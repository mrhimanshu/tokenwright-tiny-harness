// hash.cu - hash 1M keys, build a histogram and per-block sums (shared memory + warp shuffle).
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>

#define N     (1 << 20)
#define BLOCK 256
#define BINS  256

__device__ uint32_t fmix32(uint32_t h) {
    h ^= h >> 16; h *= 0x85ebca6bu;
    h ^= h >> 13; h *= 0xc2b2ae35u;
    h ^= h >> 16;
    return h;
}

__global__ void hash_kernel(unsigned int* hist, unsigned int* blockSums) {
    __shared__ unsigned int s[BLOCK];
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    uint32_t h = fmix32((uint32_t)i * 0x9E3779B9u);
    atomicAdd(&hist[h >> 24], 1u);
    s[threadIdx.x] = h >> 20;
    __syncthreads();
    for (int stride = BLOCK / 2; stride >= 32; stride >>= 1) {
        if (threadIdx.x < stride) s[threadIdx.x] += s[threadIdx.x + stride];
        __syncthreads();
    }
    if (threadIdx.x < 32) {
        unsigned int v = s[threadIdx.x];
        for (int off = 16; off > 0; off >>= 1) v += __shfl_down_sync(0xffffffffu, v, off);
        if (threadIdx.x == 0) blockSums[blockIdx.x] = v;
    }
}

int main() {
    const int grid = N / BLOCK;
    static unsigned int hist[BINS], sums[N / BLOCK];
    unsigned int *dh, *ds;
    cudaMalloc(&dh, sizeof hist); cudaMalloc(&ds, sizeof sums);
    cudaMemset(dh, 0, sizeof hist);
    hash_kernel<<<grid, BLOCK>>>(dh, ds);
    cudaMemcpy(hist, dh, sizeof hist, cudaMemcpyDeviceToHost);
    cudaMemcpy(sums, ds, sizeof sums, cudaMemcpyDeviceToHost);
    for (int b = 0; b < BINS; b++) printf("bin %d %u\n", b, hist[b]);
    for (int b = 0; b < grid; b++) printf("block %d %u\n", b, sums[b]);
    return 0;
}
