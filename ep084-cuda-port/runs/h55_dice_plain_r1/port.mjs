// dice.js - Port of the CUDA Monte Carlo dice program (PCG32 per "thread").
// Runs in Node.js or a browser ES module context. No libraries, no WebGPU/WASM.

const THREADS = 1 << 16;   // 65536
const ROLLS = 64;
const SIDES = 100;

const PCG_MULT = 6364136223846793005n;
const MASK64 = (1n << 64n) - 1n;
const MASK32 = 0xFFFFFFFFn;

// State object mirrors struct pcg32 { uint64_t state, inc; }
function pcg32Next(r) {
  const old = r.state;
  r.state = (old * PCG_MULT + r.inc) & MASK64;

  // xorshifted = (uint32)(((old >> 18) ^ old) >> 27)
  const xs = Number((((old >> 18n) ^ old) >> 27n) & MASK32);
  // rot = (uint32)(old >> 59)
  const rot = Number(old >> 59n);

  // (xorshifted >> rot) | (xorshifted << ((-rot) & 31)), as uint32
  return ((xs >>> rot) | (xs << ((32 - rot) & 31))) >>> 0;
}

function pcg32Seed(r, seed, seq) {
  r.state = 0n;
  r.inc = ((seq << 1n) | 1n) & MASK64;
  pcg32Next(r);
  r.state = (r.state + seed) & MASK64;
  pcg32Next(r);
}

function main() {
  const hist = new Array(SIDES).fill(0);
  const totals = new Array(THREADS).fill(0);

  for (let t = 0; t < THREADS; t++) {
    const bt = BigInt(t);
    const r = { state: 0n, inc: 0n };
    const seed = 0x853c49e6748fea9bn ^ bt;
    const seq = (bt * 2654435761n) & MASK64;
    pcg32Seed(r, seed, seq);

    let sum = 0;
    for (let k = 0; k < ROLLS; k++) {
      // __umulhi(x, 100) = floor(x * 100 / 2^32); exact in doubles since x*100 < 2^39
      const x = pcg32Next(r);
      const face = Math.floor((x * SIDES) / 4294967296);
      hist[face] += 1;
      sum += face;
    }
    totals[t] = sum >>> 0;
  }

  const lines = [];
  for (let f = 0; f < SIDES; f++) {
    lines.push(`face ${f} ${hist[f] >>> 0}`);
  }
  for (let t = 0; t < THREADS; t++) {
    lines.push(`thread ${t} ${totals[t]}`);
  }

  console.log(lines.join("\n"));
}

main();
