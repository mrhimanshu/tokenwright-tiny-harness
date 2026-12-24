// blur.mjs - separable 5-tap Gaussian blur of an RGBA image (port of blur.cu)
const W = 257;
const HT = 131;
const C = 4;
const R = 2;
const WTS = [1, 4, 6, 4, 1];

const clampi = (v, lo, hi) => (v < lo ? lo : (v > hi ? hi : v));

// Input image, same generator as the CUDA main().
const img = new Uint8Array(W * HT * C);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < C; c++) {
      img[(y * W + x) * C + c] = (x * 7 + y * 13 + c * 31 + ((x * y) % 17)) & 255;
    }
  }
}

// Horizontal pass: integer sum of weights * pixels (16x the float tmp in CUDA; exact).
const hbuf = new Int32Array(W * HT * C);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < C; c++) {
      let s = 0;
      for (let t = 0; t < 5; t++) {
        const sx = clampi(x + t - R, 0, W - 1);
        s += WTS[t] * img[(y * W + sx) * C + c];
      }
      hbuf[(y * W + x) * C + c] = s;
    }
  }
}

// Vertical pass: total N = sum over 5x5 of w*w*pixel, output = round_half_even(N / 256).
const out = new Uint8Array(W * HT * C);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < C; c++) {
      let n = 0;
      for (let t = 0; t < 5; t++) {
        const sy = clampi(y + t - R, 0, HT - 1);
        n += WTS[t] * hbuf[(sy * W + x) * C + c];
      }
      // n >= 0, so >> and & are safe here.
      let q = n >> 8;
      const r = n & 255;
      if (r > 128) q++;
      else if (r === 128 && (q & 1) === 1) q++;
      out[(y * W + x) * C + c] = clampi(q, 0, 255);
    }
  }
}

// Print: one row per image row, W*4 values separated by single spaces.
const lines = [];
for (let y = 0; y < HT; y++) {
  const row = new Array(W * C);
  for (let x = 0; x < W * C; x++) row[x] = out[y * W * C + x];
  lines.push(row.join(" "));
}
console.log(lines.join("\n"));
