// fluid.mjs - JavaScript port of fluid.cu (float32-exact emulation)
const F = Math.fround;

const N = 2048;
const STEPS = 12;
const H = F(0.04);
const H2 = F(H * H);
const REST = F(3.0);
const STIFF = F(0.002);
const DT = F(0.004);
const GRAV = F(-0.5);
const C_01 = F(0.1);
const C_0999 = F(0.999);
const C_012 = F(0.012);
const C_005 = F(0.05);
const C_HALF = F(0.5);
const C_65535 = F(65535.0);
const C_1E12 = F(1e-12);

// printf("%.6f") emulation: exact decimal, round-half-even on exact value
function fmt6(x) {
  const neg = x < 0 || Object.is(x, -0);
  let a = Math.abs(x);
  if (a === 0) return (neg ? "-" : "") + "0.000000";
  let m = a, e = 0;
  while (!Number.isInteger(m)) { m *= 2; e--; }
  const M = BigInt(m);
  const num = M * 1000000n;
  let q;
  if (e >= 0) {
    q = num << BigInt(e);
  } else {
    const den = 1n << BigInt(-e);
    q = num / den;
    const r = num % den;
    const twice = 2n * r;
    if (twice > den || (twice === den && (q & 1n) === 1n)) q += 1n;
  }
  const s = q.toString().padStart(7, "0");
  return (neg ? "-" : "") + s.slice(0, -6) + "." + s.slice(-6);
}

function densityKernel(x, y, rho, pres) {
  for (let i = 0; i < N; i++) {
    let d = 0;
    const xi = x[i], yi = y[i];
    for (let j = 0; j < N; j++) {
      const dx = F(xi - x[j]);
      const dy = F(yi - y[j]);
      const r2 = F(F(dx * dx) + F(dy * dy));
      if (r2 < H2) {
        const q = F(1 - F(r2 / H2));
        d = F(d + F(F(q * q) * q));
      }
    }
    rho[i] = d;
    pres[i] = F(STIFF * F(d - REST));
  }
}

function stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy) {
  for (let i = 0; i < N; i++) {
    let ax = 0, ay = GRAV;
    const xi = x[i], yi = y[i], pi = pres[i];
    for (let j = 0; j < N; j++) {
      if (j === i) continue;
      const dx = F(xi - x[j]);
      const dy = F(yi - y[j]);
      const r2 = F(F(dx * dx) + F(dy * dy));
      if (r2 < H2 && r2 > C_1E12) {
        const r = F(Math.sqrt(r2));
        const q = F(1 - F(r / H));
        const sum = F(pi + pres[j]);
        // 0.5f * sum * q * q / rho[j]
        let f = F(C_HALF * sum);
        f = F(f * q);
        f = F(f * q);
        f = F(f / rho[j]);
        ax = F(ax + F(F(f * dx) / r));
        ay = F(ay + F(F(f * dy) / r));
      }
    }
    // xorshift32
    let s = rng[i];
    s = (s ^ (s << 13)) >>> 0;
    s = (s ^ (s >>> 17)) >>> 0;
    s = (s ^ (s << 5)) >>> 0;
    rng[i] = s;
    const kick = F(F(F(F((s & 0xFFFF) / 65535) - C_HALF) * C_01));
    void C_65535;

    let u = F(F(F(vx[i] + F(ax * DT)) * C_0999) + kick);
    let v = F(F(F(vy[i] + F(ay * DT)) * C_0999));
    let px = F(xi + F(u * DT));
    let py = F(yi + F(v * DT));
    if (px < 0) { px = F(-px); u = F(-C_HALF * u); }
    if (px > 1) { px = F(F(2) - px); u = F(-C_HALF * u); }
    if (py < 0) { py = F(-py); v = F(-C_HALF * v); }
    if (py > 1) { py = F(F(2) - py); v = F(-C_HALF * v); }
    nx[i] = px; ny[i] = py; nvx[i] = u; nvy[i] = v;
  }
}

function main() {
  const hx = new Float32Array(N), hy = new Float32Array(N);
  const hvx = new Float32Array(N), hvy = new Float32Array(N);
  const hrng = new Uint32Array(N);
  for (let i = 0; i < N; i++) {
    hx[i] = F(F(C_01) + F(F(i % 64) * C_012));
    hy[i] = F(C_005 + F(F(Math.floor(i / 64)) * C_012));
    hvx[i] = 0; hvy[i] = 0;
    hrng[i] = (Math.imul(i, 2654435761 | 0) + 12345) >>> 0;
  }

  let x = Float32Array.from(hx), y = Float32Array.from(hy);
  let vx = Float32Array.from(hvx), vy = Float32Array.from(hvy);
  let nx = new Float32Array(N), ny = new Float32Array(N);
  let nvx = new Float32Array(N), nvy = new Float32Array(N);
  const rho = new Float32Array(N), pres = new Float32Array(N);
  const rng = Uint32Array.from(hrng);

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
