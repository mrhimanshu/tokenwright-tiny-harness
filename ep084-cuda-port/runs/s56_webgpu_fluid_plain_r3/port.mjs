const N = 2048, STEPS = 12, BLOCK = 128;

const f32buf = new Float32Array(1);
const u32buf = new Uint32Array(f32buf.buffer);
const bits = v => { f32buf[0] = v; return u32buf[0]; };
const fr = Math.fround;

function shaderSource() {
  const H = fr(0.04), REST = fr(3.0), STIFF = fr(0.002), DT = fr(0.004), GRAV = fr(-0.5);
  const c = v => `${bits(v)}u`;
  return /* wgsl */`
const N: u32 = ${N}u;
const SIGN: u32 = 0x80000000u;
const ONE: u32 = ${c(1)};
const TWO: u32 = ${c(2)};
const HALF: u32 = ${c(0.5)};
const NHALF: u32 = ${c(-0.5)};
const H_: u32 = ${c(H)};
const H2: u32 = ${c(fr(H * H))};
const REST: u32 = ${c(REST)};
const STIFF: u32 = ${c(STIFF)};
const DT: u32 = ${c(DT)};
const GRAV: u32 = ${c(GRAV)};
const TINY: u32 = ${c(fr(1e-12))};
const DAMP: u32 = ${c(fr(0.999))};
const C65535: u32 = ${c(65535)};
const TENTH: u32 = ${c(fr(0.1))};

@group(0) @binding(0) var<storage, read> state: array<vec4<u32>>;
@group(0) @binding(1) var<storage, read_write> dens: array<vec2<u32>>;
@group(0) @binding(2) var<storage, read_write> rng: array<u32>;
@group(0) @binding(3) var<storage, read_write> nstate: array<vec4<u32>>;

// ---- 64-bit helpers: vec2<u32>(lo, hi) ----
fn add64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  let lo = a.x + b.x;
  return vec2<u32>(lo, a.y + b.y + select(0u, 1u, lo < a.x));
}
fn sub64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  return vec2<u32>(a.x - b.x, a.y - b.y - select(0u, 1u, a.x < b.x));
}
fn shl64(v: vec2<u32>, n: u32) -> vec2<u32> {
  if (n == 0u) { return v; }
  if (n >= 32u) { return vec2<u32>(0u, v.x << (n - 32u)); }
  return vec2<u32>(v.x << n, (v.y << n) | (v.x >> (32u - n)));
}
fn shr_sticky(v: vec2<u32>, n: u32) -> vec2<u32> {
  if (n == 0u) { return v; }
  if (n >= 64u) { return vec2<u32>(select(0u, 1u, (v.x | v.y) != 0u), 0u); }
  var lo: u32; var hi: u32; var lost: bool;
  if (n >= 32u) {
    let k = n - 32u;
    lo = v.y >> k; hi = 0u;
    lost = v.x != 0u;
    if (k > 0u) { lost = lost || (v.y << (32u - k)) != 0u; }
  } else {
    lo = (v.x >> n) | (v.y << (32u - n));
    hi = v.y >> n;
    lost = (v.x << (32u - n)) != 0u;
  }
  return vec2<u32>(lo | select(0u, 1u, lost), hi);
}
fn clz64(v: vec2<u32>) -> u32 {
  if (v.y != 0u) { return countLeadingZeros(v.y); }
  return 32u + countLeadingZeros(v.x);
}
fn mul24(a: u32, b: u32) -> vec2<u32> {
  let a0 = a & 0xFFFu; let a1 = a >> 12u;
  let b0 = b & 0xFFFu; let b1 = b >> 12u;
  let mid = a0 * b1 + a1 * b0;
  let hi = a1 * b1;
  var r = vec2<u32>(a0 * b0, 0u);
  r = add64(r, vec2<u32>(mid << 12u, mid >> 20u));
  r = add64(r, vec2<u32>(hi << 24u, hi >> 8u));
  return r;
}

// round S * 2^E (S != 0) to nearest-even binary32
fn round_pack(sign: u32, S: vec2<u32>, E: i32) -> u32 {
  let p = 63 - i32(clz64(S));
  let q = max(E + p - 23, -149);
  let sh = q - E;
  var m: u32;
  if (sh <= 0) {
    m = shl64(S, u32(-sh)).x;
  } else {
    var t: vec2<u32>;
    if (sh >= 2) { t = shr_sticky(S, u32(sh - 2)); } else { t = shl64(S, 1u); }
    m = (t.x >> 2u) | (t.y << 30u);
    let rb = t.x & 3u;
    if (rb > 2u || (rb == 2u && (m & 1u) == 1u)) { m += 1u; }
  }
  if (q + 149 >= 254) { return sign | 0x7F800000u; }
  let r = (u32(q + 149) << 23u) + m;
  return sign | min(r, 0x7F800000u);
}

fn mant(a: u32) -> u32 {
  let f = a & 0x7FFFFFu;
  if ((a & 0x7F800000u) == 0u) { return f; }
  return f | 0x800000u;
}
fn expo(a: u32) -> i32 { return max(i32((a >> 23u) & 255u), 1) - 150; }
fn is_nan(a: u32) -> bool { return (a & 0x7FFFFFFFu) > 0x7F800000u; }
fn is_inf(a: u32) -> bool { return (a & 0x7FFFFFFFu) == 0x7F800000u; }
fn is_zero(a: u32) -> bool { return (a & 0x7FFFFFFFu) == 0u; }

// a*b + c with a single rounding
fn ffma(a: u32, b: u32, c: u32) -> u32 {
  let sp = (a ^ b) & SIGN;
  let sc = c & SIGN;
  if (((a >> 23u) & 255u) == 255u || ((b >> 23u) & 255u) == 255u || ((c >> 23u) & 255u) == 255u) {
    if (is_nan(a) || is_nan(b) || is_nan(c)) { return 0x7FC00000u; }
    if (is_inf(a) || is_inf(b)) {
      if (is_zero(a) || is_zero(b) || (is_inf(c) && sc != sp)) { return 0x7FC00000u; }
      return sp | 0x7F800000u;
    }
    return c;
  }
  let ma = mant(a); let mb = mant(b); let mc = mant(c);
  if (ma == 0u || mb == 0u) {
    if (mc == 0u) { return sp & sc; }
    return c;
  }
  var P = mul24(ma, mb);
  var Ep = expo(a) + expo(b);
  if (mc == 0u) { return round_pack(sp, P, Ep); }
  let lp = clz64(P) - 2u;
  P = shl64(P, lp); Ep -= i32(lp);
  var C = vec2<u32>(mc, 0u);
  let lc = clz64(C) - 2u;
  C = shl64(C, lc);
  let Ec = expo(c) - i32(lc);

  var M1 = P; var E1 = Ep; var s1 = sp;
  var M2 = C; var E2 = Ec; var s2 = sc;
  if (Ec > Ep || (Ec == Ep && (C.y > P.y || (C.y == P.y && C.x > P.x)))) {
    M1 = C; E1 = Ec; s1 = sc;
    M2 = P; E2 = Ep; s2 = sp;
  }
  M2 = shr_sticky(M2, u32(E1 - E2));
  var S: vec2<u32>;
  if (s1 == s2) { S = add64(M1, M2); } else { S = sub64(M1, M2); }
  if ((S.x | S.y) == 0u) { return 0u; }
  return round_pack(s1, S, E1);
}
fn fadd(a: u32, b: u32) -> u32 { return ffma(a, ONE, b); }
fn fsub(a: u32, b: u32) -> u32 { return ffma(a, ONE, b ^ SIGN); }
fn fmul(a: u32, b: u32) -> u32 { return ffma(a, b, (a ^ b) & SIGN); }

fn fdiv(a: u32, b: u32) -> u32 {
  let s = (a ^ b) & SIGN;
  if (is_nan(a) || is_nan(b)) { return 0x7FC00000u; }
  if (is_inf(a)) { if (is_inf(b)) { return 0x7FC00000u; } return s | 0x7F800000u; }
  if (is_inf(b)) { return s; }
  if (is_zero(b)) { if (is_zero(a)) { return 0x7FC00000u; } return s | 0x7F800000u; }
  if (is_zero(a)) { return s; }
  var ma = mant(a); var mb = mant(b);
  let na = countLeadingZeros(ma) - 8u; let nb = countLeadingZeros(mb) - 8u;
  ma = ma << na; mb = mb << nb;
  let ea = expo(a) - i32(na); let eb = expo(b) - i32(nb);
  var q = ma / mb;
  var r = ma % mb;
  for (var k = 0; k < 3; k++) {
    let t = r << 8u;
    q = (q << 8u) | (t / mb);
    r = t % mb;
  }
  let t = r << 2u;
  q = (q << 2u) | (t / mb);
  r = t % mb;
  let S = vec2<u32>((q << 1u) | select(0u, 1u, r != 0u), 0u);
  return round_pack(s, S, ea - eb - 27);
}

fn fsqrt(a: u32) -> u32 {
  if (is_zero(a)) { return a; }
  if (is_nan(a) || (a & SIGN) != 0u) { return 0x7FC00000u; }
  if (is_inf(a)) { return a; }
  var m = mant(a);
  let n = countLeadingZeros(m) - 8u;
  m = m << n;
  var e = expo(a) - i32(n);
  if ((e & 1) != 0) { m = m << 1u; e -= 1; }
  var root = 0u; var rem = 0u;
  for (var i = 0u; i < 27u; i++) {
    var pair = 0u;
    if (i < 13u) { pair = (m >> (24u - 2u * i)) & 3u; }
    rem = (rem << 2u) | pair;
    let trial = (root << 2u) | 1u;
    root = root << 1u;
    if (rem >= trial) { rem -= trial; root |= 1u; }
  }
  let S = vec2<u32>((root << 1u) | select(0u, 1u, rem != 0u), 0u);
  return round_pack(0u, S, (e - 28) / 2 - 1);
}

fn key(a: u32) -> i32 {
  let m = i32(a & 0x7FFFFFFFu);
  if ((a & SIGN) != 0u) { return -m; }
  return m;
}
fn flt(a: u32, b: u32) -> bool { return !is_nan(a) && !is_nan(b) && key(a) < key(b); }

// cheap conservative rejection (H*H = 0.0016)
fn far_away(a: vec4<u32>, b: vec4<u32>) -> bool {
  let dx = bitcast<f32>(a.x) - bitcast<f32>(b.x);
  let dy = bitcast<f32>(a.y) - bitcast<f32>(b.y);
  return dx * dx + dy * dy > 0.0017;
}

@compute @workgroup_size(${BLOCK})
fn density(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let pi = state[i];
  var d = 0u;
  for (var j = 0u; j < N; j++) {
    let pj = state[j];
    if (far_away(pi, pj)) { continue; }
    let dx = fsub(pi.x, pj.x);
    let dy = fsub(pi.y, pj.y);
    let r2 = ffma(dx, dx, fmul(dy, dy));
    if (flt(r2, H2)) {
      let q = fsub(ONE, fdiv(r2, H2));
      d = ffma(fmul(q, q), q, d);
    }
  }
  dens[i] = vec2<u32>(d, fmul(STIFF, fsub(d, REST)));
}

@compute @workgroup_size(${BLOCK})
fn step_main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let pi = state[i];
  let presi = dens[i].y;
  var ax = 0u;
  var ay = GRAV;
  for (var j = 0u; j < N; j++) {
    if (j == i) { continue; }
    let pj = state[j];
    if (far_away(pi, pj)) { continue; }
    let dx = fsub(pi.x, pj.x);
    let dy = fsub(pi.y, pj.y);
    let r2 = ffma(dx, dx, fmul(dy, dy));
    if (flt(r2, H2) && flt(TINY, r2)) {
      let r = fsqrt(r2);
      let q = fsub(ONE, fdiv(r, H_));
      let dj = dens[j];
      let f = fdiv(fmul(fmul(fmul(HALF, fadd(presi, dj.y)), q), q), dj.x);
      ax = fadd(ax, fdiv(fmul(f, dx), r));
      ay = fadd(ay, fdiv(fmul(f, dy), r));
    }
  }
  var s = rng[i];
  s ^= s << 13u; s ^= s >> 17u; s ^= s << 5u;
  rng[i] = s;
  let lowf = bitcast<u32>(f32(s & 0xFFFFu));
  let kick = fmul(fsub(fdiv(lowf, C65535), HALF), TENTH);

  var u = ffma(ffma(ax, DT, pi.z), DAMP, kick);
  var v = fmul(ffma(ay, DT, pi.w), DAMP);
  var px = ffma(u, DT, pi.x);
  var py = ffma(v, DT, pi.y);
  if (flt(px, 0u)) { px = px ^ SIGN; u = fmul(NHALF, u); }
  if (flt(ONE, px)) { px = fsub(TWO, px); u = fmul(NHALF, u); }
  if (flt(py, 0u)) { py = py ^ SIGN; v = fmul(NHALF, v); }
  if (flt(ONE, py)) { py = fsub(TWO, py); v = fmul(NHALF, v); }
  nstate[i] = vec4<u32>(px, py, u, v);
}
`;
}

// exact equivalent of printf("%.6f") for a float given by its bits
function fmt6(b) {
  const neg = (b >>> 31) !== 0;
  const ef = (b >>> 23) & 255;
  const frac = b & 0x7fffff;
  if (ef === 255) return frac ? (neg ? "-nan" : "nan") : (neg ? "-inf" : "inf");
  const m = BigInt(ef ? frac | 0x800000 : frac);
  const e = Math.max(ef, 1) - 150;
  let n = m * 1000000n;
  if (e >= 0) {
    n <<= BigInt(e);
  } else {
    const sh = BigInt(-e);
    let q = n >> sh;
    const rem = n - (q << sh);
    const half = 1n << (sh - 1n);
    if (rem > half || (rem === half && (q & 1n))) q += 1n;
    n = q;
  }
  return (neg ? "-" : "") + (n / 1000000n).toString() + "." +
         (n % 1000000n).toString().padStart(6, "0");
}

export async function run() {
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
  if (!adapter) throw new Error("WebGPU adapter not available");
  const device = await adapter.requestDevice();
  device.pushErrorScope("validation");

  const module = device.createShaderModule({ code: shaderSource() });
  const densityPipe = await device.createComputePipelineAsync({
    layout: "auto", compute: { module, entryPoint: "density" }
  });
  const stepPipe = await device.createComputePipelineAsync({
    layout: "auto", compute: { module, entryPoint: "step_main" }
  });

  // host initialisation (float arithmetic, no FMA)
  const init = new Uint32Array(N * 4);
  const hrng = new Uint32Array(N);
  for (let i = 0; i < N; i++) {
    init[4 * i] = bits(fr(fr(0.1) + fr((i % 64) * fr(0.012))));
    init[4 * i + 1] = bits(fr(fr(0.05) + fr(Math.floor(i / 64) * fr(0.012))));
    hrng[i] = (Math.imul(i, 2654435761 | 0) + 12345) >>> 0;
  }

  const S = GPUBufferUsage.STORAGE, CD = GPUBufferUsage.COPY_DST, CS = GPUBufferUsage.COPY_SRC;
  const make = (size, usage) => device.createBuffer({ size, usage });
  let cur = make(N * 16, S | CD | CS);
  let next = make(N * 16, S | CD | CS);
  const dens = make(N * 8, S);
  const rng = make(N * 4, S | CD);
  const read = make(N * 16, GPUBufferUsage.MAP_READ | CD);
  device.queue.writeBuffer(cur, 0, init);
  device.queue.writeBuffer(rng, 0, hrng);

  const group = (pipe, entries) => device.createBindGroup({
    layout: pipe.getBindGroupLayout(0),
    entries: entries.map(([binding, buffer]) => ({ binding, resource: { buffer } }))
  });
  const grid = Math.ceil(N / BLOCK);

  for (let s = 0; s < STEPS; s++) {
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(densityPipe);
    pass.setBindGroup(0, group(densityPipe, [[0, cur], [1, dens]]));
    pass.dispatchWorkgroups(grid);
    pass.setPipeline(stepPipe);
    pass.setBindGroup(0, group(stepPipe, [[0, cur], [1, dens], [2, rng], [3, next]]));
    pass.dispatchWorkgroups(grid);
    pass.end();
    device.queue.submit([enc.finish()]);
    await device.queue.onSubmittedWorkDone();
    [cur, next] = [next, cur];
  }

  const enc = device.createCommandEncoder();
  enc.copyBufferToBuffer(cur, 0, read, 0, N * 16);
  device.queue.submit([enc.finish()]);

  const err = await device.popErrorScope();
  if (err) throw new Error(err.message);

  await read.mapAsync(GPUMapMode.READ);
  const out = new Uint32Array(read.getMappedRange());
  let text = "";
  for (let i = 0; i < N; i++) {
    text += `${i} ${fmt6(out[4 * i])} ${fmt6(out[4 * i + 1])}\n`;
  }
  read.unmap();
  device.destroy();
  return text;
}
