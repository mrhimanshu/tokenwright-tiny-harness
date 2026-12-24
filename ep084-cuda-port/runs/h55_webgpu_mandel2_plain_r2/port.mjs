// mandel.js - WebGPU port of mandel.cu (Mandelbrot escape counts, deep zoom).
// One invocation per pixel; all arithmetic is f32, in the same order as the CUDA kernel.

const W = 320;
const HT = 200;
const MAXIT = 2000;

// Constants rounded to f32 exactly as CUDA's float literals.
const CX = Math.fround(-0.7436438);
const CY = Math.fround(0.1318259);
const STEP = Math.fround(2.0e-7);

const WGSL = `
struct Params {
  cx: f32,
  cy: f32,
  st: f32,
  pad: f32,
};

@group(0) @binding(0) var<uniform> params: Params;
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
  let cx: f32 = params.cx + f32(px - W / 2) * params.st;
  let cy: f32 = params.cy + f32(py - HT / 2) * params.st;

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
    y = xy + xy + cy;
    x = x2 - y2 + cx;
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

  const n = W * HT;
  const bytes = n * 4;

  const outBuf = device.createBuffer({
    size: bytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const readBuf = device.createBuffer({
    size: bytes,
    usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
  });
  const uniBuf = device.createBuffer({
    size: 16,
    usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
  });
  device.queue.writeBuffer(uniBuf, 0, new Float32Array([CX, CY, STEP, 0]));

  const module = device.createShaderModule({ code: WGSL });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module, entryPoint: "main" },
  });
  const bindGroup = device.createBindGroup({
    layout: pipeline.getBindGroupLayout(0),
    entries: [
      { binding: 0, resource: { buffer: uniBuf } },
      { binding: 1, resource: { buffer: outBuf } },
    ],
  });

  const encoder = device.createCommandEncoder();
  const pass = encoder.beginComputePass();
  pass.setPipeline(pipeline);
  pass.setBindGroup(0, bindGroup);
  // Grid matches CUDA: ceil(320/16) x ceil(200/16) = 20 x 13 workgroups.
  pass.dispatchWorkgroups(Math.ceil(W / 16), Math.ceil(HT / 16));
  pass.end();
  encoder.copyBufferToBuffer(outBuf, 0, readBuf, 0, bytes);
  device.queue.submit([encoder.finish()]);

  await readBuf.mapAsync(GPUMapMode.READ);
  const res = new Uint32Array(readBuf.getMappedRange().slice(0));
  readBuf.unmap();

  // Mirror the CUDA printf: space-separated values, newline after each row.
  let out = "";
  for (let y = 0; y < HT; y++) {
    const row = new Array(W);
    for (let x = 0; x < W; x++) {
      row[x] = res[y * W + x];
    }
    out += row.join(" ") + "\n";
  }

  outBuf.destroy();
  readBuf.destroy();
  uniBuf.destroy();
  device.destroy();

  return out;
}
