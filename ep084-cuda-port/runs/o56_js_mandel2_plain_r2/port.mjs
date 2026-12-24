// Mandelbrot escape counts (deep zoom), port of mandel.cu.
// All arithmetic is rounded to float32 after each operation (no FMA).
const W = 320;
const HT = 200;
const MAXIT = 2000;

const f = Math.fround;
const CX = f(-0.7436438);
const CY = f(0.1318259);
const STEP = f(2.0e-7);

function escapeCount(cx0, cy0) {
  const cx = f(cx0);
  const cy = f(cy0);
  let x = f(0);
  let y = f(0);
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

function mandel() {
  const out = new Uint16Array(W * HT);
  for (let py = 0; py < HT; py++) {
    const cy = f(CY + f(f(py - HT / 2) * STEP));
    for (let px = 0; px < W; px++) {
      const cx = f(CX + f(f(px - W / 2) * STEP));
      out[py * W + px] = escapeCount(cx, cy);
    }
  }
  return out;
}

const res = mandel();
const lines = new Array(HT);
for (let y = 0; y < HT; y++) {
  lines[y] = res.subarray(y * W, (y + 1) * W).join(" ");
}
// console.log adds the final newline.
console.log(lines.join("\n"));
