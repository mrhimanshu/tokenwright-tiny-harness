// fluid.js - WebGPU port of the CUDA SPH-style particle fluid.
// Both kernels run as WGSL compute shaders. JavaScript only creates buffers,
// records dispatches, reads results back, and formats the output.

const DENSITY_WGSL = `
const N: u32 = 2048u;
const H: f32 = 0.04;
const REST: f32 = 3.0;
const STIFF: f32 = 0.002;

@group(0) @binding(0) var<storage, read> x: array<f32>;
@group(0) @binding(1) var<storage, read> y: array<f32>;
@group(0) @binding(2) var<storage, read_write> rho: array<f32>;
@group(0) @binding(3) var<storage, read_write> pres: array<f32>;

@compute @workgroup_size(128)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let h2: f32 = H * H;
  var d: f32 = 0.0;
  let xi = x[i];
  let yi = y[i];
  for (var j: u32 = 0u; j < N; j = j + 1u) {
    let dx = xi - x[j];
    let dy = yi - y[j];
    let r2 = dx * dx + dy * dy;
    if (r2 < h2) {
      let q = 1.0 - r2 / h2;
      d = d + q * q * q;
    }
  }
  rho[i] = d;
  pres[i] = STIFF * (d - REST);
}
`;

const STEP_WGSL = `
const N: u32 = 2048u;
const H: f32 = 0.04;
const DT: f32 = 0.004;
const GRAV: f32 = -0.5;

@group(0) @binding(0) var<storage, read> x: array<f32>;
@group(0) @binding(1) var<storage, read> y: array<f32>;
@group(0) @binding(2) var<storage, read> vx: array<f32>;
@group(0) @binding(3) var<storage, read> vy: array<f32>;
@group(0) @binding(4) var<storage, read> rho: array<f32>;
@group(0) @binding(5) var<storage, read> pres: array<f32>;
@group(0) @binding(6) var<storage, read_write> rng: array<u32>;
@group(0) @binding(7) var<storage, read_write> nx: array<f32>;
@group(0) @binding(8) var<storage, read_write> ny: array<f32>;
@group(0) @binding(9) var<storage, read_write> nvx: array<f32>;
@group(0) @binding(10) var<storage, read_write> nvy: array<f32>;

@compute @workgroup_size(128)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }

  var ax: f32 = 0.0;
  var ay: f32 = GRAV;
  let xi = x[i];
  let yi = y[i];
  let prI = pres[i];
  for (var j: u32 = 0u; j < N; j = j + 1u) {
    if (j == i) { continue; }
    let dx = xi - x[j];
    let dy = yi - y[j];
    let r2 = dx * dx + dy * dy;
    if (r2 < H * H && r2 > 1e-12) {
      let r = sqrt(r2);
      let q = 1.0 - r / H;
      let f = 0.5 * (prI + pres[j]) * q * q / rho[j];
      ax = ax + f * dx / r;
      ay = ay + f * dy / r;
    }
  }

  // per-particle xorshift32 kick
  var s: u32 = rng[i];
  s = s ^ (s << 13u);
  s = s ^ (s >> 17u);
  s = s ^ (s << 5u);
  rng[i] = s;
  let kick: f32 = ((f32(s & 0xFFFFu) / 65535.0) - 0.5) * 0.1;

  var u: f32 = (vx[i] + ax * DT) * 0.999 + kick;
  var v: f32 = (vy[i] + ay * DT) * 0.999;
  var px: f32 = xi + u * DT;
  var py: f32 = yi + v * DT;

  if (px < 0.0) { px = -px; u = -0.5 * u; }
  if (px > 1.0) { px = 2.0 - px; u = -0.5 * u; }
  if (py < 0.0) { py = -py; v = -0.5 * v; }
  if (py > 1.0) { py = 2.0 - py; v = -0.5 * v; }

  nx[i] = px;
  ny[i] = py;
  nvx[i] = u;
  nvy[i] = v;
}
`;

// Formats a float32 value like C printf("%.6f"): exact decimal rounding,
// ties to even. Exact for float32 inputs because v*1e6 is exact in double.
function fmt6(v) {
  const neg = v < 0 || Object.is(v, -0);
  const a = Math.abs(v);
  const p = a * 1e6;
  let n = Math.floor(p);
  const frac = p - n;
  if (frac > 0.5 || (frac === 0.5 && (n % 2) === 1)) n += 1;
  const ip = Math.floor(n / 1e6);
  const fp = n - ip * 1e6;
  return (neg ? "-" : "") + ip + "." + String(fp).padStart(6, "0");
}

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available in this browser.");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found.");
  const device = await adapter.requestDevice();

  const N = 2048;
  const STEPS = 12;
  const BLOCK = 128;
  const fb = N * 4;
  const f32 = Math.fround;

  // Initial conditions (same float32 arithmetic as the C host code).
  const hx = new Float32Array(N);
  const hy = new Float32Array(N);
  const hvx = new Float32Array(N);
  const hvy = new Float32Array(N);
  const hrng = new Uint32Array(N);
  for (let i = 0; i < N; i++) {
    const xi = i % 64;
    const yi = Math.floor(i / 64);
    hx[i] = f32(f32(0.1) + f32(f32(xi) * f32(0.012)));
    hy[i] = f32(f32(0.05) + f32(f32(yi) * f32(0.012)));
    hvx[i] = 0.0;
    hvy[i] = 0.0;
    hrng[i] = (Math.imul(i, 0x9E3779B1 | 0) + 12345) >>> 0;
  }

  const STORAGE = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST;
  const mk = (data) => {
    const b = device.createBuffer({ size: data.byteLength, usage: STORAGE });
    device.queue.writeBuffer(b, 0, data);
    return b;
  };
  const mkZero = (bytes) => device.createBuffer({ size: bytes, usage: STORAGE });

  // Current state (ping) and next state (pong).
  let cur = { x: mk(hx), y: mk(hy), vx: mk(hvx), vy: mk(hvy) };
  let nxt = { x: mkZero(fb), y: mkZero(fb), vx: mkZero(fb), vy: mkZero(fb) };
  const rho = mkZero(fb);
  const pres = mkZero(fb);
  const rng = mk(hrng);

  const densityMod = device.createShaderModule({ code: DENSITY_WGSL });
  const stepMod = device.createShaderModule({ code: STEP_WGSL });
  const densityPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: densityMod, entryPoint: "main" },
  });
  const stepPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: stepMod, entryPoint: "main" },
  });

  const bind = (pipe, buffers) =>
    device.createBindGroup({
      layout: pipe.getBindGroupLayout(0),
      entries: buffers.map((buffer, binding) => ({ binding, resource: { buffer } })),
    });

  const groups = Math.ceil(N / BLOCK);
  const enc = device.createCommandEncoder();

  for (let s = 0; s < STEPS; s++) {
    const dBG = bind(densityPipe, [cur.x, cur.y, rho, pres]);
    const dPass = enc.beginComputePass();
    dPass.setPipeline(densityPipe);
    dPass.setBindGroup(0, dBG);
    dPass.dispatchWorkgroups(groups);
    dPass.end();

    const sBG = bind(stepPipe, [
      cur.x, cur.y, cur.vx, cur.vy, rho, pres, rng,
      nxt.x, nxt.y, nxt.vx, nxt.vy,
    ]);
    const sPass = enc.beginComputePass();
    sPass.setPipeline(stepPipe);
    sPass.setBindGroup(0, sBG);
    sPass.dispatchWorkgroups(groups);
    sPass.end();

    const t = cur; cur = nxt; nxt = t;
  }

  // Readback of final positions.
  const stX = device.createBuffer({ size: fb, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  const stY = device.createBuffer({ size: fb, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  enc.copyBufferToBuffer(cur.x, 0, stX, 0, fb);
  enc.copyBufferToBuffer(cur.y, 0, stY, 0, fb);
  device.queue.submit([enc.finish()]);

  await stX.mapAsync(GPUMapMode.READ);
  await stY.mapAsync(GPUMapMode.READ);
  const outX = new Float32Array(stX.getMappedRange().slice(0));
  const outY = new Float32Array(stY.getMappedRange().slice(0));
  stX.unmap();
  stY.unmap();

  let out = "";
  for (let i = 0; i < N; i++) {
    out += `${i} ${fmt6(outX[i])} ${fmt6(outY[i])}\n`;
  }
  return out;
}
