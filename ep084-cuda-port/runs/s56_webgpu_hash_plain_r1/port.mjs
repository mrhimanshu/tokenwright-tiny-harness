const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

const shaderCode = /* wgsl */ `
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
fn hash_kernel(@builtin(workgroup_id) wid: vec3<u32>,
               @builtin(local_invocation_index) tid: u32) {
  let i = wid.x * ${BLOCK}u + tid;
  let h = fmix32(i * 0x9E3779B9u);   // u32 arithmetic wraps, as in C
  atomicAdd(&hist[h >> 24u], 1u);
  s[tid] = h >> 20u;
  workgroupBarrier();

  for (var stride = ${BLOCK / 2}u; stride >= 32u; stride >>= 1u) {
    if (tid < stride) {
      s[tid] += s[tid + stride];
    }
    workgroupBarrier();
  }

  // Emulation of the 32-lane __shfl_down_sync reduction.
  // Each lane publishes v, all lanes synchronize, then each reads its source lane.
  var v = 0u;
  if (tid < 32u) {
    v = s[tid];
  }
  for (var off = 16u; off > 0u; off >>= 1u) {
    if (tid < 32u) {
      s[tid] = v;
    }
    workgroupBarrier();
    if (tid < 32u) {
      // Out-of-range source lane: the lane receives its own value.
      let src = select(tid, tid + off, tid + off < 32u);
      v += s[src];
    }
    workgroupBarrier();
  }

  if (tid == 0u) {
    blockSums[wid.x] = v;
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

    const histSize = BINS * 4;
    const sumsSize = GRID * 4;

    // WebGPU buffers are zero-initialized, which covers the cudaMemset.
    const histBuf = device.createBuffer({
      size: histSize,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const sumsBuf = device.createBuffer({
      size: sumsSize,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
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

    const error = await device.popErrorScope();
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
