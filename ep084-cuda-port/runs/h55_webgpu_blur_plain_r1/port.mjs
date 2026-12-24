// blur.js - WebGPU port of the separable 5-tap Gaussian blur (exact integer math).
// The CUDA float path is exact (all intermediates are dyadic rationals well within
// float32 precision), so it equals:
//   H(y,x,c) = sum_t w[t] * in(clampY(y), clampX(x+t-2), c)          (horizontal, integer)
//   N(y,x,c) = sum_t w[t] * H(clampY(y+t-2), x, c)                   (vertical, integer)
//   out      = roundHalfEven(N / 256), clamped to [0,255]             (__float2int_rn)

const W = 257;
const HT = 131;
const NE = W * HT * 4; // number of channel samples = 134668

const HORIZ_WGSL = /* wgsl */ `
const W: i32 = 257;
const HT: i32 = 131;
const NE: u32 = 134668u;

@group(0) @binding(0) var<storage, read> src: array<u32>;
@group(0) @binding(1) var<storage, read_write> tmp: array<u32>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= NE) { return; }
  let c = i % 4u;
  let p = i / 4u;
  let x = i32(p % 257u);
  let y = i32(p / 257u);
  var w = array<u32, 5>(1u, 4u, 6u, 4u, 1u);
  var s: u32 = 0u;
  for (var t: i32 = 0; t < 5; t = t + 1) {
    let sx = clamp(x + t - 2, 0, W - 1);
    s = s + w[t] * src[(u32(y) * 257u + u32(sx)) * 4u + c];
  }
  tmp[i] = s;
}
`;

const VERT_WGSL = /* wgsl */ `
const W: i32 = 257;
const HT: i32 = 131;
const NE: u32 = 134668u;

@group(0) @binding(0) var<storage, read> hbuf: array<u32>;
@group(0) @binding(1) var<storage, read_write> outb: array<u32>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= NE) { return; }
  let c = i % 4u;
  let p = i / 4u;
  let x = p % 257u;
  let y = i32(p / 257u);
  var w = array<u32, 5>(1u, 4u, 6u, 4u, 1u);
  var s: u32 = 0u;
  for (var t: i32 = 0; t < 5; t = t + 1) {
    let sy = clamp(y + t - 2, 0, HT - 1);
    s = s + w[t] * hbuf[(u32(sy) * 257u + x) * 4u + c];
  }
  // value = s / 256 ; round half to even
  let q = s >> 8u;
  let r = s & 255u;
  var v = q;
  if (r > 128u || (r == 128u && (q & 1u) == 1u)) {
    v = q + 1u;
  }
  outb[i] = min(v, 255u);
}
`;

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU not available");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found");
  const device = await adapter.requestDevice();

  // Build input image exactly as the CUDA program does.
  const img = new Uint32Array(NE);
  for (let y = 0; y < HT; y++) {
    for (let x = 0; x < W; x++) {
      for (let c = 0; c < 4; c++) {
        img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + ((x * y) % 17)) & 255;
      }
    }
  }

  const bytes = NE * 4;
  const inBuf = device.createBuffer({
    size: bytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
  });
  const midBuf = device.createBuffer({
    size: bytes,
    usage: GPUBufferUsage.STORAGE,
  });
  const outBuf = device.createBuffer({
    size: bytes,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });
  const readBuf = device.createBuffer({
    size: bytes,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });

  device.queue.writeBuffer(inBuf, 0, img);

  const hModule = device.createShaderModule({ code: HORIZ_WGSL });
  const vModule = device.createShaderModule({ code: VERT_WGSL });

  const hPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: hModule, entryPoint: "main" },
  });
  const vPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: vModule, entryPoint: "main" },
  });

  const hBG = device.createBindGroup({
    layout: hPipe.getBindGroupLayout(0),
    entries: [
      { binding: 0, resource: { buffer: inBuf } },
      { binding: 1, resource: { buffer: midBuf } },
    ],
  });
  const vBG = device.createBindGroup({
    layout: vPipe.getBindGroupLayout(0),
    entries: [
      { binding: 0, resource: { buffer: midBuf } },
      { binding: 1, resource: { buffer: outBuf } },
    ],
  });

  const groups = Math.ceil(NE / 64);
  const enc = device.createCommandEncoder();
  {
    const pass = enc.beginComputePass();
    pass.setPipeline(hPipe);
    pass.setBindGroup(0, hBG);
    pass.dispatchWorkgroups(groups);
    pass.end();
  }
  {
    const pass = enc.beginComputePass();
    pass.setPipeline(vPipe);
    pass.setBindGroup(0, vBG);
    pass.dispatchWorkgroups(groups);
    pass.end();
  }
  enc.copyBufferToBuffer(outBuf, 0, readBuf, 0, bytes);
  device.queue.submit([enc.finish()]);

  await readBuf.mapAsync(GPUMapMode.READ);
  const res = new Uint32Array(readBuf.getMappedRange().slice(0));
  readBuf.unmap();

  // Format exactly like the CUDA printf loop: values space-separated, each row ends with "\n".
  const rowLen = W * 4;
  const lines = [];
  for (let y = 0; y < HT; y++) {
    const row = Array.from(res.subarray(y * rowLen, (y + 1) * rowLen)).join(" ");
    lines.push(row);
  }
  const text = lines.join("\n") + "\n";

  inBuf.destroy();
  midBuf.destroy();
  outBuf.destroy();
  readBuf.destroy();
  device.destroy();

  return text;
}
