#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 12
#define NR 32
#define KC 128
#define MC 192
#define NC 512

static inline __attribute__((always_inline))
void ukernel(int mr, int kc, const float *restrict Ap, const float *restrict Bp,
             float *restrict C, int ldc, int first)
{
    __m512 acc0[MR], acc1[MR];
#pragma GCC unroll 12
    for (int i = 0; i < mr; i++) {
        acc0[i] = _mm512_setzero_ps();
        acc1[i] = _mm512_setzero_ps();
    }
#pragma GCC unroll 4
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(Bp + p * NR);
        __m512 b1 = _mm512_load_ps(Bp + p * NR + 16);
        const float *a = Ap + p * mr;
#pragma GCC unroll 12
        for (int i = 0; i < mr; i++) {
            __m512 av = _mm512_set1_ps(a[i]);
            acc0[i] = _mm512_fmadd_ps(av, b0, acc0[i]);
            acc1[i] = _mm512_fmadd_ps(av, b1, acc1[i]);
        }
    }
#pragma GCC unroll 12
    for (int i = 0; i < mr; i++) {
        float *c = C + (size_t)i * ldc;
        if (first) {
            _mm512_storeu_ps(c, acc0[i]);
            _mm512_storeu_ps(c + 16, acc1[i]);
        } else {
            _mm512_storeu_ps(c, _mm512_add_ps(_mm512_loadu_ps(c), acc0[i]));
            _mm512_storeu_ps(c + 16, _mm512_add_ps(_mm512_loadu_ps(c + 16), acc1[i]));
        }
    }
}

static void uk12(int kc, const float *Ap, const float *Bp, float *C, int ldc, int first)
{ ukernel(12, kc, Ap, Bp, C, ldc, first); }
static void uk8(int kc, const float *Ap, const float *Bp, float *C, int ldc, int first)
{ ukernel(8, kc, Ap, Bp, C, ldc, first); }
static void uk4(int kc, const float *Ap, const float *Bp, float *C, int ldc, int first)
{ ukernel(4, kc, Ap, Bp, C, ldc, first); }

void sgemm(int n, const float *A, const float *B, float *C)
{
    float *Ap = (float *)aligned_alloc(64, (size_t)n * KC * sizeof(float));
    float *Bp = (float *)aligned_alloc(64, (size_t)KC * NC * sizeof(float));

    for (int pc = 0; pc < n; pc += KC) {
        int kc = n - pc < KC ? n - pc : KC;
        int first = (pc == 0);

        /* pack all of A[:, pc:pc+kc] once, in MC blocks of MR-row micro-panels */
        for (int ic = 0; ic < n; ic += MC) {
            int mc = n - ic < MC ? n - ic : MC;
            for (int ir = 0; ir < mc; ir += MR) {
                int rem = mc - ir;
                int mr = rem >= MR ? MR : rem;
                float *dst = Ap + (size_t)ic * kc + (size_t)ir * kc;
                const float *src = A + (size_t)(ic + ir) * n + pc;
                for (int i = 0; i < mr; i++) {
                    const float *s = src + (size_t)i * n;
                    float *d = dst + i;
                    for (int p = 0; p < kc; p++)
                        d[p * mr] = s[p];
                }
            }
        }

        for (int jc = 0; jc < n; jc += NC) {
            int nc = n - jc < NC ? n - jc : NC;

            for (int jp = 0; jp < nc; jp += NR) {
                float *dst = Bp + (size_t)jp * kc;
                for (int p = 0; p < kc; p++) {
                    const float *src = B + (size_t)(pc + p) * n + jc + jp;
                    _mm512_store_ps(dst + p * NR, _mm512_loadu_ps(src));
                    _mm512_store_ps(dst + p * NR + 16, _mm512_loadu_ps(src + 16));
                }
            }

            for (int ic = 0; ic < n; ic += MC) {
                int mc = n - ic < MC ? n - ic : MC;
                const float *Ablk = Ap + (size_t)ic * kc;

                for (int jr = 0; jr < nc; jr += NR) {
                    const float *bp = Bp + (size_t)jr * kc;
                    for (int ir = 0; ir < mc; ir += MR) {
                        int rem = mc - ir;
                        int mr = rem >= MR ? MR : rem;
                        const float *ap = Ablk + (size_t)ir * kc;
                        float *c = C + (size_t)(ic + ir) * n + jc + jr;
                        if (mr == 12) uk12(kc, ap, bp, c, n, first);
                        else if (mr == 8) uk8(kc, ap, bp, c, n, first);
                        else uk4(kc, ap, bp, c, n, first);
                    }
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
