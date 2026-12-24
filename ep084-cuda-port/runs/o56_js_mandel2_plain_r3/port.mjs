// mandel.js - Mandelbrot escape counts (deep zoom), port of mandel.cu.
// Every float operation is rounded to float32 with Math.fround, matching
// the CUDA build with -fmad=false.
const W = 320;
const HT = 200;
const MAXIT = 2000;

const fround = Math.fround;
const CX = fround(-0.7436438);
const CY = fround(0.1318259);
const STEP = fround(2.0e-7);

function escapeCount(cx0, cy0) {
  const cx = fround(cx0);
  const cy = fround(cy0);
  let x = fround(0);
  let y = fround(0);
  let it = 0;
  while (it < MAXIT) {
    const x2 = fround(x * x);
    const y2 = fround(y * y);
    if (fround(x2 + y2) > 4) break;
    const xy = fround(x * y);
    y = fround(fround(xy + xy) + cy);
    x = fround(fround(x2 - y2) + cx);
    it++;
  }
  return it;
}

function mandel() {
  const out = new Uint16Array(W * HT);
  for (let py = 0; py < HT; py++) {
    const cy = fround(CY + fround((py - HT / 2) * STEP));
    for (let px = 0; px < W; px++) {
      const cx = fround(CX + fround((px - W / 2) * STEP));
      out[py * W + px] = escapeCount(cx, cy);
    }
  }
  return out;
}

const res = mandel();
const lines = [];
for (let y = 0; y < HT; y++) {
  lines.push(res.subarray(y * W, (y + 1) * W).join(" "));
}
// console.log adds the final newline.
console.log(lines.join("\n"));
