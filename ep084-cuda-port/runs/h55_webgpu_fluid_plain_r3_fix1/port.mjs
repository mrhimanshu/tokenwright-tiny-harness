// fluid.js - WebGPU port of the CUDA SPH-style particle fluid.
// Both kernels run as WGSL compute shaders. JavaScript only creates buffers,
// records dispatches, reads results back, and formats the output.
// Paired arrays are packed into vec2<f32> buffers so every stage stays
// within the default limit of 8 storage buffers per stage.

const DENSITY_WGSL = `
const N: u32 = 2048u;
const H: f32 = 0.04;
const REST: f32 = 3.0;
const STIFF: f32 = 0.002;

@group(0) @binding(0) var<storage, read> pos: array<vec2<f32>>;
@group(0) @binding(1) var<storage, read_write> rp: array<vec2<f32>>; // (rho, pres)

@compute @workgroup_size(128)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let h2: f32 = H * H;
  var d: f32 = 0.0;
  let xi = pos[i].x;
  let yi = pos[i].y;
  for (var j: u32 = 0u; j < N; j = j + 1u) {
    let dx = xi - pos[j].x;
    let dy = yi - pos[j].y;
    let r2 = dx * dx + dy * dy;
    if (r2 < h2) {
      let q = 1.0 - r2 / h2;
      d = d + q * q * q;
    }
  }
  rp[i] = vec2<f32>(d, STIFF * (d - REST));
}
`;

const STEP_WGSL = `
const N: u32 = 2048u;
const H: f32 = 0.04;
const DT: f32 = 0.004;
const GRAV: f32 = -0.5;

@group(0) @binding(0) var<storage, read> pos: array<vec2<f32>>;
@group(0) @binding(1) var<storage, read> vel: array<vec2<f32>>;
@group(0) @binding(2) var<storage, read> rp: array<vec2<f32>>; // (rho, pres)
@group(0) @binding(3) var<storage, read_write> rng: array<u32>;
@group(0) @binding(4) var<storage, read_write> npos: array<vec2<f32>>;
@group(0) @binding(5) var<storage, read_write> nvel: array<vec2<f32>>;

@compute @workgroup_size(128)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }

  var ax: f32 = 0.0;
  var ay: f32 = GRAV;
  let xi = pos[i].x;
  let yi = pos[i].y;
  let prI = rp[i].y;
  for (var j: u32 = 0u; j < N; j = j + 1u) {
    if (j == i) { continue; }
    let dx = xi - pos[j].x;
    let dy = yi - pos[j].y;
    let r2 = dx * dx + dy * dy;
    if (r2 < H * H && r2 > 1e-12) {
      let r = sqrt(r2);
      let q = 1.0 - r / H;
      let f = 0.5 * (prI + rp[j].y) * q * q / rp[j].x;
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

  var u: f32 = (vel[i].x + ax * DT) * 0.999 + kick;
  var v: f32 = (vel[i].y + ay * DT) * 0.999;
  var px: f32 = xi + u * DT;
  var py: f32 = yi + v * DT;

  if (px < 0.0) { px = -px; u = -0.5 * u; }
  if (px > 1.0) { px = 2.0 - px; u = -0.5 * u; }
  if (py < 0.0) { py = -py; v = -0.5 * v; }
  if (py > 1.0) { py = 2.0 - py; v = -0.5 * v; }

  npos[i] = vec2<f32>(px, py);
  nvel[i] = vec2<f32>(u, v);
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
  const fb2 = N * 8; // bytes for one vec2<f32> per particle
  const f32 = Math.fround;

  // Initial conditions (same float32 arithmetic as the C host code).
  const hpos = new Float32Array(2 * N);
  const hvel = new Float32Array(2 * N);
  const hrng = new Uint32Array(N);
  for (let i = 0; i < N; i++) {
    const xi = i % 64;
    const yi = Math.floor(i / 64);
    hpos[2 * i] = f32(f32(0.1) + f32(f32(xi) * f32(0.012)));
    hpos[2 * i + 1] = f32(f32(0.05) + f32(f32(yi) * f32(0.012)));
    hvel[2 * i] = 0.0;
    hvel[2 * i + 1] = 0.0;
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
  let cur = { pos: mk(hpos), vel: mk(hvel) };
  let nxt = { pos: mkZero(fb2), vel: mkZero(fb2) };
  const rp = mkZero(fb2);   // (rho, pres) per particle
  const rng = mk(hrng);

  const densityPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: device.createShaderModule({ code: DENSITY_WGSL }), entryPoint: "main" },
  });
  const stepPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: device.createShaderModule({ code: STEP_WGSL }), entryPoint: "main" },
  });

  const bind = (pipe, buffers) =>
    device.createBindGroup({
      layout: pipe.getBindGroupLayout(0),
      entries: buffers.map((buffer, binding) => ({ binding, resource: { buffer } })),
    });

  const groups = Math.ceil(N / BLOCK);
  const enc = device.createCommandEncoder();

  for (let s = 0; s < STEPS; s++) {
    const dPass = enc.beginComputePass();
    dPass.setPipeline(densityPipe);
    dPass.setBindGroup(0, bind(densityPipe, [cur.pos, rp]));
    dPass.dispatchWorkgroups(groups);
    dPass.end();

    const sPass = enc.beginComputePass();
    sPass.setPipeline(stepPipe);
    sPass.setBindGroup(0, bind(stepPipe, [cur.pos, cur.vel, rp, rng, nxt.pos, nxt.vel]));
    sPass.dispatchWorkgroups(groups);
    sPass.end();

    const t = cur; cur = nxt; nxt = t;
  }

  // Readback of final positions.
  const stP = device.createBuffer({ size: fb2, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
  enc.copyBufferToBuffer(cur.pos, 0, stP, 0, fb2);
  device.queue.submit([enc.finish()]);

  await stP.mapAsync(GPUMapMode.READ);
  const outP = new Float32Array(stP.getMappedRange().slice(0));
  stP.unmap();

  let out = "";
  for (let i = 0; i < N; i++) {
    out += `${i} ${fmt6(outP[2 * i])} ${fmt6(outP[2 * i + 1])}\n`;
  }
  return out;
}
