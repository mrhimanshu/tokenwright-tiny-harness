const W = 257;
const HT = 131;
const TILE = 16;
const R = 2;

const shader = /* wgsl */`
const W: i32 = ${W};
const HT: i32 = ${HT};
const TILE: i32 = ${TILE};
const R: i32 = ${R};
const SPAN: i32 = ${TILE + 2 * R};

@group(0) @binding(0) var<storage, read> src: array<u32>;
@group(0) @binding(1) var<storage, read_write> tmp: array<vec4<f32>>;
@group(0) @binding(2) var<storage, read_write> dst: array<u32>;

// tile_h is [TILE][TILE + 2R], tile_v is [TILE + 2R][TILE]
var<workgroup> tile_h: array<array<vec4<f32>, ${TILE + 2 * R}>, ${TILE}>;
var<workgroup> tile_v: array<array<vec4<f32>, ${TILE}>, ${TILE + 2 * R}>;

const WT = array<f32, 5>(1.0, 4.0, 6.0, 4.0, 1.0);

@compute @workgroup_size(${TILE}, ${TILE})
fn blur_h(@builtin(workgroup_id) wg: vec3<u32>, @builtin(local_invocation_id) lid: vec3<u32>) {
  let bx = i32(wg.x);
  let tx = i32(lid.x);
  let ty = i32(lid.y);
  let x = bx * TILE + tx;
  let y = i32(wg.y) * TILE + ty;
  let yy = clamp(y, 0, HT - 1);
  for (var k = tx; k < SPAN; k += TILE) {
    let sx = clamp(bx * TILE + k - R, 0, W - 1);
    let p = src[yy * W + sx];
    tile_h[ty][k] = vec4<f32>(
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
    s += w[t] * tile_h[ty][tx + t];
  }
  tmp[y * W + x] = s * (1.0 / 16.0);
}

@compute @workgroup_size(${TILE}, ${TILE})
fn blur_v(@builtin(workgroup_id) wg: vec3<u32>, @builtin(local_invocation_id) lid: vec3<u32>) {
  let by = i32(wg.y);
  let tx = i32(lid.x);
  let ty = i32(lid.y);
  let x = i32(wg.x) * TILE + tx;
  let y = by * TILE + ty;
  let xx = clamp(x, 0, W - 1);
  for (var k = ty; k < SPAN; k += TILE) {
    let sy = clamp(by * TILE + k - R, 0, HT - 1);
    tile_v[k][tx] = tmp[sy * W + xx];
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }
  var w = WT;
  var s = vec4<f32>(0.0);
  for (var t = 0; t < 5; t++) {
    s += w[t] * tile_v[ty + t][tx];
  }
  // round() is round-half-to-even, matching __float2int_rn
  let v = vec4<u32>(clamp(vec4<i32>(round(s * (1.0 / 16.0))), vec4<i32>(0), vec4<i32>(255)));
  dst[y * W + x] = v.x | (v.y << 8u) | (v.z << 16u) | (v.w << 24u);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error('WebGPU is not available');
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error('No WebGPU adapter');
  const device = await adapter.requestDevice();

  try {
    device.pushErrorScope('validation');

    const img = new Uint8Array(W * HT * 4);
    for (let y = 0; y < HT; y++)
      for (let x = 0; x < W; x++)
        for (let c = 0; c < 4; c++)
          img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + (x * y) % 17) & 255;

    const imageBytes = img.byteLength;
    const din = device.createBuffer({ size: imageBytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const dtmp = device.createBuffer({ size: W * HT * 16, usage: GPUBufferUsage.STORAGE });
    const dout = device.createBuffer({ size: imageBytes, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const staging = device.createBuffer({ size: imageBytes, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    device.queue.writeBuffer(din, 0, img);

    const module = device.createShaderModule({ code: shader });
    const makePipeline = (entryPoint) =>
      device.createComputePipelineAsync({ layout: 'auto', compute: { module, entryPoint } });
    const [pipeH, pipeV] = await Promise.all([makePipeline('blur_h'), makePipeline('blur_v')]);

    const makeGroup = (pipeline, entries) => device.createBindGroup({
      layout: pipeline.getBindGroupLayout(0),
      entries: entries.map(([binding, buffer]) => ({ binding, resource: { buffer } })),
    });
    const groupH = makeGroup(pipeH, [[0, din], [1, dtmp]]);
    const groupV = makeGroup(pipeV, [[1, dtmp], [2, dout]]);

    const gx = Math.ceil(W / TILE);
    const gy = Math.ceil(HT / TILE);
    const encoder = device.createCommandEncoder();
    const pass = encoder.beginComputePass();
    pass.setPipeline(pipeH);
    pass.setBindGroup(0, groupH);
    pass.dispatchWorkgroups(gx, gy);
    pass.setPipeline(pipeV);
    pass.setBindGroup(0, groupV);
    pass.dispatchWorkgroups(gx, gy);
    pass.end();
    encoder.copyBufferToBuffer(dout, 0, staging, 0, imageBytes);
    device.queue.submit([encoder.finish()]);

    const error = await device.popErrorScope();
    if (error) throw new Error(error.message);

    await staging.mapAsync(GPUMapMode.READ);
    const res = new Uint8Array(staging.getMappedRange().slice(0));
    staging.unmap();

    let text = '';
    const rowBytes = W * 4;
    for (let y = 0; y < HT; y++) {
      text += res.subarray(y * rowBytes, (y + 1) * rowBytes).join(' ') + '\n';
    }
    return text;
  } finally {
    device.destroy();
  }
}
