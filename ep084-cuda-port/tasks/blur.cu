// blur.cu - separable 5-tap Gaussian blur of an RGBA image, shared-memory tiles.
#include <cstdio>
#include <cuda_runtime.h>

#define W 257
#define HT 131
#define TILE 16
#define R 2

__device__ int clampi(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }

__global__ void blur_h(const unsigned char* in, float* tmp) {
    __shared__ float tile[TILE][TILE + 2 * R][4];
    int x = blockIdx.x * TILE + threadIdx.x, y = blockIdx.y * TILE + threadIdx.y;
    int yy = clampi(y, 0, HT - 1);
    for (int k = threadIdx.x; k < TILE + 2 * R; k += TILE) {
        int sx = clampi(blockIdx.x * TILE + k - R, 0, W - 1);
        for (int c = 0; c < 4; c++) tile[threadIdx.y][k][c] = in[(yy * W + sx) * 4 + c];
    }
    __syncthreads();
    if (x >= W || y >= HT) return;
    const float w[5] = {1.0f, 4.0f, 6.0f, 4.0f, 1.0f};
    for (int c = 0; c < 4; c++) {
        float s = 0.0f;
        for (int t = 0; t < 5; t++) s += w[t] * tile[threadIdx.y][threadIdx.x + t][c];
        tmp[(y * W + x) * 4 + c] = s * (1.0f / 16.0f);
    }
}

__global__ void blur_v(const float* tmp, unsigned char* out) {
    __shared__ float tile[TILE + 2 * R][TILE][4];
    int x = blockIdx.x * TILE + threadIdx.x, y = blockIdx.y * TILE + threadIdx.y;
    int xx = clampi(x, 0, W - 1);
    for (int k = threadIdx.y; k < TILE + 2 * R; k += TILE) {
        int sy = clampi(blockIdx.y * TILE + k - R, 0, HT - 1);
        for (int c = 0; c < 4; c++) tile[k][threadIdx.x][c] = tmp[(sy * W + xx) * 4 + c];
    }
    __syncthreads();
    if (x >= W || y >= HT) return;
    const float w[5] = {1.0f, 4.0f, 6.0f, 4.0f, 1.0f};
    for (int c = 0; c < 4; c++) {
        float s = 0.0f;
        for (int t = 0; t < 5; t++) s += w[t] * tile[threadIdx.y + t][threadIdx.x][c];
        int v = __float2int_rn(s * (1.0f / 16.0f));
        out[(y * W + x) * 4 + c] = (unsigned char)clampi(v, 0, 255);
    }
}

int main() {
    static unsigned char img[W * HT * 4], res[W * HT * 4];
    for (int y = 0; y < HT; y++)
        for (int x = 0; x < W; x++)
            for (int c = 0; c < 4; c++)
                img[(y * W + x) * 4 + c] = (unsigned char)((x * 7 + y * 13 + c * 31 + (x * y) % 17) & 255);
    unsigned char *din, *dout; float* dtmp;
    cudaMalloc(&din, sizeof img); cudaMalloc(&dout, sizeof res); cudaMalloc(&dtmp, W * HT * 4 * sizeof(float));
    cudaMemcpy(din, img, sizeof img, cudaMemcpyHostToDevice);
    dim3 block(TILE, TILE), grid((W + TILE - 1) / TILE, (HT + TILE - 1) / TILE);
    blur_h<<<grid, block>>>(din, dtmp);
    blur_v<<<grid, block>>>(dtmp, dout);
    cudaMemcpy(res, dout, sizeof res, cudaMemcpyDeviceToHost);
    for (int y = 0; y < HT; y++) {
        for (int x = 0; x < W * 4; x++) printf(x ? " %d" : "%d", res[y * W * 4 + x]);
        printf("\n");
    }
    return 0;
}
