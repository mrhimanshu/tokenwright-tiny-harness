// mandel.js - Mandelbrot escape counts (deep zoom) via WebGPU compute.
const W = 320;
const HT = 200;
const MAXIT = 2000;

// Single-precision constants matching the CUDA program's float literals.
const CX = Math.fround(-0.7436438);
const CY = Math.fround(0.1318259);
const STEP = Math.fround(2.0e-7);

const SHADER = /* wgsl */ `
struct Params {
  cx: f32,
  cy: f32,
  step: f32,
  pad: f32,
};

@group(0) @binding(0) var<uniform> p: Params;
@group(0) @binding(1) var<storage, read_write> outBuf: array<u32>;

const W: i32 = 320;
const HT: i32 = 200;
const MAXIT: i32 = 2000;

@compute @workgroup_size(16, 16)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let px: i32 = i32(gid.x);
  let py: i32 = i32(gid.y);
  if (px >= W || py >= HT) {
    return;
  }

  // cx = CX + (float)(px - W/2) * STEP   (multiply, then add; no FMA)
  let cx: f32 = p.cx + f32(px - 160) * p.step;
  let cy: f32 = p.cy + f32(py - 100) * p.step;

  var x: f32 = 0.0;
  var y: f32 = 0.0;
  var it: i32 = 0;
  while (it < MAXIT) {
    let x2: f32 = x * x;
    let y2: f32 = y * y;
    if (x2 + y2 > 4.0) {
      break;
    }
    let xy: f32 = x * y;
    y = (xy + xy) + cy;
    x = (x2 - y2) + cx;
    it = it + 1;
  }

  outBuf[u32(py * W + px)] = u32(it);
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

  const module = device.createShaderModule({ code: SHADER });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module, entryPoint: "main" },
  });

  const count = W * HT;
  const byteSize = count * 4;

  // Uniform parameters (f32 cx, cy, step, pad).
  const paramBuf = device.createBuffer({
    size: 16,
    usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
  });
  device.queue.writeBuffer(
    paramBuf,
    0,
    new Float32Array([CX, CY, STEP, 0])
  );

  const outBuf = device.createBuffer({
    size: byteSize,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });

  const readBuf = device.createBuffer({
    size: byteSize,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });

  const bindGroup = device.createBindGroup({
    layout: pipeline.getBindGroupLayout(0),
    entries: [
      { binding: 0, resource: { buffer: paramBuf } },
      { binding: 1, resource: { buffer: outBuf } },
    ],
  });

  const encoder = device.createCommandEncoder();
  const pass = encoder.beginComputePass();
  pass.setPipeline(pipeline);
  pass.setBindGroup(0, bindGroup);
  // Equivalent of grid((W+15)/16, (HT+15)/16), block(16,16).
  pass.dispatchWorkgroups(Math.ceil(W / 16), Math.ceil(HT / 16), 1);
  pass.end();
  encoder.copyBufferToBuffer(outBuf, 0, readBuf, 0, byteSize);
  device.queue.submit([encoder.finish()]);

  await readBuf.mapAsync(GPUMapMode.READ);
  const res = new Uint32Array(readBuf.getMappedRange().slice(0));
  readBuf.unmap();

  // Same formatting as the CUDA printf: space-separated, newline per row.
  let out = "";
  for (let y = 0; y < HT; y++) {
    const row = [];
    for (let x = 0; x < W; x++) {
      row.push(res[y * W + x]);
    }
    out += row.join(" ") + "\n";
  }

  paramBuf.destroy();
  outBuf.destroy();
  readBuf.destroy();
  device.destroy();

  return out;
}
