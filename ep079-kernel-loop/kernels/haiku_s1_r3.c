#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/*
 * Single-threaded SGEMM: C = A * B, row-major n x n float32.
 * GotoBLAS-style blocking:
 *   - B panel (KC x NC) packed into NR=32-wide micro-panels; one micro-panel
 *     (KC*NR*4 = 16 KB) stays in L1 while all A micro-panels stream past it.
 *   - A block (MC x KC) packed into MR=8-tall micro-panels (L2-resident).
 * Microkernel: 8 rows x 32 columns = 16 zmm accumulators.
 * n is a multiple of 64, so every block edge is a multiple of 8 / 32:
 * no partial-tile handling is needed. The first K-block stores into C
 * directly, so no memset is required.
 */

#define MR 8
#define NR 32
#define MC 128
#define KC 128
#define NC 1024

static inline void kern_8x32(int kc,
                             const float* restrict a,
                             const float* restrict b,
                             float* restrict c, int ldc, int first)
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

    if (first) {
#pragma GCC unroll 8
        for (int i = 0; i < MR; i++) {
            float* cr = c + (size_t)i * ldc;
            _mm512_storeu_ps(cr,      acc[i][0]);
            _mm512_storeu_ps(cr + 16, acc[i][1]);
        }
    } else {
#pragma GCC unroll 8
        for (int i = 0; i < MR; i++) {
            float* cr = c + (size_t)i * ldc;
            _mm512_storeu_ps(cr,
                _mm512_add_ps(_mm512_loadu_ps(cr), acc[i][0]));
            _mm512_storeu_ps(cr + 16,
                _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc[i][1]));
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Ap = (float*)aligned_alloc(64, sizeof(float) * (size_t)MC * KC);
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * (size_t)KC * NC);

    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;

        for (int pc = 0; pc < n; pc += KC) {
            int kc = (n - pc < KC) ? (n - pc) : KC;
            int first = (pc == 0);

            /* Pack B panel: kc x nc into NR-wide micro-panels (kc*NR floats each). */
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

                /* Pack A block: mc x kc into MR-tall micro-panels.
                 * Read each source row contiguously, scatter into panel. */
                for (int p = 0; p < mc / MR; p++) {
                    float* dst = Ap + (size_t)p * MR * kc;
                    for (int i = 0; i < MR; i++) {
                        const float* src =
                            A + (size_t)(ic + p * MR + i) * n + pc;
                        for (int k = 0; k < kc; k++) {
                            dst[(size_t)k * MR + i] = src[k];
                        }
                    }
                }

                /* Macro-kernel: B micro-panel outer (stays in L1), A inner. */
                for (int q = 0; q < nc / NR; q++) {
                    const float* bp = Bp + (size_t)q * NR * kc;
                    for (int p = 0; p < mc / MR; p++) {
                        const float* ap = Ap + (size_t)p * MR * kc;
                        float* cp = C + (size_t)(ic + p * MR) * n + jc + q * NR;
                        kern_8x32(kc, ap, bp, cp, n, first);
                    }
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
