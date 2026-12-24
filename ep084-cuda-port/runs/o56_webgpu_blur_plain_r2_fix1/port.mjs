const W = 257, HT = 131, TILE = 16;

const COMMON = /* wgsl */ `
const W: i32 = ${W};
const HT: i32 = ${HT};
const TILE: i32 = ${TILE};
const R: i32 = 2;
const SPAN: i32 = TILE + 2 * R;
`;

const BLUR_H = COMMON + /* wgsl */ `
@group(0) @binding(0) var<storage, read> src: array<u32>;
@group(0) @binding(1) var<storage, read_write> dst: array<vec4<u32>>;

var<workgroup> tile: array<array<vec4<u32>, 20>, 16>;

@compute @workgroup_size(16, 16)
fn main(@builtin(workgroup_id) wid: vec3<u32>,
        @builtin(local_invocation_id) lid: vec3<u32>) {
  let b = vec2<i32>(wid.xy);
  let t = vec2<i32>(lid.xy);
  let x = b.x * TILE + t.x;
  let y = b.y * TILE + t.y;
  let yy = clamp(y, 0, HT - 1);
  for (var k = t.x; k < SPAN; k += TILE) {
    let sx = clamp(b.x * TILE + k - R, 0, W - 1);
    let p = src[yy * W + sx];
    tile[t.y][k] = vec4<u32>(p & 255u, (p >> 8u) & 255u, (p >> 16u) & 255u, p >> 24u);
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }
  // Integer sum = 16 * the CUDA float value (which is exact).
  dst[y * W + x] = tile[t.y][t.x]
                 + 4u * tile[t.y][t.x + 1]
                 + 6u * tile[t.y][t.x + 2]
                 + 4u * tile[t.y][t.x + 3]
                 + tile[t.y][t.x + 4];
}
`;

const BLUR_V = COMMON + /* wgsl */ `
@group(0) @binding(0) var<storage, read> src: array<vec4<u32>>;
@group(0) @binding(1) var<storage, read_write> dst: array<u32>;

var<workgroup> tile: array<array<vec4<u32>, 16>, 20>;

@compute @workgroup_size(16, 16)
fn main(@builtin(workgroup_id) wid: vec3<u32>,
        @builtin(local_invocation_id) lid: vec3<u32>) {
  let b = vec2<i32>(wid.xy);
  let t = vec2<i32>(lid.xy);
  let x = b.x * TILE + t.x;
  let y = b.y * TILE + t.y;
  let xx = clamp(x, 0, W - 1);
  for (var k = t.y; k < SPAN; k += TILE) {
    let sy = clamp(b.y * TILE + k - R, 0, HT - 1);
    tile[k][t.x] = src[sy * W + xx];
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }
  // Integer sum = 256 * the CUDA float value (which is exact).
  let s = tile[t.y][t.x]
        + 4u * tile[t.y + 1][t.x]
        + 6u * tile[t.y + 2][t.x]
        + 4u * tile[t.y + 3][t.x]
        + tile[t.y + 4][t.x];
  // Divide by 256, rounding half to even (__float2int_rn).
  let q = s / 256u;
  let odd = q & vec4<u32>(1u);
  let v = min((s + 127u + odd) / 256u, vec4<u32>(255u));
  dst[y * W + x] = v.x | (v.y << 8u) | (v.z << 16u) | (v.w << 24u);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    const img = new Uint8Array(W * HT * 4);
    for (let y = 0; y < HT; y++)
      for (let x = 0; x < W; x++)
        for (let c = 0; c < 4; c++)
          img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + ((x * y) % 17)) & 255;

    const byteSize = img.byteLength;
    const din = device.createBuffer({
      size: byteSize,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
    });
    const dtmp = device.createBuffer({
      size: W * HT * 16,
      usage: GPUBufferUsage.STORAGE,
    });
    const dout = device.createBuffer({
      size: byteSize,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readback = device.createBuffer({
      size: byteSize,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });
    device.queue.writeBuffer(din, 0, img);

    const makePipeline = (code) =>
      device.createComputePipelineAsync({
        layout: "auto",
        compute: { module: device.createShaderModule({ code }), entryPoint: "main" },
      });
    const pipeH = await makePipeline(BLUR_H);
    const pipeV = await makePipeline(BLUR_V);

    const bind = (pipeline, a, b) =>
      device.createBindGroup({
        layout: pipeline.getBindGroupLayout(0),
        entries: [
          { binding: 0, resource: { buffer: a } },
          { binding: 1, resource: { buffer: b } },
        ],
      });

    const gx = Math.ceil(W / TILE), gy = Math.ceil(HT / TILE);
    const encoder = device.createCommandEncoder();
    const pass = encoder.beginComputePass();
    pass.setPipeline(pipeH);
    pass.setBindGroup(0, bind(pipeH, din, dtmp));
    pass.dispatchWorkgroups(gx, gy);
    pass.setPipeline(pipeV);
    pass.setBindGroup(0, bind(pipeV, dtmp, dout));
    pass.dispatchWorkgroups(gx, gy);
    pass.end();
    encoder.copyBufferToBuffer(dout, 0, readback, 0, byteSize);
    device.queue.submit([encoder.finish()]);

    await readback.mapAsync(GPUMapMode.READ);
    const res = new Uint8Array(readback.getMappedRange()).slice();
    readback.unmap();

    let text = "";
    for (let y = 0; y < HT; y++) {
      text += res.subarray(y * W * 4, (y + 1) * W * 4).join(" ") + "\n";
    }
    return text;
  } finally {
    device.destroy();
  }
}
