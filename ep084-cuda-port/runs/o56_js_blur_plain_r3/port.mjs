// blur.mjs - separable 5-tap Gaussian blur of an RGBA image (port of blur.cu).
const W = 257;
const HT = 131;
const R = 2;
const WEIGHTS = [1, 4, 6, 4, 1];

function clampi(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

// Horizontal pass: stores the weighted sum without dividing (scale 16).
function blurH(src, tmp) {
  for (let y = 0; y < HT; y++) {
    for (let x = 0; x < W; x++) {
      for (let c = 0; c < 4; c++) {
        let s = 0;
        for (let t = 0; t < 5; t++) {
          const sx = clampi(x + t - R, 0, W - 1);
          s += WEIGHTS[t] * src[(y * W + sx) * 4 + c];
        }
        tmp[(y * W + x) * 4 + c] = s;
      }
    }
  }
}

// Vertical pass: the sum has scale 256; round to nearest, ties to even.
function blurV(tmp, out) {
  for (let y = 0; y < HT; y++) {
    for (let x = 0; x < W; x++) {
      for (let c = 0; c < 4; c++) {
        let s = 0;
        for (let t = 0; t < 5; t++) {
          const sy = clampi(y + t - R, 0, HT - 1);
          s += WEIGHTS[t] * tmp[(sy * W + x) * 4 + c];
        }
        let q = s >> 8;
        const r = s & 255;
        if (r > 128 || (r === 128 && (q & 1) === 1)) q++;
        out[(y * W + x) * 4 + c] = clampi(q, 0, 255);
      }
    }
  }
}

function main() {
  const img = new Uint8Array(W * HT * 4);
  const tmp = new Int32Array(W * HT * 4);
  const res = new Uint8Array(W * HT * 4);

  for (let y = 0; y < HT; y++) {
    for (let x = 0; x < W; x++) {
      for (let c = 0; c < 4; c++) {
        img[(y * W + x) * 4 + c] =
          (x * 7 + y * 13 + c * 31 + ((x * y) % 17)) & 255;
      }
    }
  }

  blurH(img, tmp);
  blurV(tmp, res);

  const lines = [];
  for (let y = 0; y < HT; y++) {
    lines.push(res.subarray(y * W * 4, (y + 1) * W * 4).join(" "));
  }
  // console.log supplies the final newline.
  console.log(lines.join("\n"));
}

main();
