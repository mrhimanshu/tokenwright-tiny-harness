// fluid.js - WebGPU port of the tiny 2D SPH-style particle fluid.
// Same algorithm and per-thread operation order as the CUDA program.

const N = 2048;
const STEPS = 12;
const BLOCK = 128;

// ---------- WGSL: density pass ----------
const DENSITY_WGSL = `
const N: u32 = 2048u;
const H: f32 = 0.04f;
const REST: f32 = 3.0f;
const STIFF: f32 = 0.002f;

@group(0) @binding(0) var<storage, read> st_in: array<vec4<f32>>;
@group(0) @binding(1) var<storage, read_write> rp: array<vec2<f32>>;

@compute @workgroup_size(${BLOCK})
fn density(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }
  let h2 = H * H;
  var d: f32 = 0.0f;
  let xi = st_in[i].x;
  let yi = st_in[i].y;
  for (var j: u32 = 0u; j < N; j++) {
    let dx = xi - st_in[j].x;
    let dy = yi - st_in[j].y;
    let r2 = dx * dx + dy * dy;
    if (r2 < h2) {
      let q = 1.0f - r2 / h2;
      d = d + q * q * q;
    }
  }
  rp[i] = vec2<f32>(d, STIFF * (d - REST));
}
`;

// ---------- WGSL: integration pass ----------
const STEP_WGSL = `
const N: u32 = 2048u;
const H: f32 = 0.04f;
const DT: f32 = 0.004f;
const GRAV: f32 = -0.5f;

@group(0) @binding(0) var<storage, read> st_in: array<vec4<f32>>;
@group(0) @binding(1) var<storage, read> rp: array<vec2<f32>>;
@group(0) @binding(2) var<storage, read_write> rng: array<u32>;
@group(0) @binding(3) var<storage, read_write> st_out: array<vec4<f32>>;

@compute @workgroup_size(${BLOCK})
fn step(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= N) { return; }

  let xi = st_in[i].x;
  let yi = st_in[i].y;
  let vxi = st_in[i].z;
  let vyi = st_in[i].w;
  let presi = rp[i].y;

  var ax: f32 = 0.0f;
  var ay: f32 = GRAV;
  for (var j: u32 = 0u; j < N; j++) {
    if (j == i) { continue; }
    let dx = xi - st_in[j].x;
    let dy = yi - st_in[j].y;
    let r2 = dx * dx + dy * dy;
    if (r2 < H * H && r2 > 1e-12f) {
      let r = sqrt(r2);
      let q = 1.0f - r / H;
      let rhoj = rp[j].x;
      let presj = rp[j].y;
      let f = 0.5f * (presi + presj) * q * q / rhoj;
      ax = ax + f * dx / r;
      ay = ay + f * dy / r;
    }
  }

  // per-particle xorshift32 random kick
  var s = rng[i];
  s = s ^ (s << 13u);
  s = s ^ (s >> 17u);
  s = s ^ (s << 5u);
  rng[i] = s;
  let kick = (f32(s & 0xFFFFu) / 65535.0f - 0.5f) * 0.1f;

  var u = (vxi + ax * DT) * 0.999f + kick;
  var v = (vyi + ay * DT) * 0.999f;
  var px = xi + u * DT;
  var py = yi + v * DT;

  if (px < 0.0f) { px = -px; u = -0.5f * u; }
  if (px > 1.0f) { px = 2.0f - px; u = -0.5f * u; }
  if (py < 0.0f) { py = -py; v = -0.5f * v; }
  if (py > 1.0f) { py = 2.0f - py; v = -0.5f * v; }

  st_out[i] = vec4<f32>(px, py, u, v);
}
`;

// Exact C-style "%.6f" formatting of a float32 value (round-half-even on exact binary value).
function fmt6(x) {
  const neg = x < 0 || Object.is(x, -0);
  let a = Math.abs(x);
  let e = 0;
  while (!Number.isInteger(a)) { a *= 2; e--; }   // exact scaling to an integer mantissa
  const m = BigInt(a) * 1000000n;
  let q;
  if (e >= 0) {
    q = m << BigInt(e);
  } else {
    const k = BigInt(-e);
    q = m >> k;
    const rem = m - (q << k);
    const half = 1n << (k - 1n);
    if (rem > half || (rem === half && (q & 1n) === 1n)) q += 1n;
  }
  const s = q.toString().padStart(7, "0");
  return (neg ? "-" : "") + s.slice(0, -6) + "." + s.slice(-6);
}

export async function run() {
  if (!navigator.gpu) throw new Error("WebGPU is not available in this browser.");
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw new Error("No WebGPU adapter found.");
  const device = await adapter.requestDevice();

  const f = Math.fround;
  const k012 = f(0.012);

  // ---------- host initial state (mirrors main() in the CUDA program) ----------
  const state0 = new Float32Array(N * 4);   // (x, y, vx, vy) per particle
  const rngInit = new Uint32Array(N);
  for (let i = 0; i < N; i++) {
    state0[i * 4 + 0] = f(f(0.1) + f(f(i % 64) * k012));
    state0[i * 4 + 1] = f(f(0.05) + f(f(Math.floor(i / 64)) * k012));
    state0[i * 4 + 2] = 0;
    state0[i * 4 + 3] = 0;
    rngInit[i] = (i * 2654435761 + 12345) % 4294967296;
  }

  const STORAGE = GPUBufferUsage.STORAGE;
  const RW = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC;

  const S = [
    device.createBuffer({ size: N * 16, usage: RW }),
    device.createBuffer({ size: N * 16, usage: RW }),
  ];
  const rp = device.createBuffer({ size: N * 8, usage: RW });
  const rng = device.createBuffer({ size: N * 4, usage: RW });
  const readback = device.createBuffer({
    size: N * 16,
    usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
  });

  device.queue.writeBuffer(S[0], 0, state0);
  device.queue.writeBuffer(rng, 0, rngInit);

  // ---------- pipelines ----------
  const densityPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: device.createShaderModule({ code: DENSITY_WGSL }), entryPoint: "density" },
  });
  const stepPipe = device.createComputePipeline({
    layout: "auto",
    compute: { module: device.createShaderModule({ code: STEP_WGSL }), entryPoint: "step" },
  });

  const dLayout = densityPipe.getBindGroupLayout(0);
  const sLayout = stepPipe.getBindGroupLayout(0);

  // Ping-pong bind groups: index k means "current state is S[k]".
  const bgDensity = [0, 1].map((k) =>
    device.createBindGroup({
      layout: dLayout,
      entries: [
        { binding: 0, resource: { buffer: S[k] } },
        { binding: 1, resource: { buffer: rp } },
      ],
    })
  );
  const bgStep = [0, 1].map((k) =>
    device.createBindGroup({
      layout: sLayout,
      entries: [
        { binding: 0, resource: { buffer: S[k] } },
        { binding: 1, resource: { buffer: rp } },
        { binding: 2, resource: { buffer: rng } },
        { binding: 3, resource: { buffer: S[1 - k] } },
      ],
    })
  );

  // ---------- record and submit all steps ----------
  const groups = Math.ceil(N / BLOCK);
  const encoder = device.createCommandEncoder();
  let cur = 0;
  for (let s = 0; s < STEPS; s++) {
    const p1 = encoder.beginComputePass();
    p1.setPipeline(densityPipe);
    p1.setBindGroup(0, bgDensity[cur]);
    p1.dispatchWorkgroups(groups);
    p1.end();

    const p2 = encoder.beginComputePass();
    p2.setPipeline(stepPipe);
    p2.setBindGroup(0, bgStep[cur]);
    p2.dispatchWorkgroups(groups);
    p2.end();

    cur ^= 1;
  }
  encoder.copyBufferToBuffer(S[cur], 0, readback, 0, N * 16);
  device.queue.submit([encoder.finish()]);

  // ---------- read back and format ----------
  await readback.mapAsync(GPUMapMode.READ);
  const out = new Float32Array(readback.getMappedRange().slice(0));
  readback.unmap();

  let text = "";
  for (let i = 0; i < N; i++) {
    text += `${i} ${fmt6(out[i * 4])} ${fmt6(out[i * 4 + 1])}\n`;
  }
  return text;
}
