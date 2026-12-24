// dice.js - WebGPU port of dice.cu (PCG32 per thread, atomic histogram, per-thread totals).
// 64-bit PCG arithmetic is emulated with vec2<u32> (x = low word, y = high word).

const THREADS = 1 << 16;
const BLOCK = 256;
const SIDES = 100;

const WGSL = /* wgsl */ `
const THREADS : u32 = ${THREADS}u;
const BLOCK   : u32 = ${BLOCK}u;
const ROLLS   : u32 = 64u;
const SIDES   : u32 = ${SIDES}u;

// LCG multiplier 6364136223846793005 = 0x5851F42D4C957F2D, as (lo, hi)
const MULT : vec2<u32> = vec2<u32>(0x4C957F2Du, 0x5851F42Du);

@group(0) @binding(0) var<storage, read_write> hist : array<atomic<u32>, ${SIDES}>;
@group(0) @binding(1) var<storage, read_write> totals : array<u32>;

// Full 64-bit product of two u32 values -> (lo, hi)
fn mul32(a: u32, b: u32) -> vec2<u32> {
  let a0 = a & 0xffffu;
  let a1 = a >> 16u;
  let b0 = b & 0xffffu;
  let b1 = b >> 16u;
  let p00 = a0 * b0;
  let p01 = a0 * b1;
  let p10 = a1 * b0;
  let p11 = a1 * b1;
  let mid = (p00 >> 16u) + (p01 & 0xffffu) + (p10 & 0xffffu);
  let lo = (p00 & 0xffffu) | (mid << 16u);
  let hi = p11 + (p01 >> 16u) + (p10 >> 16u) + (mid >> 16u);
  return vec2<u32>(lo, hi);
}

// 64-bit add, wrapping mod 2^64
fn add64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  let lo = a.x + b.x;
  let c = select(0u, 1u, lo < a.x);
  return vec2<u32>(lo, a.y + b.y + c);
}

// 64-bit multiply (low 64 bits), wrapping mod 2^64
fn mul64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  let p = mul32(a.x, b.x);
  let cross = a.x * b.y + a.y * b.x;
  return vec2<u32>(p.x, p.y + cross);
}

// PCG32 step: advances the 64-bit state and returns the 32-bit output
fn pcg32_next(st: ptr<function, vec2<u32>>, inc: vec2<u32>) -> u32 {
  let old = *st;
  *st = add64(mul64(old, MULT), inc);
  // y = (old >> 18) ^ old, as two words
  let y_lo = old.x ^ ((old.x >> 18u) | (old.y << 14u));
  let y_hi = old.y ^ (old.y >> 18u);
  // xorshifted = (uint32_t)(y >> 27)
  let xs = (y_lo >> 27u) | (y_hi << 5u);
  // rot = (uint32_t)(old >> 59)
  let rot = old.y >> 27u;
  return (xs >> rot) | (xs << ((32u - rot) & 31u));
}

// __umulhi(x, 100) = (x * 100) >> 32
fn umulhi100(x: u32) -> u32 {
  let xh = x >> 16u;
  let xl = x & 0xffffu;
  let a = xh * 100u;
  let b = xl * 100u;
  return (a + (b >> 16u)) >> 16u;
}

@compute @workgroup_size(${BLOCK})
fn roll(@builtin(global_invocation_id) gid: vec3<u32>) {
  let t = gid.x;

  // seq = t * 2654435761 (64-bit), inc = (seq << 1) | 1
  let seq = mul32(t, 2654435761u);
  let inc = vec2<u32>(((seq.x << 1u)) | 1u, (seq.y << 1u) | (seq.x >> 31u));

  // seed = 0x853c49e6748fea9b ^ t
  let seed = vec2<u32>(0x748fea9bu ^ t, 0x853c49e6u);

  // pcg32_seed
  var state = vec2<u32>(0u, 0u);
  _ = pcg32_next(&state, inc);
  state = add64(state, seed);
  _ = pcg32_next(&state, inc);

  var sum: u32 = 0u;
  for (var k: u32 = 0u; k < ROLLS; k = k + 1u) {
    let face = umulhi100(pcg32_next(&state, inc));
    atomicAdd(&hist[face], 1u);
    sum = sum + face;
  }
  totals[t] = sum;
}
`;

export async function run() {
  if (!navigator.gpu) {
    throw new Error("WebGPU is not available in this browser.");
  }
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found.");
  const device = await adapter.requestDevice();

  const histBytes = SIDES * 4;
  const totalsBytes = THREADS * 4;

  const histBuf = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST,
  });
  const totalsBuf = device.createBuffer({
    size: totalsBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST,
  });
  const histRead = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });
  const totalsRead = device.createBuffer({
    size: totalsBytes,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });

  device.queue.writeBuffer(histBuf, 0, new Uint32Array(SIDES));

  const module = device.createShaderModule({ code: WGSL });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module, entryPoint: "roll" },
  });
  const bindGroup = device.createBindGroup({
    layout: pipeline.getBindGroupLayout(0),
    entries: [
      { binding: 0, resource: { buffer: histBuf } },
      { binding: 1, resource: { buffer: totalsBuf } },
    ],
  });

  const encoder = device.createCommandEncoder();
  const pass = encoder.beginComputePass();
  pass.setPipeline(pipeline);
  pass.setBindGroup(0, bindGroup);
  pass.dispatchWorkgroups(THREADS / BLOCK);
  pass.end();
  encoder.copyBufferToBuffer(histBuf, 0, histRead, 0, histBytes);
  encoder.copyBufferToBuffer(totalsBuf, 0, totalsRead, 0, totalsBytes);
  device.queue.submit([encoder.finish()]);

  await Promise.all([histRead.mapAsync(GPUMapMode.READ), totalsRead.mapAsync(GPUMapMode.READ)]);
  const hist = new Uint32Array(histRead.getMappedRange().slice(0));
  const totals = new Uint32Array(totalsRead.getMappedRange().slice(0));
  histRead.unmap();
  totalsRead.unmap();

  const lines = [];
  for (let f = 0; f < SIDES; f++) {
    lines.push(`face ${f} ${hist[f]}\n`);
  }
  for (let t = 0; t < THREADS; t++) {
    lines.push(`thread ${t} ${totals[t]}\n`);
  }

  histBuf.destroy();
  totalsBuf.destroy();
  histRead.destroy();
  totalsRead.destroy();
  device.destroy();

  return lines.join("");
}
