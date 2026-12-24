// hash.js - WebGPU port of hash.cu
// Hashes 1M keys on the GPU, builds a 256-bin histogram (atomics) and
// per-block sums (workgroup shared-memory tree reduction).

const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

const WGSL = `
@group(0) @binding(0) var<storage, read_write> hist: array<atomic<u32>, 256>;
@group(0) @binding(1) var<storage, read_write> blockSums: array<u32>;

var<workgroup> s: array<u32, 256>;

fn fmix32(h0: u32) -> u32 {
  var h = h0;
  h ^= h >> 16u;
  h *= 0x85ebca6bu;
  h ^= h >> 13u;
  h *= 0xc2b2ae35u;
  h ^= h >> 16u;
  return h;
}

@compute @workgroup_size(256)
fn main(@builtin(workgroup_id) wid: vec3<u32>,
        @builtin(local_invocation_id) lid: vec3<u32>) {
  let t = lid.x;
  let i = wid.x * 256u + t;
  let h = fmix32(i * 0x9E3779B9u);

  atomicAdd(&hist[h >> 24u], 1u);

  s[t] = h >> 20u;
  workgroupBarrier();

  for (var stride = 128u; stride > 0u; stride = stride >> 1u) {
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
  if (!adapter) throw new Error("No WebGPU adapter found.");
  const device = await adapter.requestDevice();

  const histBytes = BINS * 4;
  const sumsBytes = GRID * 4;

  const histBuf = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST,
  });
  const sumsBuf = device.createBuffer({
    size: sumsBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST,
  });
  const histRead = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
  });
  const sumsRead = device.createBuffer({
    size: sumsBytes,
    usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
  });

  // Zero the histogram (cudaMemset equivalent).
  device.queue.writeBuffer(histBuf, 0, new Uint32Array(BINS));
  device.queue.writeBuffer(sumsBuf, 0, new Uint32Array(GRID));

  const module = device.createShaderModule({ code: WGSL });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module, entryPoint: "main" },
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

  await histRead.mapAsync(GPUMapMode.READ);
  const hist = new Uint32Array(histRead.getMappedRange().slice(0));
  histRead.unmap();

  await sumsRead.mapAsync(GPUMapMode.READ);
  const sums = new Uint32Array(sumsRead.getMappedRange().slice(0));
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
