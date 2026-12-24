// Port of fluid.cu to plain JavaScript (float32 semantics, FMA contraction emulated).
const fr = Math.fround;

const N = 2048;
const STEPS = 12;
const H = fr(0.04);
const H2 = fr(H * H);
const H2_LOOSE = H2 * 1.001; // cheap double-precision prefilter
const REST = 3;
const STIFF = fr(0.002);
const DT = fr(0.004);
const GRAV = -0.5;
const DAMP = fr(0.999);
const KICK = fr(0.1);
const EPS = fr(1e-12);

// Correctly rounded float32 fused multiply-add (a, b, c are float32 values).
function fma(a, b, c) {
  const p = a * b; // exact in double
  const s = p + c;
  const r = fr(s);
  const d = s - r;
  if (d !== 0) {
    const o = s + d;
    if (fr(o) === o) {
      // s sits exactly halfway between two floats: use the residual to decide
      const bb = s - p;
      const e = (p - (s - bb)) + (c - bb);
      if (e > 0) return Math.max(r, o);
      if (e < 0) return Math.min(r, o);
    }
  }
  return r;
}

// Neighbour lists, built in the density pass and reused in the step pass.
const nbStart = new Int32Array(N + 1);
let nbIdx = new Int32Array(N * 64);
let nbR2 = new Float32Array(N * 64);

function densityPass(x, y, rho, pres) {
  let cnt = 0;
  for (let i = 0; i < N; i++) {
    nbStart[i] = cnt;
    if (cnt + N > nbIdx.length) {
      const size = nbIdx.length * 2 + N;
      const a = new Int32Array(size);
      a.set(nbIdx);
      nbIdx = a;
      const b = new Float32Array(size);
      b.set(nbR2);
      nbR2 = b;
    }
    const xi = x[i], yi = y[i];
    let d = 0;
    for (let j = 0; j < N; j++) {
      const ex = xi - x[j], ey = yi - y[j];
      if (ex * ex + ey * ey < H2_LOOSE) {
        const dx = fr(ex), dy = fr(ey);
        const r2 = fma(dx, dx, fr(dy * dy));
        if (r2 < H2) {
          const q = fr(1 - fr(r2 / H2));
          d = fma(fr(q * q), q, d);
          nbIdx[cnt] = j;
          nbR2[cnt] = r2;
          cnt++;
        }
      }
    }
    rho[i] = d;
    pres[i] = fr(STIFF * fr(d - REST));
  }
  nbStart[N] = cnt;
}

function stepPass(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy) {
  for (let i = 0; i < N; i++) {
    const xi = x[i], yi = y[i], pi = pres[i];
    let ax = 0, ay = GRAV;
    const end = nbStart[i + 1];
    for (let k = nbStart[i]; k < end; k++) {
      const j = nbIdx[k];
      if (j === i) continue;
      const r2 = nbR2[k];
      if (r2 > EPS) {
        const dx = fr(xi - x[j]), dy = fr(yi - y[j]);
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
    let s = rng[i] | 0;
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

// printf("%.6f"): same as toFixed(6) except exact ties go to even.
function fmt6(v) {
  const t = v * 128;
  if (Number.isInteger(t) && t % 2 !== 0) {
    let n = Math.floor(v * 1e6);
    if (n % 2 !== 0) n++;
    return (n / 1e6).toFixed(6);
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
    y[i] = fr(Y0 + fr((i >> 6) * SP));
    rng[i] = (Math.imul(i, 2654435761) + 12345) >>> 0;
  }

  for (let s = 0; s < STEPS; s++) {
    densityPass(x, y, rho, pres);
    stepPass(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy);
    let t;
    t = x; x = nx; nx = t;
    t = y; y = ny; ny = t;
    t = vx; vx = nvx; nvx = t;
    t = vy; vy = nvy; nvy = t;
  }

  const out = new Array(N);
  for (let i = 0; i < N; i++) {
    out[i] = i + " " + fmt6(x[i]) + " " + fmt6(y[i]);
  }
  console.log(out.join("\n"));
}

main();
