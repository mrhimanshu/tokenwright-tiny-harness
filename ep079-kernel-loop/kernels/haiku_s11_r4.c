#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/*
 * Single-threaded SGEMM: C = A * B, row-major n x n, n multiple of 64.
 * GotoBLAS-style blocking with packed panels and an AVX-512 micro-kernel.
 *   MR = 8 rows of A, NR = 32 columns of B (2 zmm vectors), 16 accumulators.
 * Since n is a multiple of 64 and MR divides 64, no edge tiles arise.
 * The first K-block writes C directly, so C is never pre-zeroed.
 */

#define MR 8
#define NR 32
#define KC 128
#define MC 128
#define NC 512

static inline void micro_kernel(int kc, const float* restrict pa,
                                const float* restrict pb,
                                float* restrict c, int ldc, int first)
{
    __m512 acc[MR][2];
#pragma GCC unroll 8
    for (int r = 0; r < MR; r++) {
        acc[r][0] = _mm512_setzero_ps();
        acc[r][1] = _mm512_setzero_ps();
    }

    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(pb + k * NR);
        __m512 b1 = _mm512_load_ps(pb + k * NR + 16);
#pragma GCC unroll 8
        for (int r = 0; r < MR; r++) {
            __m512 a = _mm512_set1_ps(pa[k * MR + r]);
            acc[r][0] = _mm512_fmadd_ps(a, b0, acc[r][0]);
            acc[r][1] = _mm512_fmadd_ps(a, b1, acc[r][1]);
        }
    }

    if (first) {
#pragma GCC unroll 8
        for (int r = 0; r < MR; r++) {
            float* cr = c + (size_t)r * ldc;
            _mm512_storeu_ps(cr,      acc[r][0]);
            _mm512_storeu_ps(cr + 16, acc[r][1]);
        }
    } else {
#pragma GCC unroll 8
        for (int r = 0; r < MR; r++) {
            float* cr = c + (size_t)r * ldc;
            _mm512_storeu_ps(cr,
                _mm512_add_ps(_mm512_loadu_ps(cr), acc[r][0]));
            _mm512_storeu_ps(cr + 16,
                _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc[r][1]));
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* packA = (float*)aligned_alloc(64, (size_t)MC * KC * sizeof(float));
    float* packB = (float*)aligned_alloc(64, (size_t)KC * NC * sizeof(float));

    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;

        for (int pc = 0; pc < n; pc += KC) {
            int kc = (n - pc < KC) ? (n - pc) : KC;
            int first = (pc == 0);

            /* Pack B block (kc x nc) into strips of kc x NR, k-major. */
            for (int j0 = 0; j0 < nc; j0 += NR) {
                float* dst = packB + (size_t)(j0 / NR) * kc * NR;
                for (int k = 0; k < kc; k++) {
                    const float* src = B + (size_t)(pc + k) * n + jc + j0;
                    memcpy(dst + k * NR, src, NR * sizeof(float));
                }
            }

            for (int ic = 0; ic < n; ic += MC) {
                int mc = (n - ic < MC) ? (n - ic) : MC;

                /* Pack A block (mc x kc) into strips of MR x kc, k-major.
                   mc is a multiple of MR because n is a multiple of 64. */
                for (int i0 = 0; i0 < mc; i0 += MR) {
                    float* dst = packA + (size_t)(i0 / MR) * kc * MR;
                    for (int r = 0; r < MR; r++) {
                        const float* src = A + (size_t)(ic + i0 + r) * n + pc;
                        for (int k = 0; k < kc; k++)
                            dst[k * MR + r] = src[k];
                    }
                }

                /* Macro-kernel: B strip stays hot in L1 across i-tiles. */
                for (int j0 = 0; j0 < nc; j0 += NR) {
                    const float* pb = packB + (size_t)(j0 / NR) * kc * NR;
                    for (int i0 = 0; i0 < mc; i0 += MR) {
                        const float* pa = packA + (size_t)(i0 / MR) * kc * MR;
                        float* c = C + (size_t)(ic + i0) * n + jc + j0;
                        micro_kernel(kc, pa, pb, c, n, first);
                    }
                }
            }
        }
    }

    free(packA);
    free(packB);
}
