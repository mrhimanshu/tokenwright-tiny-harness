const W = 320;
const HT = 200;

const shader = /* wgsl */ `
struct Params {
  cx0  : f32,
  cy0  : f32,
  step : f32,
  zero : u32,   // always 0 at run time, but unknown to the compiler
};

@group(0) @binding(0) var<uniform> params : Params;
@group(0) @binding(1) var<storage, read_write> counts : array<u32>;

const W : i32 = 320;
const HT : i32 = 200;
const MAXIT : i32 = 2000;

// Rounding barrier: prevents fusing/reassociating across operations
// (equivalent of nvcc -fmad=false).
fn r(v : f32, z : u32) -> f32 {
  return bitcast<f32>(bitcast<u32>(v) ^ z);
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid : vec3<u32>) {
  let px = i32(gid.x);
  let py = i32(gid.y);
  if (px >= W || py >= HT) { return; }

  let z = params.zero;
  let ox = r(f32(px - W / 2) * params.step, z);
  let oy = r(f32(py - HT / 2) * params.step, z);
  let cx = r(params.cx0 + ox, z);
  let cy = r(params.cy0 + oy, z);

  var x : f32 = 0.0;
  var y : f32 = 0.0;
  var it : i32 = 0;
  while (it < MAXIT) {
    let x2 = r(x * x, z);
    let y2 = r(y * y, z);
    let mag = r(x2 + y2, z);
    if (mag > 4.0) { break; }
    let xy = r(x * y, z);
    let xy2 = r(xy + xy, z);
    let diff = r(x2 - y2, z);
    y = r(xy2 + cy, z);
    x = r(diff + cx, z);
    it = it + 1;
  }
  counts[py * W + px] = u32(it);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    device.pushErrorScope("validation");

    const size = W * HT * 4;

    const paramData = new ArrayBuffer(16);
    new Float32Array(paramData, 0, 3).set([-0.7436438, 0.1318259, 2.0e-7]);
    new Uint32Array(paramData, 12, 1)[0] = 0;

    const paramBuf = device.createBuffer({
      size: 16,
      usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
    });
    device.queue.writeBuffer(paramBuf, 0, paramData);

    const outBuf = device.createBuffer({
      size,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readBuf = device.createBuffer({
      size,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    const module = device.createShaderModule({ code: shader });
    const pipeline = device.createComputePipeline({
      layout: "auto",
      compute: { module, entryPoint: "main" },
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
    pass.dispatchWorkgroups(Math.ceil(W / 8), Math.ceil(HT / 8));
    pass.end();
    encoder.copyBufferToBuffer(outBuf, 0, readBuf, 0, size);
    device.queue.submit([encoder.finish()]);

    const err = await device.popErrorScope();
    if (err) throw new Error("WebGPU validation error: " + err.message);

    await readBuf.mapAsync(GPUMapMode.READ);
    const res = new Uint32Array(readBuf.getMappedRange().slice(0));
    readBuf.unmap();

    let text = "";
    for (let y = 0; y < HT; y++) {
      text += res.subarray(y * W, (y + 1) * W).join(" ") + "\n";
    }
    return text;
  } finally {
    device.destroy();
  }
}
