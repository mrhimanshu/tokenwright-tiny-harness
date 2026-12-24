// mandel.mjs - Mandelbrot escape counts (deep zoom), float32-exact port of the CUDA kernel.
// Every arithmetic result is rounded to float32 with Math.fround, matching
// nvcc -O3 -fmad=false (no fused multiply-add).

const W = 320;
const HT = 200;
const MAXIT = 2000;

const f = Math.fround;

const CX = f(-0.7436438);
const CY = f(0.1318259);
const STEP = f(2.0e-7);

const res = new Uint16Array(W * HT);

for (let py = 0; py < HT; py++) {
  for (let px = 0; px < W; px++) {
    // cx = CX + (float)(px - W/2) * STEP, each step rounded to float
    const cx = f(CX + f(f(px - (W / 2)) * STEP));
    const cy = f(CY + f(f(py - (HT / 2)) * STEP));

    let x = 0.0;
    let y = 0.0;
    let it = 0;
    while (it < MAXIT) {
      const x2 = f(x * x);
      const y2 = f(y * y);
      if (f(x2 + y2) > 4.0) break;
      const xy = f(x * y);
      const ny = f(f(xy + xy) + cy);
      const nx = f(f(x2 - y2) + cx);
      y = ny;
      x = nx;
      it++;
    }
    res[py * W + px] = it;
  }
}

const lines = [];
for (let y = 0; y < HT; y++) {
  const row = new Array(W);
  for (let x = 0; x < W; x++) row[x] = String(res[y * W + x]);
  lines.push(row.join(" "));
}

// Each C row is followed by '\n'; console.log adds the final newline.
console.log(lines.join("\n"));
