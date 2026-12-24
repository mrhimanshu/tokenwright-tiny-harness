// fluid.cu - tiny 2D particle fluid (SPH-style), one thread per particle.
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>

#define N      2048
#define STEPS  12
#define BLOCK  128
#define H      0.04f
#define REST   3.0f
#define STIFF  0.002f
#define DT     0.004f
#define GRAV   (-0.5f)

__global__ void density_kernel(const float* x, const float* y, float* rho, float* pres) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= N) return;
    float h2 = H * H, d = 0.0f;
    for (int j = 0; j < N; j++) {
        float dx = x[i] - x[j], dy = y[i] - y[j];
        float r2 = dx * dx + dy * dy;
        if (r2 < h2) { float q = 1.0f - r2 / h2; d += q * q * q; }
    }
    rho[i] = d;
    pres[i] = STIFF * (d - REST);
}

__global__ void step_kernel(const float* x, const float* y, const float* vx, const float* vy,
                            const float* rho, const float* pres, uint32_t* rng,
                            float* nx, float* ny, float* nvx, float* nvy) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= N) return;
    float ax = 0.0f, ay = GRAV;
    for (int j = 0; j < N; j++) {
        if (j == i) continue;
        float dx = x[i] - x[j], dy = y[i] - y[j];
        float r2 = dx * dx + dy * dy;
        if (r2 < H * H && r2 > 1e-12f) {
            float r = sqrtf(r2);
            float q = 1.0f - r / H;
            float f = 0.5f * (pres[i] + pres[j]) * q * q / rho[j];
            ax += f * dx / r;
            ay += f * dy / r;
        }
    }
    // per-particle random kick (xorshift32)
    uint32_t s = rng[i];
    s ^= s << 13; s ^= s >> 17; s ^= s << 5;
    rng[i] = s;
    float kick = ((float)(s & 0xFFFF) / 65535.0f - 0.5f) * 0.1f;

    float u = (vx[i] + ax * DT) * 0.999f + kick;
    float v = (vy[i] + ay * DT) * 0.999f;
    float px = x[i] + u * DT, py = y[i] + v * DT;
    if (px < 0.0f) { px = -px; u = -0.5f * u; }
    if (px > 1.0f) { px = 2.0f - px; u = -0.5f * u; }
    if (py < 0.0f) { py = -py; v = -0.5f * v; }
    if (py > 1.0f) { py = 2.0f - py; v = -0.5f * v; }
    nx[i] = px; ny[i] = py; nvx[i] = u; nvy[i] = v;
}

int main() {
    static float hx[N], hy[N], hvx[N], hvy[N];
    static uint32_t hrng[N];
    for (int i = 0; i < N; i++) {
        hx[i] = 0.1f + (i % 64) * 0.012f;
        hy[i] = 0.05f + (i / 64) * 0.012f;
        hvx[i] = 0.0f; hvy[i] = 0.0f;
        hrng[i] = (uint32_t)i * 2654435761u + 12345u;
    }
    float *x, *y, *vx, *vy, *nx, *ny, *nvx, *nvy, *rho, *pres; uint32_t* rng;
    size_t fb = N * sizeof(float);
    cudaMalloc(&x, fb); cudaMalloc(&y, fb); cudaMalloc(&vx, fb); cudaMalloc(&vy, fb);
    cudaMalloc(&nx, fb); cudaMalloc(&ny, fb); cudaMalloc(&nvx, fb); cudaMalloc(&nvy, fb);
    cudaMalloc(&rho, fb); cudaMalloc(&pres, fb); cudaMalloc(&rng, N * sizeof(uint32_t));
    cudaMemcpy(x, hx, fb, cudaMemcpyHostToDevice);  cudaMemcpy(y, hy, fb, cudaMemcpyHostToDevice);
    cudaMemcpy(vx, hvx, fb, cudaMemcpyHostToDevice); cudaMemcpy(vy, hvy, fb, cudaMemcpyHostToDevice);
    cudaMemcpy(rng, hrng, N * sizeof(uint32_t), cudaMemcpyHostToDevice);
    int grid = (N + BLOCK - 1) / BLOCK;
    for (int s = 0; s < STEPS; s++) {
        density_kernel<<<grid, BLOCK>>>(x, y, rho, pres);
        step_kernel<<<grid, BLOCK>>>(x, y, vx, vy, rho, pres, rng, nx, ny, nvx, nvy);
        float* t;
        t = x; x = nx; nx = t;   t = y; y = ny; ny = t;
        t = vx; vx = nvx; nvx = t; t = vy; vy = nvy; nvy = t;
    }
    cudaMemcpy(hx, x, fb, cudaMemcpyDeviceToHost); cudaMemcpy(hy, y, fb, cudaMemcpyDeviceToHost);
    for (int i = 0; i < N; i++) printf("%d %.6f %.6f\n", i, hx[i], hy[i]);
    return 0;
}
