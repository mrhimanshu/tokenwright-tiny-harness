// Mandelbrot escape counts (deep zoom): JavaScript port of the CUDA program.
// Every float operation is rounded with Math.fround to match IEEE single precision
// with no fused multiply-add (-fmad=false).
const f = Math.fround;

const W = 320;
const HT = 200;
const MAXIT = 2000;
const CX = f(-0.7436438);
const CY = f(0.1318259);
const STEP = f(2.0e-7);

function escapeCount(px, py) {
  const cx = f(CX + f(f(px - W / 2) * STEP));
  const cy = f(CY + f(f(py - HT / 2) * STEP));
  let x = 0;
  let y = 0;
  let it = 0;
  while (it < MAXIT) {
    const x2 = f(x * x);
    const y2 = f(y * y);
    if (f(x2 + y2) > 4) break;
    const xy = f(x * y);
    y = f(f(xy + xy) + cy);
    x = f(f(x2 - y2) + cx);
    it++;
  }
  return it;
}

const rows = [];
for (let py = 0; py < HT; py++) {
  const row = new Array(W);
  for (let px = 0; px < W; px++) {
    row[px] = escapeCount(px, py);
  }
  rows.push(row.join(" "));
}

// console.log supplies the final newline.
console.log(rows.join("\n"));
