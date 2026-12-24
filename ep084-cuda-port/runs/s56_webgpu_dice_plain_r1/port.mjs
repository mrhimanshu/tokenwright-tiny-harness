const THREADS = 1 << 16;
const BLOCK = 256;
const ROLLS = 64;
const SIDES = 100;

const shader = /* wgsl */ `
@group(0) @binding(0) var<storage, read_write> hist: array<atomic<u32>, ${SIDES}>;
@group(0) @binding(1) var<storage, read_write> totals: array<u32>;

// 64-bit values are vec2<u32>(low, high).

// High 32 bits of the 64-bit product of two u32 values (CUDA __umulhi).
fn umulhi(a: u32, b: u32) -> u32 {
  let al = a & 0xffffu;
  let ah = a >> 16u;
  let bl = b & 0xffffu;
  let bh = b >> 16u;
  let ll = al * bl;
  let lh = al * bh;
  let hl = ah * bl;
  let hh = ah * bh;
  let mid = (ll >> 16u) + (lh & 0xffffu) + (hl & 0xffffu);
  return hh + (lh >> 16u) + (hl >> 16u) + (mid >> 16u);
}

fn add64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  let lo = a.x + b.x;
  let carry = select(0u, 1u, lo < a.x);
  return vec2<u32>(lo, a.y + b.y + carry);
}

fn mul64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  let lo = a.x * b.x;
  let hi = umulhi(a.x, b.x) + a.x * b.y + a.y * b.x;
  return vec2<u32>(lo, hi);
}

struct Pcg32 {
  st: vec2<u32>,
  inc: vec2<u32>,
}

fn pcg32_next(r: ptr<function, Pcg32>) -> u32 {
  let old = (*r).st;
  // 6364136223846793005 == 0x5851F42D4C957F2D
  (*r).st = add64(mul64(old, vec2<u32>(0x4c957f2du, 0x5851f42du)), (*r).inc);
  // ((old >> 18) ^ old) >> 27, truncated to 32 bits
  let s_lo = (old.x >> 18u) | (old.y << 14u);
  let s_hi = old.y >> 18u;
  let x_lo = s_lo ^ old.x;
  let x_hi = s_hi ^ old.y;
  let xorshifted = (x_lo >> 27u) | (x_hi << 5u);
  let rot = old.y >> 27u; // old >> 59
  return (xorshifted >> rot) | (xorshifted << ((32u - rot) & 31u));
}

fn pcg32_seed(r: ptr<function, Pcg32>, seed: vec2<u32>, seq: vec2<u32>) {
  (*r).st = vec2<u32>(0u, 0u);
  (*r).inc = vec2<u32>((seq.x << 1u) | 1u, (seq.y << 1u) | (seq.x >> 31u));
  _ = pcg32_next(r);
  (*r).st = add64((*r).st, seed);
  _ = pcg32_next(r);
}

@compute @workgroup_size(${BLOCK})
fn roll(@builtin(global_invocation_id) gid: vec3<u32>) {
  let t = gid.x;
  var r: Pcg32;
  // seed = 0x853c49e6748fea9b ^ t, seq = t * 2654435761 (64-bit)
  let seed = vec2<u32>(0x748fea9bu ^ t, 0x853c49e6u);
  let seq = vec2<u32>(t * 2654435761u, umulhi(t, 2654435761u));
  pcg32_seed(&r, seed, seq);
  var sum = 0u;
  for (var k = 0u; k < ${ROLLS}u; k++) {
    let face = umulhi(pcg32_next(&r), ${SIDES}u);
    atomicAdd(&hist[face], 1u);
    sum += face;
  }
  totals[t] = sum;
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    const histSize = SIDES * 4;
    const totalsSize = THREADS * 4;

    // WebGPU buffers are zero-initialized (matches cudaMemset of the histogram).
    const histBuf = device.createBuffer({
      size: histSize,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const totalsBuf = device.createBuffer({
      size: totalsSize,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readBuf = device.createBuffer({
      size: histSize + totalsSize,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    device.pushErrorScope("validation");

    const module = device.createShaderModule({ code: shader });
    const pipeline = await device.createComputePipelineAsync({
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
    encoder.copyBufferToBuffer(histBuf, 0, readBuf, 0, histSize);
    encoder.copyBufferToBuffer(totalsBuf, 0, readBuf, histSize, totalsSize);
    device.queue.submit([encoder.finish()]);

    const error = await device.popErrorScope();
    if (error) throw new Error(error.message);

    await readBuf.mapAsync(GPUMapMode.READ);
    const data = new Uint32Array(readBuf.getMappedRange());

    const lines = [];
    for (let f = 0; f < SIDES; f++) lines.push(`face ${f} ${data[f]}`);
    for (let t = 0; t < THREADS; t++) lines.push(`thread ${t} ${data[SIDES + t]}`);
    readBuf.unmap();

    return lines.join("\n") + "\n";
  } finally {
    device.destroy();
  }
}
