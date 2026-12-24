const N = 2048, STEPS = 12, BLOCK = 128;

export async function run() {
  const fr = Math.fround;
  const f32tmp = new Float32Array(1), u32tmp = new Uint32Array(f32tmp.buffer);
  const bits = v => { f32tmp[0] = v; return '0x' + u32tmp[0].toString(16) + 'u'; };
  const H = fr(0.04);

  const wgsl = /* wgsl */`
const N: u32 = ${N}u;
const H_: u32 = ${bits(H)};
const H2: u32 = ${bits(fr(H * H))};
const REST: u32 = ${bits(3)};
const STIFF: u32 = ${bits(fr(0.002))};
const DT: u32 = ${bits(fr(0.004))};
const GRAV: u32 = ${bits(-0.5)};
const EPS: u32 = ${bits(fr(1e-12))};
const ONE: u32 = ${bits(1)};
const TWO: u32 = ${bits(2)};
const HALF: u32 = ${bits(0.5)};
const NHALF: u32 = ${bits(-0.5)};
const DAMP: u32 = ${bits(fr(0.999))};
const C65535: u32 = ${bits(65535)};
const TENTH: u32 = ${bits(fr(0.1))};
const SIGN: u32 = 0x80000000u;

@group(0) @binding(0) var<storage, read> src: array<vec4<u32>>;
@group(0) @binding(1) var<storage, read_write> dst: array<vec4<u32>>;
@group(0) @binding(2) var<storage, read_write> rp: array<vec2<u32>>;
@group(0) @binding(3) var<storage, read_write> rng: array<u32>;

// ---------- exact IEEE-754 binary32 arithmetic on bit patterns ----------
struct Num { s: u32, m: u32, e: i32 }          // value = (-1)^s * m * 2^e
struct Shifted { v: vec2<u32>, st: bool }      // v = (hi, lo)

fn unpack(a: u32) -> Num {
  let ef = (a >> 23u) & 0xffu;
  let fr = a & 0x7fffffu;
  if (ef == 0u) { return Num(a & SIGN, fr, -149); }
  return Num(a & SIGN, fr | 0x800000u, i32(ef) - 150);
}

fn msb64(v: vec2<u32>) -> i32 {
  if (v.x != 0u) { return 32 + i32(firstLeadingBit(v.x)); }
  return i32(firstLeadingBit(v.y));
}

fn shl64(v: vec2<u32>, n: u32) -> vec2<u32> {
  if (n == 0u) { return v; }
  if (n < 32u) { return vec2<u32>((v.x << n) | (v.y >> (32u - n)), v.y << n); }
  return vec2<u32>(v.y << (n - 32u), 0u);
}

fn shr64(v: vec2<u32>, n: u32) -> Shifted {
  if (n == 0u) { return Shifted(v, false); }
  if (n < 32u) {
    return Shifted(vec2<u32>(v.x >> n, (v.y >> n) | (v.x << (32u - n))), (v.y << (32u - n)) != 0u);
  }
  if (n == 32u) { return Shifted(vec2<u32>(0u, v.x), v.y != 0u); }
  if (n < 64u) {
    return Shifted(vec2<u32>(0u, v.x >> (n - 32u)), v.y != 0u || (v.x << (64u - n)) != 0u);
  }
  return Shifted(vec2<u32>(0u, 0u), (v.x | v.y) != 0u);
}

// v must be nonzero
fn roundPack(s: u32, v: vec2<u32>, e: i32, sticky: bool) -> u32 {
  let lsb = max(e + msb64(v) - 23, -149);
  let shift = lsb - e;
  var m: u32;
  if (shift <= 0) {
    m = v.y << u32(-shift);
  } else {
    let t = shr64(v, u32(shift - 1));
    let guard = t.v.y & 1u;
    m = (t.v.y >> 1u) | (t.v.x << 31u);
    if (guard == 1u && (t.st || sticky || (m & 1u) == 1u)) { m += 1u; }
  }
  if (lsb > 104) { return s | 0x7f800000u; }
  let r = (u32(lsb + 149) << 23u) + m;
  return s | min(r, 0x7f800000u);
}

fn mulWide(a: u32, b: u32) -> vec2<u32> {
  let al = a & 0xffffu; let ah = a >> 16u;
  let bl = b & 0xffffu; let bh = b >> 16u;
  let low = al * bl;
  let mid = al * bh + ah * bl;       // operands are < 2^27, no overflow
  let lo = low + (mid << 16u);
  let hi = ah * bh + (mid >> 16u) + select(0u, 1u, lo < low);
  return vec2<u32>(hi, lo);
}

fn addCore(sa: u32, a: vec2<u32>, ea: i32, sb: u32, b: vec2<u32>, eb: i32) -> u32 {
  let za = (a.x | a.y) == 0u;
  let zb = (b.x | b.y) == 0u;
  if (za && zb) { return sa & sb; }
  if (za) { return roundPack(sb, b, eb, false); }
  if (zb) { return roundPack(sa, a, ea, false); }
  let na = 61 - msb64(a);
  let nb = 61 - msb64(b);
  var x = shl64(a, u32(na)); var ex = ea - na; var sx = sa;
  var y = shl64(b, u32(nb)); var ey = eb - nb; var sy = sb;
  if (ey > ex || (ey == ex && (y.x > x.x || (y.x == x.x && y.y > x.y)))) {
    let tv = x; x = y; y = tv;
    let te = ex; ex = ey; ey = te;
    let ts = sx; sx = sy; sy = ts;
  }
  let t = shr64(y, u32(min(ex - ey, 64)));
  var r: vec2<u32>;
  if (sx == sy) {
    let lo = x.y + t.v.y;
    r = vec2<u32>(x.x + t.v.x + select(0u, 1u, lo < x.y), lo);
  } else {
    r = vec2<u32>(x.x - t.v.x - select(0u, 1u, x.y < t.v.y), x.y - t.v.y);
    if (t.st) {
      r = vec2<u32>(r.x - select(0u, 1u, r.y == 0u), r.y - 1u);
    }
  }
  if ((r.x | r.y) == 0u && !t.st) { return 0u; }
  return roundPack(sx, r, ex, t.st);
}

fn fadd(a: u32, b: u32) -> u32 {
  let x = unpack(a); let y = unpack(b);
  return addCore(x.s, vec2<u32>(0u, x.m), x.e, y.s, vec2<u32>(0u, y.m), y.e);
}
fn fsub(a: u32, b: u32) -> u32 { return fadd(a, b ^ SIGN); }

fn fmul(a: u32, b: u32) -> u32 {
  let x = unpack(a); let y = unpack(b);
  let s = x.s ^ y.s;
  if (x.m == 0u || y.m == 0u) { return s; }
  return roundPack(s, mulWide(x.m, y.m), x.e + y.e, false);
}

fn sfma(a: u32, b: u32, c: u32) -> u32 {
  let x = unpack(a); let y = unpack(b); let z = unpack(c);
  return addCore(x.s ^ y.s, mulWide(x.m, y.m), x.e + y.e, z.s, vec2<u32>(0u, z.m), z.e);
}

fn fdiv(a: u32, b: u32) -> u32 {
  var x = unpack(a); var y = unpack(b);
  let s = x.s ^ y.s;
  if (x.m == 0u) { return s; }
  if (y.m == 0u) { return s | 0x7f800000u; }
  let nx = 23u - firstLeadingBit(x.m); x.m <<= nx; x.e -= i32(nx);
  let ny = 23u - firstLeadingBit(y.m); y.m <<= ny; y.e -= i32(ny);
  var q = x.m / y.m;
  var r = x.m % y.m;
  for (var k = 0; k < 3; k++) {
    r <<= 8u;
    q = (q << 8u) | (r / y.m);
    r %= y.m;
  }
  r <<= 2u;
  q = (q << 2u) | (r / y.m);
  r %= y.m;
  return roundPack(s, vec2<u32>(0u, q), x.e - y.e - 26, r != 0u);
}

fn fsqrt(a: u32) -> u32 {
  var x = unpack(a);
  if (x.m == 0u) { return a; }
  let n = 23u - firstLeadingBit(x.m); x.m <<= n; x.e -= i32(n);
  if ((x.e & 1) != 0) { x.m <<= 1u; x.e -= 1; }
  let target_ = shl64(vec2<u32>(0u, x.m), 26u);
  var root = 0u;
  for (var bit = 25; bit >= 0; bit--) {
    let t = root | (1u << u32(bit));
    let sq = mulWide(t, t);
    if (sq.x < target_.x || (sq.x == target_.x && sq.y <= target_.y)) { root = t; }
  }
  let sq = mulWide(root, root);
  return roundPack(0u, vec2<u32>(0u, root), (x.e - 26) / 2, sq.x != target_.x || sq.y != target_.y);
}

// cheap, conservative rejection of pairs far outside radius H = 0.04
fn far(a: vec4<u32>, b: vec4<u32>) -> bool {
  let d = bitcast<vec2<f32>>(a.xy) - bitcast<vec2<f32>>(b.xy);
  return abs(d.x) > 0.05 || abs(d.y) > 0.05;
}

// ---------- kernels ----------
@compute @workgroup_size(${BLOCK})
fn density(@builtin(global_invocation_id) id: vec3<u32>) {
  let i = id.x;
  if (i >= N) { return; }
  let pi = src[i];
  var d = 0u;
  for (var j = 0u; j < N; j++) {
    let pj = src[j];
    if (far(pi, pj)) { continue; }
    let dx = fsub(pi.x, pj.x);
    let dy = fsub(pi.y, pj.y);
    let r2 = sfma(dx, dx, fmul(dy, dy));
    if (r2 < H2) {   // both non-negative: bit order == numeric order
      let q = fsub(ONE, fdiv(r2, H2));
      d = sfma(fmul(q, q), q, d);
    }
  }
  rp[i] = vec2<u32>(d, fmul(STIFF, fsub(d, REST)));
}

@compute @workgroup_size(${BLOCK})
fn advance(@builtin(global_invocation_id) id: vec3<u32>) {
  let i = id.x;
  if (i >= N) { return; }
  let p = src[i];
  let presI = rp[i].y;
  var ax = 0u;
  var ay = GRAV;
  for (var j = 0u; j < N; j++) {
    if (j == i) { continue; }
    let o = src[j];
    if (far(p, o)) { continue; }
    let dx = fsub(p.x, o.x);
    let dy = fsub(p.y, o.y);
    let r2 = sfma(dx, dx, fmul(dy, dy));
    if (r2 < H2 && r2 > EPS) {
      let r = fsqrt(r2);
      let q = fsub(ONE, fdiv(r, H_));
      let other = rp[j];
      let f = fdiv(fmul(fmul(fmul(HALF, fadd(presI, other.y)), q), q), other.x);
      ax = fadd(ax, fdiv(fmul(f, dx), r));
      ay = fadd(ay, fdiv(fmul(f, dy), r));
    }
  }
  var s = rng[i];
  s ^= s << 13u; s ^= s >> 17u; s ^= s << 5u;
  rng[i] = s;
  let lowBits = bitcast<u32>(f32(s & 0xffffu));   // exact conversion
  let kick = fmul(fsub(fdiv(lowBits, C65535), HALF), TENTH);

  var u = sfma(sfma(ax, DT, p.z), DAMP, kick);
  var v = fmul(sfma(ay, DT, p.w), DAMP);
  var px = sfma(u, DT, p.x);
  var py = sfma(v, DT, p.y);
  if (px > SIGN) { px ^= SIGN; u = fmul(NHALF, u); }                    // px < 0
  if (px < SIGN && px > ONE) { px = fsub(TWO, px); u = fmul(NHALF, u); } // px > 1
  if (py > SIGN) { py ^= SIGN; v = fmul(NHALF, v); }
  if (py < SIGN && py > ONE) { py = fsub(TWO, py); v = fmul(NHALF, v); }
  dst[i] = vec4<u32>(px, py, u, v);
}
`;

  if (!navigator.gpu) throw new Error('WebGPU is not available');
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
  if (!adapter) throw new Error('No GPU adapter');
  const device = await adapter.requestDevice();

  // host initialisation (single precision, no contraction)
  const init = new Float32Array(N * 4);
  const seeds = new Uint32Array(N);
  const spacing = fr(0.012);
  for (let i = 0; i < N; i++) {
    init[4 * i] = fr(fr(0.1) + fr((i % 64) * spacing));
    init[4 * i + 1] = fr(fr(0.05) + fr(Math.floor(i / 64) * spacing));
    seeds[i] = (Math.imul(i, 2654435761 | 0) + 12345) >>> 0;
  }

  const makeBuffer = (size, data) => {
    const b = device.createBuffer({
      size,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC,
    });
    if (data) device.queue.writeBuffer(b, 0, data);
    return b;
  };
  const state = [makeBuffer(N * 16, init), makeBuffer(N * 16)];
  const rpBuf = makeBuffer(N * 8);
  const rngBuf = makeBuffer(N * 4, seeds);

  device.pushErrorScope('validation');
  const module = device.createShaderModule({ code: wgsl });
  const bgl = device.createBindGroupLayout({
    entries: ['read-only-storage', 'storage', 'storage', 'storage'].map((type, binding) => ({
      binding, visibility: GPUShaderStage.COMPUTE, buffer: { type },
    })),
  });
  const layout = device.createPipelineLayout({ bindGroupLayouts: [bgl] });
  const [densityPipe, stepPipe] = await Promise.all(['density', 'advance'].map(entryPoint =>
    device.createComputePipelineAsync({ layout, compute: { module, entryPoint } })));
  const groups = [0, 1].map(k => device.createBindGroup({
    layout: bgl,
    entries: [state[k], state[1 - k], rpBuf, rngBuf].map((buffer, binding) => ({
      binding, resource: { buffer },
    })),
  }));
  const err = await device.popErrorScope();
  if (err) throw new Error(err.message);

  const grid = Math.ceil(N / BLOCK);
  for (let s = 0; s < STEPS; s++) {
    const enc = device.createCommandEncoder();
    for (const pipe of [densityPipe, stepPipe]) {
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, groups[s & 1]);
      pass.dispatchWorkgroups(grid);
      pass.end();
    }
    device.queue.submit([enc.finish()]);
    await device.queue.onSubmittedWorkDone();
  }

  const readback = device.createBuffer({
    size: N * 16,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });
  const enc = device.createCommandEncoder();
  enc.copyBufferToBuffer(state[STEPS & 1], 0, readback, 0, N * 16);
  device.queue.submit([enc.finish()]);
  await readback.mapAsync(GPUMapMode.READ);
  const out = new Float32Array(readback.getMappedRange().slice(0));
  readback.unmap();
  device.destroy();

  // printf "%.6f": v * 1e6 is exact in double for these floats; round half to even
  const fmt = v => {
    const neg = v < 0 || Object.is(v, -0);
    const scaled = Math.abs(v) * 1e6;
    let n = Math.floor(scaled);
    const rem = scaled - n;
    if (rem > 0.5 || (rem === 0.5 && n % 2 === 1)) n++;
    const digits = String(n).padStart(7, '0');
    return (neg ? '-' : '') + digits.slice(0, -6) + '.' + digits.slice(-6);
  };

  let text = '';
  for (let i = 0; i < N; i++) text += `${i} ${fmt(out[4 * i])} ${fmt(out[4 * i + 1])}\n`;
  return text;
}
