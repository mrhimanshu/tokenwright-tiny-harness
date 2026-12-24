const f = Math.fround;

const N = 2048;
const STEPS = 12;
const H = f(0.04);
const REST = f(3.0);
const STIFF = f(0.002);
const DT = f(0.004);
const GRAV = f(-0.5);
const H2 = f(H * H);
const EPS = f(1e-12);
const DAMP = f(0.999);
const TENTH = f(0.1);
// Conservative early-rejection bound: |d| above this guarantees r2 >= H2
const FAR = 0.0401;

// Scratch space for bit manipulation of doubles
const f64 = new Float64Array(1);
const u32 = new Uint32Array(f64.buffer); // little-endian: [lo, hi]

// Correctly rounded float32 fused multiply-add: round(a*b + c).
// a*b is exact in double; the sum is rounded to odd, then to float32.
function fma(a, b, c) {
  const p = a * b;
  let s = p + c;
  const bv = s - p;
  const err = (p - (s - bv)) + (c - bv);
  if (err !== 0) {
    f64[0] = s;
    if ((u32[0] & 1) === 0) {
      // Step one ulp toward the exact value
      const away = (err > 0) === (s > 0); // increase magnitude?
      if (away) {
        u32[0] = u32[0] + 1;
      } else {
        if (u32[0] === 0) u32[1] = u32[1] - 1;
        u32[0] = u32[0] - 1;
      }
      s = f64[0];
    }
  }
  return f(s);
}

function densityKernel(x, y, rho, pres) {
  for (let i = 0; i < N; i++) {
    const xi = x[i], yi = y[i];
    let d = 0;
    for (let j = 0; j < N; j++) {
      const dx = f(xi - x[j]);
      if (dx > FAR || dx < -FAR) continue;
      const dy = f(yi - y[j]);
      if (dy > FAR || dy < -FAR) continue;
      const r2 = fma(dx, dx, f(dy * dy));
      if (r2 < H2) {
        const q = f(1 - f(r2 / H2));
        d = fma(f(q * q), q, d);
      }
    }
    rho[i] = d;
    pres[i] = f(STIFF * f(d - REST));
  }
}

function stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy) {
  for (let i = 0; i < N; i++) {
    const xi = x[i], yi = y[i], pi = pres[i];
    let ax = 0, ay = GRAV;
    for (let j = 0; j < N; j++) {
      if (j === i) continue;
      const dx = f(xi - x[j]);
      if (dx > FAR || dx < -FAR) continue;
      const dy = f(yi - y[j]);
      if (dy > FAR || dy < -FAR) continue;
      const r2 = fma(dx, dx, f(dy * dy));
      if (r2 < H2 && r2 > EPS) {
        const r = f(Math.sqrt(r2));
        const q = f(1 - f(r / H));
        const F = f(f(f(f(0.5 * f(pi + pres[j])) * q) * q) / rho[j]);
        ax = f(ax + f(f(F * dx) / r));
        ay = f(ay + f(f(F * dy) / r));
      }
    }
    // per-particle random kick (xorshift32)
    let s = rng[i];
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    rng[i] = s;
    const kick = f(f(f((s & 0xFFFF) / 65535) - 0.5) * TENTH);

    let u = fma(fma(ax, DT, vx[i]), DAMP, kick);
    let v = f(fma(ay, DT, vy[i]) * DAMP);
    let px = fma(u, DT, xi);
    let py = fma(v, DT, yi);
    if (px < 0) { px = -px; u = f(-0.5 * u); }
    if (px > 1) { px = f(2 - px); u = f(-0.5 * u); }
    if (py < 0) { py = -py; v = f(-0.5 * v); }
    if (py > 1) { py = f(2 - py); v = f(-0.5 * v); }
    nx[i] = px;
    ny[i] = py;
    nvx[i] = u;
    nvy[i] = v;
  }
}

// Equivalent of printf("%.6f") for float32 values
function fmt(v) {
  const sign = (v < 0 || Object.is(v, -0)) ? "-" : "";
  const a = Math.abs(v);
  const t = a * 128;
  if (Number.isInteger(t) && t % 2 === 1) {
    // exact tie at the 7th decimal: round half to even
    const truncated = a.toFixed(7).slice(0, -1);
    if (Number(truncated[truncated.length - 1]) % 2 === 0) return sign + truncated;
  }
  return sign + a.toFixed(6);
}

function main() {
  let x = new Float32Array(N), y = new Float32Array(N);
  let vx = new Float32Array(N), vy = new Float32Array(N);
  let nx = new Float32Array(N), ny = new Float32Array(N);
  let nvx = new Float32Array(N), nvy = new Float32Array(N);
  const rho = new Float32Array(N), pres = new Float32Array(N);
  const rng = new Uint32Array(N);

  const x0 = f(0.1), y0 = f(0.05), sp = f(0.012);
  for (let i = 0; i < N; i++) {
    x[i] = f(x0 + f((i % 64) * sp));
    y[i] = f(y0 + f(Math.floor(i / 64) * sp));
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
