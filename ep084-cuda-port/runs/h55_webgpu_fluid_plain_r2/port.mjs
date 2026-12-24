// fluid.js - WebGPU port of the CUDA SPH-style particle fluid.
// Compute runs in WGSL compute shaders; JS only sets up buffers,
// dispatches, reads back, and formats the output like printf("%.6f").

const N = 2048;
const STEPS = 12;
const BLOCK = 128;
const GRID = Math.ceil(N / BLOCK);

const DENSITY_WGSL = /* wgsl */`
const N: u32 = 2048u;
const H: f32 = 0.04;
const REST: f32 = 3.0;
const STIFF: f32 = 0.002;

@group(0) @binding(0) var<storage, read> pos: array<vec2<f32>>;
@group(0) @binding(1) var<storage, read_write> rho: array<f32>;
@group(0) @binding(2) var<storage, read_write> pres: array<f32>;

@compute @workgroup_size(128)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let h2 = H * H;
  var d: f32 = 0.0;
  let pa = pos[i];
  for (var j: u32 = 0u; j < N; j = j + 1u) {
    let pb = pos[j];
    let dx = pa.x - pb.x;
    let dy = pa.y - pb.y;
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

const STEP_WGSL = /* wgsl */`
const N: u32 = 2048u;
const H: f32 = 0.04;
const DT: f32 = 0.004;
const GRAV: f32 = -0.5;

@group(0) @binding(0) var<storage, read> pin: array<vec2<f32>>;
@group(0) @binding(1) var<storage, read> vin: array<vec2<f32>>;
@group(0) @binding(2) var<storage, read> rho: array<f32>;
@group(0) @binding(3) var<storage, read> pres: array<f32>;
@group(0) @binding(4) var<storage, read_write> rng: array<u32>;
@group(0) @binding(5) var<storage, read_write> pout: array<vec2<f32>>;
@group(0) @binding(6) var<storage, read_write> vout: array<vec2<f32>>;

@compute @workgroup_size(128)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }

  let pa = pin[i];
  let va = vin[i];
  let prs_i = pres[i];

  var ax: f32 = 0.0;
  var ay: f32 = GRAV;
  for (var j: u32 = 0u; j < N; j = j + 1u) {
    if (j == i) { continue; }
    let pb = pin[j];
    let dx = pa.x - pb.x;
    let dy = pa.y - pb.y;
    let r2 = dx * dx + dy * dy;
    if (r2 < H * H && r2 > 1e-12) {
      let r = sqrt(r2);
      let q = 1.0 - r / H;
      let f = 0.5 * (prs_i + pres[j]) * q * q / rho[j];
      ax = ax + f * dx / r;
      ay = ay + f * dy / r;
    }
  }

  // xorshift32 per-particle kick
  var s = rng[i];
  s = s ^ (s << 13u);
  s = s ^ (s >> 17u);
  s = s ^ (s << 5u);
  rng[i] = s;
  let kick = ((f32(s & 0xFFFFu) / 65535.0) - 0.5) * 0.1;

  var u = (va.x + ax * DT) * 0.999 + kick;
  var v = (va.y + ay * DT) * 0.999;
  var px = pa.x + u * DT;
  var py = pa.y + v * DT;

  if (px < 0.0) { px = -px; u = -0.5 * u; }
  if (px > 1.0) { px = 2.0 - px; u = -0.5 * u; }
  if (py < 0.0) { py = -py; v = -0.5 * v; }
  if (py > 1.0) { py = 2.0 - py; v = -0.5 * v; }

  pout[i] = vec2<f32>(px, py);
  vout[i] = vec2<f32>(u, v);
}
`;

// Exact emulation of printf("%.6f", (double)value) (round-half-even on exact binary value).
function fmt6(value) {
  const neg = value < 0 || Object.is(value, -0);
  const a = Math.abs(value);
  const dv = new DataView(new ArrayBuffer(8));
  dv.setFloat64(0, a);
  const bits = dv.getBigUint64(0);
  const expBits = Number((bits >> 52n) & 0x7FFn);
  let mant = bits & ((1n << 52n) - 1n);
  let e;
  if (expBits === 0) {
    e = -1074;
  } else {
    mant |= 1n << 52n;
    e = expBits - 1075;
  }
  const scale = 1000000n;
  let q;
  if (e >= 0) {
    q = (mant << BigInt(e)) * scale;
  } else {
    const num = mant * scale;
    const den = 1n << BigInt(-e);
    q = num / den;
    const r = num % den;
    const twice = r * 2n;
    if (twice > den || (twice === den && (q & 1n) === 1n)) q += 1n;
  }
  const ip = q / scale;
  const fp = q % scale;
  return (neg ? "-" : "") + ip.toString() + "." + fp.toString().padStart(6, "0");
}

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU not supported");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter");
  const device = await adapter.requestDevice();

  // ---- host-side initial conditions (same float arithmetic as the CUDA host code) ----
  const f01 = Math.fround(0.1);
  const f012 = Math.fround(0.012);
  const initPos = new Float32Array(N * 2);
  const initVel = new Float32Array(N * 2); // zeros
  const initRng = new Uint32Array(N);
  for (let i = 0; i < N; i++) {
    const kx = i % 64;
    const ky = Math.trunc(i / 64);
    initPos[2 * i]     = Math.fround(f01 + Math.fround(kx * f012));
    initPos[2 * i + 1] = Math.fround(Math.fround(0.05) + Math.fround(ky * f012));
    initRng[i] = (Math.imul(i, 0x9E3779B1) + 12345) >>> 0;
  }

  const usageStore = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC;
  const mkBuf = (size) => device.createBuffer({ size, usage: usageStore });

  // ping-pong state: P[k] positions (vec2), V[k] velocities (vec2)
  const P = [mkBuf(N * 8), mkBuf(N * 8)];
  const V = [mkBuf(N * 8), mkBuf(N * 8)];
  const rho = mkBuf(N * 4);
  const pres = mkBuf(N * 4);
  const rng = mkBuf(N * 4);

  device.queue.writeBuffer(P[0], 0, initPos);
  device.queue.writeBuffer(V[0], 0, initVel);
  device.queue.writeBuffer(rng, 0, initRng);

  // ---- pipelines ----
  const densityModule = device.createShaderModule({ code: DENSITY_WGSL });
  const stepModule = device.createShaderModule({ code: STEP_WGSL });
  const densityPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: densityModule, entryPoint: "main" },
  });
  const stepPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: stepModule, entryPoint: "main" },
  });

  // ---- bind groups (k = which ping-pong set is the current input) ----
  const densityBG = [0, 1].map((k) =>
    device.createBindGroup({
      layout: densityPipe.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: P[k] } },
        { binding: 1, resource: { buffer: rho } },
        { binding: 2, resource: { buffer: pres } },
      ],
    })
  );
  const stepBG = [0, 1].map((k) =>
    device.createBindGroup({
      layout: stepPipe.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: { buffer: P[k] } },
        { binding: 1, resource: { buffer: V[k] } },
        { binding: 2, resource: { buffer: rho } },
        { binding: 3, resource: { buffer: pres } },
        { binding: 4, resource: { buffer: rng } },
        { binding: 5, resource: { buffer: P[1 - k] } },
        { binding: 6, resource: { buffer: V[1 - k] } },
      ],
    })
  );

  // ---- encode all steps ----
  const enc = device.createCommandEncoder();
  let cur = 0;
  for (let s = 0; s < STEPS; s++) {
    let pass = enc.beginComputePass();
    pass.setPipeline(densityPipe);
    pass.setBindGroup(0, densityBG[cur]);
    pass.dispatchWorkgroups(GRID);
    pass.end();

    pass = enc.beginComputePass();
    pass.setPipeline(stepPipe);
    pass.setBindGroup(0, stepBG[cur]);
    pass.dispatchWorkgroups(GRID);
    pass.end();

    cur = 1 - cur;
  }

  // final state is in P[cur]
  const staging = device.createBuffer({
    size: N * 8,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });
  enc.copyBufferToBuffer(P[cur], 0, staging, 0, N * 8);
  device.queue.submit([enc.finish()]);

  await staging.mapAsync(GPUMapMode.READ);
  const out = new Float32Array(staging.getMappedRange().slice(0));
  staging.unmap();

  // ---- format exactly like: printf("%d %.6f %.6f\n", i, x, y) ----
  let text = "";
  for (let i = 0; i < N; i++) {
    text += `${i} ${fmt6(out[2 * i])} ${fmt6(out[2 * i + 1])}\n`;
  }
  return text;
}
