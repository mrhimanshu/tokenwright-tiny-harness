const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

const shaderCode = /* wgsl */ `
const BLOCK: u32 = ${BLOCK}u;

@group(0) @binding(0) var<storage, read_write> hist: array<atomic<u32>, ${BINS}>;
@group(0) @binding(1) var<storage, read_write> blockSums: array<u32, ${GRID}>;

var<workgroup> s: array<u32, ${BLOCK}>;

fn fmix32(x: u32) -> u32 {
  var h = x;
  h ^= h >> 16u; h *= 0x85ebca6bu;
  h ^= h >> 13u; h *= 0xc2b2ae35u;
  h ^= h >> 16u;
  return h;
}

@compute @workgroup_size(${BLOCK})
fn hash_kernel(@builtin(workgroup_id) block: vec3<u32>,
               @builtin(local_invocation_id) local: vec3<u32>) {
  let t = local.x;
  let i = block.x * BLOCK + t;
  let h = fmix32(i * 0x9E3779B9u);
  atomicAdd(&hist[h >> 24u], 1u);
  s[t] = h >> 20u;
  workgroupBarrier();

  // Strides 128, 64, 32 match the CUDA shared-memory reduction.
  // Strides 16..1 produce the value that lane 0 gets from the warp shuffle reduction.
  for (var stride = BLOCK / 2u; stride > 0u; stride >>= 1u) {
    if (t < stride) {
      s[t] += s[t + stride];
    }
    workgroupBarrier();
  }

  if (t == 0u) {
    blockSums[block.x] = s[0];
  }
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available in this browser.");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found.");
  const device = await adapter.requestDevice();

  try {
    device.pushErrorScope("validation");
    device.pushErrorScope("out-of-memory");

    const histSize = BINS * 4;
    const sumsSize = GRID * 4;

    // WebGPU buffers are zero-initialized, which covers the cudaMemset of hist.
    const storageUsage = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC;
    const histBuffer = device.createBuffer({ size: histSize, usage: storageUsage });
    const sumsBuffer = device.createBuffer({ size: sumsSize, usage: storageUsage });
    const readBuffer = device.createBuffer({
      size: histSize + sumsSize,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    const module = device.createShaderModule({ code: shaderCode });
    const pipeline = await device.createComputePipelineAsync({
      layout: "auto",
      compute: { module, entryPoint: "hash_kernel" },
    });
    const bindGroup = device.createBindGroup({
      layout: pipeline.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: histBuffer } },
        { binding: 1, resource: { buffer: sumsBuffer } },
      ],
    });

    const encoder = device.createCommandEncoder();
    const pass = encoder.beginComputePass();
    pass.setPipeline(pipeline);
    pass.setBindGroup(0, bindGroup);
    pass.dispatchWorkgroups(GRID);
    pass.end();
    encoder.copyBufferToBuffer(histBuffer, 0, readBuffer, 0, histSize);
    encoder.copyBufferToBuffer(sumsBuffer, 0, readBuffer, histSize, sumsSize);
    device.queue.submit([encoder.finish()]);

    const oomError = await device.popErrorScope();
    const validationError = await device.popErrorScope();
    const gpuError = oomError || validationError;
    if (gpuError) throw new Error(gpuError.message);

    await readBuffer.mapAsync(GPUMapMode.READ);
    const data = new Uint32Array(readBuffer.getMappedRange());

    let out = "";
    for (let b = 0; b < BINS; b++) out += `bin ${b} ${data[b]}\n`;
    for (let b = 0; b < GRID; b++) out += `block ${b} ${data[BINS + b]}\n`;

    readBuffer.unmap();
    return out;
  } finally {
    device.destroy();
  }
}
