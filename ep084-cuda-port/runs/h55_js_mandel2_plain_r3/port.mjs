// mandel.mjs - Mandelbrot escape counts (deep zoom), float32-exact port of mandel.cu
// Run with: node mandel.mjs

const W = 320;
const HT = 200;
const MAXIT = 2000;

// float32 constants (CUDA float literals)
const f = Math.fround;
const CX = f(-0.7436438);
const CY = f(0.1318259);
const STEP = f(2.0e-7);

// Each arithmetic result is rounded to float32, mirroring CUDA float ops
// with -fmad=false (no fused multiply-add).
function mandelPixel(px, py) {
    // cx = CX + (float)(px - W/2) * STEP
    const cx = f(CX + f(f(px - (W / 2 | 0)) * STEP));
    // cy = CY + (float)(py - HT/2) * STEP
    const cy = f(CY + f(f(py - (HT / 2 | 0)) * STEP));

    let x = 0.0, y = 0.0;
    let it = 0;
    while (it < MAXIT) {
        const x2 = f(x * x);
        const y2 = f(y * y);
        if (f(x2 + y2) > 4.0) break;
        const xy = f(x * y);
        // y = xy + xy + cy
        y = f(f(xy + xy) + cy);
        // x = x2 - y2 + cx
        x = f(f(x2 - y2) + cx);
        it++;
    }
    return it;
}

const rows = [];
for (let py = 0; py < HT; py++) {
    const row = new Array(W);
    for (let px = 0; px < W; px++) {
        row[px] = mandelPixel(px, py);
    }
    rows.push(row.join(" "));
}

console.log(rows.join("\n"));
