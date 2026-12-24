const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;
const TWO32 = 4294967296;

// PCG32 multiplier 6364136223846793005 = 0x5851F42D4C957F2D
const MUL_HI = 0x5851f42d;
const MUL_LO = 0x4c957f2d;

// Generator state and increment, each as two unsigned 32-bit halves
let stateHi = 0;
let stateLo = 0;
let incHi = 0;
let incLo = 0;

// High 32 bits of the unsigned 32x32-bit product
function mulHi32(a, b) {
  const a0 = a & 0xffff;
  const a1 = a >>> 16;
  const b0 = b & 0xffff;
  const b1 = b >>> 16;
  const t = a0 * b0;
  const w1 = a1 * b0 + (t >>> 16);
  const w2 = a0 * b1 + (w1 & 0xffff);
  return (a1 * b1 + Math.floor(w1 / 65536) + Math.floor(w2 / 65536)) >>> 0;
}

function pcg32Next() {
  const oh = stateHi;
  const ol = stateLo;

  // state = old * MUL + inc (mod 2^64)
  const prodLo = Math.imul(ol, MUL_LO) >>> 0;
  const prodHi = (mulHi32(ol, MUL_LO) + Math.imul(ol, MUL_HI) + Math.imul(oh, MUL_LO)) >>> 0;
  const sumLo = prodLo + incLo;
  stateLo = sumLo >>> 0;
  stateHi = (prodHi + incHi + (sumLo >= TWO32 ? 1 : 0)) >>> 0;

  // xorshifted = (uint32)(((old >> 18) ^ old) >> 27)
  const yl = (((ol >>> 18) | (oh << 14)) ^ ol) >>> 0;
  const yh = ((oh >>> 18) ^ oh) >>> 0;
  const xorshifted = ((yl >>> 27) | (yh << 5)) >>> 0;
  const rot = oh >>> 27;
  return ((xorshifted >>> rot) | (xorshifted << (-rot & 31))) >>> 0;
}

function pcg32Seed(seedHi, seedLo, seq) {
  stateHi = 0;
  stateLo = 0;
  const inc = seq * 2 + 1; // exact: well below 2^53 for all thread ids
  incLo = inc % TWO32 >>> 0;
  incHi = Math.floor(inc / TWO32) >>> 0;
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
