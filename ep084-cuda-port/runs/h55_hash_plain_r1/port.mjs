// hash.mjs - JavaScript port of hash.cu
// Hashes 1M keys with fmix32, builds a 256-bin histogram of the top byte,
// and computes per-block sums of (h >> 20).

const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

// 32-bit unsigned multiply (low 32 bits), matching C uint32_t arithmetic.
function mul32(a, b) {
  return Math.imul(a, b) >>> 0;
}

function fmix32(h) {
  h >>>= 0;
  h ^= h >>> 16; h = mul32(h, 0x85ebca6b);
  h ^= h >>> 13; h = mul32(h, 0xc2b2ae35);
  h ^= h >>> 16;
  return h >>> 0;
}

const hist = new Array(BINS).fill(0);
const sums = new Array(GRID).fill(0);

for (let b = 0; b < GRID; b++) {
  let blockSum = 0;
  for (let t = 0; t < BLOCK; t++) {
    const i = b * BLOCK + t;
    const h = fmix32(mul32(i, 0x9e3779b9));
    hist[h >>> 24] += 1;
    blockSum += h >>> 20;
  }
  sums[b] = blockSum >>> 0;
}

const out = [];
for (let b = 0; b < BINS; b++) out.push(`bin ${b} ${hist[b] >>> 0}`);
for (let b = 0; b < GRID; b++) out.push(`block ${b} ${sums[b]}`);

console.log(out.join("\n"));
