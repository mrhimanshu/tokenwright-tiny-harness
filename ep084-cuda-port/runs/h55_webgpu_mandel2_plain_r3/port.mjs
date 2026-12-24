// mandel.js - Mandelbrot escape counts (deep zoom) on WebGPU, one invocation per pixel.
// Mirrors the CUDA kernel: f32 arithmetic, same operation order, no fused multiply-add.

const W = 320;
const HT = 200;

const WGSL = /* wgsl */ `
const W: i32 = 320;
const HT: i32 = 200;
const MAXIT: i32 = 2000;
const CX: f32 = -0.7436438;
const CY: f32 = 0.1318259;
const STEP: f32 = 2.0e-7;

@group(0) @binding(0) var<storage, read_write> outv: array<u32>;

@compute @workgroup_size(16, 16)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let px: i32 = i32(gid.x);
  let py: i32 = i32(gid.y);
  if (px >= W || py >= HT) {
    return;
  }
  let cx: f32 = CX + f32(px - 160) * STEP;
  let cy: f32 = CY + f32(py - 100) * STEP;
  var x: f32 = 0.0;
  var y: f32 = 0.0;
  var it: i32 = 0;
  loop {
    if (it >= MAXIT) {
      break;
    }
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
  outv[u32(py * W + px)] = u32(it);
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

  const module = device.createShaderModule({ code: WGSL });
  const pipeline = device.createComputePipeline({
    layout: "auto",
    compute: { module, entryPoint: "main" },
  });

  const byteSize = W * HT * 4;
  const outBuf = device.createBuffer({
    size: byteSize,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const readBuf = device.createBuffer({
    size: byteSize,
    usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
  });

  const bindGroup = device.createBindGroup({
    layout: pipeline.getBindGroupLayout(0),
    entries: [{ binding: 0, resource: { buffer: outBuf } }],
  });

  const encoder = device.createCommandEncoder();
  const pass = encoder.beginComputePass();
  pass.setPipeline(pipeline);
  pass.setBindGroup(0, bindGroup);
  // 16x16 workgroups: ceil(320/16) x ceil(200/16) = 20 x 13
  pass.dispatchWorkgroups(Math.ceil(W / 16), Math.ceil(HT / 16));
  pass.end();
  encoder.copyBufferToBuffer(outBuf, 0, readBuf, 0, byteSize);
  device.queue.submit([encoder.finish()]);

  await readBuf.mapAsync(GPUMapMode.READ);
  const data = new Uint32Array(readBuf.getMappedRange().slice(0));
  readBuf.unmap();

  const lines = [];
  for (let y = 0; y < HT; y++) {
    const row = [];
    for (let x = 0; x < W; x++) {
      row.push(String(data[y * W + x]));
    }
    lines.push(row.join(" ") + "\n");
  }

  outBuf.destroy();
  readBuf.destroy();
  device.destroy();

  return lines.join("");
}
