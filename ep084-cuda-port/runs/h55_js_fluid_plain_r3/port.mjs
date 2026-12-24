// fluid.js - exact JavaScript port of fluid.cu (tiny 2D SPH-style particle fluid).
// Every float32 operation is emulated with Math.fround, which gives the same
// correctly rounded results as IEEE binary32 for +, -, *, / and sqrt.

const F = Math.fround;

const N = 2048;
const STEPS = 12;
const H = F(0.04);
const REST = F(3.0);
const STIFF = F(0.002);
const DT = F(0.004);
const GRAV = F(-0.5);

const H2 = F(H * H);
const EPS = F(1e-12);
const K0999 = F(0.999);
const K01 = F(0.1);
const K0012 = F(0.012);
const K005 = F(0.05);
const K65535 = F(65535.0);
const HALF = 0.5;

// Format a double like C's printf("%.6f") (exact value, round-half-even on exact ties).
function fmt6(x) {
  let neg = x < 0 || Object.is(x, -0);
  if (neg) x = -x;
  const dv = new DataView(new ArrayBuffer(8));
  dv.setFloat64(0, x);
  const hi = dv.getUint32(0);
  const lo = dv.getUint32(4);
  const bexp = (hi >>> 20) & 0x7ff;
  let mant = (BigInt(hi & 0xfffff) << 32n) | BigInt(lo);
  let e;
  if (bexp === 0) {
    e = -1074;
  } else {
    mant |= 1n << 52n;
    e = bexp - 1075;
  }
  // value = mant * 2^e ; we want round(value * 10^6)
  const num = mant * 1000000n;
  let q, r = 0n, den = 1n;
  if (e >= 0) {
    q = num << BigInt(e);
  } else {
    den = 1n << BigInt(-e);
    q = num / den;
    r = num % den;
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
        const q = F(1.0 - F(r2 / H2));
        d = F(d + F(F(q * q) * q));
      }
    }
    rho[i] = d;
    pres[i] = F(STIFF * F(d - REST));
  }
}

function stepKernel(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy) {
  for (let i = 0; i < N; i++) {
    let ax = 0;
    let ay = GRAV;
    const xi = x[i], yi = y[i], pi = pres[i];
    for (let j = 0; j < N; j++) {
      if (j === i) continue;
      const dx = F(xi - x[j]);
      const dy = F(yi - y[j]);
      const r2 = F(F(dx * dx) + F(dy * dy));
      if (r2 < H2 && r2 > EPS) {
        const r = F(Math.sqrt(r2));
        const q = F(1.0 - F(r / H));
        let t = F(pi + pres[j]);
        t = F(HALF * t);
        t = F(t * q);
        t = F(t * q);
        const f = F(t / rho[j]);
        ax = F(ax + F(F(f * dx) / r));
        ay = F(ay + F(F(f * dy) / r));
      }
    }

    // per-particle random kick (xorshift32)
    let s = rng[i];
    s = (s ^ (s << 13)) >>> 0;
    s = (s ^ (s >>> 17)) >>> 0;
    s = (s ^ (s << 5)) >>> 0;
    rng[i] = s;
    const kick = F(F(F(F(s & 0xffff) / K65535) - HALF) * K01);

    let u = F(F(F(vx[i] + F(ax * DT)) * K0999) + kick);
    let v = F(F(vy[i] + F(ay * DT)) * K0999);
    let px = F(x[i] + F(u * DT));
    let py = F(y[i] + F(v * DT));

    if (px < 0) { px = F(-px); u = F(-HALF * u); }
    if (px > 1) { px = F(2.0 - px); u = F(-HALF * u); }
    if (py < 0) { py = F(-py); v = F(-HALF * v); }
    if (py > 1) { py = F(2.0 - py); v = F(-HALF * v); }

    nx[i] = px; ny[i] = py; nvx[i] = u; nvy[i] = v;
  }
}

function main() {
  const hx = new Float32Array(N), hy = new Float32Array(N);
  const hvx = new Float32Array(N), hvy = new Float32Array(N);
  const hrng = new Uint32Array(N);
  for (let i = 0; i < N; i++) {
    hx[i] = F(K005 * 0 + F(0.1) + F(F(i % 64) * K0012));
    hy[i] = F(K005 + F(F(Math.floor(i / 64)) * K0012));
    hvx[i] = 0;
    hvy[i] = 0;
    hrng[i] = (Math.imul(i, 2654435761) + 12345) >>> 0;
  }

  let x = hx, y = hy, vx = hvx, vy = hvy;
  let nx = new Float32Array(N), ny = new Float32Array(N);
  let nvx = new Float32Array(N), nvy = new Float32Array(N);
  const rho = new Float32Array(N), pres = new Float32Array(N);
  const rng = hrng;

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
