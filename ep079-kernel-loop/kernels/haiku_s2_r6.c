#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 12
#define NR 32
#define KC 128    /* B strip = KC*NR*4 = 16 KB (stays in L1) */
#define MC 96     /* A block = MC*KC*4 = 48 KB (lives in L2), 8 panels of MR */

/* C[0:mr, 0:NR] += Ap (kc x MR packed, k-major) * Bp (kc x NR packed, k-major) */
static inline void kernel_12x32(int kc, const float* restrict Ap,
                                const float* restrict Bp,
                                float* restrict C, int ldc, int mr)
{
    __m512 c[MR][2];
#pragma GCC unroll 12
    for (int i = 0; i < MR; i++) {
        c[i][0] = _mm512_setzero_ps();
        c[i][1] = _mm512_setzero_ps();
    }

    for (int k = 0; k < kc; k++) {
        const float* b = Bp + (size_t)k * NR;
        const float* a = Ap + (size_t)k * MR;
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            __m512 ai = _mm512_set1_ps(a[i]);
            c[i][0] = _mm512_fmadd_ps(ai, b0, c[i][0]);
            c[i][1] = _mm512_fmadd_ps(ai, b1, c[i][1]);
        }
    }

    for (int i = 0; i < mr; i++) {
        float* p = C + (size_t)i * ldc;
        _mm512_storeu_ps(p,      _mm512_add_ps(_mm512_loadu_ps(p),      c[i][0]));
        _mm512_storeu_ps(p + 16, _mm512_add_ps(_mm512_loadu_ps(p + 16), c[i][1]));
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    memset(C, 0, sizeof(float) * (size_t)n * n);

    int nstrip = n / NR;
    float* Ap = (float*)aligned_alloc(64, sizeof(float) * MC * KC);
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * (size_t)KC * n);

    for (int pc = 0; pc < n; pc += KC) {
        int kc = (n - pc < KC) ? (n - pc) : KC;

        /* Pack kc x n slab of B into NR-wide strips: [strip][k][NR] */
        for (int jr = 0; jr < nstrip; jr++) {
            float* dst = Bp + (size_t)jr * kc * NR;
            for (int k = 0; k < kc; k++)
                memcpy(dst + (size_t)k * NR,
                       B + (size_t)(pc + k) * n + jr * NR,
                       sizeof(float) * NR);
        }

        for (int ic = 0; ic < n; ic += MC) {
            int mc = (n - ic < MC) ? (n - ic) : MC;
            int np = (mc + MR - 1) / MR;

            /* Pack A block: [panel][k][MR], rows beyond n zero-padded */
            for (int ir = 0; ir < np; ir++) {
                float* dst = Ap + (size_t)ir * kc * MR;
                for (int k = 0; k < kc; k++) {
                    for (int i = 0; i < MR; i++) {
                        int row = ic + ir * MR + i;
                        dst[(size_t)k * MR + i] = (row < n)
                            ? A[(size_t)row * n + pc + k] : 0.0f;
                    }
                }
            }

            /* B strip stays in L1 while A panels stream through it */
            for (int jr = 0; jr < nstrip; jr++) {
                const float* bp = Bp + (size_t)jr * kc * NR;
                for (int ir = 0; ir < np; ir++) {
                    int row0 = ic + ir * MR;
                    int mr = (n - row0 < MR) ? (n - row0) : MR;
                    kernel_12x32(kc, Ap + (size_t)ir * kc * MR, bp,
                                 C + (size_t)row0 * n + jr * NR, n, mr);
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
