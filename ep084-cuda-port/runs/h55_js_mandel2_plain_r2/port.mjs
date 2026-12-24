// mandel.mjs - Mandelbrot escape counts (deep zoom), emulating CUDA float32
// arithmetic exactly (no FMA, each op rounded to float32 via Math.fround).

const W = 320;
const HT = 200;
const MAXIT = 2000;
const f = Math.fround;

const CX = f(-0.7436438);
const CY = f(0.1318259);
const STEP = f(2.0e-7);

const res = new Array(W * HT);

for (let py = 0; py < HT; py++) {
  // cy = CY + (float)(py - HT/2) * STEP
  const cy = f(CY + f(f(py - (HT >> 1)) * STEP));
  for (let px = 0; px < W; px++) {
    const cx = f(CX + f(f(px - (W >> 1)) * STEP));
    let x = 0.0, y = 0.0;
    let it = 0;
    while (it < MAXIT) {
      const x2 = f(x * x);
      const y2 = f(y * y);
      if (f(x2 + y2) > 4.0) break;
      const xy = f(x * y);
      y = f(f(xy + xy) + cy);
      x = f(f(x2 - y2) + cx);
      it++;
    }
    res[py * W + px] = it;
  }
}

const lines = [];
for (let y = 0; y < HT; y++) {
  const row = [];
  for (let x = 0; x < W; x++) row.push(res[y * W + x]);
  lines.push(row.join(" "));
}
console.log(lines.join("\n"));
