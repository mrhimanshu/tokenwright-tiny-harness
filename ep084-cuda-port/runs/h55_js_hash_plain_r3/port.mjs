// hash.js - JavaScript port of hash.cu
// Hashes 1M keys with fmix32, builds a 256-bin histogram of the top 8 bits,
// and computes per-block sums of (h >> 20) over blocks of 256 keys.

const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;
const GRID = N / BLOCK;

// 32-bit murmur3 finalizer; all arithmetic wraps modulo 2^32 like CUDA uint32_t.
function fmix32(h) {
  h >>>= 0;
  h ^= h >>> 16;
  h = Math.imul(h, 0x85ebca6b);
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35);
  h ^= h >>> 16;
  return h >>> 0;
}

const hist = new Uint32Array(BINS);
const blockSums = new Uint32Array(GRID);

for (let i = 0; i < N; i++) {
  // (uint32_t)i * 0x9E3779B9u with 32-bit wraparound
  const key = Math.imul(i, 0x9E3779B9) >>> 0;
  const h = fmix32(key);

  // atomicAdd(&hist[h >> 24], 1u)
  hist[h >>> 24] = (hist[h >>> 24] + 1) >>> 0;

  // Block-level reduction of (h >> 20); integer sums are order-independent.
  const blk = (i / BLOCK) | 0;
  blockSums[blk] = (blockSums[blk] + (h >>> 20)) >>> 0;
}

const lines = [];
for (let b = 0; b < BINS; b++) lines.push(`bin ${b} ${hist[b]}`);
for (let b = 0; b < GRID; b++) lines.push(`block ${b} ${blockSums[b]}`);

console.log(lines.join("\n"));
