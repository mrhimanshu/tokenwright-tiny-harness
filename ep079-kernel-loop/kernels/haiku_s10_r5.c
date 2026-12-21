#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 6
#define NR 64
#define KC 128
#define MC 96   /* multiple of MR (6*16) */

/* Microkernel: C[6 x 64] (+)= Ap[kc x 6] * Bp[kc x 64]
   a: packed A micro-panel, a[k*6 + i]
   b: packed B micro-panel, b[k*64 + j]  (32 KB for kc=128)
   first: if nonzero, start from zero instead of loading C */
static inline void kern(int kc, const float* __restrict a, const float* __restrict b,
                        float* __restrict c, int ldc, int first)
{
    __m512 acc[MR][4];
    if (first) {
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++)
#pragma GCC unroll 4
            for (int q = 0; q < 4; q++)
                acc[i][q] = _mm512_setzero_ps();
    } else {
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++)
#pragma GCC unroll 4
            for (int q = 0; q < 4; q++)
                acc[i][q] = _mm512_loadu_ps(c + (size_t)i * ldc + 16 * q);
    }

    for (int k = 0; k < kc; k++) {
        const float* bk = b + k * NR;
        __m512 b0 = _mm512_load_ps(bk);
        __m512 b1 = _mm512_load_ps(bk + 16);
        __m512 b2 = _mm512_load_ps(bk + 32);
        __m512 b3 = _mm512_load_ps(bk + 48);
        const float* ak = a + k * MR;
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            __m512 ai = _mm512_set1_ps(ak[i]);
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);
            acc[i][2] = _mm512_fmadd_ps(ai, b2, acc[i][2]);
            acc[i][3] = _mm512_fmadd_ps(ai, b3, acc[i][3]);
        }
    }

#pragma GCC unroll 6
    for (int i = 0; i < MR; i++)
#pragma GCC unroll 4
        for (int q = 0; q < 4; q++)
            _mm512_storeu_ps(c + (size_t)i * ldc + 16 * q, acc[i][q]);
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * n * sizeof(float));
    float* Ap = (float*)aligned_alloc(64, (size_t)MC * KC * sizeof(float));
    float tmp[MR * NR] __attribute__((aligned(64)));

    for (int pc = 0; pc < n; pc += KC) {
        int kc = (n - pc < KC) ? (n - pc) : KC;

        /* Pack B[pc:pc+kc, :] into NR-wide column panels: layout [k][j] */
        for (int jb = 0; jb < n / NR; jb++) {
            float* dst = Bp + (size_t)jb * kc * NR;
            for (int k = 0; k < kc; k++) {
                memcpy(dst + k * NR,
                       B + (size_t)(pc + k) * n + jb * NR,
                       NR * sizeof(float));
            }
        }

        for (int ic = 0; ic < n; ic += MC) {
            int mc = (n - ic < MC) ? (n - ic) : MC;
            int npan = (mc + MR - 1) / MR;

            /* Pack A[ic:ic+mc, pc:pc+kc] into MR-tall panels: layout [k][i].
               Rows past n are zero-padded. */
            for (int ib = 0; ib < npan; ib++) {
                float* dst = Ap + (size_t)ib * kc * MR;
                for (int i = 0; i < MR; i++) {
                    int row = ic + ib * MR + i;
                    if (row < n) {
                        const float* src = A + (size_t)row * n + pc;
                        for (int k = 0; k < kc; k++)
                            dst[k * MR + i] = src[k];
                    } else {
                        for (int k = 0; k < kc; k++)
                            dst[k * MR + i] = 0.0f;
                    }
                }
            }

            for (int jb = 0; jb < n / NR; jb++) {
                const float* bpanel = Bp + (size_t)jb * kc * NR;
                for (int ib = 0; ib < npan; ib++) {
                    const float* apanel = Ap + (size_t)ib * kc * MR;
                    int r0 = ic + ib * MR;
                    int valid = (n - r0 < MR) ? (n - r0) : MR;
                    float* cblk = C + (size_t)r0 * n + jb * NR;
                    if (valid == MR) {
                        kern(kc, apanel, bpanel, cblk, n, pc == 0);
                    } else {
                        if (pc != 0) {
                            for (int i = 0; i < valid; i++)
                                memcpy(tmp + i * NR, cblk + (size_t)i * n, NR * sizeof(float));
                        }
                        kern(kc, apanel, bpanel, tmp, NR, pc == 0);
                        for (int i = 0; i < valid; i++)
                            memcpy(cblk + (size_t)i * n, tmp + i * NR, NR * sizeof(float));
                    }
                }
            }
        }
    }

    free(Bp);
    free(Ap);
}
