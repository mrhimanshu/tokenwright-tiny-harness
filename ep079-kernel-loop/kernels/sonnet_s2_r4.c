#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 12
#define NR 32
#define KC 128
#define MC 192
#define NC 256

static inline __attribute__((always_inline))
void ukernel(int kc, const float *restrict Ap, const float *restrict Bp,
             float *restrict C, int ldc, int first, int pf)
{
    __m512 acc0[MR], acc1[MR];
    if (pf) {
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            _mm_prefetch((const char *)(C + (size_t)i * ldc), _MM_HINT_T0);
            _mm_prefetch((const char *)(C + (size_t)i * ldc + 16), _MM_HINT_T0);
        }
    }
#pragma GCC unroll 12
    for (int i = 0; i < MR; i++) {
        acc0[i] = _mm512_setzero_ps();
        acc1[i] = _mm512_setzero_ps();
    }
#pragma GCC unroll 4
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(Bp + p * NR);
        __m512 b1 = _mm512_load_ps(Bp + p * NR + 16);
        const float *a = Ap + p * MR;
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            __m512 av = _mm512_set1_ps(a[i]);
            acc0[i] = _mm512_fmadd_ps(av, b0, acc0[i]);
            acc1[i] = _mm512_fmadd_ps(av, b1, acc1[i]);
        }
    }
#pragma GCC unroll 12
    for (int i = 0; i < MR; i++) {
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

static void uk_full(int kc, const float *Ap, const float *Bp, float *C, int ldc, int first)
{ ukernel(kc, Ap, Bp, C, ldc, first, 1); }
static void uk_tmp(int kc, const float *Ap, const float *Bp, float *C, int ldc, int first)
{ ukernel(kc, Ap, Bp, C, ldc, first, 0); }

void sgemm(int n, const float *A, const float *B, float *C)
{
    float *Ap = (float *)aligned_alloc(64, ((size_t)(n + MR) * KC * sizeof(float) + 63) / 64 * 64);
    float *Bp = (float *)aligned_alloc(64, (size_t)KC * NC * sizeof(float));
    float tmp[MR * NR] __attribute__((aligned(64)));

    for (int pc = 0; pc < n; pc += KC) {
        int kc = n - pc < KC ? n - pc : KC;
        int first = (pc == 0);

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
                        d[p * MR] = s[p];
                }
                for (int i = mr; i < MR; i++) {
                    float *d = dst + i;
                    for (int p = 0; p < kc; p++)
                        d[p * MR] = 0.0f;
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
                        const float *ap = Ablk + (size_t)ir * kc;
                        float *c = C + (size_t)(ic + ir) * n + jc + jr;
                        if (rem >= MR) {
                            uk_full(kc, ap, bp, c, n, first);
                        } else {
                            uk_tmp(kc, ap, bp, tmp, NR, 1);
                            for (int i = 0; i < rem; i++) {
                                float *cc = c + (size_t)i * n;
                                const float *t = tmp + i * NR;
                                if (first) {
                                    _mm512_storeu_ps(cc, _mm512_load_ps(t));
                                    _mm512_storeu_ps(cc + 16, _mm512_load_ps(t + 16));
                                } else {
                                    _mm512_storeu_ps(cc, _mm512_add_ps(_mm512_loadu_ps(cc), _mm512_load_ps(t)));
                                    _mm512_storeu_ps(cc + 16, _mm512_add_ps(_mm512_loadu_ps(cc + 16), _mm512_load_ps(t + 16)));
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
