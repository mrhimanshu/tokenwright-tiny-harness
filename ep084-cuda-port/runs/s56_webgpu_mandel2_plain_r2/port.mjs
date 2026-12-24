const W = 320;
const HT = 200;
const MAXIT = 2000;
const CHUNK = 100;

// Exact binary32 bit patterns of the program's constants.
function floatBits(v) {
  return new Uint32Array(new Float32Array([v]).buffer)[0];
}

const shaderCode = /* wgsl */ `
const W: i32 = ${W};
const HT: i32 = ${HT};
const MAXIT: u32 = ${MAXIT}u;
const CHUNK: u32 = ${CHUNK}u;
const CX: u32 = ${floatBits(-0.7436438)}u;
const CY: u32 = ${floatBits(0.1318259)}u;
const STEP: u32 = ${floatBits(2.0e-7)}u;
const FOUR: u32 = 0x40800000u;
const SIGN: u32 = 0x80000000u;

struct Pixel { x: u32, y: u32, it: u32, done: u32 }

@group(0) @binding(0) var<storage, read_write> state: array<Pixel>;

// Shift right, ORing all lost bits into the LSB (sticky bit).
fn shiftSticky(m: u32, s: u32) -> u32 {
  if (s == 0u) { return m; }
  if (s >= 32u) { return u32(m != 0u); }
  return (m >> s) | u32((m << (32u - s)) != 0u);
}

// m has its leading 1 at bit 31; value = m * 2^(e - 127 - 31).
// Rounds to nearest even; handles subnormal results.
fn roundPack(sign: u32, e_in: i32, m_in: u32) -> u32 {
  var e = e_in;
  var m = m_in;
  if (e <= 0) {
    m = shiftSticky(m, u32(1 - e));
    e = 1;
  }
  var frac = m >> 8u;
  let rem = m & 0xffu;
  if (rem > 128u || (rem == 128u && (frac & 1u) == 1u)) {
    frac += 1u;
  }
  // The implicit bit (and any rounding carry) adds into the exponent field.
  return sign | ((u32(e - 1) << 23u) + frac);
}

fn fmul(a: u32, b: u32) -> u32 {
  let sign = (a ^ b) & SIGN;
  var ea = i32((a >> 23u) & 0xffu);
  var eb = i32((b >> 23u) & 0xffu);
  var ma = a & 0x7fffffu;
  var mb = b & 0x7fffffu;

  if (ea == 0) {
    if (ma == 0u) { return sign; }
    let s = countLeadingZeros(ma) - 8u;
    ma = ma << s;
    ea = 1 - i32(s);
  } else {
    ma |= 0x800000u;
  }
  if (eb == 0) {
    if (mb == 0u) { return sign; }
    let s = countLeadingZeros(mb) - 8u;
    mb = mb << s;
    eb = 1 - i32(s);
  } else {
    mb |= 0x800000u;
  }

  // 32x32 -> 64 bit product
  let p = ma << 8u;
  let q = mb << 8u;
  let pl = p & 0xffffu;
  let ph = p >> 16u;
  let ql = q & 0xffffu;
  let qh = q >> 16u;
  let ll = pl * ql;
  let lh = pl * qh;
  let hl = ph * ql;
  let hh = ph * qh;
  let mid = (ll >> 16u) + (lh & 0xffffu) + (hl & 0xffffu);
  let hi = hh + (lh >> 16u) + (hl >> 16u) + (mid >> 16u);
  let lo = (mid << 16u) | (ll & 0xffffu);

  var m = hi | u32(lo != 0u);
  var e = ea + eb - 126;
  if (m < SIGN) {
    m = m << 1u;
    e -= 1;
  }
  return roundPack(sign, e, m);
}

fn fadd(a_in: u32, b_in: u32) -> u32 {
  var a = a_in;
  var b = b_in;
  if ((a & 0x7fffffffu) < (b & 0x7fffffffu)) {
    a = b_in;
    b = a_in;
  }
  let xa = (a >> 23u) & 0xffu;
  let xb = (b >> 23u) & 0xffu;
  let ma = ((a & 0x7fffffu) | select(0u, 0x800000u, xa != 0u)) << 7u;
  var mb = ((b & 0x7fffffu) | select(0u, 0x800000u, xb != 0u)) << 7u;
  let ea = max(xa, 1u);
  let eb = max(xb, 1u);
  mb = shiftSticky(mb, ea - eb);

  let same = ((a ^ b) & SIGN) == 0u;
  var m: u32;
  if (same) { m = ma + mb; } else { m = ma - mb; }
  if (m == 0u) {
    if (same) { return a & SIGN; }
    return 0u;
  }
  let lz = countLeadingZeros(m);
  return roundPack(a & SIGN, i32(ea) + 1 - i32(lz), m << lz);
}

@compute @workgroup_size(16, 16)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
  let px = i32(id.x);
  let py = i32(id.y);
  if (px >= W || py >= HT) { return; }
  let idx = py * W + px;

  var s = state[idx];
  if (s.done != 0u) { return; }

  // Small integers convert to f32 exactly.
  let cx = fadd(CX, fmul(bitcast<u32>(f32(px - W / 2)), STEP));
  let cy = fadd(CY, fmul(bitcast<u32>(f32(py - HT / 2)), STEP));

  for (var k = 0u; k < CHUNK; k++) {
    if (s.it >= MAXIT) {
      s.done = 1u;
      break;
    }
    let x2 = fmul(s.x, s.x);
    let y2 = fmul(s.y, s.y);
    // Both squares are non-negative, so bit order equals numeric order.
    if (fadd(x2, y2) > FOUR) {
      s.done = 1u;
      break;
    }
    let xy = fmul(s.x, s.y);
    s.y = fadd(fadd(xy, xy), cy);
    s.x = fadd(fadd(x2, y2 ^ SIGN), cx);
    s.it += 1u;
  }
  state[idx] = s;
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
  if (!adapter) throw new Error("No WebGPU adapter");
  const device = await adapter.requestDevice();

  const size = W * HT * 16;
  const stateBuf = device.createBuffer({
    size,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const readBuf = device.createBuffer({
    size,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });

  device.pushErrorScope("validation");
  const module = device.createShaderModule({ code: shaderCode });
  const pipeline = await device.createComputePipelineAsync({
    layout: "auto",
    compute: { module, entryPoint: "main" },
  });
  const bindGroup = device.createBindGroup({
    layout: pipeline.getBindGroupLayout(0),
    entries: [{ binding: 0, resource: { buffer: stateBuf } }],
  });

  // One extra pass is harmless and marks the MAXIT pixels as done.
  const passes = Math.ceil(MAXIT / CHUNK) + 1;
  for (let i = 0; i < passes; i++) {
    const encoder = device.createCommandEncoder();
    const pass = encoder.beginComputePass();
    pass.setPipeline(pipeline);
    pass.setBindGroup(0, bindGroup);
    pass.dispatchWorkgroups(Math.ceil(W / 16), Math.ceil(HT / 16));
    pass.end();
    device.queue.submit([encoder.finish()]);
    await device.queue.onSubmittedWorkDone();
  }

  const encoder = device.createCommandEncoder();
  encoder.copyBufferToBuffer(stateBuf, 0, readBuf, 0, size);
  device.queue.submit([encoder.finish()]);

  const error = await device.popErrorScope();
  if (error) throw new Error(error.message);

  await readBuf.mapAsync(GPUMapMode.READ);
  const data = new Uint32Array(readBuf.getMappedRange());

  let text = "";
  for (let y = 0; y < HT; y++) {
    const row = new Array(W);
    for (let x = 0; x < W; x++) row[x] = data[(y * W + x) * 4 + 2];
    text += row.join(" ") + "\n";
  }

  readBuf.unmap();
  device.destroy();
  return text;
}
