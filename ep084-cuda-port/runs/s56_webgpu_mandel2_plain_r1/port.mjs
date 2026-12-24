const W = 320;
const HT = 200;
const MAXIT = 2000;
const CHUNK = 100;

// IEEE-754 bit pattern of a float literal
const floatBits = (v) => new Uint32Array(new Float32Array([v]).buffer)[0] + 'u';

const shader = /* wgsl */ `
const W: i32 = ${W};
const HT: i32 = ${HT};
const MAXIT: u32 = ${MAXIT}u;
const CHUNK: u32 = ${CHUNK}u;
const CX: u32 = ${floatBits(-0.7436438)};
const CY: u32 = ${floatBits(0.1318259)};
const STEP: u32 = ${floatBits(2.0e-7)};
const FOUR: u32 = 0x40800000u;

// per pixel: x bits, y bits, iteration count, unused
@group(0) @binding(0) var<storage, read_write> state: array<vec4<u32>>;

// m carries 3 extra bits (guard, round, sticky); leading 1 of a normal number is bit 26
fn roundPack(s: u32, eIn: i32, mIn: u32) -> u32 {
  var e = eIn;
  var m = mIn;
  if (e <= 0) {
    let d = u32(1 - e);
    if (d > 31u) {
      m = u32(m != 0u);
    } else {
      m = (m >> d) | u32((m & ((1u << d) - 1u)) != 0u);
    }
    e = 1;
  }
  let r = m & 7u;
  m = m >> 3u;
  if (r > 4u || (r == 4u && (m & 1u) == 1u)) {
    m += 1u;
  }
  return s | ((u32(e - 1) << 23u) + m);
}

fn fadd(p: u32, q: u32) -> u32 {
  var a = p;
  var b = q;
  if ((a & 0x7fffffffu) < (b & 0x7fffffffu)) {
    a = q;
    b = p;
  }
  let s = a & 0x80000000u;
  var ea = i32((a >> 23u) & 255u);
  var eb = i32((b >> 23u) & 255u);
  var ma = a & 0x7fffffu;
  var mb = b & 0x7fffffu;
  if (ea == 0) { ea = 1; } else { ma |= 0x800000u; }
  if (eb == 0) { eb = 1; } else { mb |= 0x800000u; }
  ma = ma << 3u;
  mb = mb << 3u;

  let d = u32(ea - eb);
  if (d > 31u) {
    mb = u32(mb != 0u);
  } else if (d > 0u) {
    mb = (mb >> d) | u32((mb & ((1u << d) - 1u)) != 0u);
  }

  var m: u32;
  if (((a ^ b) & 0x80000000u) == 0u) {
    m = ma + mb;
    if (m >= (1u << 27u)) {
      m = (m >> 1u) | (m & 1u);
      ea += 1;
    }
  } else {
    m = ma - mb;
    if (m == 0u) {
      return 0u;
    }
    let sh = countLeadingZeros(m) - 5u;
    m = m << sh;
    ea -= i32(sh);
  }
  return roundPack(s, ea, m);
}

fn fsub(a: u32, b: u32) -> u32 {
  return fadd(a, b ^ 0x80000000u);
}

fn fmul(a: u32, b: u32) -> u32 {
  let s = (a ^ b) & 0x80000000u;
  var ea = i32((a >> 23u) & 255u);
  var eb = i32((b >> 23u) & 255u);
  var ma = a & 0x7fffffu;
  var mb = b & 0x7fffffu;
  if (ea == 0) { ea = 1; } else { ma |= 0x800000u; }
  if (eb == 0) { eb = 1; } else { mb |= 0x800000u; }
  if (ma == 0u || mb == 0u) {
    return s;
  }
  // normalize subnormal inputs
  let sa = countLeadingZeros(ma) - 8u;
  let sb = countLeadingZeros(mb) - 8u;
  ma = ma << sa;
  mb = mb << sb;
  ea -= i32(sa);
  eb -= i32(sb);

  // 24 x 24 -> 48 bit product
  let al = ma & 0xfffu;
  let ah = ma >> 12u;
  let bl = mb & 0xfffu;
  let bh = mb >> 12u;
  let mid = ah * bl + al * bh;
  let t = al * bl + ((mid & 0xfffu) << 12u);
  let low = t & 0xffffffu;
  let high = ah * bh + (mid >> 12u) + (t >> 24u);

  var m = (high << 4u) | (low >> 20u) | u32((low & 0xfffffu) != 0u);
  var e = ea + eb - 127;
  if (m >= (1u << 27u)) {
    m = (m >> 1u) | (m & 1u);
    e += 1;
  }
  return roundPack(s, e, m);
}

@compute @workgroup_size(16, 16)
fn mandel(@builtin(global_invocation_id) id: vec3<u32>) {
  let px = i32(id.x);
  let py = i32(id.y);
  if (px >= W || py >= HT) {
    return;
  }
  let index = py * W + px;
  // small integers convert to f32 exactly
  let cx = fadd(CX, fmul(bitcast<u32>(f32(px - W / 2)), STEP));
  let cy = fadd(CY, fmul(bitcast<u32>(f32(py - HT / 2)), STEP));

  var st = state[index];
  var x = st.x;
  var y = st.y;
  var it = st.z;
  for (var n = 0u; n < CHUNK && it < MAXIT; n++) {
    let x2 = fmul(x, x);
    let y2 = fmul(y, y);
    // the sum is non-negative, so comparing bit patterns is valid
    if (fadd(x2, y2) > FOUR) {
      break;
    }
    let xy = fmul(x, y);
    y = fadd(fadd(xy, xy), cy);
    x = fadd(fsub(x2, y2), cx);
    it++;
  }
  state[index] = vec4<u32>(x, y, it, 0u);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error('WebGPU is not available');
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
  if (!adapter) throw new Error('No WebGPU adapter');
  const device = await adapter.requestDevice();

  try {
    device.pushErrorScope('validation');

    const size = W * HT * 16;
    const stateBuffer = device.createBuffer({
      size,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readBuffer = device.createBuffer({
      size,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    const module = device.createShaderModule({ code: shader });
    const pipeline = await device.createComputePipelineAsync({
      layout: 'auto',
      compute: { module, entryPoint: 'mandel' },
    });
    const bindGroup = device.createBindGroup({
      layout: pipeline.getBindGroupLayout(0),
      entries: [{ binding: 0, resource: { buffer: stateBuffer } }],
    });

    for (let done = 0; done < MAXIT; done += CHUNK) {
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
    encoder.copyBufferToBuffer(stateBuffer, 0, readBuffer, 0, size);
    device.queue.submit([encoder.finish()]);

    const error = await device.popErrorScope();
    if (error) throw new Error(error.message);

    await readBuffer.mapAsync(GPUMapMode.READ);
    const data = new Uint32Array(readBuffer.getMappedRange());
    let text = '';
    for (let y = 0; y < HT; y++) {
      const row = new Array(W);
      for (let x = 0; x < W; x++) row[x] = data[(y * W + x) * 4 + 2];
      text += row.join(' ') + '\n';
    }
    readBuffer.unmap();
    return text;
  } finally {
    device.destroy();
  }
}
