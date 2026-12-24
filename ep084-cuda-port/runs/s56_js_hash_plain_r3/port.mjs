// Port of hash.cu: hash 1M keys, build a histogram and per-block sums.
const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;

function fmix32(h) {
  h ^= h >>> 16;
  h = Math.imul(h, 0x85ebca6b);
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35);
  h ^= h >>> 16;
  return h >>> 0;
}

const grid = N / BLOCK;
const hist = new Uint32Array(BINS);
const sums = new Uint32Array(grid);

for (let b = 0; b < grid; b++) {
  let sum = 0;
  for (let t = 0; t < BLOCK; t++) {
    const i = b * BLOCK + t;
    const h = fmix32(Math.imul(i, 0x9e3779b9));
    hist[h >>> 24]++;
    sum += h >>> 20;
  }
  sums[b] = sum;
}

const out = [];
for (let b = 0; b < BINS; b++) out.push(`bin ${b} ${hist[b]}`);
for (let b = 0; b < grid; b++) out.push(`block ${b} ${sums[b]}`);
console.log(out.join("\n"));
