// dice.cu - Monte Carlo dice rolls with a PCG32 generator per thread, histogram + per-thread totals.
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>

#define THREADS (1 << 16)
#define BLOCK   256
#define ROLLS   64
#define SIDES   100u

struct pcg32 { uint64_t state, inc; };

__device__ uint32_t pcg32_next(pcg32* r) {
    uint64_t old = r->state;
    r->state = old * 6364136223846793005ULL + r->inc;
    uint32_t xorshifted = (uint32_t)(((old >> 18u) ^ old) >> 27u);
    uint32_t rot = (uint32_t)(old >> 59u);
    return (xorshifted >> rot) | (xorshifted << ((-rot) & 31));
}

__device__ void pcg32_seed(pcg32* r, uint64_t seed, uint64_t seq) {
    r->state = 0u; r->inc = (seq << 1u) | 1u;
    pcg32_next(r); r->state += seed; pcg32_next(r);
}

__global__ void roll(unsigned int* hist, unsigned int* totals) {
    int t = blockIdx.x * blockDim.x + threadIdx.x;
    pcg32 r;
    pcg32_seed(&r, 0x853c49e6748fea9bULL ^ (uint64_t)t, (uint64_t)t * 2654435761ULL);
    unsigned int sum = 0;
    for (int k = 0; k < ROLLS; k++) {
        unsigned int face = __umulhi(pcg32_next(&r), SIDES);  // unbiased-ish range reduction
        atomicAdd(&hist[face], 1u);
        sum += face;
    }
    totals[t] = sum;
}

int main() {
    static unsigned int hist[SIDES], totals[THREADS];
    unsigned int *dh, *dt;
    cudaMalloc(&dh, sizeof hist); cudaMalloc(&dt, sizeof totals);
    cudaMemset(dh, 0, sizeof hist);
    roll<<<THREADS / BLOCK, BLOCK>>>(dh, dt);
    cudaMemcpy(hist, dh, sizeof hist, cudaMemcpyDeviceToHost);
    cudaMemcpy(totals, dt, sizeof totals, cudaMemcpyDeviceToHost);
    for (unsigned int f = 0; f < SIDES; f++) printf("face %u %u\n", f, hist[f]);
    for (int t = 0; t < THREADS; t += 1) printf("thread %d %u\n", t, totals[t]);
    return 0;
}
