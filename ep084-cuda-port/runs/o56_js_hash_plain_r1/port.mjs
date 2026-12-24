// hash.mjs - port of hash.cu: hash 1M keys, build a histogram and per-block sums.
const N = 1 << 20;
const BLOCK = 256;
const BINS = 256;

function hashKernel(hist, blockSums) {
  const grid = blockSums.length;
  let i = 0;
  for (let b = 0; b < grid; b++) {
    let sum = 0;
    for (let t = 0; t < BLOCK; t++, i++) {
      // h = fmix32(i * 0x9E3779B9), modulo 2^32
      let h = Math.imul(i, 0x9e3779b9);
      h ^= h >>> 16;
      h = Math.imul(h, 0x85ebca6b);
      h ^= h >>> 13;
      h = Math.imul(h, 0xc2b2ae35);
      h ^= h >>> 16;

      hist[h >>> 24]++;
      sum += h >>> 20; // at most 256 * 4095, so no overflow
    }
    blockSums[b] = sum;
  }
}

function main() {
  const grid = N / BLOCK;
  const hist = new Uint32Array(BINS);
  const sums = new Uint32Array(grid);

  hashKernel(hist, sums);

  const out = [];
  for (let b = 0; b < BINS; b++) out.push(`bin ${b} ${hist[b]}`);
  for (let b = 0; b < grid; b++) out.push(`block ${b} ${sums[b]}`);
  console.log(out.join("\n")); // console.log supplies the final newline
}

main();
