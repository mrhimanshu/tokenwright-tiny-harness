// dice.js - Port of the CUDA Monte Carlo dice program (PCG32 per "thread").
// Runs in Node.js (ES module). Prints exactly what the CUDA program prints.

const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;

const MASK64 = (1n << 64n) - 1n;
const MULT = 6364136223846793005n;
const TWO32 = 4294967296;

// pcg32 state: { state: BigInt (u64), inc: BigInt (u64) }

function pcg32Next(r) {
  const old = r.state;
  r.state = (old * MULT + r.inc) & MASK64;

  // xorshifted = (uint32)(((old >> 18) ^ old) >> 27)
  const xs = Number((((old >> 18n) ^ old) >> 27n) & 0xffffffffn) >>> 0;
  // rot = (uint32)(old >> 59)
  const rot = Number(old >> 59n) & 31;

  // (xs >> rot) | (xs << ((-rot) & 31)), as uint32
  return ((xs >>> rot) | (xs << ((-rot) & 31))) >>> 0;
}

function pcg32Seed(r, seed, seq) {
  r.state = 0n;
  r.inc = ((seq << 1n) | 1n) & MASK64;
  pcg32Next(r);
  r.state = (r.state + seed) & MASK64;
  pcg32Next(r);
}

const hist = new Array(SIDES).fill(0);
const totals = new Array(THREADS).fill(0);

for (let t = 0; t < THREADS; t++) {
  const bt = BigInt(t);
  const r = { state: 0n, inc: 0n };
  pcg32Seed(
    r,
    (0x853c49e6748fea9bn ^ bt) & MASK64,
    (bt * 2654435761n) & MASK64
  );

  let sum = 0;
  for (let k = 0; k < ROLLS; k++) {
    const x = pcg32Next(r);
    // __umulhi(x, 100) = (x * 100) >> 32
    const face = Math.floor((x * SIDES) / TWO32);
    hist[face] += 1;
    sum += face;
  }
  totals[t] = sum >>> 0;
}

const lines = [];
for (let f = 0; f < SIDES; f++) {
  lines.push(`face ${f} ${hist[f]}`);
}
for (let t = 0; t < THREADS; t++) {
  lines.push(`thread ${t} ${totals[t]}`);
}
console.log(lines.join("\n"));
