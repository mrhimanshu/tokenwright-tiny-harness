// mandel.mjs - Mandelbrot escape counts (deep zoom), float32-exact port of mandel.cu.
// Every float operation is rounded to float32 with Math.fround, matching CUDA
// with -fmad=false (no fused multiply-add contraction).
// run: node mandel.mjs

const W = 320;
const HT = 200;
const MAXIT = 2000;

const f = Math.fround;

const CX = f(-0.7436438);
const CY = f(0.1318259);
const STEP = f(2.0e-7);
const FOUR = f(4.0);

const rows = [];
for (let py = 0; py < HT; py++) {
  const cols = new Array(W);
  for (let px = 0; px < W; px++) {
    // cx = CX + (float)(px - W/2) * STEP, each step rounded to float32
    const cx = f(CX + f(f(px - (W >> 1)) * STEP));
    const cy = f(CY + f(f(py - (HT >> 1)) * STEP));

    let x = 0.0, y = 0.0;
    let it = 0;
    while (it < MAXIT) {
      const x2 = f(x * x);
      const y2 = f(y * y);
      if (f(x2 + y2) > FOUR) break;
      const xy = f(x * y);
      y = f(f(xy + xy) + cy);
      x = f(f(x2 - y2) + cx);
      it++;
    }
    cols[px] = it;
  }
  rows.push(cols.join(" "));
}

console.log(rows.join("\n"));
