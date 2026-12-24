// Port of dice.cu: Monte Carlo dice rolls with a PCG32 generator per "thread".
const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;

// PCG multiplier 6364136223846793005 = 0x5851F42D4C957F2D
const MUL_HI = 0x5851f42d;
const MUL_LO = 0x4c957f2d;

// High 32 bits of the unsigned 32x32 -> 64 bit product.
function umulhi32(a, b) {
  const ah = a >>> 16, al = a & 0xffff;
  const bh = b >>> 16, bl = b & 0xffff;
  const ll = al * bl;
  const lh = al * bh;
  const hl = ah * bl;
  const hh = ah * bh;
  const mid = (ll >>> 16) + (lh & 0xffff) + (hl & 0xffff);
  return (hh + (lh >>> 16) + (hl >>> 16) + (mid >>> 16)) >>> 0;
}

// Generator state, stored as unsigned 32-bit halves.
let stateHi = 0, stateLo = 0, incHi = 0, incLo = 0;

function pcg32Next() {
  const oldHi = stateHi, oldLo = stateLo;

  // state = old * MUL + inc (mod 2^64)
  const prodLo = Math.imul(oldLo, MUL_LO) >>> 0;
  const prodHi = (umulhi32(oldLo, MUL_LO) +
                  Math.imul(oldLo, MUL_HI) +
                  Math.imul(oldHi, MUL_LO)) >>> 0;
  const sumLo = prodLo + incLo;
  stateLo = sumLo >>> 0;
  stateHi = (prodHi + incHi + (sumLo > 0xffffffff ? 1 : 0)) >>> 0;

  // xorshifted = (uint32_t)(((old >> 18) ^ old) >> 27)
  const xLo = (((oldLo >>> 18) | (oldHi << 14)) ^ oldLo) >>> 0;
  const xHi = ((oldHi >>> 18) ^ oldHi) >>> 0;
  const xorshifted = ((xLo >>> 27) | (xHi << 5)) >>> 0;

  const rot = oldHi >>> 27;
  return ((xorshifted >>> rot) | (xorshifted << ((-rot) & 31))) >>> 0;
}

function pcg32Seed(seedHi, seedLo, seq) {
  stateHi = 0;
  stateLo = 0;
  // inc = (seq << 1) | 1; seq < 2^48, so this is exact in a double.
  const inc = seq * 2 + 1;
  incLo = inc >>> 0;
  incHi = Math.floor(inc / 4294967296) >>> 0;
  pcg32Next();
  const sumLo = stateLo + seedLo;
  stateLo = sumLo >>> 0;
  stateHi = (stateHi + seedHi + (sumLo > 0xffffffff ? 1 : 0)) >>> 0;
  pcg32Next();
}

const hist = new Uint32Array(SIDES);
const totals = new Uint32Array(THREADS);

for (let t = 0; t < THREADS; t++) {
  // seed = 0x853c49e6748fea9b ^ t, seq = t * 2654435761
  pcg32Seed(0x853c49e6, (0x748fea9b ^ t) >>> 0, t * 2654435761);
  let sum = 0;
  for (let k = 0; k < ROLLS; k++) {
    // __umulhi(x, SIDES): x * 100 < 2^39, so this is exact.
    const face = Math.floor((pcg32Next() * SIDES) / 4294967296);
    hist[face]++;
    sum += face;
  }
  totals[t] = sum;
}

const out = [];
for (let f = 0; f < SIDES; f++) out.push(`face ${f} ${hist[f]}`);
for (let t = 0; t < THREADS; t++) out.push(`thread ${t} ${totals[t]}`);
console.log(out.join("\n"));
