// Port of fluid.cu to plain JavaScript (float32-exact, with FMA contraction).
const N = 2048;
const STEPS = 12;
const fr = Math.fround;

const H = fr(0.04);
const H2 = fr(H * H);
const REST = 3;
const STIFF = fr(0.002);
const DT = fr(0.004);
const GRAV = -0.5;
const DAMP = fr(0.999);
const KICK = fr(0.1);
const EPS = fr(1e-12);
const FAR = 0.00161; // safely above H2: cheap rejection before exact math

// Correctly rounded single-precision fused multiply-add.
function fma(a, b, c) {
  const p = a * b; // exact in double
  const s = p + c;
  const r = fr(s);
  if (r === s) return r;
  const other = s + (s - r);
  if (fr(other) === other) {
    // s is exactly halfway between two floats: use the lost error to decide
    const bb = s - p;
    const err = (p - (s - bb)) + (c - bb);
    if (err > 0) return Math.max(r, other);
    if (err < 0) return Math.min(r, other);
  }
  return r;
}

function densityKernel(x, y, rho, pres) {
  for (let i = 0; i < N; i++) {
    const xi = x[i], yi = y[i];
    let d = 0;
    for (let j = 0; j < N; j++) {
      const dx = fr(xi - x[j]);
      const dy = fr(yi - y[j]);
      if (dx * dx + dy * dy > FAR) continue;
      const r2 = fma(dx, dx, fr(dy * dy));
      if (r2 < H2) {
        const q = fr(1 - fr(r2 / H2));
        d = fma(fr(q * q), q, d);
      }
    }
    rho[i] = d;
    pres[i] = fr(STIFF * fr(d - REST));
  }
}

function stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy) {
  for (let i = 0; i < N; i++) {
    const xi = x[i], yi = y[i], pi = pres[i];
    let ax = 0, ay = GRAV;
    for (let j = 0; j < N; j++) {
      if (j === i) continue;
      const dx = fr(xi - x[j]);
      const dy = fr(yi - y[j]);
      if (dx * dx + dy * dy > FAR) continue;
      const r2 = fma(dx, dx, fr(dy * dy));
      if (r2 < H2 && r2 > EPS) {
        const r = fr(Math.sqrt(r2));
        const q = fr(1 - fr(r / H));
        let f = fr(0.5 * fr(pi + pres[j]));
        f = fr(f * q);
        f = fr(f * q);
        f = fr(f / rho[j]);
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
    const kick = fr(fr(fr((s & 0xffff) / 65535) - 0.5) * KICK);

    let u = fma(fma(ax, DT, vx[i]), DAMP, kick);
    let v = fr(fma(ay, DT, vy[i]) * DAMP);
    let px = fma(u, DT, xi);
    let py = fma(v, DT, yi);
    if (px < 0) { px = -px; u = fr(-0.5 * u); }
    if (px > 1) { px = fr(2 - px); u = fr(-0.5 * u); }
    if (py < 0) { py = -py; v = fr(-0.5 * v); }
    if (py > 1) { py = fr(2 - py); v = fr(-0.5 * v); }
    nx[i] = px;
    ny[i] = py;
    nvx[i] = u;
    nvy[i] = v;
  }
}

// printf("%.6f") for non-negative floats, with ties rounded to even like C.
function fmt(v) {
  const k = v * 128;
  if (Number.isInteger(k) && k % 2 !== 0) {
    let n = Math.floor(v * 1e6);
    if (n % 2 !== 0) n++;
    const t = String(n).padStart(7, "0");
    return t.slice(0, -6) + "." + t.slice(-6);
  }
  return v.toFixed(6);
}

function main() {
  let x = new Float32Array(N), y = new Float32Array(N);
  let vx = new Float32Array(N), vy = new Float32Array(N);
  let nx = new Float32Array(N), ny = new Float32Array(N);
  let nvx = new Float32Array(N), nvy = new Float32Array(N);
  const rho = new Float32Array(N), pres = new Float32Array(N);
  const rng = new Uint32Array(N);

  const X0 = fr(0.1), Y0 = fr(0.05), SP = fr(0.012);
  for (let i = 0; i < N; i++) {
    x[i] = fr(X0 + fr((i % 64) * SP));
    y[i] = fr(Y0 + fr(Math.floor(i / 64) * SP));
    rng[i] = (Math.imul(i, 2654435761) + 12345) >>> 0;
  }

  for (let s = 0; s < STEPS; s++) {
    densityKernel(x, y, rho, pres);
    stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy);
    [x, nx] = [nx, x];
    [y, ny] = [ny, y];
    [vx, nvx] = [nvx, vx];
    [vy, nvy] = [nvy, vy];
  }

  const out = new Array(N);
  for (let i = 0; i < N; i++) out[i] = `${i} ${fmt(x[i])} ${fmt(y[i])}`;
  console.log(out.join("\n"));
}

main();
