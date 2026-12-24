// fluid.mjs - JavaScript port of fluid.cu (tiny 2D SPH-style particle fluid).
// All arithmetic is done in IEEE-754 binary32 by rounding every operation with Math.fround.
// Multiply-add pairs that nvcc typically contracts into FMA are computed as a single
// rounding (exact double product + addend, then one fround).

const F = Math.fround;

const N = 2048;
const STEPS = 12;
const H = F(0.04);
const REST = F(3.0);
const STIFF = F(0.002);
const DT = F(0.004);
const GRAV = F(-0.5);
const H2 = F(H * H);
const R_EPS = F(1e-12);
const C_HALF = F(0.5);
const C_0999 = F(0.999);
const C_01 = F(0.1);
const C_65535 = F(65535.0);
const C_2 = F(2.0);
const C_1 = F(1.0);
const C_012 = F(0.012);
const C_005 = F(0.05);
const C_0 = F(0.0);

// Single-rounding fused multiply-add for binary32 operands:
// a*b is exact in double (48 significant bits), so only the final rounding matters.
function fma(a, b, c) {
  return F(a * b + c);
}

// C-style "%.6f" formatting of a float32 value, with exact decimal expansion
// and round-half-to-even on exact ties (matches glibc printf).
function fmt6(x) {
  const neg = x < 0 || Object.is(x, -0);
  const full = Math.abs(x).toFixed(100); // exact for float32 magnitudes here
  const dot = full.indexOf(".");
  const ip = full.slice(0, dot);
  const fp = full.slice(dot + 1);
  let n = BigInt(ip + fp.slice(0, 6));
  const rest = fp.slice(6);
  const d0 = rest.charCodeAt(0) - 48;
  let up = false;
  if (d0 > 5) up = true;
  else if (d0 === 5) {
    up = /[1-9]/.test(rest.slice(1)) || (n % 2n === 1n);
  }
  if (up) n += 1n;
  const s = n.toString().padStart(7, "0");
  return (neg ? "-" : "") + s.slice(0, -6) + "." + s.slice(-6);
}

// density_kernel, executed for every particle i
function densityKernel(x, y, rho, pres) {
  for (let i = 0; i < N; i++) {
    let d = C_0;
    const xi = x[i], yi = y[i];
    for (let j = 0; j < N; j++) {
      const dx = F(xi - x[j]);
      const dy = F(yi - y[j]);
      const t = F(dy * dy);
      const r2 = fma(dx, dx, t);
      if (r2 < H2) {
        const q = F(C_1 - F(r2 / H2));
        const qq = F(q * q);
        d = fma(qq, q, d); // d += q*q*q
      }
    }
    rho[i] = d;
    pres[i] = F(STIFF * F(d - REST));
  }
}

// step_kernel, executed for every particle i; writes to nx/ny/nvx/nvy
function stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy) {
  for (let i = 0; i < N; i++) {
    let ax = C_0;
    let ay = GRAV;
    const xi = x[i], yi = y[i];
    const pi = pres[i];
    for (let j = 0; j < N; j++) {
      if (j === i) continue;
      const dx = F(xi - x[j]);
      const dy = F(yi - y[j]);
      const t = F(dy * dy);
      const r2 = fma(dx, dx, t);
      if (r2 < H2 && r2 > R_EPS) {
        const r = F(Math.sqrt(r2));
        const q = F(C_1 - F(r / H));
        let f = F(C_HALF * F(pi + pres[j]));
        f = F(f * q);
        f = F(f * q);
        f = F(f / rho[j]);
        ax = F(ax + F(F(f * dx) / r));
        ay = F(ay + F(F(f * dy) / r));
      }
    }

    // per-particle xorshift32 random kick
    let s = rng[i] >>> 0;
    s = (s ^ (s << 13)) >>> 0;
    s = (s ^ (s >>> 17)) >>> 0;
    s = (s ^ (s << 5)) >>> 0;
    rng[i] = s;
    const kick = F(F(F(F(s & 0xFFFF) / C_65535) - C_HALF) * C_01);

    let u = fma(F(fma(ax, DT, vx[i])), C_0999, kick);
    let v = F(F(fma(ay, DT, vy[i])) * C_0999);
    let px = fma(u, DT, xi);
    let py = fma(v, DT, yi);

    if (px < C_0) { px = F(-px); u = F(-C_HALF * u); }
    if (px > C_1) { px = F(C_2 - px); u = F(-C_HALF * u); }
    if (py < C_0) { py = F(-py); v = F(-C_HALF * v); }
    if (py > C_1) { py = F(C_2 - py); v = F(-C_HALF * v); }

    nx[i] = px;
    ny[i] = py;
    nvx[i] = u;
    nvy[i] = v;
  }
}

function main() {
  const hx = new Float32Array(N);
  const hy = new Float32Array(N);
  const hvx = new Float32Array(N);
  const hvy = new Float32Array(N);
  const hrng = new Uint32Array(N);

  for (let i = 0; i < N; i++) {
    hx[i] = F(C_01 + F(F(i % 64) * C_012));
    hy[i] = F(C_005 + F(F(Math.floor(i / 64)) * C_012));
    hvx[i] = 0;
    hvy[i] = 0;
    // (uint32)i * 2654435761u + 12345u, computed exactly then wrapped to 32 bits
    hrng[i] = (i * 2654435761 + 12345) % 4294967296;
  }

  let x = new Float32Array(hx), y = new Float32Array(hy);
  let vx = new Float32Array(hvx), vy = new Float32Array(hvy);
  let nx = new Float32Array(N), ny = new Float32Array(N);
  let nvx = new Float32Array(N), nvy = new Float32Array(N);
  const rho = new Float32Array(N), pres = new Float32Array(N);
  const rng = new Uint32Array(hrng);

  for (let s = 0; s < STEPS; s++) {
    densityKernel(x, y, rho, pres);
    stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy);
    let t;
    t = x; x = nx; nx = t;
    t = y; y = ny; ny = t;
    t = vx; vx = nvx; nvx = t;
    t = vy; vy = nvy; nvy = t;
  }

  const lines = [];
  for (let i = 0; i < N; i++) {
    lines.push(`${i} ${fmt6(x[i])} ${fmt6(y[i])}`);
  }
  console.log(lines.join("\n"));
}

main();
