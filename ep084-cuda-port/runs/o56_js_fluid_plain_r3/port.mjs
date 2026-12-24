// Browser/Node port of fluid.cu (plain JavaScript, single-precision exact).
const f = Math.fround;

const N = 2048;
const STEPS = 12;
const H = f(0.04);
const H2 = f(H * H);
const REST = 3;
const STIFF = f(0.002);
const DT = f(0.004);
const GRAV = -0.5;
const DAMP = f(0.999);
const KICK = f(0.1);
const EPS = f(1e-12);
const CUTOFF = 0.00161; // slightly above H*H: cheap conservative rejection

// Correctly rounded single-precision fused multiply-add.
function fma(a, b, c) {
  const p = a * b; // exact in double
  const s = p + c;
  const r = f(s);
  const d = s - r;
  if (d !== 0) {
    const o = s + d;
    if (f(o) === o) {
      // s is exactly halfway between two floats: use the lost error term
      const bb = s - p;
      const err = (p - (s - bb)) + (c - bb);
      if (err > 0) return Math.max(r, o);
      if (err < 0) return Math.min(r, o);
    }
  }
  return r;
}

// Equivalent of printf("%.6f") for the non-negative floats used here.
function fmt6(v) {
  const t = v * 1e6; // exact in double for a float input
  let n = Math.floor(t);
  const frac = t - n;
  if (frac > 0.5 || (frac === 0.5 && n % 2 !== 0)) n++;
  return (n / 1e6).toFixed(6);
}

function main() {
  const x = new Float32Array(N), y = new Float32Array(N);
  const vx = new Float32Array(N), vy = new Float32Array(N);
  const rho = new Float32Array(N), pres = new Float32Array(N);
  const ax = new Float32Array(N), ay = new Float32Array(N);
  const rng = new Int32Array(N);

  const spacing = f(0.012), x0 = f(0.1), y0 = f(0.05);
  for (let i = 0; i < N; i++) {
    x[i] = f(x0 + f((i % 64) * spacing));
    y[i] = f(y0 + f((i >> 6) * spacing));
    rng[i] = (Math.imul(i, 2654435761) + 12345) | 0;
  }

  for (let step = 0; step < STEPS; step++) {
    // Density pass. Each pair is visited once; every particle still
    // receives its contributions in ascending neighbour order.
    const pairI = [], pairJ = [], pairDx = [], pairDy = [], pairR2 = [];
    rho.fill(0);
    for (let i = 0; i < N; i++) {
      const xi = x[i], yi = y[i];
      let d = f(rho[i] + 1); // self contribution (q = 1)
      for (let j = i + 1; j < N; j++) {
        const dx = f(xi - x[j]), dy = f(yi - y[j]);
        if (dx * dx + dy * dy > CUTOFF) continue;
        const r2 = fma(dx, dx, f(dy * dy));
        if (r2 < H2) {
          const q = f(1 - f(r2 / H2));
          const qq = f(q * q);
          d = fma(qq, q, d);
          rho[j] = fma(qq, q, rho[j]);
          if (r2 > EPS) {
            pairI.push(i);
            pairJ.push(j);
            pairDx.push(dx);
            pairDy.push(dy);
            pairR2.push(r2);
          }
        }
      }
      rho[i] = d;
      pres[i] = f(STIFF * f(d - REST));
    }

    // Force pass over the same pairs, in the same order.
    ax.fill(0);
    ay.fill(GRAV);
    const count = pairI.length;
    for (let k = 0; k < count; k++) {
      const i = pairI[k], j = pairJ[k];
      const dx = pairDx[k], dy = pairDy[k];
      const r = f(Math.sqrt(pairR2[k]));
      const q = f(1 - f(r / H));
      const g = f(f(f(0.5 * f(pres[i] + pres[j])) * q) * q);
      const fi = f(g / rho[j]);
      const fj = f(g / rho[i]);
      ax[i] = ax[i] + f(f(fi * dx) / r);
      ay[i] = ay[i] + f(f(fi * dy) / r);
      ax[j] = ax[j] - f(f(fj * dx) / r);
      ay[j] = ay[j] - f(f(fj * dy) / r);
    }

    // Integration.
    for (let i = 0; i < N; i++) {
      let s = rng[i];
      s ^= s << 13;
      s ^= s >>> 17;
      s ^= s << 5;
      rng[i] = s;
      const kick = f(f(f((s & 0xffff) / 65535) - 0.5) * KICK);

      let u = fma(fma(ax[i], DT, vx[i]), DAMP, kick);
      let v = f(fma(ay[i], DT, vy[i]) * DAMP);
      let px = fma(u, DT, x[i]);
      let py = fma(v, DT, y[i]);
      if (px < 0) { px = -px; u = f(-0.5 * u); }
      if (px > 1) { px = f(2 - px); u = f(-0.5 * u); }
      if (py < 0) { py = -py; v = f(-0.5 * v); }
      if (py > 1) { py = f(2 - py); v = f(-0.5 * v); }
      x[i] = px;
      y[i] = py;
      vx[i] = u;
      vy[i] = v;
    }
  }

  const lines = new Array(N);
  for (let i = 0; i < N; i++) {
    lines[i] = i + " " + fmt6(x[i]) + " " + fmt6(y[i]);
  }
  console.log(lines.join("\n"));
}

main();
