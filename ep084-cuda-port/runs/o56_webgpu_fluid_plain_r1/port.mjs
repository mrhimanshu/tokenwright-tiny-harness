const N = 2048;
const STEPS = 12;
const BLOCK = 128;

const f = Math.fround;
const cvt = new DataView(new ArrayBuffer(4));
function bits(v) {
  cvt.setFloat32(0, v);
  return "0x" + cvt.getUint32(0).toString(16).padStart(8, "0") + "u";
}

const H = f(0.04);
const H2 = f(H * H);

const WGSL = /* wgsl */ `
const N = ${N}u;
const SIGN = 0x80000000u;
const ONE = ${bits(1)};
const TWO = ${bits(2)};
const HALF = ${bits(0.5)};
const NEG_HALF = ${bits(-0.5)};
const H = ${bits(H)};
const H2 = ${bits(H2)};
const NEG_REST = ${bits(-3)};
const STIFF = ${bits(0.002)};
const DT = ${bits(0.004)};
const GRAV = ${bits(-0.5)};
const EPS = ${bits(1e-12)};
const DAMP = ${bits(0.999)};
const KICK = ${bits(0.1)};
const F65535 = ${bits(65535)};

// All floats are stored as raw IEEE-754 bits.
@group(0) @binding(0) var<storage, read> src : array<vec4<u32>>;        // x, y, vx, vy
@group(0) @binding(1) var<storage, read_write> dst : array<vec4<u32>>;
@group(0) @binding(2) var<storage, read_write> dens : array<vec2<u32>>; // rho, pres
@group(0) @binding(3) var<storage, read_write> rng : array<u32>;

// ---- 64-bit helpers: vec2(hi, lo) ----
fn shl64(v : vec2<u32>, n : u32) -> vec2<u32> {
  if (n == 0u) { return v; }
  if (n < 32u) {
    return vec2<u32>((v.x << n) | (v.y >> (32u - n)), v.y << n);
  }
  return vec2<u32>(v.y << (n - 32u), 0u);
}

// Right shift, OR-ing any lost bits into bit 0.
fn shrJam64(v : vec2<u32>, n : u32) -> vec2<u32> {
  if (n == 0u) { return v; }
  if (n < 32u) {
    let lost = v.y << (32u - n);
    let lo = (v.y >> n) | (v.x << (32u - n));
    return vec2<u32>(v.x >> n, lo | select(0u, 1u, lost != 0u));
  }
  if (n == 32u) {
    return vec2<u32>(0u, v.x | select(0u, 1u, v.y != 0u));
  }
  if (n < 64u) {
    let k = n - 32u;
    let lost = v.y | (v.x << (32u - k));
    return vec2<u32>(0u, (v.x >> k) | select(0u, 1u, lost != 0u));
  }
  return vec2<u32>(0u, select(0u, 1u, (v.x | v.y) != 0u));
}

fn mul24(a : u32, b : u32) -> vec2<u32> {
  let a1 = a >> 12u;
  let a0 = a & 0xfffu;
  let b1 = b >> 12u;
  let b0 = b & 0xfffu;
  let top = a1 * b1;
  let mid = a1 * b0 + a0 * b1;
  let l0 = a0 * b0;
  let l1 = l0 + (mid << 12u);
  let c1 = select(0u, 1u, l1 < l0);
  let l2 = l1 + (top << 24u);
  let c2 = select(0u, 1u, l2 < l1);
  return vec2<u32>((top >> 8u) + (mid >> 20u) + c1 + c2, l2);
}

fn packF(sign : u32, e : i32, mant : u32) -> u32 {
  if (e <= 0) { return sign; }
  // A mantissa carry to 2^24 propagates into the exponent.
  return sign | ((u32(e) << 23u) + (mant - 0x800000u));
}

// ---- correctly rounded (nearest-even) single precision ----
fn sfma(a : u32, b : u32, c : u32) -> u32 {
  let ea = (a >> 23u) & 0xffu;
  let eb = (b >> 23u) & 0xffu;
  let ec = (c >> 23u) & 0xffu;
  let sp = (a ^ b) & SIGN;
  let sc = c & SIGN;
  if (ea == 0u || eb == 0u) {
    if (ec == 0u) { return sp & sc; }
    return c;
  }
  let p = mul24((a & 0x7fffffu) | 0x800000u, (b & 0x7fffffu) | 0x800000u);
  let big = (p.x & 0x8000u) != 0u;

  // Leading one at bit 61.
  var l = shl64(p, select(15u, 14u, big));
  var el = i32(ea) + i32(eb) - 127 + select(0, 1, big);
  var sl = sp;

  if (ec != 0u) {
    var s = vec2<u32>(((c & 0x7fffffu) | 0x800000u) << 6u, 0u);
    var es = i32(ec);
    var ss = sc;
    let less = el < es ||
      (el == es && (l.x < s.x || (l.x == s.x && l.y < s.y)));
    if (less) {
      let tv = l; l = s; s = tv;
      let te = el; el = es; es = te;
      let ts = sl; sl = ss; ss = ts;
    }
    s = shrJam64(s, u32(el - es));
    if (sl == ss) {
      let lo = l.y + s.y;
      let hi = l.x + s.x + select(0u, 1u, lo < l.y);
      l = vec2<u32>(hi, lo);
    } else {
      let hi = l.x - s.x - select(0u, 1u, l.y < s.y);
      let lo = l.y - s.y;
      l = vec2<u32>(hi, lo);
      if ((hi | lo) == 0u) { return 0u; }
    }
  }

  var lz = countLeadingZeros(l.x);
  if (l.x == 0u) { lz = 32u + countLeadingZeros(l.y); }
  let n = shl64(l, lz);
  let e = el + 2 - i32(lz);
  var mant = n.x >> 8u;
  let sticky = (n.x & 0x7fu) | n.y;
  if ((n.x & 0x80u) != 0u && (sticky != 0u || (mant & 1u) != 0u)) {
    mant = mant + 1u;
  }
  return packF(sl, e, mant);
}

fn smul(a : u32, b : u32) -> u32 { return sfma(a, b, (a ^ b) & SIGN); }
fn sadd(a : u32, b : u32) -> u32 { return sfma(a, ONE, b); }
fn ssub(a : u32, b : u32) -> u32 { return sfma(a, ONE, b ^ SIGN); }

fn sdiv(a : u32, b : u32) -> u32 {
  let sign = (a ^ b) & SIGN;
  let ea = (a >> 23u) & 0xffu;
  let eb = (b >> 23u) & 0xffu;
  if (ea == 0u) { return sign; }
  var r = (a & 0x7fffffu) | 0x800000u;
  let d = (b & 0x7fffffu) | 0x800000u;
  var e = i32(ea) - i32(eb) + 127;
  if (r < d) { r = r << 1u; e = e - 1; }
  var q = 0u;
  for (var k = 0u; k < 25u; k = k + 1u) {
    q = q << 1u;
    if (r >= d) { r = r - d; q = q | 1u; }
    r = r << 1u;
  }
  var mant = q >> 1u;
  if ((q & 1u) != 0u && (r != 0u || (mant & 1u) != 0u)) { mant = mant + 1u; }
  return packF(sign, e, mant);
}

fn ssqrt(a : u32) -> u32 {
  let ea = (a >> 23u) & 0xffu;
  if (ea == 0u) { return a & SIGN; }
  var e = i32(ea) - 127;
  var m = (a & 0x7fffffu) | 0x800000u;
  if ((e & 1) != 0) { m = m << 1u; e = e - 1; }
  var x = m << 7u;
  var rem = 0u;
  var root = 0u;
  for (var k = 0u; k < 25u; k = k + 1u) {
    rem = (rem << 2u) | (x >> 30u);
    x = x << 2u;
    let t = (root << 2u) | 1u;
    root = root << 1u;
    if (rem >= t) { rem = rem - t; root = root | 1u; }
  }
  var mant = root >> 1u;
  if ((root & 1u) != 0u && (rem != 0u || (mant & 1u) != 0u)) { mant = mant + 1u; }
  return packF(0u, e / 2 + 127, mant);
}

// Exact for t < 2^24.
fn fromU16(t : u32) -> u32 {
  if (t == 0u) { return 0u; }
  let e = 31u - countLeadingZeros(t);
  return ((e + 127u) << 23u) | ((t << (23u - e)) & 0x7fffffu);
}

fn isNeg(a : u32) -> bool { return a > SIGN; }
fn gtOne(a : u32) -> bool { return a < SIGN && a > ONE; }

// Conservative rejection only; the exact test follows in software.
fn farApart(a : vec2<u32>, b : vec2<u32>) -> bool {
  let d = bitcast<vec2<f32>>(a) - bitcast<vec2<f32>>(b);
  return d.x * d.x + d.y * d.y > 0.0017;
}

@compute @workgroup_size(${BLOCK})
fn density(@builtin(global_invocation_id) gid : vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let pi = src[i].xy;
  var d = 0u;
  for (var j = 0u; j < N; j = j + 1u) {
    let pj = src[j].xy;
    if (farApart(pi, pj)) { continue; }
    let dx = ssub(pi.x, pj.x);
    let dy = ssub(pi.y, pj.y);
    let r2 = sfma(dx, dx, smul(dy, dy));
    if (r2 < H2) {
      let q = ssub(ONE, sdiv(r2, H2));
      d = sfma(smul(q, q), q, d);
    }
  }
  dens[i] = vec2<u32>(d, smul(sadd(d, NEG_REST), STIFF));
}

@compute @workgroup_size(${BLOCK})
fn step_main(@builtin(global_invocation_id) gid : vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let me = src[i];
  let presI = dens[i].y;
  var ax = 0u;
  var ay = GRAV;
  for (var j = 0u; j < N; j = j + 1u) {
    if (j == i) { continue; }
    let pj = src[j].xy;
    if (farApart(me.xy, pj)) { continue; }
    let dx = ssub(me.x, pj.x);
    let dy = ssub(me.y, pj.y);
    let r2 = sfma(dx, dx, smul(dy, dy));
    if (r2 < H2 && r2 > EPS) {
      let r = ssqrt(r2);
      let q = ssub(ONE, sdiv(r, H));
      let dj = dens[j];
      let fo = sdiv(smul(smul(smul(sadd(presI, dj.y), HALF), q), q), dj.x);
      ax = sadd(ax, sdiv(smul(fo, dx), r));
      ay = sadd(ay, sdiv(smul(fo, dy), r));
    }
  }

  var s = rng[i];
  s = s ^ (s << 13u);
  s = s ^ (s >> 17u);
  s = s ^ (s << 5u);
  rng[i] = s;
  let kick = smul(sadd(sdiv(fromU16(s & 0xffffu), F65535), NEG_HALF), KICK);

  var u = sfma(sfma(ax, DT, me.z), DAMP, kick);
  var v = smul(sfma(ay, DT, me.w), DAMP);
  var px = sfma(u, DT, me.x);
  var py = sfma(v, DT, me.y);
  if (isNeg(px)) { px = px ^ SIGN; u = smul(u, NEG_HALF); }
  if (gtOne(px)) { px = ssub(TWO, px); u = smul(u, NEG_HALF); }
  if (isNeg(py)) { py = py ^ SIGN; v = smul(v, NEG_HALF); }
  if (gtOne(py)) { py = ssub(TWO, py); v = smul(v, NEG_HALF); }
  dst[i] = vec4<u32>(px, py, u, v);
}
`;

// printf("%.6f"): float32 * 1e6 is exact in a double, so ties are detected
// exactly and rounded half-to-even as glibc does.
function fmt6(v) {
  const neg = v < 0 || Object.is(v, -0);
  const t = Math.abs(v) * 1e6;
  let n = Math.floor(t);
  const frac = t - n;
  if (frac > 0.5 || (frac === 0.5 && n % 2 === 1)) n++;
  const s = String(n).padStart(7, "0");
  return (neg ? "-" : "") + s.slice(0, -6) + "." + s.slice(-6);
}

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    device.pushErrorScope("validation");

    // Initial state, using single-precision host arithmetic.
    const state = new Float32Array(N * 4);
    const seeds = new Uint32Array(N);
    const spacing = f(0.012);
    for (let i = 0; i < N; i++) {
      state[4 * i] = f(f(0.1) + f((i % 64) * spacing));
      state[4 * i + 1] = f(f(0.05) + f(Math.floor(i / 64) * spacing));
      seeds[i] = (Math.imul(i, 2654435761) + 12345) >>> 0;
    }

    const U = GPUBufferUsage;
    const storage = U.STORAGE | U.COPY_DST | U.COPY_SRC;
    const stateBytes = N * 16;
    const bufA = device.createBuffer({ size: stateBytes, usage: storage });
    const bufB = device.createBuffer({ size: stateBytes, usage: storage });
    const bufDens = device.createBuffer({ size: N * 8, usage: storage });
    const bufRng = device.createBuffer({ size: N * 4, usage: storage });
    const readback = device.createBuffer({
      size: stateBytes,
      usage: U.MAP_READ | U.COPY_DST,
    });
    device.queue.writeBuffer(bufA, 0, state);
    device.queue.writeBuffer(bufRng, 0, seeds);

    const module = device.createShaderModule({ code: WGSL });
    const info = await module.getCompilationInfo();
    const errors = info.messages.filter((m) => m.type === "error");
    if (errors.length) {
      throw new Error(
        "WGSL compilation failed:\n" +
          errors.map((m) => `${m.lineNum}:${m.linePos} ${m.message}`).join("\n")
      );
    }

    const bgl = device.createBindGroupLayout({
      entries: ["read-only-storage", "storage", "storage", "storage"].map(
        (type, binding) => ({
          binding,
          visibility: GPUShaderStage.COMPUTE,
          buffer: { type },
        })
      ),
    });
    const layout = device.createPipelineLayout({ bindGroupLayouts: [bgl] });
    const [densityPipe, stepPipe] = await Promise.all(
      ["density", "step_main"].map((entryPoint) =>
        device.createComputePipelineAsync({
          layout,
          compute: { module, entryPoint },
        })
      )
    );

    const makeGroup = (src, dst) =>
      device.createBindGroup({
        layout: bgl,
        entries: [src, dst, bufDens, bufRng].map((buffer, binding) => ({
          binding,
          resource: { buffer },
        })),
      });
    const groups = [makeGroup(bufA, bufB), makeGroup(bufB, bufA)];

    const grid = Math.ceil(N / BLOCK);
    for (let s = 0; s < STEPS; s++) {
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setBindGroup(0, groups[s % 2]);
      pass.setPipeline(densityPipe);
      pass.dispatchWorkgroups(grid);
      pass.setPipeline(stepPipe);
      pass.dispatchWorkgroups(grid);
      pass.end();
      device.queue.submit([enc.finish()]);
    }

    const enc = device.createCommandEncoder();
    enc.copyBufferToBuffer(
      STEPS % 2 === 0 ? bufA : bufB, 0, readback, 0, stateBytes
    );
    device.queue.submit([enc.finish()]);

    const err = await device.popErrorScope();
    if (err) throw new Error("WebGPU validation error: " + err.message);

    await readback.mapAsync(GPUMapMode.READ);
    const out = new Float32Array(readback.getMappedRange().slice(0));
    readback.unmap();

    let text = "";
    for (let i = 0; i < N; i++) {
      text += `${i} ${fmt6(out[4 * i])} ${fmt6(out[4 * i + 1])}\n`;
    }
    return text;
  } finally {
    device.destroy();
  }
}
