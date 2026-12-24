// mandel.cu - Mandelbrot escape counts in single precision (deep zoom), one thread per pixel.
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
    float cx = __fadd_rn(CX, __fmul_rn((float)(px - W / 2), STEP));
    float cy = __fadd_rn(CY, __fmul_rn((float)(py - HT / 2), STEP));
    float x = 0.0f, y = 0.0f;
    int it = 0;
    while (it < MAXIT) {
        float x2 = __fmul_rn(x, x), y2 = __fmul_rn(y, y);
        if (__fadd_rn(x2, y2) > 4.0f) break;
        float xy = __fmul_rn(x, y);
        y = __fadd_rn(__fadd_rn(xy, xy), cy);
        x = __fadd_rn(__fsub_rn(x2, y2), cx);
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
