// dice.js - port of dice.cu: PCG32 generator per thread, histogram + per-thread totals.
const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;
const TWO32 = 4294967296;

// PCG multiplier, split into 32-bit halves (and 16-bit limbs of the low half)
const MULT = 6364136223846793005n;
const ML = Number(MULT & 0xffffffffn);
const MH = Number(MULT >> 32n);
const ML0 = ML & 0xffff;
const ML1 = ML >>> 16;

// Seed constant 0x853c49e6748fea9b
const SEED_HI = 0x853c49e6;
const SEED_LO = 0x748fea9b;

function roll(hist, totals) {
  for (let t = 0; t < THREADS; t++) {
    // inc = (seq << 1) | 1, with seq = t * 2654435761 (below 2^48, exact in a double)
    const inc = t * 2654435761 * 2 + 1;
    const incLo = inc >>> 0;
    const incHi = Math.floor(inc / TWO32) | 0;

    // The first seeding step from state 0 gives state = inc; then add the seed.
    const s = incLo + ((SEED_LO ^ t) >>> 0);
    let lo = s >>> 0;
    let hi = (incHi + SEED_HI + (s >= TWO32 ? 1 : 0)) >>> 0;

    let sum = 0;
    // k = -1 is the second seeding step, whose output is discarded.
    for (let k = -1; k < ROLLS; k++) {
      if (k >= 0) {
        // Output function on the old state
        const xlo = ((lo >>> 18) | (hi << 14)) ^ lo;
        const xhi = (hi >>> 18) ^ hi;
        const x = (xlo >>> 27) | (xhi << 5);
        const rot = hi >>> 27;
        const r = ((x >>> rot) | (x << (-rot & 31))) >>> 0;

        // __umulhi(r, SIDES)
        const face = Math.floor((r * SIDES) / TWO32);
        hist[face]++;
        sum += face;
      }

      // state = state * MULT + inc (mod 2^64)
      const a0 = lo & 0xffff;
      const a1 = lo >>> 16;
      const mid = a1 * ML0 + ((a0 * ML0) >>> 16);
      const mid2 = a0 * ML1 + (mid & 0xffff);
      const high = a1 * ML1 + (mid >>> 16) + (mid2 >>> 16);
      const cross = (Math.imul(lo, MH) + Math.imul(hi, ML)) | 0;
      const low = (Math.imul(lo, ML) >>> 0) + incLo;
      hi = (high + cross + incHi + (low >= TWO32 ? 1 : 0)) >>> 0;
      lo = low >>> 0;
    }
    totals[t] = sum;
  }
}

const hist = new Uint32Array(SIDES);
const totals = new Uint32Array(THREADS);
roll(hist, totals);

const out = [];
for (let f = 0; f < SIDES; f++) out.push(`face ${f} ${hist[f]}`);
for (let t = 0; t < THREADS; t++) out.push(`thread ${t} ${totals[t]}`);
console.log(out.join("\n"));
