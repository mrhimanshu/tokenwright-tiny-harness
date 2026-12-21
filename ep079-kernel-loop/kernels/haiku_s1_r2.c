#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/*
 * Single-threaded SGEMM: C = A * B, row-major n x n float32.
 * Blocking (GotoBLAS style):
 *   - B panel kc x nc packed into NR-wide micro-panels (B micro-panel ~16 KB -> L1)
 *   - A block mc x kc packed into MR-tall micro-panels (zero-padded at edges)
 * Microkernel: MR=12 rows x NR=32 columns (2 zmm per row), 24 accumulators.
 * The first K-block stores directly into C, so no memset is needed.
 */

#define MR 12
#define NR 32
#define MC 96      /* multiple of MR */
#define KC 128
#define NC 1024

static inline void kern_12x32(int kc,
                              const float* restrict a,
                              const float* restrict b,
                              float* restrict c, int ldc,
                              int mv, int first)
{
    __m512 acc[MR][2];
#pragma GCC unroll 12
    for (int i = 0; i < MR; i++) {
        acc[i][0] = _mm512_setzero_ps();
        acc[i][1] = _mm512_setzero_ps();
    }

    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            __m512 ai = _mm512_set1_ps(a[i]);
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);
        }
        a += MR;
        b += NR;
    }

    if (mv == MR) {
        if (first) {
#pragma GCC unroll 12
            for (int i = 0; i < MR; i++) {
                float* cr = c + (size_t)i * ldc;
                _mm512_storeu_ps(cr,      acc[i][0]);
                _mm512_storeu_ps(cr + 16, acc[i][1]);
            }
        } else {
#pragma GCC unroll 12
            for (int i = 0; i < MR; i++) {
                float* cr = c + (size_t)i * ldc;
                _mm512_storeu_ps(cr,
                    _mm512_add_ps(_mm512_loadu_ps(cr), acc[i][0]));
                _mm512_storeu_ps(cr + 16,
                    _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc[i][1]));
            }
        }
    } else {
        /* Partial tile: only mv rows are valid. */
        float t[MR][NR] __attribute__((aligned(64)));
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            _mm512_store_ps(&t[i][0],  acc[i][0]);
            _mm512_store_ps(&t[i][16], acc[i][1]);
        }
        for (int i = 0; i < mv; i++) {
            float* cr = c + (size_t)i * ldc;
            for (int j = 0; j < NR; j++) {
                cr[j] = first ? t[i][j] : cr[j] + t[i][j];
            }
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    size_t apsz = (size_t)((MC + MR - 1) / MR) * MR * KC;
    size_t bpsz = (size_t)KC * NC;
    float* Ap = (float*)aligned_alloc(64, sizeof(float) * apsz);
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * bpsz);

    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;

        for (int pc = 0; pc < n; pc += KC) {
            int kc = (n - pc < KC) ? (n - pc) : KC;
            int first = (pc == 0);

            /* Pack B panel: kc x nc into NR-wide micro-panels. nc is a multiple of 32. */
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
                int npan = (mc + MR - 1) / MR;

                /* Pack A block: mc x kc into MR-tall micro-panels, zero-padded. */
                for (int p = 0; p < npan; p++) {
                    float* dst = Ap + (size_t)p * MR * kc;
                    int r0 = ic + p * MR;
                    int mv = (mc - p * MR < MR) ? (mc - p * MR) : MR;
                    for (int k = 0; k < kc; k++) {
                        float* d = dst + (size_t)k * MR;
                        for (int i = 0; i < MR; i++) {
                            d[i] = (i < mv)
                                 ? A[(size_t)(r0 + i) * n + pc + k]
                                 : 0.0f;
                        }
                    }
                }

                /* Macro-kernel: B micro-panel outer (stays in L1), A micro-panels inner. */
                for (int q = 0; q < nc / NR; q++) {
                    const float* bp = Bp + (size_t)q * NR * kc;
                    for (int p = 0; p < npan; p++) {
                        const float* ap = Ap + (size_t)p * MR * kc;
                        int mv = (mc - p * MR < MR) ? (mc - p * MR) : MR;
                        float* cp = C + (size_t)(ic + p * MR) * n + jc + q * NR;
                        kern_12x32(kc, ap, bp, cp, n, mv, first);
                    }
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
