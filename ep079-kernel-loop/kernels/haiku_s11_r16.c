#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/*
 * Single-threaded SGEMM: C = A * B, row-major n x n, n multiple of 64.
 * GotoBLAS-style blocking, packed panels, AVX-512 micro-kernel.
 *   MR = 12 rows of A, NR = 32 columns of B (2 zmm), 24 accumulators.
 *   Per k-step: 2 B loads + 12 broadcasts for 24 FMAs.
 * KC = 128 halves the number of passes over C compared with KC = 64.
 * Loop order jc -> pc -> ic: each packed B block (KC x NC) is built once
 * per (jc, pc) and reused across all row blocks of A.
 * Edge row strips are zero-padded in packA; only valid rows are stored.
 * The first K-block (pc == 0) writes C directly, so C is never pre-zeroed.
 */

#define MR 12
#define NR 32
#define KC 128
#define MC 96
#define NC 512

static inline void micro_kernel(int kc, const float* restrict pa,
                                const float* restrict pb,
                                float* restrict c, int ldc, int mr, int first)
{
    __m512 acc[MR][2];
#pragma GCC unroll 12
    for (int r = 0; r < MR; r++) {
        acc[r][0] = _mm512_setzero_ps();
        acc[r][1] = _mm512_setzero_ps();
    }

    for (int k = 0; k < kc; k++) {
        const float* bk = pb + k * NR;
        __m512 b0 = _mm512_load_ps(bk);
        __m512 b1 = _mm512_load_ps(bk + 16);
        const float* ak = pa + k * MR;
#pragma GCC unroll 12
        for (int r = 0; r < MR; r++) {
            __m512 a = _mm512_set1_ps(ak[r]);
            acc[r][0] = _mm512_fmadd_ps(a, b0, acc[r][0]);
            acc[r][1] = _mm512_fmadd_ps(a, b1, acc[r][1]);
        }
    }

    if (mr == MR) {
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
                _mm512_storeu_ps(cr,
                    _mm512_add_ps(_mm512_loadu_ps(cr), acc[r][0]));
                _mm512_storeu_ps(cr + 16,
                    _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc[r][1]));
            }
        }
    } else {
        float t[MR][NR] __attribute__((aligned(64)));
#pragma GCC unroll 12
        for (int r = 0; r < MR; r++) {
            _mm512_store_ps(&t[r][0],  acc[r][0]);
            _mm512_store_ps(&t[r][16], acc[r][1]);
        }
        for (int r = 0; r < mr; r++) {
            float* cr = c + (size_t)r * ldc;
            if (first) {
                for (int j = 0; j < NR; j++) cr[j] = t[r][j];
            } else {
                for (int j = 0; j < NR; j++) cr[j] += t[r][j];
            }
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
                int w = (nc - j0 < NR) ? (nc - j0) : NR;
                float* dst = packB + (size_t)(j0 / NR) * kc * NR;
                for (int k = 0; k < kc; k++) {
                    const float* src = B + (size_t)(pc + k) * n + jc + j0;
                    memcpy(dst + k * NR, src, w * sizeof(float));
                    for (int j = w; j < NR; j++) dst[k * NR + j] = 0.0f;
                }
            }

            for (int ic = 0; ic < n; ic += MC) {
                int mc = (n - ic < MC) ? (n - ic) : MC;
                int nstrips = (mc + MR - 1) / MR;

                /* Pack A block into strips of MR x kc, k-major, zero-padded. */
                for (int s = 0; s < nstrips; s++) {
                    float* dst = packA + (size_t)s * kc * MR;
                    for (int r = 0; r < MR; r++) {
                        int row = ic + s * MR + r;
                        if (row < n) {
                            const float* src = A + (size_t)row * n + pc;
                            for (int k = 0; k < kc; k++)
                                dst[k * MR + r] = src[k];
                        } else {
                            for (int k = 0; k < kc; k++)
                                dst[k * MR + r] = 0.0f;
                        }
                    }
                }

                /* B micro-panel stays in L1 while all A strips stream past. */
                for (int j0 = 0; j0 < nc; j0 += NR) {
                    const float* pb = packB + (size_t)(j0 / NR) * kc * NR;
                    for (int s = 0; s < nstrips; s++) {
                        int i0 = s * MR;
                        int mr = (mc - i0 < MR) ? (mc - i0) : MR;
                        const float* pa = packA + (size_t)s * kc * MR;
                        float* c = C + (size_t)(ic + i0) * n + jc + j0;
                        micro_kernel(kc, pa, pb, c, n, mr, first);
                    }
                }
            }
        }
    }

    free(packA);
    free(packB);
}
