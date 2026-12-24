const W = 257;
const HT = 131;
const TILE = 16;
const R = 2;

const COMMON = /* wgsl */`
const W: i32 = ${W};
const HT: i32 = ${HT};
const TILE: i32 = ${TILE};
const R: i32 = ${R};
const WT = array<f32, 5>(1.0, 4.0, 6.0, 4.0, 1.0);
`;

// Horizontal pass. Each RGBA8 pixel is one u32 (R in the lowest byte).
const BLUR_H = COMMON + /* wgsl */`
@group(0) @binding(0) var<storage, read> src: array<u32>;
@group(0) @binding(1) var<storage, read_write> tmp: array<vec4<f32>>;

var<workgroup> tile: array<array<vec4<f32>, ${TILE + 2 * R}>, ${TILE}>;

@compute @workgroup_size(${TILE}, ${TILE})
fn main(@builtin(workgroup_id) wg: vec3<u32>,
        @builtin(local_invocation_id) lid: vec3<u32>) {
  let bx = i32(wg.x);
  let by = i32(wg.y);
  let tx = i32(lid.x);
  let ty = i32(lid.y);
  let x = bx * TILE + tx;
  let y = by * TILE + ty;
  let yy = clamp(y, 0, HT - 1);

  for (var k = tx; k < TILE + 2 * R; k += TILE) {
    let sx = clamp(bx * TILE + k - R, 0, W - 1);
    let p = src[yy * W + sx];
    tile[ty][k] = vec4<f32>(
      f32(p & 255u),
      f32((p >> 8u) & 255u),
      f32((p >> 16u) & 255u),
      f32(p >> 24u));
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }

  var w = WT;
  var s = vec4<f32>(0.0);
  for (var t = 0; t < 5; t++) {
    s += w[t] * tile[ty][tx + t];
  }
  tmp[y * W + x] = s * (1.0 / 16.0);
}
`;

// Vertical pass.
const BLUR_V = COMMON + /* wgsl */`
@group(0) @binding(0) var<storage, read> tmp: array<vec4<f32>>;
@group(0) @binding(1) var<storage, read_write> dst: array<u32>;

var<workgroup> tile: array<array<vec4<f32>, ${TILE}>, ${TILE + 2 * R}>;

@compute @workgroup_size(${TILE}, ${TILE})
fn main(@builtin(workgroup_id) wg: vec3<u32>,
        @builtin(local_invocation_id) lid: vec3<u32>) {
  let bx = i32(wg.x);
  let by = i32(wg.y);
  let tx = i32(lid.x);
  let ty = i32(lid.y);
  let x = bx * TILE + tx;
  let y = by * TILE + ty;
  let xx = clamp(x, 0, W - 1);

  for (var k = ty; k < TILE + 2 * R; k += TILE) {
    let sy = clamp(by * TILE + k - R, 0, HT - 1);
    tile[k][tx] = tmp[sy * W + xx];
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }

  var w = WT;
  var s = vec4<f32>(0.0);
  for (var t = 0; t < 5; t++) {
    s += w[t] * tile[ty + t][tx];
  }
  // round() is round-half-to-even, matching __float2int_rn.
  let v = clamp(vec4<i32>(round(s * (1.0 / 16.0))), vec4<i32>(0), vec4<i32>(255));
  let u = vec4<u32>(v);
  dst[y * W + x] = u.x | (u.y << 8u) | (u.z << 16u) | (u.w << 24u);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    // Input image, same formula as the host code.
    const img = new Uint8Array(W * HT * 4);
    for (let y = 0; y < HT; y++)
      for (let x = 0; x < W; x++)
        for (let c = 0; c < 4; c++)
          img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + (x * y) % 17) & 255;

    device.pushErrorScope("validation");
    device.pushErrorScope("out-of-memory");

    const makeBuffer = (size, usage) => device.createBuffer({ size, usage });
    const din = makeBuffer(img.byteLength, GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST);
    const dtmp = makeBuffer(W * HT * 16, GPUBufferUsage.STORAGE);
    const dout = makeBuffer(img.byteLength, GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC);
    const staging = makeBuffer(img.byteLength, GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST);
    device.queue.writeBuffer(din, 0, img);

    const makePass = (code, buffers) => {
      const pipeline = device.createComputePipeline({
        layout: "auto",
        compute: { module: device.createShaderModule({ code }), entryPoint: "main" },
      });
      const bindGroup = device.createBindGroup({
        layout: pipeline.getBindGroupLayout(0),
        entries: buffers.map((buffer, binding) => ({ binding, resource: { buffer } })),
      });
      return { pipeline, bindGroup };
    };

    const passes = [
      makePass(BLUR_H, [din, dtmp]),
      makePass(BLUR_V, [dtmp, dout]),
    ];

    const encoder = device.createCommandEncoder();
    for (const { pipeline, bindGroup } of passes) {
      const pass = encoder.beginComputePass();
      pass.setPipeline(pipeline);
      pass.setBindGroup(0, bindGroup);
      pass.dispatchWorkgroups(Math.ceil(W / TILE), Math.ceil(HT / TILE));
      pass.end();
    }
    encoder.copyBufferToBuffer(dout, 0, staging, 0, img.byteLength);
    device.queue.submit([encoder.finish()]);

    const oomError = await device.popErrorScope();
    const validationError = await device.popErrorScope();
    const error = validationError || oomError;
    if (error) throw new Error(error.message);

    await staging.mapAsync(GPUMapMode.READ);
    const res = new Uint8Array(staging.getMappedRange());

    let text = "";
    for (let y = 0; y < HT; y++) {
      text += res.subarray(y * W * 4, (y + 1) * W * 4).join(" ") + "\n";
    }
    staging.unmap();
    return text;
  } finally {
    device.destroy();
  }
}
