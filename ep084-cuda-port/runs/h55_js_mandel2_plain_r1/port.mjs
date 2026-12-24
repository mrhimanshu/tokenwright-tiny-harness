// mandel.mjs - Mandelbrot escape counts (deep zoom), float32-exact port of the CUDA kernel.
// Every float32 operation is emulated with Math.fround, matching nvcc -O3 -fmad=false.

const W = 320;
const HT = 200;
const MAXIT = 2000;

const f = Math.fround;

const CX = f(-0.7436438);
const CY = f(0.1318259);
const STEP = f(2.0e-7);

const lines = [];

for (let py = 0; py < HT; py++) {
  const row = new Array(W);
  for (let px = 0; px < W; px++) {
    // cx = CX + (float)(px - W/2) * STEP
    const cx = f(CX + f((px - W / 2) * STEP));
    // cy = CY + (float)(py - HT/2) * STEP
    const cy = f(CY + f((py - HT / 2) * STEP));

    let x = 0.0;
    let y = 0.0;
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
    row[px] = it;
  }
  lines.push(row.join(" "));
}

console.log(lines.join("\n"));
