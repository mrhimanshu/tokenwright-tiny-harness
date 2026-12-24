// Port of blur.cu: separable 5-tap Gaussian blur of an RGBA image.
const W = 257;
const HT = 131;
const R = 2;
const WEIGHTS = [1, 4, 6, 4, 1];

const clampi = (v, lo, hi) => (v < lo ? lo : (v > hi ? hi : v));

// Round to nearest, ties to even (matches __float2int_rn).
function roundHalfEven(v) {
  const f = Math.floor(v);
  const d = v - f;
  if (d > 0.5) return f + 1;
  if (d < 0.5) return f;
  return f % 2 === 0 ? f : f + 1;
}

// Input image
const img = new Uint8Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + (x * y) % 17) & 255;
    }
  }
}

// Horizontal pass (all values are exact in binary floating point)
const tmp = new Float32Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      let s = 0;
      for (let t = 0; t < 5; t++) {
        const sx = clampi(x + t - R, 0, W - 1);
        s += WEIGHTS[t] * img[(y * W + sx) * 4 + c];
      }
      tmp[(y * W + x) * 4 + c] = s / 16;
    }
  }
}

// Vertical pass
const res = new Uint8Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      let s = 0;
      for (let t = 0; t < 5; t++) {
        const sy = clampi(y + t - R, 0, HT - 1);
        s += WEIGHTS[t] * tmp[(sy * W + x) * 4 + c];
      }
      res[(y * W + x) * 4 + c] = clampi(roundHalfEven(s / 16), 0, 255);
    }
  }
}

// Output
const lines = [];
for (let y = 0; y < HT; y++) {
  lines.push(res.subarray(y * W * 4, (y + 1) * W * 4).join(" "));
}
console.log(lines.join("\n"));
