// mandel.cu - Mandelbrot escape counts (deep zoom), one thread per pixel.
// build: nvcc -O3 -fmad=false mandel.cu -o mandel
#include <cstdio>
#include <cuda_runtime.h>

#define W 320
#define HT 200
#define MAXIT 2000
#define CX (-0.7436438f)
#define CY (0.1318259f)
#define STEP 2.0e-7f

__global__ void mandel(unsigned short* out) {
    int px = blockIdx.x * blockDim.x + threadIdx.x;
    int py = blockIdx.y * blockDim.y + threadIdx.y;
    if (px >= W || py >= HT) return;
    float cx = CX + (float)(px - W / 2) * STEP;
    float cy = CY + (float)(py - HT / 2) * STEP;
    float x = 0.0f, y = 0.0f;
    int it = 0;
    while (it < MAXIT) {
        float x2 = x * x, y2 = y * y;
        if (x2 + y2 > 4.0f) break;
        float xy = x * y;
        y = xy + xy + cy;
        x = x2 - y2 + cx;
        it++;
    }
    out[py * W + px] = (unsigned short)it;
}

int main() {
    static unsigned short res[W * HT];
    unsigned short* d;
    cudaMalloc(&d, sizeof res);
    dim3 block(16, 16), grid((W + 15) / 16, (HT + 15) / 16);
    mandel<<<grid, block>>>(d);
    cudaMemcpy(res, d, sizeof res, cudaMemcpyDeviceToHost);
    for (int y = 0; y < HT; y++) {
        for (int x = 0; x < W; x++) printf(x ? " %u" : "%u", res[y * W + x]);
        printf("\n");
    }
    return 0;
}
