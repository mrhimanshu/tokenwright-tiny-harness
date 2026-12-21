#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define NR 32
#define KC 256
#define MC 192

/* Microkernel: C[MR x 32] (+)= Ap[kc x MR] * Bp[kc x 32]
   a: packed A panel, a[k*MR + i]
   b: packed B panel, b[k*32 + j]
   c: row-major output with leading dimension ldc
   first: if nonzero, start from zero instead of loading C */
static inline __attribute__((always_inline))
void kern_gen(int MR, int kc, const float* __restrict a, const float* __restrict b,
              float* __restrict c, int ldc, int first)
{
    __m512 acc[12][2];
    if (first) {
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            acc[i][0] = _mm512_setzero_ps();
            acc[i][1] = _mm512_setzero_ps();
        }
    } else {
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            acc[i][0] = _mm512_loadu_ps(c + (size_t)i * ldc);
            acc[i][1] = _mm512_loadu_ps(c + (size_t)i * ldc + 16);
        }
    }

    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_loadu_ps(b + k * NR);
        __m512 b1 = _mm512_loadu_ps(b + k * NR + 16);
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

static inline int panel_h(int rem)
{
    if (rem >= 12) return 12;
    if (rem >= 8) return 8;
    return 4;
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

            /* Pack A[ic:ic+mc, pc:pc+kc] into row panels of height h.
               Panel starting at local row r is stored at Ap + r*kc,
               layout [k][i] with h entries per k. */
            {
                int r = 0;
                while (r < mc) {
                    int h = panel_h(mc - r);
                    float* dst = Ap + (size_t)r * kc;
                    for (int k = 0; k < kc; k++) {
                        for (int i = 0; i < h; i++) {
                            dst[k * h + i] = A[(size_t)(ic + r + i) * n + pc + k];
                        }
                    }
                    r += h;
                }
            }

            for (int jb = 0; jb < n / NR; jb++) {
                const float* bpanel = Bp + (size_t)jb * kc * NR;
                int r = 0;
                while (r < mc) {
                    int h = panel_h(mc - r);
                    const float* apanel = Ap + (size_t)r * kc;
                    float* cblk = C + (size_t)(ic + r) * n + jb * NR;
                    int first = (pc == 0);
                    if (h == 12)
                        kern_gen(12, kc, apanel, bpanel, cblk, n, first);
                    else if (h == 8)
                        kern_gen(8, kc, apanel, bpanel, cblk, n, first);
                    else
                        kern_gen(4, kc, apanel, bpanel, cblk, n, first);
                    r += h;
                }
            }
        }
    }

    free(Bp);
    free(Ap);
}
