// dice.mjs - Port of the CUDA Monte Carlo dice program (PCG32 per "thread").
// Pure JavaScript: BigInt for 64-bit PCG state, 32-bit unsigned math for output.

const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;

const MASK64 = (1n << 64n) - 1n;
const PCG_MULT = 6364136223846793005n;
const TWO32 = 4294967296;

// pcg32 state: { state: BigInt, inc: BigInt }
function pcg32Next(r) {
  const old = r.state;
  r.state = (old * PCG_MULT + r.inc) & MASK64;

  // xorshifted = (uint32_t)(((old >> 18) ^ old) >> 27)
  const xorshifted = Number((((old >> 18n) ^ old) >> 27n) & 0xffffffffn);
  // rot = (uint32_t)(old >> 59)
  const rot = Number(old >> 59n);

  // (xorshifted >> rot) | (xorshifted << ((-rot) & 31)), all in uint32
  const k = (-rot) & 31;
  return ((xorshifted >>> rot) | (xorshifted << k)) >>> 0;
}

function pcg32Seed(r, seedVal, seq) {
  r.state = 0n;
  r.inc = ((seq << 1n) | 1n) & MASK64;
  pcg32Next(r);
  r.state = (r.state + seedVal) & MASK64;
  pcg32Next(r);
}

function main() {
  const hist = new Array(SIDES).fill(0);
  const totals = new Array(THREADS).fill(0);

  for (let t = 0; t < THREADS; t++) {
    const r = { state: 0n, inc: 0n };
    const seedVal = (0x853c49e6748fea9bn ^ BigInt(t)) & MASK64;
    const seq = (BigInt(t) * 2654435761n) & MASK64;
    pcg32Seed(r, seedVal, seq);

    let sum = 0;
    for (let k = 0; k < ROLLS; k++) {
      // __umulhi(x, 100) = (x * 100) >> 32
      const face = Math.floor((pcg32Next(r) * SIDES) / TWO32);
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
    lines.push(`thread ${t} ${totals[t] >>> 0}`);
  }

  console.log(lines.join("\n"));
}

main();
