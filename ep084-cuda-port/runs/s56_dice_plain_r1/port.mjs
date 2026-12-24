// Port of dice.cu: Monte Carlo dice rolls with a PCG32 generator per "thread".
const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;
const TWO32 = 4294967296;

// PCG multiplier 6364136223846793005 = 0x5851F42D4C957F2D
const MUL_HI = 0x5851f42d;
const MUL_LO = 0x4c957f2d;

// Generator state and increment, as 32-bit halves
let stateHi = 0, stateLo = 0, incHi = 0, incLo = 0;

// High 32 bits of the unsigned 32x32-bit product
function umulhi(a, b) {
  const a0 = a & 0xffff, a1 = a >>> 16;
  const b0 = b & 0xffff, b1 = b >>> 16;
  const p00 = a0 * b0;
  const w1 = a1 * b0 + (p00 >>> 16);
  const w2 = a0 * b1 + (w1 & 0xffff);
  return (a1 * b1 + (w1 >>> 16) + (w2 >>> 16)) >>> 0;
}

function pcg32Next() {
  const hi = stateHi, lo = stateLo;

  // state = old * MUL + inc (mod 2^64)
  const productLo = Math.imul(lo, MUL_LO) >>> 0;
  const productHi =
    (umulhi(lo, MUL_LO) + Math.imul(lo, MUL_HI) + Math.imul(hi, MUL_LO)) >>> 0;
  const sumLo = productLo + incLo;
  stateLo = sumLo >>> 0;
  stateHi = (productHi + incHi + (sumLo >= TWO32 ? 1 : 0)) >>> 0;

  // xorshifted = (uint32)(((old >> 18) ^ old) >> 27)
  const xLo = (((lo >>> 18) | (hi << 14)) ^ lo) >>> 0;
  const xHi = ((hi >>> 18) ^ hi) >>> 0;
  const xorshifted = ((xLo >>> 27) | (xHi << 5)) >>> 0;
  const rot = hi >>> 27; // old >> 59

  return ((xorshifted >>> rot) | (xorshifted << (-rot & 31))) >>> 0;
}

function pcg32Seed(seedHi, seedLo, seq) {
  // seq is below 2^48 here, so 2 * seq + 1 is exact in a double
  const inc = seq * 2 + 1;
  incLo = inc >>> 0;
  incHi = Math.floor(inc / TWO32) >>> 0;

  stateHi = 0;
  stateLo = 0;
  pcg32Next();

  const sumLo = stateLo + seedLo;
  stateLo = sumLo >>> 0;
  stateHi = (stateHi + seedHi + (sumLo >= TWO32 ? 1 : 0)) >>> 0;
  pcg32Next();
}

const hist = new Uint32Array(SIDES);
const totals = new Uint32Array(THREADS);

for (let t = 0; t < THREADS; t++) {
  // seed = 0x853c49e6748fea9b ^ t, seq = t * 2654435761
  pcg32Seed(0x853c49e6, (0x748fea9b ^ t) >>> 0, t * 2654435761);
  let sum = 0;
  for (let k = 0; k < ROLLS; k++) {
    // __umulhi(x, SIDES): exact because x * 100 < 2^53
    const face = Math.floor((pcg32Next() * SIDES) / TWO32);
    hist[face]++;
    sum += face;
  }
  totals[t] = sum;
}

const out = [];
for (let f = 0; f < SIDES; f++) out.push(`face ${f} ${hist[f]}`);
for (let t = 0; t < THREADS; t++) out.push(`thread ${t} ${totals[t]}`);
console.log(out.join("\n"));
