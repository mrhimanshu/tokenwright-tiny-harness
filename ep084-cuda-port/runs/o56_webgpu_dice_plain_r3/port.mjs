const THREADS = 1 << 16;
const BLOCK = 256;
const ROLLS = 64;
const SIDES = 100;

const lo32 = (x) => `${x & 0xffffffffn}u`;
const hi32 = (x) => `${(x >> 32n) & 0xffffffffn}u`;
const MULT = 6364136223846793005n;
const SEED = 0x853c49e6748fea9bn;

const shader = /* wgsl */ `
// 64-bit integers are vec2<u32>(lo, hi)
const MULT = vec2<u32>(${lo32(MULT)}, ${hi32(MULT)});
const SEED = vec2<u32>(${lo32(SEED)}, ${hi32(SEED)});
const SEQ_MUL = 2654435761u;

@group(0) @binding(0) var<storage, read_write> hist: array<atomic<u32>, ${SIDES}>;
@group(0) @binding(1) var<storage, read_write> totals: array<u32, ${THREADS}>;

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
  return vec2<u32>(a.x * b.x, umulhi(a.x, b.x) + a.x * b.y + a.y * b.x);
}

struct Pcg32 {
  state: vec2<u32>,
  inc: vec2<u32>,
}

fn pcg32_next(r: ptr<function, Pcg32>) -> u32 {
  let old = (*r).state;
  let inc = (*r).inc;
  (*r).state = add64(mul64(old, MULT), inc);
  // x = (old >> 18) ^ old
  let xlo = old.x ^ ((old.x >> 18u) | (old.y << 14u));
  let xhi = old.y ^ (old.y >> 18u);
  // (uint32_t)(x >> 27)
  let xorshifted = (xlo >> 27u) | (xhi << 5u);
  let rot = old.y >> 27u;
  return (xorshifted >> rot) | (xorshifted << ((32u - rot) & 31u));
}

@compute @workgroup_size(${BLOCK})
fn roll(@builtin(global_invocation_id) gid: vec3<u32>) {
  let t = gid.x;
  let seed = vec2<u32>(SEED.x ^ t, SEED.y);
  let seq = vec2<u32>(t * SEQ_MUL, umulhi(t, SEQ_MUL));

  var r: Pcg32;
  r.state = vec2<u32>(0u, 0u);
  r.inc = vec2<u32>((seq.x << 1u) | 1u, (seq.y << 1u) | (seq.x >> 31u));
  _ = pcg32_next(&r);
  r.state = add64(r.state, seed);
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

    const module = device.createShaderModule({ code: shader });
    const pipeline = await device.createComputePipelineAsync({
      layout: "auto",
      compute: { module, entryPoint: "roll" },
    });

    // WebGPU buffers are zero-initialized, matching cudaMemset on the histogram.
    const usage = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC;
    const dh = device.createBuffer({ size: histBytes, usage });
    const dt = device.createBuffer({ size: totalsBytes, usage });
    const readback = device.createBuffer({
      size: histBytes + totalsBytes,
      usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
    });

    const bindGroup = device.createBindGroup({
      layout: pipeline.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: dh } },
        { binding: 1, resource: { buffer: dt } },
      ],
    });

    const encoder = device.createCommandEncoder();
    const pass = encoder.beginComputePass();
    pass.setPipeline(pipeline);
    pass.setBindGroup(0, bindGroup);
    pass.dispatchWorkgroups(THREADS / BLOCK);
    pass.end();
    encoder.copyBufferToBuffer(dh, 0, readback, 0, histBytes);
    encoder.copyBufferToBuffer(dt, 0, readback, histBytes, totalsBytes);
    device.queue.submit([encoder.finish()]);

    await readback.mapAsync(GPUMapMode.READ);
    const data = new Uint32Array(readback.getMappedRange().slice(0));
    readback.unmap();

    const lines = [];
    for (let f = 0; f < SIDES; f++) lines.push(`face ${f} ${data[f]}`);
    for (let t = 0; t < THREADS; t++) lines.push(`thread ${t} ${data[SIDES + t]}`);
    return lines.join("\n") + "\n";
  } finally {
    device.destroy();
  }
}
