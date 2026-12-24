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
fn hash_kernel(
  @builtin(global_invocation_id) gid: vec3<u32>,
  @builtin(local_invocation_id) lid: vec3<u32>,
  @builtin(workgroup_id) wid: vec3<u32>
) {
  let i = gid.x;
  let t = lid.x;
  let h = fmix32(i * 0x9E3779B9u);
  atomicAdd(&hist[h >> 24u], 1u);
  s[t] = h >> 20u;
  workgroupBarrier();

  // Strides 128, 64, 32 are the CUDA shared-memory loop.
  // Strides 16..1 give lane 0 the same result as the warp-shuffle reduction.
  for (var stride: u32 = BLOCK / 2u; stride > 0u; stride >>= 1u) {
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
    device.pushErrorScope("out-of-memory");

    const histSize = BINS * 4;
    const sumsSize = GRID * 4;

    // WebGPU buffers are zero-initialized, which covers cudaMemset.
    const storage = (size) => device.createBuffer({
      size,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const histBuf = storage(histSize);
    const sumsBuf = storage(sumsSize);
    const readBuf = device.createBuffer({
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
    encoder.copyBufferToBuffer(histBuf, 0, readBuf, 0, histSize);
    encoder.copyBufferToBuffer(sumsBuf, 0, readBuf, histSize, sumsSize);
    device.queue.submit([encoder.finish()]);

    const oomError = await device.popErrorScope();
    const validationError = await device.popErrorScope();
    const error = oomError || validationError;
    if (error) throw new Error(error.message);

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
