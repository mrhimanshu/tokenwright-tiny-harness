const N = 2048, STEPS = 12, BLOCK = 128;

const f32buf = new Float32Array(1);
const u32buf = new Uint32Array(f32buf.buffer);
const bits = (v) => { f32buf[0] = v; return u32buf[0] + 'u'; };
const fr = Math.fround;
const Hf = fr(0.04);

const WGSL = /* wgsl */`
const N = ${N}u;
const SGN = 0x80000000u;
const ONE = ${bits(1)};
const NEG_HALF = ${bits(-0.5)};
const HALF = ${bits(0.5)};
const TWO = ${bits(2)};
const H = ${bits(Hf)};
const H2 = ${bits(fr(Hf * Hf))};
const EPS = ${bits(1e-12)};
const NEG_REST = ${bits(-3)};
const STIFF = ${bits(0.002)};
const DT = ${bits(0.004)};
const GRAV = ${bits(-0.5)};
const DAMP = ${bits(0.999)};
const KICK = ${bits(0.1)};
const K65535 = ${bits(65535)};

// All floats are stored as raw IEEE-754 bit patterns.
@group(0) @binding(0) var<storage, read> src : array<vec4u>;        // x, y, vx, vy
@group(0) @binding(1) var<storage, read_write> rp : array<vec2u>;   // rho, pres
@group(0) @binding(2) var<storage, read_write> rng : array<u32>;
@group(0) @binding(3) var<storage, read_write> dst : array<vec4u>;

// m has its leading one at bit 31, with sticky information in bit 0.
fn pack(s : u32, e : i32, m : u32) -> u32 {
  if (e <= 0) { return s; }
  var r = m >> 8u;
  let low = m & 255u;
  if (low > 128u || (low == 128u && (r & 1u) == 1u)) { r += 1u; }
  return s | ((u32(e) << 23u) + (r - 0x800000u));
}

// Exact 24x24 -> 48 bit product, returned as (hi, lo).
fn mul24(a : u32, b : u32) -> vec2u {
  let a0 = a & 4095u;
  let a1 = a >> 12u;
  let b0 = b & 4095u;
  let b1 = b >> 12u;
  let p00 = a0 * b0;
  let mid = a0 * b1 + a1 * b0;
  let p11 = a1 * b1;
  var hi = (p11 >> 8u) + (mid >> 20u);
  let l1 = p00 + (mid << 12u);
  if (l1 < p00) { hi += 1u; }
  let l2 = l1 + (p11 << 24u);
  if (l2 < l1) { hi += 1u; }
  return vec2u(hi, l2);
}

// 64-bit right shift, ORing lost bits into bit 0.
fn shrJam(v : vec2u, d : u32) -> vec2u {
  if (d == 0u) { return v; }
  var r = vec2u(0u, 0u);
  var lost = 0u;
  if (d < 32u) {
    r = vec2u(v.x >> d, (v.x << (32u - d)) | (v.y >> d));
    lost = v.y << (32u - d);
  } else if (d == 32u) {
    r = vec2u(0u, v.x);
    lost = v.y;
  } else if (d < 64u) {
    r = vec2u(0u, v.x >> (d - 32u));
    lost = (v.x << (64u - d)) | v.y;
  } else {
    lost = v.x | v.y;
  }
  if (lost != 0u) { r.y |= 1u; }
  return r;
}

// Correctly rounded a * b + c.
fn ffma(a : u32, b : u32, c : u32) -> u32 {
  let ps = (a ^ b) & SGN;
  let cs = c & SGN;
  let ea = i32((a >> 23u) & 255u);
  let eb = i32((b >> 23u) & 255u);
  var ec = i32((c >> 23u) & 255u);
  if (ea == 0 || eb == 0) {
    if (ec == 0) { return ps & cs; }
    return c;
  }
  let raw = mul24((a & 0x7fffffu) | 0x800000u, (b & 0x7fffffu) | 0x800000u);
  var ep = ea + eb - 127;
  var sh = 16u;
  if ((raw.x & 0x8000u) != 0u) { sh = 15u; ep += 1; }
  let p = vec2u((raw.x << sh) | (raw.y >> (32u - sh)), raw.y << sh);
  var q = vec2u(0u, 0u);
  if (ec == 0) { ec = -1000; }
  else { q.x = ((c & 0x7fffffu) | 0x800000u) << 7u; }

  var big = p;
  var small = q;
  var e = ep;
  var es = ec;
  var s = ps;
  if (ep < ec || (ep == ec && (p.x < q.x || (p.x == q.x && p.y < q.y)))) {
    big = q;
    small = p;
    e = ec;
    es = ep;
    s = cs;
  }
  small = shrJam(small, u32(e - es));
  var hi = 0u;
  var lo = 0u;
  if (ps == cs) {
    lo = big.y + small.y;
    hi = big.x + small.x + select(0u, 1u, lo < big.y);
  } else {
    lo = big.y - small.y;
    hi = big.x - small.x - select(0u, 1u, big.y < small.y);
  }
  if (hi == 0u) {
    if (lo == 0u) { return 0u; }
    hi = lo;
    lo = 0u;
    e -= 32;
  }
  let n = countLeadingZeros(hi);
  if (n > 0u) {
    hi = (hi << n) | (lo >> (32u - n));
    lo = lo << n;
  }
  e += 1 - i32(n);
  return pack(s, e, hi | select(0u, 1u, lo != 0u));
}

fn fadd(a : u32, b : u32) -> u32 { return ffma(a, ONE, b); }
fn fsub(a : u32, b : u32) -> u32 { return ffma(a, ONE, b ^ SGN); }
fn fmul(a : u32, b : u32) -> u32 { return ffma(a, b, (a ^ b) & SGN); }

// Correctly rounded a / b (b is never zero here).
fn fdiv(a : u32, b : u32) -> u32 {
  let s = (a ^ b) & SGN;
  let ea = i32((a >> 23u) & 255u);
  let eb = i32((b >> 23u) & 255u);
  if (ea == 0) { return s; }
  var rem = (a & 0x7fffffu) | 0x800000u;
  let mb = (b & 0x7fffffu) | 0x800000u;
  var e = ea - eb + 127;
  if (rem < mb) { rem = rem << 1u; e -= 1; }
  var q = 0u;
  for (var i = 0u; i < 26u; i++) {
    q = q << 1u;
    if (rem >= mb) { rem -= mb; q |= 1u; }
    rem = rem << 1u;
  }
  return pack(s, e, (q << 6u) | select(0u, 1u, rem != 0u));
}

// Correctly rounded sqrt of a positive normal number.
fn fsqrt(a : u32) -> u32 {
  var e = i32((a >> 23u) & 255u) - 127;
  var m = (a & 0x7fffffu) | 0x800000u;
  if ((e & 1) != 0) { m = m << 1u; e -= 1; }
  var top = m << 7u;
  var rem = 0u;
  var root = 0u;
  for (var i = 0u; i < 26u; i++) {
    rem = (rem << 2u) | (top >> 30u);
    top = top << 2u;
    let t = (root << 2u) | 1u;
    root = root << 1u;
    if (rem >= t) { rem -= t; root |= 1u; }
  }
  return pack(0u, (e >> 1u) + 127, (root << 6u) | select(0u, 1u, rem != 0u));
}

// Exact for the 16-bit values used here.
fn fromU32(v : u32) -> u32 {
  if (v == 0u) { return 0u; }
  let n = countLeadingZeros(v);
  return pack(0u, 158 - i32(n), v << n);
}

// Conservative rejection only; H*H is 0.0016.
fn tooFar(a : vec2u, b : vec2u) -> bool {
  let d = bitcast<vec2f>(a) - bitcast<vec2f>(b);
  return d.x * d.x + d.y * d.y > 0.0017;
}

@compute @workgroup_size(${BLOCK})
fn density(@builtin(global_invocation_id) gid : vec3u) {
  let i = gid.x;
  if (i >= N) { return; }
  let pi = src[i].xy;
  var d = 0u;
  for (var j = 0u; j < N; j++) {
    let pj = src[j].xy;
    if (tooFar(pi, pj)) { continue; }
    let dx = fsub(pi.x, pj.x);
    let dy = fsub(pi.y, pj.y);
    let r2 = ffma(dx, dx, fmul(dy, dy));
    if (r2 < H2) {
      let q = fsub(ONE, fdiv(r2, H2));
      d = ffma(fmul(q, q), q, d);
    }
  }
  rp[i] = vec2u(d, fmul(STIFF, fadd(d, NEG_REST)));
}

@compute @workgroup_size(${BLOCK})
fn advance(@builtin(global_invocation_id) gid : vec3u) {
  let i = gid.x;
  if (i >= N) { return; }
  let me = src[i];
  let presI = rp[i].y;
  var ax = 0u;
  var ay = GRAV;
  for (var j = 0u; j < N; j++) {
    if (j == i) { continue; }
    let pj = src[j].xy;
    if (tooFar(me.xy, pj)) { continue; }
    let dx = fsub(me.x, pj.x);
    let dy = fsub(me.y, pj.y);
    let r2 = ffma(dx, dx, fmul(dy, dy));
    if (r2 < H2 && r2 > EPS) {
      let r = fsqrt(r2);
      let q = fsub(ONE, fdiv(r, H));
      let o = rp[j];
      let f = fdiv(fmul(fmul(fmul(HALF, fadd(presI, o.y)), q), q), o.x);
      ax = fadd(ax, fdiv(fmul(f, dx), r));
      ay = fadd(ay, fdiv(fmul(f, dy), r));
    }
  }

  var s = rng[i];
  s ^= s << 13u;
  s ^= s >> 17u;
  s ^= s << 5u;
  rng[i] = s;
  let kick = fmul(fadd(fdiv(fromU32(s & 0xffffu), K65535), NEG_HALF), KICK);

  var u = ffma(ffma(ax, DT, me.z), DAMP, kick);
  var v = fmul(ffma(ay, DT, me.w), DAMP);
  var px = ffma(u, DT, me.x);
  var py = ffma(v, DT, me.y);
  if (px > SGN) { px ^= SGN; u = fmul(NEG_HALF, u); }
  if (px < SGN && px > ONE) { px = fsub(TWO, px); u = fmul(NEG_HALF, u); }
  if (py > SGN) { py ^= SGN; v = fmul(NEG_HALF, v); }
  if (py < SGN && py > ONE) { py = fsub(TWO, py); v = fmul(NEG_HALF, v); }
  dst[i] = vec4u(px, py, u, v);
}
`;

// printf("%.6f") for a float: v * 1e6 is exact in a double; ties go to even.
function fmt6(v) {
  const neg = v < 0 || Object.is(v, -0);
  const t = Math.abs(v) * 1e6;
  let n = Math.floor(t);
  const d = t - n;
  if (d > 0.5 || (d === 0.5 && n % 2 === 1)) n++;
  const s = String(n).padStart(7, '0');
  return (neg ? '-' : '') + s.slice(0, -6) + '.' + s.slice(-6);
}

export async function run() {
  if (!navigator.gpu) throw new Error('WebGPU is not available');
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error('No WebGPU adapter found');
  const device = await adapter.requestDevice();

  try {
    device.pushErrorScope('validation');

    const init = new Float32Array(N * 4);
    const seeds = new Uint32Array(N);
    const spacing = fr(0.012);
    for (let i = 0; i < N; i++) {
      init[i * 4] = fr(fr(0.1) + fr((i % 64) * spacing));
      init[i * 4 + 1] = fr(fr(0.05) + fr(Math.floor(i / 64) * spacing));
      seeds[i] = (Math.imul(i, 2654435761) + 12345) >>> 0;
    }

    const S = GPUBufferUsage.STORAGE;
    const usage = S | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC;
    const state = [0, 1].map(() => device.createBuffer({ size: N * 16, usage }));
    const rp = device.createBuffer({ size: N * 8, usage });
    const rng = device.createBuffer({ size: N * 4, usage });
    const readback = device.createBuffer({
      size: N * 16,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });
    device.queue.writeBuffer(state[0], 0, init);
    device.queue.writeBuffer(rng, 0, seeds);

    const module = device.createShaderModule({ code: WGSL });
    const [densityPipe, stepPipe] = await Promise.all(
      ['density', 'advance'].map((entryPoint) =>
        device.createComputePipelineAsync({
          layout: 'auto',
          compute: { module, entryPoint },
        })));

    const bind = (pipe, buffers) => device.createBindGroup({
      layout: pipe.getBindGroupLayout(0),
      entries: buffers.map((buffer, binding) => ({ binding, resource: { buffer } })),
    });
    const densityBG = [0, 1].map((k) => bind(densityPipe, [state[k], rp]));
    const stepBG = [0, 1].map((k) => bind(stepPipe, [state[k], rp, rng, state[1 - k]]));

    const groups = Math.ceil(N / BLOCK);
    for (let s = 0; s < STEPS; s++) {
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(densityPipe);
      pass.setBindGroup(0, densityBG[s & 1]);
      pass.dispatchWorkgroups(groups);
      pass.setPipeline(stepPipe);
      pass.setBindGroup(0, stepBG[s & 1]);
      pass.dispatchWorkgroups(groups);
      pass.end();
      device.queue.submit([enc.finish()]);
    }

    const enc = device.createCommandEncoder();
    enc.copyBufferToBuffer(state[STEPS & 1], 0, readback, 0, N * 16);
    device.queue.submit([enc.finish()]);

    const err = await device.popErrorScope();
    if (err) throw new Error(err.message);

    await readback.mapAsync(GPUMapMode.READ);
    const out = new Float32Array(readback.getMappedRange());
    let text = '';
    for (let i = 0; i < N; i++) {
      text += `${i} ${fmt6(out[i * 4])} ${fmt6(out[i * 4 + 1])}\n`;
    }
    readback.unmap();
    return text;
  } finally {
    device.destroy();
  }
}
