const W = 320;
const HT = 200;
const MAXIT = 2000;
const CHUNK = 250;

const shaderCode = /* wgsl */ `
struct Params {
  cx: f32,
  cy: f32,
  step: f32,
  zero: u32,
}

struct Pixel {
  x: f32,
  y: f32,
  it: u32,
}

@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read_write> pix: array<Pixel>;

// Optimization barrier: forces each operation to be rounded individually
// (no FMA contraction, no reassociation). P.zero is 0 at run time.
fn r(v: f32) -> f32 {
  return bitcast<f32>(bitcast<u32>(v) ^ P.zero);
}

@compute @workgroup_size(16, 16)
fn mandel(@builtin(global_invocation_id) gid: vec3<u32>) {
  let px = i32(gid.x);
  let py = i32(gid.y);
  if (px >= ${W} || py >= ${HT}) { return; }

  let cx = r(P.cx + r(f32(px - ${W / 2}) * P.step));
  let cy = r(P.cy + r(f32(py - ${HT / 2}) * P.step));

  let idx = py * ${W} + px;
  var x = pix[idx].x;
  var y = pix[idx].y;
  var it = pix[idx].it;

  for (var n = 0; n < ${CHUNK}; n++) {
    if (it >= ${MAXIT}u) { break; }
    let x2 = r(x * x);
    let y2 = r(y * y);
    // Escaped pixels leave x, y, it untouched, so later passes exit here too.
    if (r(x2 + y2) > 4.0) { break; }
    let xy = r(x * y);
    y = r(r(xy + xy) + cy);
    x = r(r(x2 - y2) + cx);
    it++;
  }

  pix[idx] = Pixel(x, y, it);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    device.pushErrorScope("validation");

    // Parameters: Float32Array rounds to nearest, like the C float literals.
    const paramData = new ArrayBuffer(16);
    new Float32Array(paramData, 0, 3).set([-0.7436438, 0.1318259, 2.0e-7]);
    new Uint32Array(paramData, 12, 1)[0] = 0;

    const paramBuf = device.createBuffer({
      size: paramData.byteLength,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
    });
    device.queue.writeBuffer(paramBuf, 0, paramData);

    // Per-pixel state (x, y, it); WebGPU zero-initializes it.
    const stateSize = W * HT * 12;
    const stateBuf = device.createBuffer({
      size: stateSize,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readBuf = device.createBuffer({
      size: stateSize,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    const module = device.createShaderModule({ code: shaderCode });
    const pipeline = await device.createComputePipelineAsync({
      layout: "auto",
      compute: { module, entryPoint: "mandel" },
    });
    const bindGroup = device.createBindGroup({
      layout: pipeline.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: paramBuf } },
        { binding: 1, resource: { buffer: stateBuf } },
      ],
    });

    const passes = Math.ceil(MAXIT / CHUNK);
    for (let i = 0; i < passes; i++) {
      const encoder = device.createCommandEncoder();
      const pass = encoder.beginComputePass();
      pass.setPipeline(pipeline);
      pass.setBindGroup(0, bindGroup);
      pass.dispatchWorkgroups(Math.ceil(W / 16), Math.ceil(HT / 16));
      pass.end();
      if (i === passes - 1) {
        encoder.copyBufferToBuffer(stateBuf, 0, readBuf, 0, stateSize);
      }
      device.queue.submit([encoder.finish()]);
      await device.queue.onSubmittedWorkDone();
    }

    const error = await device.popErrorScope();
    if (error) throw new Error(error.message);

    await readBuf.mapAsync(GPUMapMode.READ);
    const data = new Uint32Array(readBuf.getMappedRange());
    let text = "";
    for (let y = 0; y < HT; y++) {
      const row = new Array(W);
      for (let x = 0; x < W; x++) row[x] = data[(y * W + x) * 3 + 2];
      text += row.join(" ") + "\n";
    }
    readBuf.unmap();
    return text;
  } finally {
    device.destroy();
  }
}
