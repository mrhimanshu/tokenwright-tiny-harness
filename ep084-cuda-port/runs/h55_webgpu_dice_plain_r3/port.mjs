// dice.js - WebGPU port of dice.cu (PCG32 per invocation, exact 64-bit emulation)
const WGSL = /* wgsl */`
const SIDES: u32 = 100u;
const ROLLS: u32 = 64u;

@group(0) @binding(0) var<storage, read_write> hist: array<atomic<u32>, 100>;
@group(0) @binding(1) var<storage, read_write> totals: array<u32>;

// Full 32x32 -> 64 multiply, result as (lo, hi)
fn mul32(a: u32, b: u32) -> vec2<u32> {
  let a0 = a & 0xffffu;
  let a1 = a >> 16u;
  let b0 = b & 0xffffu;
  let b1 = b >> 16u;
  let p00 = a0 * b0;
  let p01 = a0 * b1;
  let p10 = a1 * b0;
  let p11 = a1 * b1;
  let mid = (p00 >> 16u) + (p01 & 0xffffu) + (p10 & 0xffffu);
  let lo = (mid << 16u) | (p00 & 0xffffu);
  let hi = p11 + (p01 >> 16u) + (p10 >> 16u) + (mid >> 16u);
  return vec2<u32>(lo, hi);
}

// 64-bit multiply, low 64 bits
fn mul64lo(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  let p = mul32(a.x, b.x);
  return vec2<u32>(p.x, p.y + a.x * b.y + a.y * b.x);
}

// 64-bit add with carry
fn add64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
  let lo = a.x + b.x;
  let c = select(0u, 1u, lo < a.x);
  return vec2<u32>(lo, a.y + b.y + c);
}

const MULT: vec2<u32> = vec2<u32>(0x4C957F2Du, 0x5851F42Du);

struct Rng {
  s: vec2<u32>,
  inc: vec2<u32>,
};

// pcg32_next
fn pcg_next(r: ptr<function, Rng>) -> u32 {
  let old = (*r).s;
  (*r).s = add64(mul64lo(old, MULT), (*r).inc);

  // x = (old >> 18) ^ old  (64-bit), we need bits 27..58 of x
  let x_lo = ((old.x >> 18u) | (old.y << 14u)) ^ old.x;
  let x_hi = (old.y >> 18u) ^ old.y;
  let xs = (x_lo >> 27u) | (x_hi << 5u);   // (uint32)(x >> 27)
  let rot = old.y >> 27u;                  // (uint32)(old >> 59)
  return (xs >> rot) | (xs << ((0u - rot) & 31u));
}

// (uint32)(((uint64)x * 100) >> 32), exact
fn umulhi100(x: u32) -> u32 {
  let a = (x >> 16u) * 100u;
  let b = (x & 0xffffu) * 100u;
  return (a + (b >> 16u)) >> 16u;
}

@compute @workgroup_size(256)
fn roll(@builtin(global_invocation_id) gid: vec3<u32>) {
  let t = gid.x;

  // seq = (uint64)t * 2654435761
  let seq = mul32(t, 2654435761u);
  // inc = (seq << 1) | 1
  let inc = vec2<u32>((seq.x << 1u) | 1u, (seq.y << 1u) | (seq.x >> 31u));
  // seed = 0x853c49e6748fea9b ^ t
  let seed = vec2<u32>(0x748fea9bu ^ t, 0x853c49e6u);

  var r: Rng;
  r.inc = inc;
  r.s = inc;                    // first pcg32_next from state 0
  r.s = add64(r.s, seed);       // state += seed
  _ = pcg_next(&r);             // discarded advance

  var sum: u32 = 0u;
  for (var k: u32 = 0u; k < ROLLS; k = k + 1u) {
    let face = umulhi100(pcg_next(&r));
    _ = atomicAdd(&hist[face], 1u);
    sum = sum + face;
  }
  totals[t] = sum;
}
`;

const THREADS = 1 << 16;
const BLOCK = 256;
const SIDES = 100;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No GPU adapter");
  const device = await adapter.requestDevice();

  const module = device.createShaderModule({ code: WGSL });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module, entryPoint: "roll" },
  });

  const histBytes = SIDES * 4;
  const totalsBytes = THREADS * 4;

  const histBuf = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST,
  });
  const totalsBuf = device.createBuffer({
    size: totalsBytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const histStage = device.createBuffer({
    size: histBytes,
    usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
  });
  const totalsStage = device.createBuffer({
    size: totalsBytes,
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
  encoder.clearBuffer(histBuf);
  const pass = encoder.beginComputePass();
  pass.setPipeline(pipeline);
  pass.setBindGroup(0, bindGroup);
  pass.dispatchWorkgroups(THREADS / BLOCK);
  pass.end();
  encoder.copyBufferToBuffer(histBuf, 0, histStage, 0, histBytes);
  encoder.copyBufferToBuffer(totalsBuf, 0, totalsStage, 0, totalsBytes);
  device.queue.submit([encoder.finish()]);

  await histStage.mapAsync(GPUMapMode.READ);
  const hist = new Uint32Array(histStage.getMappedRange().slice(0));
  histStage.unmap();

  await totalsStage.mapAsync(GPUMapMode.READ);
  const totals = new Uint32Array(totalsStage.getMappedRange().slice(0));
  totalsStage.unmap();

  const lines = [];
  for (let f = 0; f < SIDES; f++) lines.push(`face ${f} ${hist[f]}`);
  for (let t = 0; t < THREADS; t++) lines.push(`thread ${t} ${totals[t]}`);

  histBuf.destroy();
  totalsBuf.destroy();
  histStage.destroy();
  totalsStage.destroy();
  device.destroy();

  return lines.join("\n") + "\n";
}
