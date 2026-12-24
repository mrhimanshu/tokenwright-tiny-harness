const W = 257;
const HT = 131;
const TILE = 16;

const shader = /* wgsl */ `
const W: i32 = 257;
const HT: i32 = 131;
const TILE: i32 = 16;
const R: i32 = 2;
const SPAN: i32 = 20; // TILE + 2 * R

@group(0) @binding(0) var<storage, read> src: array<u32>;
@group(0) @binding(1) var<storage, read_write> tmp: array<vec4<u32>>;
@group(0) @binding(2) var<storage, read_write> dst: array<u32>;

var<workgroup> tileH: array<array<vec4<u32>, 20>, 16>;
var<workgroup> tileV: array<array<vec4<u32>, 16>, 20>;

fn unpackPixel(p: u32) -> vec4<u32> {
  return vec4<u32>(p & 255u, (p >> 8u) & 255u, (p >> 16u) & 255u, (p >> 24u) & 255u);
}

// Stores the horizontal sum unscaled (16x the CUDA value).
@compute @workgroup_size(16, 16)
fn blur_h(@builtin(workgroup_id) wid: vec3<u32>,
          @builtin(local_invocation_id) lid: vec3<u32>) {
  let b = vec2<i32>(wid.xy);
  let t = vec2<i32>(lid.xy);
  let x = b.x * TILE + t.x;
  let y = b.y * TILE + t.y;
  let yy = clamp(y, 0, HT - 1);
  for (var k = t.x; k < SPAN; k += TILE) {
    let sx = clamp(b.x * TILE + k - R, 0, W - 1);
    tileH[t.y][k] = unpackPixel(src[yy * W + sx]);
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }
  let s = tileH[t.y][t.x]
        + tileH[t.y][t.x + 1] * 4u
        + tileH[t.y][t.x + 2] * 6u
        + tileH[t.y][t.x + 3] * 4u
        + tileH[t.y][t.x + 4];
  tmp[y * W + x] = s;
}

@compute @workgroup_size(16, 16)
fn blur_v(@builtin(workgroup_id) wid: vec3<u32>,
          @builtin(local_invocation_id) lid: vec3<u32>) {
  let b = vec2<i32>(wid.xy);
  let t = vec2<i32>(lid.xy);
  let x = b.x * TILE + t.x;
  let y = b.y * TILE + t.y;
  let xx = clamp(x, 0, W - 1);
  for (var k = t.y; k < SPAN; k += TILE) {
    let sy = clamp(b.y * TILE + k - R, 0, HT - 1);
    tileV[k][t.x] = tmp[sy * W + xx];
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }
  let s = tileV[t.y][t.x]
        + tileV[t.y + 1][t.x] * 4u
        + tileV[t.y + 2][t.x] * 6u
        + tileV[t.y + 3][t.x] * 4u
        + tileV[t.y + 4][t.x];
  // s / 256, rounded to nearest, ties to even (same as __float2int_rn).
  var v = vec4<u32>(0u);
  for (var c = 0; c < 4; c++) {
    let q = s[c] >> 8u;
    let r = s[c] & 255u;
    var up = 0u;
    if (r > 128u || (r == 128u && (q & 1u) == 1u)) { up = 1u; }
    v[c] = min(q + up, 255u);
  }
  dst[y * W + x] = v.x | (v.y << 8u) | (v.z << 16u) | (v.w << 24u);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  try {
    const size = W * HT * 4;
    const img = new Uint8Array(size);
    for (let y = 0; y < HT; y++)
      for (let x = 0; x < W; x++)
        for (let c = 0; c < 4; c++)
          img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + ((x * y) % 17)) & 255;

    const din = device.createBuffer({
      size,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
    });
    const dtmp = device.createBuffer({
      size: W * HT * 16,
      usage: GPUBufferUsage.STORAGE,
    });
    const dout = device.createBuffer({
      size,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readback = device.createBuffer({
      size,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });
    device.queue.writeBuffer(din, 0, img);

    const module = device.createShaderModule({ code: shader });
    const [pipeH, pipeV] = await Promise.all(
      ["blur_h", "blur_v"].map((entryPoint) =>
        device.createComputePipelineAsync({
          layout: "auto",
          compute: { module, entryPoint },
        })
      )
    );

    const bindH = device.createBindGroup({
      layout: pipeH.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: din } },
        { binding: 1, resource: { buffer: dtmp } },
      ],
    });
    const bindV = device.createBindGroup({
      layout: pipeV.getBindGroupLayout(0),
      entries: [
        { binding: 1, resource: { buffer: dtmp } },
        { binding: 2, resource: { buffer: dout } },
      ],
    });

    const gx = Math.ceil(W / TILE);
    const gy = Math.ceil(HT / TILE);
    const encoder = device.createCommandEncoder();
    const pass = encoder.beginComputePass();
    pass.setPipeline(pipeH);
    pass.setBindGroup(0, bindH);
    pass.dispatchWorkgroups(gx, gy);
    pass.setPipeline(pipeV);
    pass.setBindGroup(0, bindV);
    pass.dispatchWorkgroups(gx, gy);
    pass.end();
    encoder.copyBufferToBuffer(dout, 0, readback, 0, size);
    device.queue.submit([encoder.finish()]);

    await readback.mapAsync(GPUMapMode.READ);
    const res = new Uint8Array(readback.getMappedRange().slice(0));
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
