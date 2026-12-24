const W = 257;
const HT = 131;
const TILE = 16;
const R = 2;

const common = /* wgsl */`
const W: i32 = ${W};
const HT: i32 = ${HT};
const TILE: i32 = ${TILE};
const R: i32 = ${R};
`;

const blurH = common + /* wgsl */`
@group(0) @binding(0) var<storage, read> src: array<u32>;
@group(0) @binding(1) var<storage, read_write> tmp: array<f32>;

var<workgroup> sh: array<array<vec4<f32>, ${TILE + 2 * R}>, ${TILE}>;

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
    sh[ty][k] = vec4<f32>(
      f32(p & 255u),
      f32((p >> 8u) & 255u),
      f32((p >> 16u) & 255u),
      f32(p >> 24u));
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }

  var w = array<f32, 5>(1.0, 4.0, 6.0, 4.0, 1.0);
  var s = vec4<f32>(0.0);
  for (var t = 0; t < 5; t++) {
    s += w[t] * sh[ty][tx + t];
  }
  let r = s * (1.0 / 16.0);
  let base = (y * W + x) * 4;
  for (var c = 0; c < 4; c++) {
    tmp[base + c] = r[c];
  }
}
`;

const blurV = common + /* wgsl */`
@group(0) @binding(0) var<storage, read> tmp: array<f32>;
@group(0) @binding(1) var<storage, read_write> dst: array<u32>;

var<workgroup> sh: array<array<vec4<f32>, ${TILE}>, ${TILE + 2 * R}>;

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
    let base = (sy * W + xx) * 4;
    sh[k][tx] = vec4<f32>(tmp[base], tmp[base + 1], tmp[base + 2], tmp[base + 3]);
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }

  var w = array<f32, 5>(1.0, 4.0, 6.0, 4.0, 1.0);
  var s = vec4<f32>(0.0);
  for (var t = 0; t < 5; t++) {
    s += w[t] * sh[ty + t][tx];
  }
  // round() is round-half-to-even, like __float2int_rn
  let v = vec4<u32>(clamp(vec4<i32>(round(s * (1.0 / 16.0))), vec4<i32>(0), vec4<i32>(255)));
  dst[y * W + x] = v.x | (v.y << 8u) | (v.z << 16u) | (v.w << 24u);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No GPU adapter found");
  const device = await adapter.requestDevice();

  const img = new Uint8Array(W * HT * 4);
  for (let y = 0; y < HT; y++)
    for (let x = 0; x < W; x++)
      for (let c = 0; c < 4; c++)
        img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + (x * y) % 17) & 255;

  device.pushErrorScope("validation");

  const makeBuffer = (size, usage) => device.createBuffer({ size, usage });
  const din = makeBuffer(img.byteLength, GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST);
  const dtmp = makeBuffer(W * HT * 4 * 4, GPUBufferUsage.STORAGE);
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

  const passes = [makePass(blurH, [din, dtmp]), makePass(blurV, [dtmp, dout])];
  const gx = Math.ceil(W / TILE);
  const gy = Math.ceil(HT / TILE);

  const encoder = device.createCommandEncoder();
  for (const { pipeline, bindGroup } of passes) {
    const pass = encoder.beginComputePass();
    pass.setPipeline(pipeline);
    pass.setBindGroup(0, bindGroup);
    pass.dispatchWorkgroups(gx, gy);
    pass.end();
  }
  encoder.copyBufferToBuffer(dout, 0, staging, 0, img.byteLength);
  device.queue.submit([encoder.finish()]);

  const error = await device.popErrorScope();
  if (error) throw new Error(error.message);

  await staging.mapAsync(GPUMapMode.READ);
  const res = new Uint8Array(staging.getMappedRange().slice(0));
  staging.unmap();

  let text = "";
  for (let y = 0; y < HT; y++) {
    text += res.subarray(y * W * 4, (y + 1) * W * 4).join(" ") + "\n";
  }

  for (const b of [din, dtmp, dout, staging]) b.destroy();
  device.destroy();
  return text;
}
