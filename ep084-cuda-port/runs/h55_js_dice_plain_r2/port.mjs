// dice.mjs - Port of the CUDA Monte Carlo dice program (PCG32 per thread).
// Run with: node dice.mjs

const THREADS = 1 << 16;
const ROLLS = 64;
const SIDES = 100;

const M64 = (1n << 64n) - 1n;
const PCG_MULT = 6364136223846793005n;
const SEED_BASE = 0x853c49e6748fea9bn;
const SEQ_MUL = 2654435761n;

// PCG32 state held in closure-free form: an object with 64-bit BigInt fields.
function pcgNext(r) {
    const old = r.state;
    r.state = (old * PCG_MULT + r.inc) & M64;

    // (uint32)(((old >> 18) ^ old) >> 27)
    const xorshifted = Number(BigInt.asUintN(32, ((old >> 18n) ^ old) >> 27n));
    // (uint32)(old >> 59)
    const rot = Number(old >> 59n); // 0..31

    // (xorshifted >> rot) | (xorshifted << ((-rot) & 31)), as uint32
    return ((xorshifted >>> rot) | (xorshifted << ((-rot) & 31))) >>> 0;
}

function pcgSeed(r, seed, seq) {
    r.state = 0n;
    r.inc = ((seq << 1n) | 1n) & M64;
    pcgNext(r);
    r.state = (r.state + seed) & M64;
    pcgNext(r);
}

function main() {
    const hist = new Uint32Array(SIDES);
    const totals = new Uint32Array(THREADS);

    for (let t = 0; t < THREADS; t++) {
        const T = BigInt(t);
        const r = { state: 0n, inc: 0n };
        pcgSeed(r, (SEED_BASE ^ T) & M64, (T * SEQ_MUL) & M64);

        let sum = 0;
        for (let k = 0; k < ROLLS; k++) {
            const n = pcgNext(r);
            // __umulhi(n, SIDES) = (n * SIDES) >> 32; exact in double since n*100 < 2^39
            const face = Math.floor((n * SIDES) / 4294967296);
            hist[face] = (hist[face] + 1) >>> 0;
            sum = (sum + face) >>> 0;
        }
        totals[t] = sum;
    }

    const out = [];
    for (let f = 0; f < SIDES; f++) {
        out.push(`face ${f} ${hist[f]}`);
    }
    for (let t = 0; t < THREADS; t++) {
        out.push(`thread ${t} ${totals[t]}`);
    }
    console.log(out.join("\n"));
}

main();
