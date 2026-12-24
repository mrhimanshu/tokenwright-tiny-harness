const N = 2048;
const STEPS = 12;
const BLOCK = 128;

const fr = Math.fround;
const cvtF = new Float32Array(1);
const cvtU = new Uint32Array(cvtF.buffer);
function bits(v) {
  cvtF[0] = v;
  return "0x" + cvtU[0].toString(16).padStart(8, "0") + "u";
}

const WGSL = /* wgsl */ `
const N : u32 = ${N}u;
const SIGN : u32 = 0x80000000u;
const ONE : u32 = ${bits(1)};
const TWO : u32 = ${bits(2)};
const HALF : u32 = ${bits(0.5)};
const NEG_HALF : u32 = ${bits(-0.5)};
const H : u32 = ${bits(0.04)};
const H2 : u32 = ${bits(fr(fr(0.04) * fr(0.04)))};
const NEG_REST : u32 = ${bits(-3)};
const STIFF : u32 = ${bits(0.002)};
const DT : u32 = ${bits(0.004)};
const GRAV : u32 = ${bits(-0.5)};
const EPS : u32 = ${bits(1e-12)};
const DAMP : u32 = ${bits(0.999)};
const KICK : u32 = ${bits(0.1)};
const F65535 : u32 = ${bits(65535)};

// All floats are stored as raw IEEE-754 bits.
// state = (x, y, vx, vy), dp = (rho, pres)
@group(0) @binding(0) var<storage, read> stIn : array<vec4<u32>>;
@group(0) @binding(1) var<storage, read_write> stOut : array<vec4<u32>>;
@group(0) @binding(2) var<storage, read_write> dp : array<vec2<u32>>;
@group(0) @binding(3) var<storage, read_write> rng : array<u32>;

// ---- 64-bit helpers, vec2(hi, lo) ----
fn clz64(v : vec2<u32>) -> u32 {
  if (v.x != 0u) { return countLeadingZeros(v.x); }
  return 32u + countLeadingZeros(v.y);
}

fn shl64(v : vec2<u32>, n : u32) -> vec2<u32> {
  if (n == 0u) { return v; }
  if (n >= 32u) { return vec2<u32>(v.y << (n - 32u), 0u); }
  return vec2<u32>((v.x << n) | (v.y >> (32u - n)), v.y << n);
}

// Right shift, ORing any lost bits into bit 0.
fn shrJam64(v : vec2<u32>, n : u32) -> vec2<u32> {
  if (n == 0u) { return v; }
  if (n >= 64u) {
    return vec2<u32>(0u, select(0u, 1u, (v.x | v.y) != 0u));
  }
  if (n < 32u) {
    let lost = v.y << (32u - n);
    return vec2<u32>(v.x >> n,
      (v.y >> n) | (v.x << (32u - n)) | select(0u, 1u, lost != 0u));
  }
  if (n == 32u) {
    return vec2<u32>(0u, v.x | select(0u, 1u, v.y != 0u));
  }
  let k = n - 32u;
  let lost2 = (v.x << (32u - k)) | v.y;
  return vec2<u32>(0u, (v.x >> k) | select(0u, 1u, lost2 != 0u));
}

// ---- software binary32, round to nearest even ----
// Rounds nonzero m * 2^e.
fn roundPack(sign : u32, e : i32, m : vec2<u32>) -> u32 {
  let lz = clz64(m);
  var v = shl64(m, lz);
  var be = e - i32(lz) + 190;
  if (be >= 255) { return sign | 0x7f800000u; }
  if (be <= 0) {
    v = shrJam64(v, u32(1 - be));
    be = 1;
  }
  let mant = v.x >> 8u;
  let rem = v.x & 0xffu;
  var up = 0u;
  if (rem > 0x80u || (rem == 0x80u && (v.y != 0u || (mant & 1u) != 0u))) {
    up = 1u;
  }
  return sign | ((u32(be - 1) << 23u) + mant + up);
}

fn expOf(a : u32) -> i32 {
  return max(i32((a >> 23u) & 255u), 1) - 150;
}

fn manOf(a : u32) -> u32 {
  let m = a & 0x7fffffu;
  if (((a >> 23u) & 255u) == 0u) { return m; }
  return m | 0x800000u;
}

fn mul24(a : u32, b : u32) -> vec2<u32> {
  let al = a & 0xfffu;
  let ah = a >> 12u;
  let bl = b & 0xfffu;
  let bh = b >> 12u;
  let mid = ah * bl + al * bh;
  let top = ah * bh + ((mid + ((al * bl) >> 12u)) >> 12u);
  return vec2<u32>(top >> 8u, a * b);
}

fn sMul(a : u32, b : u32) -> u32 {
  let sign = (a ^ b) & SIGN;
  let p = mul24(manOf(a), manOf(b));
  if ((p.x | p.y) == 0u) { return sign; }
  return roundPack(sign, expOf(a) + expOf(b), p);
}

fn sFma(a : u32, b : u32, c : u32) -> u32 {
  let sp = (a ^ b) & SIGN;
  let sc = c & SIGN;
  var p = mul24(manOf(a), manOf(b));
  var q = vec2<u32>(0u, manOf(c));
  var ep = expOf(a) + expOf(b);
  var eq = expOf(c);
  if ((p.x | p.y) == 0u) {
    if (q.y == 0u) { return sp & sc; }
    return c;
  }
  if (q.y == 0u) { return roundPack(sp, ep, p); }

  // Put both leading bits at bit 62.
  let lp = clz64(p) - 1u;
  let lq = clz64(q) - 1u;
  p = shl64(p, lp);
  q = shl64(q, lq);
  ep = ep - i32(lp);
  eq = eq - i32(lq);

  var big = p;
  var small = q;
  var eb = ep;
  var es = eq;
  var sb = sp;
  let pBig = ep > eq || (ep == eq && (p.x > q.x || (p.x == q.x && p.y >= q.y)));
  if (!pBig) {
    big = q;
    small = p;
    eb = eq;
    es = ep;
    sb = sc;
  }
  small = shrJam64(small, u32(eb - es));

  var r : vec2<u32>;
  if (sp == sc) {
    let lo = big.y + small.y;
    r = vec2<u32>(big.x + small.x + select(0u, 1u, lo < big.y), lo);
  } else {
    r = vec2<u32>(big.x - small.x - select(0u, 1u, big.y < small.y),
                  big.y - small.y);
    if ((r.x | r.y) == 0u) { return 0u; }
  }
  return roundPack(sb, eb, r);
}

fn sAdd(a : u32, b : u32) -> u32 { return sFma(a, ONE, b); }
fn sSub(a : u32, b : u32) -> u32 { return sFma(a, ONE, b ^ SIGN); }

fn sDiv(a : u32, b : u32) -> u32 {
  let sign = (a ^ b) & SIGN;
  var ma = manOf(a);
  var mb = manOf(b);
  if (ma == 0u) { return sign; }
  if (mb == 0u) { return sign | 0x7f800000u; }
  let la = countLeadingZeros(ma) - 8u;
  let lb = countLeadingZeros(mb) - 8u;
  ma = ma << la;
  mb = mb << lb;
  let e = (expOf(a) - i32(la)) - (expOf(b) - i32(lb));
  var q = 0u;
  var rem = ma;
  for (var i = 0u; i < 27u; i = i + 1u) {
    q = q << 1u;
    if (rem >= mb) {
      rem = rem - mb;
      q = q | 1u;
    }
    rem = rem << 1u;
  }
  let m = (q << 1u) | select(0u, 1u, rem != 0u);
  return roundPack(sign, e - 27, vec2<u32>(0u, m));
}

// Only called with positive arguments.
fn sSqrt(a : u32) -> u32 {
  var m = manOf(a);
  if (m == 0u) { return a; }
  let l = countLeadingZeros(m) - 8u;
  m = m << l;
  var e = expOf(a) - i32(l);
  if ((e & 1) != 0) {
    m = m << 1u;
    e = e - 1;
  }
  var root = 0u;
  var rem = 0u;
  for (var i = 0u; i < 27u; i = i + 1u) {
    var next = 0u;
    if (i < 13u) { next = (m >> (24u - 2u * i)) & 3u; }
    rem = (rem << 2u) | next;
    let trial = (root << 2u) | 1u;
    root = root << 1u;
    if (rem >= trial) {
      rem = rem - trial;
      root = root | 1u;
    }
  }
  let r = (root << 1u) | select(0u, 1u, rem != 0u);
  return roundPack(0u, (e - 28) / 2 - 1, vec2<u32>(0u, r));
}

fn orderKey(a : u32) -> i32 {
  let mag = i32(a & 0x7fffffffu);
  if ((a & SIGN) != 0u) { return -mag; }
  return mag;
}
fn sLt(a : u32, b : u32) -> bool { return orderKey(a) < orderKey(b); }

// Conservative rejection only; the exact test follows for all candidates.
fn maybeNear(a : vec2<u32>, b : vec2<u32>) -> bool {
  let d = bitcast<vec2<f32>>(a) - bitcast<vec2<f32>>(b);
  return d.x * d.x + d.y * d.y < 0.00162;
}

@compute @workgroup_size(${BLOCK})
fn density_kernel(@builtin(global_invocation_id) gid : vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let pi = stIn[i].xy;
  var d = 0u;
  for (var j = 0u; j < N; j = j + 1u) {
    let pj = stIn[j].xy;
    if (!maybeNear(pi, pj)) { continue; }
    let dx = sSub(pi.x, pj.x);
    let dy = sSub(pi.y, pj.y);
    let r2 = sFma(dx, dx, sMul(dy, dy));
    if (sLt(r2, H2)) {
      let q = sSub(ONE, sDiv(r2, H2));
      d = sFma(sMul(q, q), q, d);
    }
  }
  dp[i] = vec2<u32>(d, sMul(STIFF, sAdd(d, NEG_REST)));
}

@compute @workgroup_size(${BLOCK})
fn step_kernel(@builtin(global_invocation_id) gid : vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let me = stIn[i];
  let presI = dp[i].y;
  var ax = 0u;
  var ay = GRAV;
  for (var j = 0u; j < N; j = j + 1u) {
    if (j == i) { continue; }
    let pj = stIn[j].xy;
    if (!maybeNear(me.xy, pj)) { continue; }
    let dx = sSub(me.x, pj.x);
    let dy = sSub(me.y, pj.y);
    let r2 = sFma(dx, dx, sMul(dy, dy));
    if (sLt(r2, H2) && sLt(EPS, r2)) {
      let r = sSqrt(r2);
      let q = sSub(ONE, sDiv(r, H));
      let other = dp[j];
      let avg = sMul(HALF, sAdd(presI, other.y));
      let f = sDiv(sMul(sMul(avg, q), q), other.x);
      ax = sAdd(ax, sDiv(sMul(f, dx), r));
      ay = sAdd(ay, sDiv(sMul(f, dy), r));
    }
  }

  var s = rng[i];
  s = s ^ (s << 13u);
  s = s ^ (s >> 17u);
  s = s ^ (s << 5u);
  rng[i] = s;
  // Integers up to 65535 convert exactly.
  let rf = bitcast<u32>(f32(s & 0xffffu));
  let kick = sMul(sAdd(sDiv(rf, F65535), NEG_HALF), KICK);

  var u = sFma(sFma(ax, DT, me.z), DAMP, kick);
  var v = sMul(sFma(ay, DT, me.w), DAMP);
  var px = sFma(u, DT, me.x);
  var py = sFma(v, DT, me.y);
  if (sLt(px, 0u)) { px = px ^ SIGN; u = sMul(NEG_HALF, u); }
  if (sLt(ONE, px)) { px = sSub(TWO, px); u = sMul(NEG_HALF, u); }
  if (sLt(py, 0u)) { py = py ^ SIGN; v = sMul(NEG_HALF, v); }
  if (sLt(ONE, py)) { py = sSub(TWO, py); v = sMul(NEG_HALF, v); }
  stOut[i] = vec4<u32>(px, py, u, v);
}
`;

// printf("%.6f") for a float32 value, including round-half-even on exact ties.
// A float32 times 1e6 is exact in a double.
function fmt6(x) {
  if (Number.isNaN(x)) return "nan";
  const neg = x < 0 || Object.is(x, -0);
  const a = Math.abs(x);
  if (a === Infinity) return neg ? "-inf" : "inf";
  const p = a * 1e6;
  let n = Math.floor(p);
  const diff = p - n;
  if (diff > 0.5 || (diff === 0.5 && n % 2 === 1)) n += 1;
  const digits = BigInt(n).toString().padStart(7, "0");
  return (neg ? "-" : "") + digits.slice(0, -6) + "." + digits.slice(-6);
}

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    // Initial conditions, computed in single precision as on the CUDA host.
    const initF = new Float32Array(N * 4);
    const initRng = new Uint32Array(N);
    const spacing = fr(0.012);
    for (let i = 0; i < N; i++) {
      initF[4 * i] = fr(fr(0.1) + fr((i % 64) * spacing));
      initF[4 * i + 1] = fr(fr(0.05) + fr(Math.floor(i / 64) * spacing));
      initRng[i] = (Math.imul(i, 2654435761) + 12345) >>> 0;
    }

    const usage =
      GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST;
    const stateSize = N * 16;
    const stateA = device.createBuffer({ size: stateSize, usage });
    const stateB = device.createBuffer({ size: stateSize, usage });
    const dpBuf = device.createBuffer({ size: N * 8, usage });
    const rngBuf = device.createBuffer({ size: N * 4, usage });
    const readBuf = device.createBuffer({
      size: stateSize,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });
    device.queue.writeBuffer(stateA, 0, initF);
    device.queue.writeBuffer(rngBuf, 0, initRng);

    const module = device.createShaderModule({ code: WGSL });
    const info = await module.getCompilationInfo();
    const errors = info.messages.filter((m) => m.type === "error");
    if (errors.length) {
      throw new Error(
        errors.map((m) => `WGSL ${m.lineNum}:${m.linePos} ${m.message}`).join("\n")
      );
    }

    const bgl = device.createBindGroupLayout({
      entries: [0, 1, 2, 3].map((binding) => ({
        binding,
        visibility: GPUShaderStage.COMPUTE,
        buffer: { type: binding === 0 ? "read-only-storage" : "storage" },
      })),
    });
    const layout = device.createPipelineLayout({ bindGroupLayouts: [bgl] });
    const [densityPipe, stepPipe] = await Promise.all(
      ["density_kernel", "step_kernel"].map((entryPoint) =>
        device.createComputePipelineAsync({
          layout,
          compute: { module, entryPoint },
        })
      )
    );

    const makeGroup = (src, dst) =>
      device.createBindGroup({
        layout: bgl,
        entries: [src, dst, dpBuf, rngBuf].map((buffer, binding) => ({
          binding,
          resource: { buffer },
        })),
      });
    const groups = [makeGroup(stateA, stateB), makeGroup(stateB, stateA)];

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

    const finalState = STEPS % 2 === 0 ? stateA : stateB;
    const enc = device.createCommandEncoder();
    enc.copyBufferToBuffer(finalState, 0, readBuf, 0, stateSize);
    device.queue.submit([enc.finish()]);

    await readBuf.mapAsync(GPUMapMode.READ);
    const result = new Float32Array(readBuf.getMappedRange().slice(0));
    readBuf.unmap();

    let out = "";
    for (let i = 0; i < N; i++) {
      out += `${i} ${fmt6(result[4 * i])} ${fmt6(result[4 * i + 1])}\n`;
    }
    return out;
  } finally {
    device.destroy();
  }
}
