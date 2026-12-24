const THREADS = 1 << 16;
const BLOCK = 256;
const ROLLS = 64;
const SIDES = 100;

const u64 = (v) =>
  `vec2<u32>(${v & 0xffffffffn}u, ${(v >> 32n) & 0xffffffffn}u)`;

const WGSL = /* wgsl */ `
// 64-bit values are vec2<u32>(low, high)
const PCG_MULT = ${u64(6364136223846793005n)};
const SEED_BASE = ${u64(0x853c49e6748fea9bn)};
const SEQ_MULT = ${u64(2654435761n)};

@group(0) @binding(0) var<storage, read_write> hist: array<atomic<u32>, ${SIDES}>;
@group(0) @binding(1) var<storage, read_write> totals: array<u32, ${THREADS}>;

struct Pcg32 {
  st: vec2<u32>,
  inc: vec2<u32>,
}

fn umulhi(a: u32, b: u32) -> u32 {
  let al = a & 0xffffu;
  let ah = a >> 16u;
  let bl = b & 0xffffu;
  let bh = b >> 16u;
  let ll = al * bl;
  let m1 = ah * bl + (ll >> 16u);
  let m2 = al * bh + (m1 & 0xffffu);
  return ah * bh + (m1 >> 16u) + (m2 >> 16u);
}

fn mul64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  return vec2<u32>(a.x * b.x, umulhi(a.x, b.x) + a.x * b.y + a.y * b.x);
}

fn add64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  let lo = a.x + b.x;
  return vec2<u32>(lo, a.y + b.y + select(0u, 1u, lo < a.x));
}

fn pcg32_next(r: ptr<function, Pcg32>) -> u32 {
  let old = (*r).st;
  let inc = (*r).inc;
  (*r).st = add64(mul64(old, PCG_MULT), inc);
  // (old >> 18) ^ old
  let xlo = ((old.x >> 18u) | (old.y << 14u)) ^ old.x;
  let xhi = (old.y >> 18u) ^ old.y;
  // low 32 bits of (that >> 27)
  let xorshifted = (xlo >> 27u) | (xhi << 5u);
  let rot = old.y >> 27u;
  return (xorshifted >> rot) | (xorshifted << ((32u - rot) & 31u));
}

@compute @workgroup_size(${BLOCK})
fn roll(@builtin(global_invocation_id) gid: vec3<u32>) {
  let t = gid.x;
  let seed = vec2<u32>(SEED_BASE.x ^ t, SEED_BASE.y);
  let seq = mul64(vec2<u32>(t, 0u), SEQ_MULT);

  var r: Pcg32;
  r.st = vec2<u32>(0u, 0u);
  r.inc = vec2<u32>((seq.x << 1u) | 1u, (seq.y << 1u) | (seq.x >> 31u));
  _ = pcg32_next(&r);
  r.st = add64(r.st, seed);
  _ = pcg32_next(&r);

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
    const histBytes = SIDES * 4;
    const totalsBytes = THREADS * 4;

    const module = device.createShaderModule({ code: WGSL });
    const pipeline = await device.createComputePipelineAsync({
      layout: "auto",
      compute: { module, entryPoint: "roll" },
    });

    // WebGPU buffers are zero-initialized, which covers the cudaMemset.
    const histBuf = device.createBuffer({
      size: histBytes,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const totalsBuf = device.createBuffer({
      size: totalsBytes,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readBuf = device.createBuffer({
      size: histBytes + totalsBytes,
      usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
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
    encoder.copyBufferToBuffer(histBuf, 0, readBuf, 0, histBytes);
    encoder.copyBufferToBuffer(totalsBuf, 0, readBuf, histBytes, totalsBytes);
    device.queue.submit([encoder.finish()]);

    await readBuf.mapAsync(GPUMapMode.READ);
    const data = new Uint32Array(readBuf.getMappedRange().slice(0));
    readBuf.unmap();

    const lines = [];
    for (let f = 0; f < SIDES; f++) lines.push(`face ${f} ${data[f]}`);
    for (let t = 0; t < THREADS; t++) lines.push(`thread ${t} ${data[SIDES + t]}`);
    return lines.join("\n") + "\n";
  } finally {
    device.destroy();
  }
}
