#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* 12 x 32 register block: 24 zmm accumulators, 2 B loads, 1 broadcast.
   n is always a multiple of 32, so only the M dimension has edges. */
#define MR 12
#define NR 32
#define KC 128
#define MC 120   /* multiple of MR */

/* C[12 x 32] (+)= Ap[kc x 12] * Bp[kc x 32]
   a: packed A panel, a[k*12 + i]
   b: packed B panel, b[k*32 + j], 16 KB for kc=128 (stays in L1)
   c: row-major output with leading dimension ldc
   load: if nonzero, accumulate onto existing C; else start from zero */
static inline void kern(int kc, const float* __restrict a, const float* __restrict b,
                        float* __restrict c, int ldc, int load)
{
    __m512 acc[MR][2];
    if (load) {
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            acc[i][0] = _mm512_loadu_ps(c + (size_t)i * ldc);
            acc[i][1] = _mm512_loadu_ps(c + (size_t)i * ldc + 16);
        }
    } else {
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            acc[i][0] = _mm512_setzero_ps();
            acc[i][1] = _mm512_setzero_ps();
        }
    }

    for (int k = 0; k < kc; k++) {
        const float* bk = b + k * NR;
        __m512 b0 = _mm512_load_ps(bk);
        __m512 b1 = _mm512_load_ps(bk + 16);
        const float* ak = a + k * MR;
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            __m512 ai = _mm512_set1_ps(ak[i]);
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);
        }
    }

#pragma GCC unroll 12
    for (int i = 0; i < MR; i++) {
        _mm512_storeu_ps(c + (size_t)i * ldc, acc[i][0]);
        _mm512_storeu_ps(c + (size_t)i * ldc + 16, acc[i][1]);
    }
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
            int nb = (mc + MR - 1) / MR;

            /* Pack A[ic:ic+mc, pc:pc+kc] into MR-tall panels: layout [k][i].
               Rows past the end of the matrix are zero-padded. */
            for (int ib = 0; ib < nb; ib++) {
                float* dst = Ap + (size_t)ib * kc * MR;
                for (int i = 0; i < MR; i++) {
                    int row = ic + ib * MR + i;
                    if (row < ic + mc) {
                        const float* src = A + (size_t)row * n + pc;
                        for (int k = 0; k < kc; k++)
                            dst[k * MR + i] = src[k];
                    } else {
                        for (int k = 0; k < kc; k++)
                            dst[k * MR + i] = 0.0f;
                    }
                }
            }

            /* Each B micro-panel stays in L1 while we sweep all A panels */
            for (int jb = 0; jb < n / NR; jb++) {
                const float* bpanel = Bp + (size_t)jb * kc * NR;
                for (int ib = 0; ib < nb; ib++) {
                    const float* apanel = Ap + (size_t)ib * kc * MR;
                    int rows = mc - ib * MR;
                    if (rows > MR) rows = MR;
                    float* cblk = C + (size_t)(ic + ib * MR) * n + jb * NR;

                    if (rows == MR) {
                        kern(kc, apanel, bpanel, cblk, n, pc != 0);
                    } else {
                        /* Edge: compute into a full tile, copy back valid rows */
                        for (int i = 0; i < MR; i++) {
                            for (int j = 0; j < NR; j++) {
                                tmp[i * NR + j] = (i < rows && pc != 0)
                                                  ? cblk[(size_t)i * n + j]
                                                  : 0.0f;
                            }
                        }
                        kern(kc, apanel, bpanel, tmp, NR, 1);
                        for (int i = 0; i < rows; i++) {
                            for (int j = 0; j < NR; j++)
                                cblk[(size_t)i * n + j] = tmp[i * NR + j];
                        }
                    }
                }
            }
        }
    }

    free(Bp);
    free(Ap);
}
