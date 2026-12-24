// Port of hash.cu: hash 1M keys, build a histogram and per-block sums.
const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

function fmix32(h) {
  h ^= h >>> 16;
  h = Math.imul(h, 0x85ebca6b);
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35);
  h ^= h >>> 16;
  return h >>> 0;
}

function hashKernel(hist, blockSums) {
  for (let b = 0; b < GRID; b++) {
    const base = b * BLOCK;
    let sum = 0;
    for (let t = 0; t < BLOCK; t++) {
      const h = fmix32(Math.imul(base + t, 0x9e3779b9));
      hist[h >>> 24]++;
      sum += h >>> 20;
    }
    blockSums[b] = sum;
  }
}

const hist = new Uint32Array(BINS);
const sums = new Uint32Array(GRID);
hashKernel(hist, sums);

const lines = [];
for (let b = 0; b < BINS; b++) lines.push(`bin ${b} ${hist[b]}`);
for (let b = 0; b < GRID; b++) lines.push(`block ${b} ${sums[b]}`);
console.log(lines.join("\n"));
