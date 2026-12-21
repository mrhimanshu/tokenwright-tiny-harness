#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/*
 * Single-threaded SGEMM: C = A * B, row-major n x n float32.
 * Blocking: NC x KC panels of B, MC x KC panels of A, packed.
 * Microkernel: MR=8 rows x NR=32 columns (2 zmm per row), 16 accumulators.
 * n is a multiple of 64, so all block edges are multiples of 8 / 32.
 */

#define MR 8
#define NR 32
#define MC 128
#define KC 256
#define NC 1024

static inline void kern_8x32(int kc, const float* restrict a,
                             const float* restrict b,
                             float* restrict c, int ldc)
{
    __m512 acc[MR][2];
#pragma GCC unroll 8
    for (int i = 0; i < MR; i++) {
        acc[i][0] = _mm512_setzero_ps();
        acc[i][1] = _mm512_setzero_ps();
    }

    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
#pragma GCC unroll 8
        for (int i = 0; i < MR; i++) {
            __m512 ai = _mm512_set1_ps(a[i]);
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);
        }
        a += MR;
        b += NR;
    }

#pragma GCC unroll 8
    for (int i = 0; i < MR; i++) {
        float* cr = c + (size_t)i * ldc;
        _mm512_storeu_ps(cr,      _mm512_add_ps(_mm512_loadu_ps(cr),      acc[i][0]));
        _mm512_storeu_ps(cr + 16, _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc[i][1]));
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    memset(C, 0, sizeof(float) * (size_t)n * (size_t)n);

    float* Ap = (float*)aligned_alloc(64, sizeof(float) * MC * KC);
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * KC * NC);

    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;

        for (int pc = 0; pc < n; pc += KC) {
            int kc = (n - pc < KC) ? (n - pc) : KC;

            /* Pack B panel: kc x nc into NR-wide micro-panels. */
            for (int q = 0; q < nc / NR; q++) {
                float* dst = Bp + (size_t)q * NR * kc;
                for (int k = 0; k < kc; k++) {
                    memcpy(dst + (size_t)k * NR,
                           B + (size_t)(pc + k) * n + jc + q * NR,
                           sizeof(float) * NR);
                }
            }

            for (int ic = 0; ic < n; ic += MC) {
                int mc = (n - ic < MC) ? (n - ic) : MC;

                /* Pack A block: mc x kc into MR-tall micro-panels. */
                for (int p = 0; p < mc / MR; p++) {
                    float* dst = Ap + (size_t)p * MR * kc;
                    for (int k = 0; k < kc; k++) {
                        for (int i = 0; i < MR; i++) {
                            dst[(size_t)k * MR + i] =
                                A[(size_t)(ic + p * MR + i) * n + pc + k];
                        }
                    }
                }

                /* Macro-kernel. */
                for (int q = 0; q < nc / NR; q++) {
                    const float* bp = Bp + (size_t)q * NR * kc;
                    for (int p = 0; p < mc / MR; p++) {
                        const float* ap = Ap + (size_t)p * MR * kc;
                        float* cp = C + (size_t)(ic + p * MR) * n + jc + q * NR;
                        kern_8x32(kc, ap, bp, cp, n);
                    }
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
