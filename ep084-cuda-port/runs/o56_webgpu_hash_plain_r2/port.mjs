const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

const WGSL = /* wgsl */ `
const BLOCK: u32 = ${BLOCK}u;

@group(0) @binding(0) var<storage, read_write> hist: array<atomic<u32>, ${BINS}>;
@group(0) @binding(1) var<storage, read_write> blockSums: array<u32, ${GRID}>;

var<workgroup> s: array<u32, ${BLOCK}>;

fn fmix32(x: u32) -> u32 {
  var h = x;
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
  let i = wid.x * BLOCK + t;
  let h = fmix32(i * 0x9E3779B9u);
  atomicAdd(&hist[h >> 24u], 1u);
  s[t] = h >> 20u;
  workgroupBarrier();

  // Strides 128..32 match the CUDA shared-memory loop; strides 16..1
  // replace the warp-shuffle reduction (same result in lane 0).
  for (var stride = BLOCK / 2u; stride > 0u; stride = stride >> 1u) {
    if (t < stride) {
      s[t] += s[t + stride];
    }
    workgroupBarrier();
  }

  if (t == 0u) {
    blockSums[wid.x] = s[0];
  }
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    device.pushErrorScope("validation");

    const histBytes = BINS * 4;
    const sumsBytes = GRID * 4;

    // WebGPU buffers are zero-initialized, which covers the cudaMemset.
    const histBuf = device.createBuffer({
      size: histBytes,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const sumsBuf = device.createBuffer({
      size: sumsBytes,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readBuf = device.createBuffer({
      size: histBytes + sumsBytes,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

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
    encoder.copyBufferToBuffer(histBuf, 0, readBuf, 0, histBytes);
    encoder.copyBufferToBuffer(sumsBuf, 0, readBuf, histBytes, sumsBytes);
    device.queue.submit([encoder.finish()]);

    const error = await device.popErrorScope();
    if (error) throw new Error("WebGPU validation error: " + error.message);

    await readBuf.mapAsync(GPUMapMode.READ);
    const data = new Uint32Array(readBuf.getMappedRange().slice(0));
    readBuf.unmap();

    const lines = [];
    for (let b = 0; b < BINS; b++) lines.push(`bin ${b} ${data[b]}`);
    for (let b = 0; b < GRID; b++) lines.push(`block ${b} ${data[BINS + b]}`);
    return lines.join("\n") + "\n";
  } finally {
    device.destroy();
  }
}
