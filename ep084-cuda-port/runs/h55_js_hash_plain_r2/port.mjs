// hash.js - JavaScript port of hash.cu (no WebGPU, no WebAssembly, no libraries)
// Reproduces: 256-bin histogram of (hash >>> 24) and per-block sums of (hash >>> 20).

const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

// Murmur3 finalizer on 32-bit unsigned values.
function fmix32(h) {
  h ^= h >>> 16;
  h = Math.imul(h, 0x85ebca6b);
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35);
  h ^= h >>> 16;
  return h >>> 0;
}

const hist = new Uint32Array(BINS);
const blockSums = new Uint32Array(GRID);

for (let b = 0; b < GRID; b++) {
  let sum = 0;
  for (let t = 0; t < BLOCK; t++) {
    const i = b * BLOCK + t;
    const h = fmix32(Math.imul(i >>> 0, 0x9E3779B9));
    hist[h >>> 24] += 1;
    sum += h >>> 20;
  }
  blockSums[b] = sum >>> 0;
}

const lines = [];
for (let b = 0; b < BINS; b++) {
  lines.push(`bin ${b} ${hist[b]}`);
}
for (let b = 0; b < GRID; b++) {
  lines.push(`block ${b} ${blockSums[b]}`);
}

console.log(lines.join("\n"));
