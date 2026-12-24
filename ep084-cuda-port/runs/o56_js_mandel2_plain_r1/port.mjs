// Mandelbrot escape counts (deep zoom), port of mandel.cu to plain JavaScript.
// All arithmetic is rounded to float32 after each operation, matching
// the CUDA build with -fmad=false (no fused multiply-add).

const f = Math.fround;

const W = 320;
const HT = 200;
const MAXIT = 2000;
const CX = f(-0.7436438);
const CY = f(0.1318259);
const STEP = f(2.0e-7);

function escapeCount(cxIn, cyIn) {
  const fround = Math.fround;
  const cx = fround(cxIn);
  const cy = fround(cyIn);
  const four = fround(4);
  let x = fround(0);
  let y = fround(0);
  let it = 0;
  while (it < MAXIT) {
    const x2 = fround(x * x);
    const y2 = fround(y * y);
    if (fround(x2 + y2) > four) break;
    const xy = fround(x * y);
    y = fround(fround(xy + xy) + cy);
    x = fround(fround(x2 - y2) + cx);
    it = (it + 1) | 0;
  }
  return it;
}

function main() {
  const res = new Uint16Array(W * HT);
  for (let py = 0; py < HT; py++) {
    const cy = f(CY + f(f(py - HT / 2) * STEP));
    for (let px = 0; px < W; px++) {
      const cx = f(CX + f(f(px - W / 2) * STEP));
      res[py * W + px] = escapeCount(cx, cy);
    }
  }

  const lines = new Array(HT);
  for (let y = 0; y < HT; y++) {
    lines[y] = res.subarray(y * W, (y + 1) * W).join(" ");
  }
  // console.log supplies the final newline.
  console.log(lines.join("\n"));
}

main();
