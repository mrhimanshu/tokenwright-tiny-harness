// blur.mjs - separable 5-tap Gaussian blur of an RGBA image (port of blur.cu)
const W = 257;
const HT = 131;
const R = 2;
const WEIGHTS = [1, 4, 6, 4, 1];

function clampi(v, lo, hi) {
  return v < lo ? lo : (v > hi ? hi : v);
}

// Round-half-to-even of S/256 for non-negative integer S (matches __float2int_rn).
function roundDiv256HalfEven(S) {
  let q = Math.floor(S / 256);
  const r = S - q * 256;
  if (r > 128 || (r === 128 && (q & 1) === 1)) q++;
  return q;
}

// Build input image exactly as the CUDA host code does.
const img = new Uint8Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      img[(y * W + x) * 4 + c] = (x * 7 + y * 13 + c * 31 + ((x * y) % 17)) & 255;
    }
  }
}

// Horizontal pass: integer sums of weights * pixels (CUDA stores this / 16 exactly).
const hsum = new Int32Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      let acc = 0;
      for (let t = 0; t < 5; t++) {
        const sx = clampi(x + t - R, 0, W - 1);
        acc += WEIGHTS[t] * img[(y * W + sx) * 4 + c];
      }
      hsum[(y * W + x) * 4 + c] = acc;
    }
  }
}

// Vertical pass: S = sum w * tmp*16 ; final value = round_half_even(S / 256), clamped.
const out = new Uint8Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      let S = 0;
      for (let t = 0; t < 5; t++) {
        const sy = clampi(y + t - R, 0, HT - 1);
        S += WEIGHTS[t] * hsum[(sy * W + x) * 4 + c];
      }
      const v = roundDiv256HalfEven(S);
      out[(y * W + x) * 4 + c] = clampi(v, 0, 255);
    }
  }
}

// Print: each row of W*4 values separated by single spaces.
const lines = [];
for (let y = 0; y < HT; y++) {
  const row = new Array(W * 4);
  for (let x = 0; x < W * 4; x++) {
    row[x] = out[y * W * 4 + x];
  }
  lines.push(row.join(" "));
}
console.log(lines.join("\n") + "\n");
