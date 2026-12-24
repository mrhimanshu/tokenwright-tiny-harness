const W = 257;
const HT = 131;
const TILE = 16;

const WGSL = /* wgsl */ `
const W: i32 = ${W};
const HT: i32 = ${HT};
const TILE: i32 = ${TILE};
const R: i32 = 2;
const EXT: i32 = 20; // TILE + 2 * R

@group(0) @binding(0) var<storage, read> src: array<u32>;
@group(0) @binding(1) var<storage, read_write> tmp: array<vec4<f32>>;
@group(0) @binding(2) var<storage, read_write> dst: array<u32>;

var<workgroup> tileH: array<array<vec4<f32>, 20>, 16>;
var<workgroup> tileV: array<array<vec4<f32>, 16>, 20>;

fn unpackPixel(p: u32) -> vec4<f32> {
  return vec4<f32>(
    f32(p & 255u),
    f32((p >> 8u) & 255u),
    f32((p >> 16u) & 255u),
    f32((p >> 24u) & 255u));
}

@compute @workgroup_size(16, 16)
fn blur_h(@builtin(workgroup_id) wid: vec3<u32>,
          @builtin(local_invocation_id) lid: vec3<u32>) {
  let b = vec2<i32>(wid.xy);
  let l = vec2<i32>(lid.xy);
  let x = b.x * TILE + l.x;
  let y = b.y * TILE + l.y;
  let yy = clamp(y, 0, HT - 1);
  for (var k = l.x; k < EXT; k += TILE) {
    let sx = clamp(b.x * TILE + k - R, 0, W - 1);
    tileH[l.y][k] = unpackPixel(src[yy * W + sx]);
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }
  var w = array<f32, 5>(1.0, 4.0, 6.0, 4.0, 1.0);
  var s = vec4<f32>(0.0);
  for (var t = 0; t < 5; t++) {
    s += w[t] * tileH[l.y][l.x + t];
  }
  tmp[y * W + x] = s * 0.0625;
}

@compute @workgroup_size(16, 16)
fn blur_v(@builtin(workgroup_id) wid: vec3<u32>,
          @builtin(local_invocation_id) lid: vec3<u32>) {
  let b = vec2<i32>(wid.xy);
  let l = vec2<i32>(lid.xy);
  let x = b.x * TILE + l.x;
  let y = b.y * TILE + l.y;
  let xx = clamp(x, 0, W - 1);
  for (var k = l.y; k < EXT; k += TILE) {
    let sy = clamp(b.y * TILE + k - R, 0, HT - 1);
    tileV[k][l.x] = tmp[sy * W + xx];
  }
  workgroupBarrier();
  if (x >= W || y >= HT) { return; }
  var w = array<f32, 5>(1.0, 4.0, 6.0, 4.0, 1.0);
  var s = vec4<f32>(0.0);
  for (var t = 0; t < 5; t++) {
    s += w[t] * tileV[l.y + t][l.x];
  }
  // round() is round-half-to-even, like __float2int_rn
  let v = vec4<u32>(clamp(vec4<i32>(round(s * 0.0625)), vec4<i32>(0), vec4<i32>(255)));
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
    const srcBuf = device.createBuffer({
      size: byteSize,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
    });
    const tmpBuf = device.createBuffer({
      size: W * HT * 16,
      usage: GPUBufferUsage.STORAGE,
    });
    const dstBuf = device.createBuffer({
      size: byteSize,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });
    const readBuf = device.createBuffer({
      size: byteSize,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });
    device.queue.writeBuffer(srcBuf, 0, img);

    const module = device.createShaderModule({ code: WGSL });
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
        { binding: 0, resource: { buffer: srcBuf } },
        { binding: 1, resource: { buffer: tmpBuf } },
      ],
    });
    const bindV = device.createBindGroup({
      layout: pipeV.getBindGroupLayout(0),
      entries: [
        { binding: 1, resource: { buffer: tmpBuf } },
        { binding: 2, resource: { buffer: dstBuf } },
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
    encoder.copyBufferToBuffer(dstBuf, 0, readBuf, 0, byteSize);
    device.queue.submit([encoder.finish()]);

    await readBuf.mapAsync(GPUMapMode.READ);
    const res = new Uint8Array(readBuf.getMappedRange().slice(0));
    readBuf.unmap();

    let text = "";
    for (let y = 0; y < HT; y++) {
      text += res.subarray(y * W * 4, (y + 1) * W * 4).join(" ") + "\n";
    }
    return text;
  } finally {
    device.destroy();
  }
}
