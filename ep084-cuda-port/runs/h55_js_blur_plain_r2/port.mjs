// blur.mjs - separable 5-tap Gaussian blur of an RGBA image (port of blur.cu)
const W = 257;
const HT = 131;
const R = 2;
const WTS = [1, 4, 6, 4, 1];

function clampi(v, lo, hi) {
  return v < lo ? lo : (v > hi ? hi : v);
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

// Horizontal pass: h = sum_t w[t] * in[row, clamp(x+t-R)]  (tmp = h / 16 in CUDA, kept as integer h here)
const H = new Int32Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      let s = 0;
      for (let t = 0; t < 5; t++) {
        const sx = clampi(x + t - R, 0, W - 1);
        s += WTS[t] * img[(y * W + sx) * 4 + c];
      }
      H[(y * W + x) * 4 + c] = s;
    }
  }
}

// Vertical pass: total = sum_t w[t] * H[clamp(y+t-R), x]; result = round_half_even(total / 256)
const out = new Uint8Array(W * HT * 4);
for (let y = 0; y < HT; y++) {
  for (let x = 0; x < W; x++) {
    for (let c = 0; c < 4; c++) {
      let total = 0;
      for (let t = 0; t < 5; t++) {
        const sy = clampi(y + t - R, 0, HT - 1);
        total += WTS[t] * H[(sy * W + x) * 4 + c];
      }
      // total is a non-negative integer; divide by 256 with round-half-to-even
      let q = total >> 8;
      const r = total & 255;
      if (r > 128 || (r === 128 && (q & 1) === 1)) q++;
      out[(y * W + x) * 4 + c] = clampi(q, 0, 255);
    }
  }
}

// Print: each row's values separated by single spaces, rows separated by newlines.
const lines = [];
for (let y = 0; y < HT; y++) {
  const vals = new Array(W * 4);
  for (let x = 0; x < W * 4; x++) {
    vals[x] = out[y * W * 4 + x];
  }
  lines.push(vals.join(" "));
}
console.log(lines.join("\n"));
