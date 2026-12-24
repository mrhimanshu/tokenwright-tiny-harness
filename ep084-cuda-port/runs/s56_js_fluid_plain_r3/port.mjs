// Port of fluid.cu (2D SPH-style particle fluid) with float32 semantics
// matching nvcc's default device code generation (FMA contraction, no FTZ).
const fr = Math.fround;

const N = 2048;
const STEPS = 12;
const H = fr(0.04);
const REST = fr(3.0);
const STIFF = fr(0.002);
const DT = fr(0.004);
const GRAV = fr(-0.5);
const H2 = fr(H * H);
const H2_GUARD = H2 * 1.001; // cheap early rejection, well outside rounding error
const EPS = fr(1e-12);
const DAMP = fr(0.999);
const TENTH = fr(0.1);

// Scratch for bit manipulation of doubles (detect host endianness).
const f64 = new Float64Array(1);
const u32 = new Uint32Array(f64.buffer);
f64[0] = 1.0;
const LO = u32[0] === 0 ? 0 : 1;
const HI = 1 - LO;

// Correctly rounded float32 fma(a, b, c) for float32 inputs.
// a*b is exact in double; the sum is rounded to odd, then to float32.
function fma(a, b, c) {
  const p = a * b;
  const s = p + c;
  const bv = s - p;
  const err = (p - (s - bv)) + (c - bv);
  if (err !== 0 && Number.isFinite(err)) {
    f64[0] = s;
    if ((u32[LO] & 1) === 0) {
      if ((err > 0) === (s > 0)) {
        u32[LO] |= 1;
      } else {
        if (u32[LO] === 0) u32[HI] -= 1;
        u32[LO] -= 1;
      }
      return fr(f64[0]);
    }
  }
  return fr(s);
}

function densityKernel(x, y, rho, pres) {
  for (let i = 0; i < N; i++) {
    const xi = x[i], yi = y[i];
    let d = 0;
    for (let j = 0; j < N; j++) {
      const dx = fr(xi - x[j]), dy = fr(yi - y[j]);
      if (dx * dx + dy * dy > H2_GUARD) continue;
      const r2 = fma(dx, dx, fr(dy * dy));
      if (r2 < H2) {
        const q = fr(1 - fr(r2 / H2));
        d = fma(fr(q * q), q, d);
      }
    }
    rho[i] = d;
    pres[i] = STIFF * fr(d - REST);
  }
}

function stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy) {
  for (let i = 0; i < N; i++) {
    const xi = x[i], yi = y[i], pi = pres[i];
    let ax = 0, ay = GRAV;
    for (let j = 0; j < N; j++) {
      if (j === i) continue;
      const dx = fr(xi - x[j]), dy = fr(yi - y[j]);
      if (dx * dx + dy * dy > H2_GUARD) continue;
      const r2 = fma(dx, dx, fr(dy * dy));
      if (r2 < H2 && r2 > EPS) {
        const r = fr(Math.sqrt(r2));
        const q = fr(1 - fr(r / H));
        const f = fr(fr(fr(fr(0.5 * fr(pi + pres[j])) * q) * q) / rho[j]);
        ax = fr(ax + fr(fr(f * dx) / r));
        ay = fr(ay + fr(fr(f * dy) / r));
      }
    }
    // per-particle random kick (xorshift32)
    let s = rng[i];
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    rng[i] = s;
    const kick = fr(fr(fr((s & 0xFFFF) / 65535) - 0.5) * TENTH);

    let u = fma(fma(ax, DT, vx[i]), DAMP, kick);
    let v = fr(fma(ay, DT, vy[i]) * DAMP);
    let px = fma(u, DT, xi), py = fma(v, DT, yi);
    if (px < 0) { px = -px; u = fr(-0.5 * u); }
    if (px > 1) { px = fr(2 - px); u = fr(-0.5 * u); }
    if (py < 0) { py = -py; v = fr(-0.5 * v); }
    if (py > 1) { py = fr(2 - py); v = fr(-0.5 * v); }
    nx[i] = px; ny[i] = py; nvx[i] = u; nvy[i] = v;
  }
}

// printf("%.6f") for float32 values: exact ties round to even.
function fmt(v) {
  const neg = v < 0 || Object.is(v, -0);
  let a = Math.abs(v);
  const t = a * 1e6; // exact for the float32 values that can tie
  const fl = Math.floor(t);
  if (t - fl === 0.5 && Number.isInteger(a * 128)) {
    a = (fl % 2 === 0 ? fl : fl + 1) / 1e6;
  }
  return (neg ? "-" : "") + a.toFixed(6);
}

function main() {
  let x = new Float32Array(N), y = new Float32Array(N);
  let vx = new Float32Array(N), vy = new Float32Array(N);
  let nx = new Float32Array(N), ny = new Float32Array(N);
  let nvx = new Float32Array(N), nvy = new Float32Array(N);
  const rho = new Float32Array(N), pres = new Float32Array(N);
  const rng = new Uint32Array(N);

  const spacing = fr(0.012);
  for (let i = 0; i < N; i++) {
    x[i] = fr(0.1) + fr((i % 64) * spacing);
    y[i] = fr(0.05) + fr(Math.floor(i / 64) * spacing);
    rng[i] = (Math.imul(i, 2654435761 | 0) + 12345) >>> 0;
  }

  for (let s = 0; s < STEPS; s++) {
    densityKernel(x, y, rho, pres);
    stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy);
    [x, nx] = [nx, x];
    [y, ny] = [ny, y];
    [vx, nvx] = [nvx, vx];
    [vy, nvy] = [nvy, vy];
  }

  const out = [];
  for (let i = 0; i < N; i++) out.push(`${i} ${fmt(x[i])} ${fmt(y[i])}`);
  console.log(out.join("\n"));
}

main();
