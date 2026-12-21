#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/*
 * Single-threaded SGEMM: C = A * B, row-major n x n, n multiple of 64.
 * GotoBLAS-style blocking with packed panels and an AVX-512 micro-kernel.
 *   MR = 12 rows of A, NR = 32 columns of B (2 zmm vectors).
 *   24 zmm accumulators per micro-tile.
 * Full tiles store directly from registers; edge tiles go through a
 * temporary buffer. The first K-block writes C, so C is never pre-zeroed.
 */

#define MR 12
#define NR 32
#define KC 128
#define MC 192
#define NC 512

static inline void micro_kernel(int kc, const float* restrict pa,
                                const float* restrict pb,
                                float* restrict c, int ldc,
                                int rows, int first)
{
    __m512 acc[MR][2];
#pragma GCC unroll 12
    for (int r = 0; r < MR; r++) {
        acc[r][0] = _mm512_setzero_ps();
        acc[r][1] = _mm512_setzero_ps();
    }

    for (int k = 0; k < kc; k++) {
        _mm_prefetch((const char*)(pb + (k + 8) * NR), _MM_HINT_T0);
        _mm_prefetch((const char*)(pb + (k + 8) * NR + 16), _MM_HINT_T0);
        __m512 b0 = _mm512_load_ps(pb + k * NR);
        __m512 b1 = _mm512_load_ps(pb + k * NR + 16);
#pragma GCC unroll 12
        for (int r = 0; r < MR; r++) {
            __m512 a = _mm512_set1_ps(pa[k * MR + r]);
            acc[r][0] = _mm512_fmadd_ps(a, b0, acc[r][0]);
            acc[r][1] = _mm512_fmadd_ps(a, b1, acc[r][1]);
        }
    }

    if (rows == MR) {
        if (first) {
#pragma GCC unroll 12
            for (int r = 0; r < MR; r++) {
                float* cr = c + (size_t)r * ldc;
                _mm512_storeu_ps(cr,      acc[r][0]);
                _mm512_storeu_ps(cr + 16, acc[r][1]);
            }
        } else {
#pragma GCC unroll 12
            for (int r = 0; r < MR; r++) {
                float* cr = c + (size_t)r * ldc;
                _mm512_storeu_ps(cr,      _mm512_add_ps(_mm512_loadu_ps(cr),      acc[r][0]));
                _mm512_storeu_ps(cr + 16, _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc[r][1]));
            }
        }
    } else {
        /* Edge tile: spill accumulators and copy only valid rows. */
        float tmp[MR][NR] __attribute__((aligned(64)));
#pragma GCC unroll 12
        for (int r = 0; r < MR; r++) {
            _mm512_store_ps(&tmp[r][0],  acc[r][0]);
            _mm512_store_ps(&tmp[r][16], acc[r][1]);
        }
        for (int r = 0; r < rows; r++) {
            float* cr = c + (size_t)r * ldc;
            for (int j = 0; j < NR; j++)
                cr[j] = first ? tmp[r][j] : cr[j] + tmp[r][j];
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    size_t packA_sz = (size_t)MC * KC * sizeof(float);
    size_t packB_sz = (size_t)KC * NC * sizeof(float);
    float* packA = (float*)aligned_alloc(64, packA_sz);
    float* packB = (float*)aligned_alloc(64, packB_sz);

    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;

        for (int pc = 0; pc < n; pc += KC) {
            int kc = (n - pc < KC) ? (n - pc) : KC;
            int first = (pc == 0);

            /* Pack B block (kc x nc) into strips of kc x NR (k-major). */
            for (int j0 = 0; j0 < nc; j0 += NR) {
                float* dst = packB + (size_t)(j0 / NR) * kc * NR;
                for (int k = 0; k < kc; k++) {
                    const float* src = B + (size_t)(pc + k) * n + jc + j0;
                    memcpy(dst + k * NR, src, NR * sizeof(float));
                }
            }

            for (int ic = 0; ic < n; ic += MC) {
                int mc = (n - ic < MC) ? (n - ic) : MC;

                /* Pack A block (mc x kc) into strips of MR x kc (k-major),
                   zero-padding partial strips. */
                for (int i0 = 0; i0 < mc; i0 += MR) {
                    int rows = (mc - i0 < MR) ? (mc - i0) : MR;
                    float* dst = packA + (size_t)(i0 / MR) * kc * MR;
                    for (int r = 0; r < MR; r++) {
                        if (r < rows) {
                            const float* src = A + (size_t)(ic + i0 + r) * n + pc;
                            for (int k = 0; k < kc; k++)
                                dst[k * MR + r] = src[k];
                        } else {
                            for (int k = 0; k < kc; k++)
                                dst[k * MR + r] = 0.0f;
                        }
                    }
                }

                /* Macro-kernel: loop over micro-tiles. */
                for (int j0 = 0; j0 < nc; j0 += NR) {
                    const float* pb = packB + (size_t)(j0 / NR) * kc * NR;
                    for (int i0 = 0; i0 < mc; i0 += MR) {
                        int rows = (mc - i0 < MR) ? (mc - i0) : MR;
                        const float* pa = packA + (size_t)(i0 / MR) * kc * MR;
                        float* c = C + (size_t)(ic + i0) * n + jc + j0;
                        micro_kernel(kc, pa, pb, c, n, rows, first);
                    }
                }
            }
        }
    }

    free(packA);
    free(packB);
}
