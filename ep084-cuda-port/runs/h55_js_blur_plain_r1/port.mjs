// blur.mjs - separable 5-tap Gaussian blur of an RGBA image (port of blur.cu).
// The CUDA float math is exact here (integers / 16 and / 256 fit in float32),
// so this integer implementation produces identical output.

const W = 257;
const HT = 131;
const R = 2;
const WT = [1, 4, 6, 4, 1];

function clampi(v, lo, hi) {
  return v < lo ? lo : (v > hi ? hi : v);
}

// Input image, same formula as the CUDA main().
const img = new Uint8Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + ((x * y) % 17)) & 255;
    }
  }
}

// Horizontal pass: Hs = 16 * tmp (exact integer sum of weighted pixels).
const Hs = new Int32Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      let s = 0;
      for (let t = 0; t < 5; t++) {
        const sx = clampi(x + t - R, 0, W - 1);
        s += WT[t] * img[(y * W + sx) * 4 + c];
      }
      Hs[(y * W + x) * 4 + c] = s;
    }
  }
}

// Vertical pass: S = 256 * (output before rounding); round half to even.
const res = new Uint8Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      let S = 0;
      for (let t = 0; t < 5; t++) {
        const sy = clampi(y + t - R, 0, HT - 1);
        S += WT[t] * Hs[(sy * W + x) * 4 + c];
      }
      // S / 256 rounded to nearest, ties to even (matches __float2int_rn)
      let q = Math.floor(S / 256);
      const r = S - q * 256;
      if (r > 128) {
        q++;
      } else if (r === 128 && (q & 1) === 1) {
        q++;
      }
      res[(y * W + x) * 4 + c] = clampi(q, 0, 255);
    }
  }
}

// Output: one row per line, values separated by single spaces.
const rows = [];
for (let y = 0; y < HT; y++) {
  const parts = new Array(W * 4);
  for (let x = 0; x < W * 4; x++) {
    parts[x] = res[y * W * 4 + x];
  }
  rows.push(parts.join(" "));
}
console.log(rows.join("\n"));
