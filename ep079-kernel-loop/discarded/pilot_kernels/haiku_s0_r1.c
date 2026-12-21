#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/*
 * Single-threaded SGEMM: C = A * B, all n x n row-major float32.
 * Blocking: NC x KC panels of B are packed, MC x KC blocks of A are packed.
 * Micro-kernel: MR=8 rows x NR=32 columns, held in 16 zmm accumulators.
 * n is a multiple of 64, so no M/N edge tiles are needed (8 | n, 32 | n).
 */

#define MR 8
#define NR 32
#define KC 256
#define MC 128
#define NC 1024

static inline void kern_8x32(int kc, const float* restrict a,
                             const float* restrict b,
                             float* restrict c, int ldc)
{
    __m512 acc0[MR], acc1[MR];
    for (int r = 0; r < MR; r++) {
        acc0[r] = _mm512_setzero_ps();
        acc1[r] = _mm512_setzero_ps();
    }

    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(b + k * NR);
        __m512 b1 = _mm512_load_ps(b + k * NR + 16);
        const float* ak = a + k * MR;
        for (int r = 0; r < MR; r++) {
            __m512 av = _mm512_set1_ps(ak[r]);
            acc0[r] = _mm512_fmadd_ps(av, b0, acc0[r]);
            acc1[r] = _mm512_fmadd_ps(av, b1, acc1[r]);
        }
    }

    for (int r = 0; r < MR; r++) {
        float* cr = c + (size_t)r * ldc;
        _mm512_storeu_ps(cr,
            _mm512_add_ps(_mm512_loadu_ps(cr), acc0[r]));
        _mm512_storeu_ps(cr + 16,
            _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc1[r]));
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    memset(C, 0, sizeof(float) * (size_t)n * (size_t)n);

    size_t szA = (size_t)MC * KC * sizeof(float);
    size_t szB = (size_t)KC * NC * sizeof(float);
    float* packA = (float*)aligned_alloc(64, szA);
    float* packB = (float*)aligned_alloc(64, szB);

    for (int jj = 0; jj < n; jj += NC) {
        int nc = (n - jj < NC) ? (n - jj) : NC;

        for (int pp = 0; pp < n; pp += KC) {
            int kc = (n - pp < KC) ? (n - pp) : KC;

            /* Pack B block: panels of NR columns, each kc x NR contiguous. */
            for (int p = 0; p < nc / NR; p++) {
                float* dst = packB + (size_t)p * kc * NR;
                for (int k = 0; k < kc; k++) {
                    memcpy(dst + (size_t)k * NR,
                           B + (size_t)(pp + k) * n + jj + p * NR,
                           sizeof(float) * NR);
                }
            }

            for (int ii = 0; ii < n; ii += MC) {
                int mc = (n - ii < MC) ? (n - ii) : MC;

                /* Pack A block: panels of MR rows, each kc x MR contiguous. */
                for (int q = 0; q < mc / MR; q++) {
                    float* dst = packA + (size_t)q * kc * MR;
                    for (int r = 0; r < MR; r++) {
                        const float* src = A + (size_t)(ii + q * MR + r) * n + pp;
                        for (int k = 0; k < kc; k++) {
                            dst[(size_t)k * MR + r] = src[k];
                        }
                    }
                }

                for (int p = 0; p < nc / NR; p++) {
                    const float* bp = packB + (size_t)p * kc * NR;
                    for (int q = 0; q < mc / MR; q++) {
                        const float* ap = packA + (size_t)q * kc * MR;
                        float* cp = C + (size_t)(ii + q * MR) * n + jj + p * NR;
                        kern_8x32(kc, ap, bp, cp, n);
                    }
                }
            }
        }
    }

    free(packA);
    free(packB);
}
