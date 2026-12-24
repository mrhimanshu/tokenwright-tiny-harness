const W = 320;
const HT = 200;
const MAXIT = 2000;
const ITERS_PER_PASS = 100;

// Bit pattern of a float literal, as a WGSL u32 literal.
function f32bits(v) {
  return new Uint32Array(new Float32Array([v]).buffer)[0] + "u";
}

const SHADER = /* wgsl */ `
const W : u32 = ${W}u;
const HT : u32 = ${HT}u;
const MAXIT : u32 = ${MAXIT}u;
const PASS_ITERS : u32 = ${ITERS_PER_PASS}u;
const CX : u32 = ${f32bits(-0.7436438)};
const CY : u32 = ${f32bits(0.1318259)};
const STEP : u32 = ${f32bits(2.0e-7)};
const FOUR : u32 = 0x40800000u;
const SIGN : u32 = 0x80000000u;

// Per pixel: x bits, y bits, iteration count, unused. Starts zeroed.
@group(0) @binding(0) var<storage, read_write> state : array<vec4<u32>>;

// IEEE-754 binary32 multiply, round to nearest even (zero/normal values).
fn fmul(a : u32, b : u32) -> u32 {
  let sign = (a ^ b) & SIGN;
  if ((a & 0x7fffffffu) == 0u || (b & 0x7fffffffu) == 0u) {
    return sign;
  }
  let ea = (a >> 23u) & 0xffu;
  let eb = (b >> 23u) & 0xffu;
  let ma = (a & 0x7fffffu) | 0x800000u;
  let mb = (b & 0x7fffffu) | 0x800000u;
  let ah = ma >> 12u;
  let al = ma & 0xfffu;
  let bh = mb >> 12u;
  let bl = mb & 0xfffu;
  let mid = ah * bl + al * bh;
  let t = al * bl + ((mid & 0xfffu) << 12u);
  let h = ah * bh + (mid >> 12u) + (t >> 24u);
  let l = t & 0xffffffu;
  // product = h * 2^24 + l
  var mant = h;
  var rem = l;
  var e = ea + eb - 126u;
  if (h < 0x800000u) {
    mant = (h << 1u) | (l >> 23u);
    rem = (l << 1u) & 0xffffffu;
    e = e - 1u;
  }
  let inc = select(0u, 1u,
    rem > 0x800000u || (rem == 0x800000u && (mant & 1u) == 1u));
  return sign | (((e - 1u) << 23u) + mant + inc);
}

// IEEE-754 binary32 add, round to nearest even (zero/normal values).
fn fadd(p : u32, q : u32) -> u32 {
  let swap = (p & 0x7fffffffu) < (q & 0x7fffffffu);
  let a = select(p, q, swap);
  let b = select(q, p, swap);
  if ((b & 0x7fffffffu) == 0u) {
    return a;
  }
  let ea = (a >> 23u) & 0xffu;
  let eb = (b >> 23u) & 0xffu;
  let ma = ((a & 0x7fffffu) | 0x800000u) << 6u;
  let mb = ((b & 0x7fffffu) | 0x800000u) << 6u;
  let d = min(ea - eb, 31u);
  var s = mb >> d;
  if ((s << d) != mb) {
    s = s | 1u; // sticky bit
  }
  var m = ma + s;
  if (((a ^ b) & SIGN) != 0u) {
    m = ma - s;
  }
  if (m == 0u) {
    return 0u;
  }
  let lz = countLeadingZeros(m);
  let n = m << lz;
  let mant = n >> 8u;
  let rem = n & 0xffu;
  let inc = select(0u, 1u,
    rem > 0x80u || (rem == 0x80u && (mant & 1u) == 1u));
  return (a & SIGN) | (((ea + 1u - lz) << 23u) + mant + inc);
}

// Exact conversion of a small integer to binary32 bits.
fn itof(i : i32) -> u32 {
  if (i == 0) {
    return 0u;
  }
  let sign = select(0u, SIGN, i < 0);
  let n = u32(abs(i));
  let lz = countLeadingZeros(n);
  let mant = ((n << lz) >> 8u) & 0x7fffffu;
  return sign | ((158u - lz) << 23u) | mant;
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid : vec3<u32>) {
  if (gid.x >= W || gid.y >= HT) {
    return;
  }
  let idx = gid.y * W + gid.x;
  let cx = fadd(CX, fmul(itof(i32(gid.x) - i32(W / 2u)), STEP));
  let cy = fadd(CY, fmul(itof(i32(gid.y) - i32(HT / 2u)), STEP));

  let st = state[idx];
  var x = st.x;
  var y = st.y;
  var it = st.z;

  for (var k = 0u; k < PASS_ITERS; k = k + 1u) {
    if (it >= MAXIT) {
      break;
    }
    let x2 = fmul(x, x);
    let y2 = fmul(y, y);
    // Both sides are non-negative, so bit patterns order like the floats.
    if (fadd(x2, y2) > FOUR) {
      break;
    }
    let xy = fmul(x, y);
    y = fadd(fadd(xy, xy), cy);
    x = fadd(fadd(x2, y2 ^ SIGN), cx);
    it = it + 1u;
  }
  state[idx] = vec4<u32>(x, y, it, 0u);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    device.pushErrorScope("validation");

    const size = W * HT * 16;
    const stateBuf = device.createBuffer({
      size,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    }); // zero-initialized by WebGPU
    const readBuf = device.createBuffer({
      size,
      usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
    });

    const module = device.createShaderModule({ code: SHADER });
    const pipeline = await device.createComputePipelineAsync({
      layout: "auto",
      compute: { module, entryPoint: "main" },
    });
    const bindGroup = device.createBindGroup({
      layout: pipeline.getBindGroupLayout(0),
      entries: [{ binding: 0, resource: { buffer: stateBuf } }],
    });

    // Separate submissions keep each piece of GPU work short.
    const passes = Math.ceil(MAXIT / ITERS_PER_PASS);
    for (let i = 0; i < passes; i++) {
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipeline);
      pass.setBindGroup(0, bindGroup);
      pass.dispatchWorkgroups(Math.ceil(W / 8), Math.ceil(HT / 8));
      pass.end();
      device.queue.submit([enc.finish()]);
    }

    const enc = device.createCommandEncoder();
    enc.copyBufferToBuffer(stateBuf, 0, readBuf, 0, size);
    device.queue.submit([enc.finish()]);

    const err = await device.popErrorScope();
    if (err) throw new Error("WebGPU error: " + err.message);

    await readBuf.mapAsync(GPUMapMode.READ);
    const data = new Uint32Array(readBuf.getMappedRange());

    let text = "";
    for (let y = 0; y < HT; y++) {
      const row = new Array(W);
      for (let x = 0; x < W; x++) row[x] = data[(y * W + x) * 4 + 2];
      text += row.join(" ") + "\n";
    }
    readBuf.unmap();
    return text;
  } finally {
    device.destroy();
  }
}
