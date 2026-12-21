#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* 8 x 32 register tile: 16 zmm accumulators, 2 zmm for B, broadcasts for A.
   KC = 256 keeps the B panel (32 KB) streamed from L1/L2.
   MC = 128 keeps the packed A block (128 KB) in L2.
   n is a multiple of 64, so kc is always a multiple of 64 and the
   k-loop unroll by 4 never needs a remainder. */
#define MR 8
#define NR 32
#define KC 256
#define MC 128

static inline void kern(int kc, const float* __restrict a, const float* __restrict b,
                        float* __restrict c, int ldc, int load)
{
    __m512 acc[MR][2];
    if (load) {
        for (int i = 0; i < MR; i++) {
            acc[i][0] = _mm512_loadu_ps(c + (size_t)i * ldc);
            acc[i][1] = _mm512_loadu_ps(c + (size_t)i * ldc + 16);
        }
    } else {
        for (int i = 0; i < MR; i++) {
            acc[i][0] = _mm512_setzero_ps();
            acc[i][1] = _mm512_setzero_ps();
        }
    }

#pragma GCC unroll 4
    for (int k = 0; k < kc; k++) {
        __builtin_prefetch(b + (k + 8) * NR, 0, 3);
        __m512 b0 = _mm512_load_ps(b + k * NR);
        __m512 b1 = _mm512_load_ps(b + k * NR + 16);
        const float* ak = a + k * MR;
        for (int i = 0; i < MR; i++) {
            __m512 ai = _mm512_set1_ps(ak[i]);
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);
        }
    }

    for (int i = 0; i < MR; i++) {
        _mm512_storeu_ps(c + (size_t)i * ldc, acc[i][0]);
        _mm512_storeu_ps(c + (size_t)i * ldc + 16, acc[i][1]);
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * n * sizeof(float));
    float* Ap = (float*)aligned_alloc(64, (size_t)MC * KC * sizeof(float));

    for (int pc = 0; pc < n; pc += KC) {
        int kc = (n - pc < KC) ? (n - pc) : KC;

        /* Pack B[pc:pc+kc, :] into NR-wide panels, layout [k][j] */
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

            /* Pack A[ic:ic+mc, pc:pc+kc] into MR-tall panels, layout [k][i] */
            for (int ib = 0; ib < mc / MR; ib++) {
                float* dst = Ap + (size_t)ib * kc * MR;
                for (int i = 0; i < MR; i++) {
                    const float* src = A + (size_t)(ic + ib * MR + i) * n + pc;
                    for (int k = 0; k < kc; k++)
                        dst[k * MR + i] = src[k];
                }
            }

            /* For each B panel (L1/L2 resident), sweep all A panels */
            for (int jb = 0; jb < n / NR; jb++) {
                const float* bpanel = Bp + (size_t)jb * kc * NR;
                for (int ib = 0; ib < mc / MR; ib++) {
                    const float* apanel = Ap + (size_t)ib * kc * MR;
                    float* cblk = C + (size_t)(ic + ib * MR) * n + jb * NR;
                    kern(kc, apanel, bpanel, cblk, n, pc != 0);
                }
            }
        }
    }

    free(Bp);
    free(Ap);
}
