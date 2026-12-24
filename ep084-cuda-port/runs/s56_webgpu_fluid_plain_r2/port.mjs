const N = 2048, STEPS = 12, BLOCK = 128;

const fr = Math.fround;
const bitsOf = v => new Uint32Array(new Float32Array([v]).buffer)[0];
const hex = v => `0x${bitsOf(v).toString(16)}u`;

const H = fr(0.04);

const COMMON = /* wgsl */`
const N: u32 = ${N}u;
const ONE: u32 = ${hex(1)};
const TWO: u32 = ${hex(2)};
const HALF: u32 = ${hex(0.5)};
const NEG_HALF: u32 = ${hex(-0.5)};
const HH: u32 = ${hex(H)};
const H2: u32 = ${hex(fr(H * H))};
const REST: u32 = ${hex(fr(3.0))};
const STIFF: u32 = ${hex(fr(0.002))};
const DT: u32 = ${hex(fr(0.004))};
const GRAV: u32 = ${hex(fr(-0.5))};
const TINY: u32 = ${hex(fr(1e-12))};
const DAMP: u32 = ${hex(fr(0.999))};
const KICK: u32 = ${hex(fr(0.1))};
const U16MAX: u32 = ${hex(65535)};
const SIGN: u32 = 0x80000000u;

// 64-bit helpers: vec2u(lo, hi)
fn msb64(v: vec2u) -> u32 {
  if (v.y != 0u) { return 32u + firstLeadingBit(v.y); }
  return firstLeadingBit(v.x);
}
fn shl64(v: vec2u, n: u32) -> vec2u {
  if (n == 0u) { return v; }
  if (n >= 32u) { return vec2u(0u, v.x << (n - 32u)); }
  return vec2u(v.x << n, (v.y << n) | (v.x >> (32u - n)));
}
// right shift, OR-ing all lost bits into the lowest bit
fn shr64s(v: vec2u, n: u32) -> vec2u {
  if (n == 0u) { return v; }
  if (n >= 64u) { return vec2u(u32((v.x | v.y) != 0u), 0u); }
  if (n >= 32u) {
    let m = n - 32u;
    let lost = v.x != 0u || (v.y & ((1u << m) - 1u)) != 0u;
    return vec2u((v.y >> m) | u32(lost), 0u);
  }
  let lost = (v.x & ((1u << n) - 1u)) != 0u;
  return vec2u((v.x >> n) | (v.y << (32u - n)) | u32(lost), v.y >> n);
}
fn add64(a: vec2u, b: vec2u) -> vec2u {
  let lo = a.x + b.x;
  return vec2u(lo, a.y + b.y + u32(lo < a.x));
}
fn sub64(a: vec2u, b: vec2u) -> vec2u {
  return vec2u(a.x - b.x, a.y - b.y - u32(a.x < b.x));
}
fn less64(a: vec2u, b: vec2u) -> bool {
  return a.y < b.y || (a.y == b.y && a.x < b.x);
}
// product of two values below 2^26
fn mulwide(a: u32, b: u32) -> vec2u {
  let al = a & 0xfffu; let ah = a >> 12u;
  let bl = b & 0xfffu; let bh = b >> 12u;
  let lo = al * bl;
  let mid = al * bh + ah * bl;
  let hi = ah * bh;
  let t = lo + ((mid & 0xfffffu) << 12u);
  let low = t + (hi << 24u);
  let high = (mid >> 20u) + (hi >> 8u) + u32(t < lo) + u32(low < t);
  return vec2u(low, high);
}

// round M * 2^E (M != 0) to the nearest float, ties to even
fn rpack(sg: u32, M: vec2u, E: i32) -> u32 {
  let p = i32(msb64(M));
  let e = p + E;
  var sh: i32;
  if (e >= -126) { sh = p - 23; } else { sh = -149 - E; }
  var q: u32;
  if (sh <= 0) {
    q = M.x << u32(-sh);
  } else {
    var t: u32;
    if (sh >= 2) { t = shr64s(M, u32(sh - 2)).x; } else { t = M.x << 1u; }
    q = t >> 2u;
    let rem = t & 3u;
    if (rem > 2u || (rem == 2u && (q & 1u) == 1u)) { q += 1u; }
  }
  if (e > 127) { return sg | 0x7f800000u; }
  var bits = q;
  if (e >= -126) { bits = (u32(e + 126) << 23u) + q; }
  return sg | min(bits, 0x7f800000u);
}

struct Num { m: u32, e: i32 }
fn unpk(a: u32) -> Num {
  let f = (a >> 23u) & 255u;
  let m = a & 0x7fffffu;
  if (f == 0u) { return Num(m, -149); }
  return Num(m | 0x800000u, i32(f) - 150);
}
fn norm(a: u32) -> Num {
  var n = unpk(a);
  let s = 23u - firstLeadingBit(n.m);
  n.m = n.m << s;
  n.e -= i32(s);
  return n;
}

fn fmul(a: u32, b: u32) -> u32 {
  let sg = (a ^ b) & SIGN;
  let x = unpk(a); let y = unpk(b);
  if (x.m == 0u || y.m == 0u) { return sg; }
  return rpack(sg, mulwide(x.m, y.m), x.e + y.e);
}

fn sfma(a: u32, b: u32, c: u32) -> u32 {
  let sp = (a ^ b) & SIGN;
  let sc = c & SIGN;
  let x = unpk(a); let y = unpk(b); let z = unpk(c);
  if (x.m == 0u || y.m == 0u) {
    if (z.m != 0u) { return c; }
    return sp & sc;
  }
  var P = mulwide(x.m, y.m);
  if (z.m == 0u) { return rpack(sp, P, x.e + y.e); }
  let kp = 61u - msb64(P);
  P = shl64(P, kp);
  var Ep = x.e + y.e - i32(kp);
  var C = vec2u(z.m, 0u);
  let kc = 61u - msb64(C);
  C = shl64(C, kc);
  var Ec = z.e - i32(kc);

  var A = P; var B = C; var Ea = Ep; var Eb = Ec; var sa = sp; var sb = sc;
  if (Ep < Ec || (Ep == Ec && less64(P, C))) {
    A = C; B = P; Ea = Ec; Eb = Ep; sa = sc; sb = sp;
  }
  B = shr64s(B, u32(Ea - Eb));
  var R: vec2u;
  if (sa == sb) { R = add64(A, B); } else { R = sub64(A, B); }
  if ((R.x | R.y) == 0u) { return 0u; }
  return rpack(sa, R, Ea);
}

fn fadd(a: u32, b: u32) -> u32 { return sfma(a, ONE, b); }
fn fsub(a: u32, b: u32) -> u32 { return sfma(a, ONE, b ^ SIGN); }

fn fdiv(a: u32, b: u32) -> u32 {
  let sg = (a ^ b) & SIGN;
  if ((a & 0x7fffffffu) == 0u) { return sg; }
  var x = norm(a);
  let y = norm(b);
  if (x.m < y.m) { x.m = x.m << 1u; x.e -= 1; }
  var r = x.m;
  var q = 0u;
  for (var i = 0u; i < 26u; i++) {
    q = q << 1u;
    if (r >= y.m) { r -= y.m; q |= 1u; }
    r = r << 1u;
  }
  return rpack(sg, vec2u((q << 1u) | u32(r != 0u), 0u), x.e - y.e - 26);
}

fn fsqrt(a: u32) -> u32 {
  if ((a & 0x7fffffffu) == 0u) { return a; }
  var x = norm(a);
  if ((x.e & 1) != 0) { x.m = x.m << 1u; x.e -= 1; }
  let goal = shl64(vec2u(x.m, 0u), 26u);
  var s = 0u;
  for (var bit = 25i; bit >= 0; bit--) {
    let t = s | (1u << u32(bit));
    if (!less64(goal, mulwide(t, t))) { s = t; }
  }
  let sq = mulwide(s, s);
  let inexact = sq.x != goal.x || sq.y != goal.y;
  return rpack(0u, vec2u((s << 1u) | u32(inexact), 0u), (x.e - 26) / 2 - 1);
}

// Cheap, conservative rejection of pairs that are clearly farther than H.
fn far(a: vec2u, b: vec2u) -> bool {
  let d = bitcast<vec2f>(a) - bitcast<vec2f>(b);
  return dot(d, d) > 0.0018;
}
`;

const DENSITY = COMMON + /* wgsl */`
@group(0) @binding(0) var<storage, read> src: array<vec4u>;
@group(0) @binding(2) var<storage, read_write> dens: array<vec2u>;

@compute @workgroup_size(${BLOCK})
fn main(@builtin(global_invocation_id) gid: vec3u) {
  let i = gid.x;
  if (i >= N) { return; }
  let pi = src[i].xy;
  var d = 0u;
  for (var j = 0u; j < N; j++) {
    let pj = src[j].xy;
    if (far(pi, pj)) { continue; }
    let dx = fsub(pi.x, pj.x);
    let dy = fsub(pi.y, pj.y);
    let r2 = sfma(dx, dx, fmul(dy, dy));
    if (r2 < H2) {
      let q = fsub(ONE, fdiv(r2, H2));
      d = sfma(fmul(q, q), q, d);
    }
  }
  dens[i] = vec2u(d, fmul(STIFF, fsub(d, REST)));
}
`;

const STEP = COMMON + /* wgsl */`
@group(0) @binding(0) var<storage, read> src: array<vec4u>;
@group(0) @binding(1) var<storage, read_write> dst: array<vec4u>;
@group(0) @binding(2) var<storage, read> dens: array<vec2u>;
@group(0) @binding(3) var<storage, read_write> rng: array<u32>;

fn isNeg(a: u32) -> bool { return a > SIGN; }
fn gtOne(a: u32) -> bool { return a < SIGN && a > ONE; }

@compute @workgroup_size(${BLOCK})
fn main(@builtin(global_invocation_id) gid: vec3u) {
  let i = gid.x;
  if (i >= N) { return; }
  let me = src[i];
  let presI = dens[i].y;
  var ax = 0u;
  var ay = GRAV;
  for (var j = 0u; j < N; j++) {
    if (j == i) { continue; }
    let pj = src[j].xy;
    if (far(me.xy, pj)) { continue; }
    let dx = fsub(me.x, pj.x);
    let dy = fsub(me.y, pj.y);
    let r2 = sfma(dx, dx, fmul(dy, dy));
    if (r2 < H2 && r2 > TINY) {
      let r = fsqrt(r2);
      let q = fsub(ONE, fdiv(r, HH));
      let dj = dens[j];
      let f = fdiv(fmul(fmul(fmul(HALF, fadd(presI, dj.y)), q), q), dj.x);
      ax = fadd(ax, fdiv(fmul(f, dx), r));
      ay = fadd(ay, fdiv(fmul(f, dy), r));
    }
  }
  var s = rng[i];
  s ^= s << 13u;
  s ^= s >> 17u;
  s ^= s << 5u;
  rng[i] = s;
  let low = bitcast<u32>(f32(s & 0xffffu));
  let kick = fmul(fsub(fdiv(low, U16MAX), HALF), KICK);

  var u = sfma(sfma(ax, DT, me.z), DAMP, kick);
  var v = fmul(sfma(ay, DT, me.w), DAMP);
  var px = sfma(u, DT, me.x);
  var py = sfma(v, DT, me.y);
  if (isNeg(px)) { px ^= SIGN; u = fmul(NEG_HALF, u); }
  if (gtOne(px)) { px = fsub(TWO, px); u = fmul(NEG_HALF, u); }
  if (isNeg(py)) { py ^= SIGN; v = fmul(NEG_HALF, v); }
  if (gtOne(py)) { py = fsub(TWO, py); v = fmul(NEG_HALF, v); }
  dst[i] = vec4u(px, py, u, v);
}
`;

// printf("%.6f") for a float: exact value, ties to even
function fmt6(v) {
  const neg = v < 0 || Object.is(v, -0);
  const s = Math.abs(v) * 1e6; // exact in double for a float input
  let n = Math.floor(s);
  const frac = s - n;
  if (frac > 0.5 || (frac === 0.5 && n % 2 === 1)) n += 1;
  const ip = Math.floor(n / 1e6);
  const fp = String(n - ip * 1e6).padStart(6, "0");
  return `${neg ? "-" : ""}${ip}.${fp}`;
}

export async function run() {
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
  if (!adapter) throw new Error("No WebGPU adapter");
  const device = await adapter.requestDevice();
  device.pushErrorScope("validation");

  // Host initialisation (float arithmetic, no FMA)
  const init = new Float32Array(N * 4);
  const seeds = new Uint32Array(N);
  for (let i = 0; i < N; i++) {
    init[4 * i] = fr(fr(0.1) + fr((i % 64) * fr(0.012)));
    init[4 * i + 1] = fr(fr(0.05) + fr(Math.floor(i / 64) * fr(0.012)));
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
  const dens = makeBuffer(N * 8);
  const rng = makeBuffer(N * 4, seeds);

  const makePipeline = code => device.createComputePipelineAsync({
    layout: "auto",
    compute: { module: device.createShaderModule({ code }), entryPoint: "main" },
  });
  const densityPipe = await makePipeline(DENSITY);
  const stepPipe = await makePipeline(STEP);

  const bind = (pipe, entries) => device.createBindGroup({
    layout: pipe.getBindGroupLayout(0),
    entries: entries.map(([binding, buffer]) => ({ binding, resource: { buffer } })),
  });
  const densityBG = [0, 1].map(k => bind(densityPipe, [[0, state[k]], [2, dens]]));
  const stepBG = [0, 1].map(k =>
    bind(stepPipe, [[0, state[k]], [1, state[1 - k]], [2, dens], [3, rng]]));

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
    await device.queue.onSubmittedWorkDone();
  }

  const read = device.createBuffer({
    size: N * 16,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });
  const enc = device.createCommandEncoder();
  enc.copyBufferToBuffer(state[STEPS & 1], 0, read, 0, N * 16);
  device.queue.submit([enc.finish()]);

  const error = await device.popErrorScope();
  if (error) throw new Error(error.message);

  await read.mapAsync(GPUMapMode.READ);
  const out = new Float32Array(read.getMappedRange());
  let text = "";
  for (let i = 0; i < N; i++) {
    text += `${i} ${fmt6(out[4 * i])} ${fmt6(out[4 * i + 1])}\n`;
  }
  read.unmap();
  device.destroy();
  return text;
}
