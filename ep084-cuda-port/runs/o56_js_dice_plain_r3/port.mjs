// Port of dice.cu: PCG32 per logical thread, histogram + per-thread totals.
const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;

// PCG multiplier 6364136223846793005 = 0x5851F42D4C957F2D
const MUL_HI = 0x5851f42d;
const MUL_LO = 0x4c957f2d;
const MUL_LO_0 = 0x7f2d; // low 16 bits of MUL_LO
const MUL_LO_1 = 0x4c95; // high 16 bits of MUL_LO

const SEED_HI = 0x853c49e6;
const SEED_LO = 0x748fea9b;

function roll(hist, totals) {
  for (let t = 0; t < THREADS; t++) {
    // inc = (seq << 1) | 1, seq = t * 2654435761; below 2^49, so exact in a double
    const inc = t * 2654435761 * 2 + 1;
    const incLo = inc >>> 0;
    const incHi = Math.floor(inc / 4294967296) | 0;

    // Seeding: the first step from state 0 yields state = inc, then the seed is added.
    const sum0 = incLo + ((SEED_LO ^ t) >>> 0);
    let lo = sum0 | 0;
    let hi = (incHi + SEED_HI + (sum0 >= 4294967296 ? 1 : 0)) | 0;

    let sum = 0;
    // k = -1 is the final seeding step, whose output is discarded.
    for (let k = -1; k < ROLLS; k++) {
      const oldLo = lo;
      const oldHi = hi;

      // state = old * MUL + inc (mod 2^64)
      const a0 = oldLo & 0xffff;
      const a1 = oldLo >>> 16;
      const m = a1 * MUL_LO_0 + ((a0 * MUL_LO_0) >>> 16);
      const w = (m & 0xffff) + a0 * MUL_LO_1;
      const mulHi = a1 * MUL_LO_1 + (m >>> 16) + (w >>> 16);
      const newLo = (Math.imul(oldLo, MUL_LO) + incLo) >>> 0;
      const carry = newLo < incLo ? 1 : 0;
      hi = (mulHi + Math.imul(oldLo, MUL_HI) + Math.imul(oldHi, MUL_LO) + incHi + carry) | 0;
      lo = newLo | 0;

      if (k < 0) continue;

      // xorshifted = (uint32_t)(((old >> 18) ^ old) >> 27)
      const xHi = (oldHi >>> 18) ^ oldHi;
      const xLo = ((oldHi << 14) | (oldLo >>> 18)) ^ oldLo;
      const xs = (xHi << 5) | (xLo >>> 27);
      const rot = oldHi >>> 27;
      const u = (xs >>> rot) | (xs << (-rot & 31));

      // __umulhi(u, SIDES)
      const face = ((u >>> 16) * SIDES + (((u & 0xffff) * SIDES) >>> 16)) >>> 16;
      hist[face]++;
      sum += face;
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
