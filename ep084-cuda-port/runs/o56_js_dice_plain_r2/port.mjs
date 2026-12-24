// Port of dice.cu - Monte Carlo dice rolls, one PCG32 generator per "thread".
const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;

// 64-bit LCG multiplier split into 32-bit halves, and the low half into 16-bit limbs.
const MULT = 6364136223846793005n;
const M_LO = Number(MULT & 0xffffffffn) | 0;
const M_HI = Number(MULT >> 32n) | 0;
const M_L0 = M_LO & 0xffff;
const M_L1 = M_LO >>> 16;

const SEED_HI = 0x853c49e6;
const SEED_LO = 0x748fea9b;

// Generator state (64-bit values as int32 halves).
let sHi = 0, sLo = 0, iHi = 0, iLo = 0;

// state = state * MULT + inc (mod 2^64)
function step() {
  const lo = sLo, hi = sHi;
  const a0 = lo & 0xffff, a1 = lo >>> 16;
  const p00 = Math.imul(a0, M_L0);
  const t = (Math.imul(a1, M_L0) + (p00 >>> 16)) | 0;
  const w = (Math.imul(a0, M_L1) + (t & 0xffff)) | 0;
  const carryHi = (Math.imul(a1, M_L1) + (t >>> 16) + (w >>> 16)) | 0;
  const prodLo = Math.imul(lo, M_LO);
  const prodHi = (carryHi + Math.imul(hi, M_LO) + Math.imul(lo, M_HI)) | 0;
  const newLo = (prodLo + iLo) | 0;
  const carry = (newLo >>> 0) < (prodLo >>> 0) ? 1 : 0;
  sLo = newLo;
  sHi = (prodHi + iHi + carry) | 0;
}

function next() {
  const hi = sHi, lo = sLo;
  step();
  const xHi = hi ^ (hi >>> 18);
  const xLo = lo ^ ((lo >>> 18) | (hi << 14));
  const xorshifted = (xLo >>> 27) | (xHi << 5);
  const rot = hi >>> 27;
  return ((xorshifted >>> rot) | (xorshifted << ((-rot) & 31))) >>> 0;
}

function seed(t) {
  // inc = (seq << 1) | 1; seq = t * 2654435761 stays below 2^48, so doubles are exact.
  const inc = t * 2654435761 * 2 + 1;
  iHi = Math.floor(inc / 4294967296) | 0;
  iLo = (inc % 4294967296) | 0;
  sHi = 0;
  sLo = 0;
  step();
  const addLo = (SEED_LO ^ t) | 0;
  const newLo = (sLo + addLo) | 0;
  const carry = (newLo >>> 0) < (addLo >>> 0) ? 1 : 0;
  sLo = newLo;
  sHi = (sHi + SEED_HI + carry) | 0;
  step();
}

function main() {
  const hist = new Uint32Array(SIDES);
  const totals = new Uint32Array(THREADS);

  for (let t = 0; t < THREADS; t++) {
    seed(t);
    let sum = 0;
    for (let k = 0; k < ROLLS; k++) {
      // __umulhi(x, SIDES): the product is below 2^53, so this is exact.
      const face = Math.floor((next() * SIDES) / 4294967296);
      hist[face]++;
      sum += face;
    }
    totals[t] = sum;
  }

  const out = [];
  for (let f = 0; f < SIDES; f++) out.push(`face ${f} ${hist[f]}`);
  for (let t = 0; t < THREADS; t++) out.push(`thread ${t} ${totals[t]}`);
  console.log(out.join("\n"));
}

main();
