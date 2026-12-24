// hash.js - WebGPU port of hash.cu
// Computes a 256-bin histogram of fmix32(i * 0x9E3779B9) >> 24 over 2^20 keys,
// plus per-workgroup sums of (hash >> 20), and returns the same text as the CUDA program.

const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

const WGSL = `
@group(0) @binding(0) var<storage, read_write> hist: array<atomic<u32>, ${BINS}>;
@group(0) @binding(1) var<storage, read_write> blockSums: array<u32, ${GRID}>;

var<workgroup> s: array<u32, ${BLOCK}>;

fn fmix32(h0: u32) -> u32 {
  var h = h0;
  h ^= h >> 16u;
  h *= 0x85ebca6bu;
  h ^= h >> 13u;
  h *= 0xc2b2ae35u;
  h ^= h >> 16u;
  return h;
}

@compute @workgroup_size(${BLOCK})
fn main(@builtin(workgroup_id) wid: vec3<u32>,
        @builtin(local_invocation_id) lid: vec3<u32>) {
  let t = lid.x;
  let i = wid.x * ${BLOCK}u + t;
  let h = fmix32(i * 0x9E3779B9u);

  atomicAdd(&hist[h >> 24u], 1u);

  s[t] = h >> 20u;
  workgroupBarrier();

  for (var stride = ${BLOCK / 2}u; stride > 0u; stride = stride >> 1u) {
    if (t < stride) {
      s[t] = s[t] + s[t + stride];
    }
    workgroupBarrier();
  }

  if (t == 0u) {
    blockSums[wid.x] = s[0];
  }
}
`;

export async function run() {
  if (!navigator.gpu) {
    throw new Error("WebGPU is not available in this browser.");
  }
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) {
    throw new Error("No WebGPU adapter found.");
  }
  const device = await adapter.requestDevice();

  const module = device.createShaderModule({ code: WGSL });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module, entryPoint: "main" },
  });

  // Storage buffers are zero-initialized in WebGPU, matching cudaMemset(dh, 0, ...).
  const histBytes = BINS * 4;
  const sumsBytes = GRID * 4;

  const histBuf = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const sumsBuf = device.createBuffer({
    size: sumsBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const histRead = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });
  const sumsRead = device.createBuffer({
    size: sumsBytes,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });

  const bindGroup = device.createBindGroup({
    layout: pipeline.getBindGroupLayout(0),
    entries: [
      { binding: 0, resource: { buffer: histBuf } },
      { binding: 1, resource: { buffer: sumsBuf } },
    ],
  });

  const encoder = device.createCommandEncoder();
  const pass = encoder.beginComputePass();
  pass.setPipeline(pipeline);
  pass.setBindGroup(0, bindGroup);
  pass.dispatchWorkgroups(GRID);
  pass.end();
  encoder.copyBufferToBuffer(histBuf, 0, histRead, 0, histBytes);
  encoder.copyBufferToBuffer(sumsBuf, 0, sumsRead, 0, sumsBytes);
  device.queue.submit([encoder.finish()]);

  await Promise.all([histRead.mapAsync(GPUMapMode.READ), sumsRead.mapAsync(GPUMapMode.READ)]);
  const hist = new Uint32Array(histRead.getMappedRange().slice(0));
  const sums = new Uint32Array(sumsRead.getMappedRange().slice(0));
  histRead.unmap();
  sumsRead.unmap();

  const lines = [];
  for (let b = 0; b < BINS; b++) lines.push(`bin ${b} ${hist[b]}`);
  for (let b = 0; b < GRID; b++) lines.push(`block ${b} ${sums[b]}`);

  histBuf.destroy();
  sumsBuf.destroy();
  histRead.destroy();
  sumsRead.destroy();
  device.destroy();

  return lines.join("\n") + "\n";
}
