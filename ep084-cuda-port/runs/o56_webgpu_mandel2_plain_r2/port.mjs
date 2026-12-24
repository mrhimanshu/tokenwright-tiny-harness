const W = 320;
const HT = 200;
const MAXIT = 2000;

const shader = /* wgsl */ `
struct Params {
  cx0  : f32,
  cy0  : f32,
  step : f32,
  zero : u32,   // always 0 at run time, but opaque to the compiler
};

@group(0) @binding(0) var<uniform> P : Params;
@group(0) @binding(1) var<storage, read_write> out : array<u32>;

const W : i32 = ${W};
const HT : i32 = ${HT};
const MAXIT : u32 = ${MAXIT}u;

// Forces v to be materialised as a rounded f32: prevents FMA contraction
// and reassociation across this point (equivalent of -fmad=false).
fn r(v : f32) -> f32 {
  return bitcast<f32>(bitcast<u32>(v) ^ P.zero);
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid : vec3<u32>) {
  let px = i32(gid.x);
  let py = i32(gid.y);
  if (px >= W || py >= HT) { return; }

  let dx = r(f32(px - W / 2) * P.step);
  let dy = r(f32(py - HT / 2) * P.step);
  let cx = r(P.cx0 + dx);
  let cy = r(P.cy0 + dy);

  var x : f32 = 0.0;
  var y : f32 = 0.0;
  var it : u32 = 0u;
  while (it < MAXIT) {
    let x2 = r(x * x);
    let y2 = r(y * y);
    let mag = r(x2 + y2);
    if (mag > 4.0) { break; }
    let xy = r(x * y);
    let xy2 = r(xy + xy);
    let diff = r(x2 - y2);
    y = r(xy2 + cy);
    x = r(diff + cx);
    it = it + 1u;
  }
  out[u32(py * W + px)] = it;
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    const module = device.createShaderModule({ code: shader });
    const pipeline = await device.createComputePipelineAsync({
      layout: "auto",
      compute: { module, entryPoint: "main" },
    });

    // Uniforms: three f32 constants and the opaque zero.
    const paramData = new ArrayBuffer(16);
    new Float32Array(paramData, 0, 3).set([-0.7436438, 0.1318259, 2.0e-7]);
    new Uint32Array(paramData, 12, 1)[0] = 0;
    const paramBuf = device.createBuffer({
      size: 16,
      usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
    });
    device.queue.writeBuffer(paramBuf, 0, paramData);

    const size = W * HT * 4;
    const outBuf = device.createBuffer({
      size,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readBuf = device.createBuffer({
      size,
      usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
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
