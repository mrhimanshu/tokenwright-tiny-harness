// hash.mjs - JavaScript port of hash.cu
// Hashes 1M keys with fmix32, builds a 256-bin histogram of the top byte,
// and computes per-block sums of (h >>> 20) over blocks of 256 keys.

const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

function fmix32(h) {
  h >>>= 0;
  h ^= h >>> 16;
  h = Math.imul(h, 0x85ebca6b) >>> 0;
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35) >>> 0;
  h ^= h >>> 16;
  return h >>> 0;
}

const hist = new Array(BINS).fill(0);
const sums = new Array(GRID).fill(0);

for (let i = 0; i < N; i++) {
  const key = Math.imul(i, 0x9e3779b9) >>> 0;
  const h = fmix32(key);
  hist[h >>> 24] += 1;
  sums[(i / BLOCK) | 0] += h >>> 20;
}

const out = [];
for (let b = 0; b < BINS; b++) out.push(`bin ${b} ${hist[b] >>> 0}`);
for (let b = 0; b < GRID; b++) out.push(`block ${b} ${sums[b] >>> 0}`);

console.log(out.join("\n"));

export {};
