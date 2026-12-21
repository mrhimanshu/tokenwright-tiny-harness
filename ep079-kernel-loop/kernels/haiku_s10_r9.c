#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* Register block: 8 x 32 (16 zmm accumulators, 2 B loads, 1 broadcast).
   n is a multiple of 64, so MR = 8 and NR = 32 always divide evenly. */
#define MR 8
#define NR 32
#define KC 128    /* B micro-panel = KC*NR*4 = 16 KB, resident in L1 */
#define MC 256    /* A block = MC*KC*4 = 128 KB, resident in L2 */

/* C[8 x 32] (+)= Ap[kc x 8] * Bp[kc x 32]
   a: packed A panel, a[k*MR + i]
   b: packed B panel, b[k*NR + j]
   c: row-major output, leading dimension ldc
   load: if nonzero, accumulate onto existing C; else start from zero */
static inline void kern(int kc, const float* __restrict a, const float* __restrict b,
                        float* __restrict c, int ldc, int load)
{
    __m512 acc[MR][2];
    if (load) {
#pragma GCC unroll 8
        for (int i = 0; i < MR; i++) {
            acc[i][0] = _mm512_loadu_ps(c + (size_t)i * ldc);
            acc[i][1] = _mm512_loadu_ps(c + (size_t)i * ldc + 16);
        }
    } else {
#pragma GCC unroll 8
        for (int i = 0; i < MR; i++) {
            acc[i][0] = _mm512_setzero_ps();
            acc[i][1] = _mm512_setzero_ps();
        }
    }

    int k = 0;
    for (; k + 4 <= kc; k += 4) {
#pragma GCC unroll 4
        for (int u = 0; u < 4; u++) {
            const float* bk = b + (k + u) * NR;
            __m512 b0 = _mm512_load_ps(bk);
            __m512 b1 = _mm512_load_ps(bk + 16);
            const float* ak = a + (k + u) * MR;
#pragma GCC unroll 8
            for (int i = 0; i < MR; i++) {
                __m512 ai = _mm512_set1_ps(ak[i]);
                acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);
                acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);
            }
        }
    }
    for (; k < kc; k++) {
        const float* bk = b + k * NR;
        __m512 b0 = _mm512_load_ps(bk);
        __m512 b1 = _mm512_load_ps(bk + 16);
        const float* ak = a + k * MR;
#pragma GCC unroll 8
        for (int i = 0; i < MR; i++) {
            __m512 ai = _mm512_set1_ps(ak[i]);
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);
        }
    }

#pragma GCC unroll 8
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

        /* Pack B[pc:pc+kc, :] into NR-wide column panels, layout [k][j] */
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
            int nb = mc / MR;

            /* Pack A[ic:ic+mc, pc:pc+kc] into MR-tall panels, layout [k][i] */
            for (int ib = 0; ib < nb; ib++) {
                float* dst = Ap + (size_t)ib * kc * MR;
                for (int i = 0; i < MR; i++) {
                    const float* src = A + (size_t)(ic + ib * MR + i) * n + pc;
                    for (int k = 0; k < kc; k++)
                        dst[k * MR + i] = src[k];
                }
            }

            /* For each B micro-panel (L1-resident), sweep all A panels (L2) */
            for (int jb = 0; jb < n / NR; jb++) {
                const float* bpanel = Bp + (size_t)jb * kc * NR;
                for (int ib = 0; ib < nb; ib++) {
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
