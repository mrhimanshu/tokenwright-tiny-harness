const N = 2048;
const STEPS = 12;
const fr = Math.fround;

const H = fr(0.04);
const REST = fr(3.0);
const STIFF = fr(0.002);
const DT = fr(0.004);
const GRAV = fr(-0.5);
const H2 = fr(H * H);
const EPS = fr(1e-12);
const DAMP = fr(0.999);
const TENTH = fr(0.1);
const REJECT = H2 * 1.001;

// Correctly rounded float32 fma(a, b, c) for float32 inputs.
const f64 = new Float64Array(1);
const u32 = new Uint32Array(f64.buffer); // little-endian: [low, high]

function fma(a, b, c) {
  const p = a * b; // exact in double
  const s = p + c;
  const bb = s - p;
  const err = (p - (s - bb)) + (c - bb);
  if (err !== 0) {
    // round-to-odd, so that the final fround does not double-round
    f64[0] = s;
    if ((u32[0] & 1) === 0) {
      if ((err > 0) === (s > 0)) {
        u32[0] += 1;
      } else {
        if (u32[0] === 0) u32[1] -= 1;
        u32[0] -= 1;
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
      if (dx * dx + dy * dy > REJECT) continue;
      const r2 = fma(dx, dx, fr(dy * dy));
      if (r2 < H2) {
        const q = fr(1 - fr(r2 / H2));
        d = fma(fr(q * q), q, d);
      }
    }
    rho[i] = d;
    pres[i] = STIFF * fr(d - REST); // Float32Array store rounds
  }
}

function stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy) {
  for (let i = 0; i < N; i++) {
    const xi = x[i], yi = y[i], pi = pres[i];
    let ax = 0, ay = GRAV;
    for (let j = 0; j < N; j++) {
      if (j === i) continue;
      const dx = fr(xi - x[j]), dy = fr(yi - y[j]);
      if (dx * dx + dy * dy > REJECT) continue;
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

    let s = rng[i];
    s = (s ^ (s << 13)) >>> 0;
    s = (s ^ (s >>> 17)) >>> 0;
    s = (s ^ (s << 5)) >>> 0;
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
  const t = Math.abs(v) * 1e6; // exact for float32 values in this range
  const fl = Math.floor(t);
  if (t - fl === 0.5) {
    const n = fl % 2 === 0 ? fl : fl + 1;
    const sign = v < 0 ? "-" : "";
    return sign + Math.floor(n / 1e6) + "." + String(n % 1e6).padStart(6, "0");
  }
  const out = v.toFixed(6);
  return Object.is(v, -0) ? "-" + out : out;
}

function main() {
  const F = () => new Float32Array(N);
  let x = F(), y = F(), vx = F(), vy = F();
  let nx = F(), ny = F(), nvx = F(), nvy = F();
  const rho = F(), pres = F();
  const rng = new Uint32Array(N);

  const X0 = fr(0.1), Y0 = fr(0.05), SP = fr(0.012);
  for (let i = 0; i < N; i++) {
    // Host code: no fma contraction (typical x86-64 build)
    x[i] = X0 + fr((i % 64) * SP);
    y[i] = Y0 + fr(Math.floor(i / 64) * SP);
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

  const lines = [];
  for (let i = 0; i < N; i++) lines.push(`${i} ${fmt(x[i])} ${fmt(y[i])}`);
  console.log(lines.join("\n"));
}

main();
