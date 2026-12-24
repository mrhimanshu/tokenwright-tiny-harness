// hash.js - WebGPU port of hash.cu
// Computes a 256-bin histogram of fmix32(i * 0x9E3779B9) >> 24 over 1M keys,
// and per-block sums of (hash >> 20) over 256-key blocks.

const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

const WGSL = /* wgsl */ `
@group(0) @binding(0) var<storage, read_write> hist : array<atomic<u32>, 256>;
@group(0) @binding(1) var<storage, read_write> blockSums : array<u32>;

var<workgroup> s : array<u32, 256>;

fn fmix32(h0 : u32) -> u32 {
  var h = h0;
  h ^= h >> 16u;
  h *= 0x85ebca6bu;
  h ^= h >> 13u;
  h *= 0xc2b2ae35u;
  h ^= h >> 16u;
  return h;
}

@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) gid : vec3<u32>,
        @builtin(local_invocation_index) lid : u32,
        @builtin(workgroup_id) wid : vec3<u32>) {
  let i = gid.x;
  let h = fmix32(i * 0x9E3779B9u);
  atomicAdd(&hist[h >> 24u], 1u);
  s[lid] = h >> 20u;
  workgroupBarrier();
  for (var stride = 128u; stride >= 1u; stride = stride >> 1u) {
    if (lid < stride) {
      s[lid] = s[lid] + s[lid + stride];
    }
    workgroupBarrier();
  }
  if (lid == 0u) {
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

  const histBytes = BINS * 4;
  const sumBytes = GRID * 4;

  const histBuf = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST,
  });
  const sumBuf = device.createBuffer({
    size: sumBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const histRead = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });
  const sumRead = device.createBuffer({
    size: sumBytes,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });

  device.queue.writeBuffer(histBuf, 0, new Uint32Array(BINS));

  const module = device.createShaderModule({ code: WGSL });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module, entryPoint: "main" },
  });
  const bindGroup = device.createBindGroup({
    layout: pipeline.getBindGroupLayout(0),
    entries: [
      { binding: 0, resource: { buffer: histBuf } },
      { binding: 1, resource: { buffer: sumBuf } },
    ],
  });

  const encoder = device.createCommandEncoder();
  const pass = encoder.beginComputePass();
  pass.setPipeline(pipeline);
  pass.setBindGroup(0, bindGroup);
  pass.dispatchWorkgroups(GRID);
  pass.end();
  encoder.copyBufferToBuffer(histBuf, 0, histRead, 0, histBytes);
  encoder.copyBufferToBuffer(sumBuf, 0, sumRead, 0, sumBytes);
  device.queue.submit([encoder.finish()]);

  await Promise.all([histRead.mapAsync(GPUMapMode.READ), sumRead.mapAsync(GPUMapMode.READ)]);
  const hist = new Uint32Array(histRead.getMappedRange().slice(0));
  const sums = new Uint32Array(sumRead.getMappedRange().slice(0));
  histRead.unmap();
  sumRead.unmap();

  const lines = [];
  for (let b = 0; b < BINS; b++) lines.push(`bin ${b} ${hist[b]}`);
  for (let b = 0; b < GRID; b++) lines.push(`block ${b} ${sums[b]}`);

  histBuf.destroy();
  sumBuf.destroy();
  histRead.destroy();
  sumRead.destroy();

  return lines.join("\n") + "\n";
}
