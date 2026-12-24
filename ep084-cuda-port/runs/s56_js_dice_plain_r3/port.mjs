// dice.mjs - port of dice.cu: PCG32 per "thread", histogram + per-thread totals.
const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;

// PCG multiplier 6364136223846793005 = 0x5851F42D4C957F2D
const MUL_HI = 0x5851f42d;
const MUL_LO = 0x4c957f2d;

const TWO32 = 4294967296;

// High 32 bits of the unsigned 32x32-bit product.
function umulhi(a, b) {
  const a0 = a & 0xffff, a1 = a >>> 16;
  const b0 = b & 0xffff, b1 = b >>> 16;
  const t = a1 * b0 + ((a0 * b0) >>> 16);
  const u = a0 * b1 + (t & 0xffff);
  return (a1 * b1 + Math.floor(t / 65536) + Math.floor(u / 65536)) >>> 0;
}

// Generator state (64-bit values as unsigned 32-bit halves).
let stateHi = 0, stateLo = 0;
let incHi = 0, incLo = 0;

function pcg32Next() {
  const oh = stateHi, ol = stateLo;

  // state = old * MUL + inc (mod 2^64)
  const lo = (Math.imul(ol, MUL_LO) >>> 0) + incLo;
  const carry = lo >= TWO32 ? 1 : 0;
  stateLo = lo >>> 0;
  stateHi = (umulhi(ol, MUL_LO) + Math.imul(ol, MUL_HI) + Math.imul(oh, MUL_LO) + incHi + carry) >>> 0;

  // xorshifted = (uint32)(((old >> 18) ^ old) >> 27)
  const xl = (((ol >>> 18) | (oh << 14)) ^ ol) >>> 0;
  const xh = ((oh >>> 18) ^ oh) >>> 0;
  const xorshifted = ((xl >>> 27) | (xh << 5)) >>> 0;

  const rot = oh >>> 27; // old >> 59
  return ((xorshifted >>> rot) | (xorshifted << (-rot & 31))) >>> 0;
}

function pcg32Seed(seedHi, seedLo, seq) {
  stateHi = 0;
  stateLo = 0;
  const inc = seq * 2 + 1; // below 2^53, so exact
  incHi = Math.floor(inc / TWO32) >>> 0;
  incLo = inc >>> 0;
  pcg32Next();
  const lo = stateLo + seedLo;
  stateLo = lo >>> 0;
  stateHi = (stateHi + seedHi + (lo >= TWO32 ? 1 : 0)) >>> 0;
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
