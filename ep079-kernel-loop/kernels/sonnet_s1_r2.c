#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 6
#define NR 64
#define KC 96
#define MC 192   /* multiple of MR */
#define NC 512   /* multiple of NR */

__attribute__((noinline))
static void kern(int kc, const float *restrict a, const float *restrict b,
                 float *restrict c, int ldc, int acc)
{
    __m512 r[MR][4];
#pragma GCC unroll 6
    for (int i = 0; i < MR; i++) {
        r[i][0] = _mm512_setzero_ps();
        r[i][1] = _mm512_setzero_ps();
        r[i][2] = _mm512_setzero_ps();
        r[i][3] = _mm512_setzero_ps();
    }
    if (acc) {
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            const char *cp = (const char *)(c + (size_t)i * ldc);
            _mm_prefetch(cp, _MM_HINT_T0);
            _mm_prefetch(cp + 64, _MM_HINT_T0);
            _mm_prefetch(cp + 128, _MM_HINT_T0);
            _mm_prefetch(cp + 192, _MM_HINT_T0);
        }
    }
#pragma GCC unroll 2
    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
        __m512 b2 = _mm512_load_ps(b + 32);
        __m512 b3 = _mm512_load_ps(b + 48);
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            __m512 av = _mm512_set1_ps(a[i]);
            r[i][0] = _mm512_fmadd_ps(av, b0, r[i][0]);
            r[i][1] = _mm512_fmadd_ps(av, b1, r[i][1]);
            r[i][2] = _mm512_fmadd_ps(av, b2, r[i][2]);
            r[i][3] = _mm512_fmadd_ps(av, b3, r[i][3]);
        }
        a += MR;
        b += NR;
    }
    if (acc) {
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            float *cp = c + (size_t)i * ldc;
            _mm512_storeu_ps(cp,      _mm512_add_ps(r[i][0], _mm512_loadu_ps(cp)));
            _mm512_storeu_ps(cp + 16, _mm512_add_ps(r[i][1], _mm512_loadu_ps(cp + 16)));
            _mm512_storeu_ps(cp + 32, _mm512_add_ps(r[i][2], _mm512_loadu_ps(cp + 32)));
            _mm512_storeu_ps(cp + 48, _mm512_add_ps(r[i][3], _mm512_loadu_ps(cp + 48)));
        }
    } else {
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            float *cp = c + (size_t)i * ldc;
            _mm512_storeu_ps(cp,      r[i][0]);
            _mm512_storeu_ps(cp + 16, r[i][1]);
            _mm512_storeu_ps(cp + 32, r[i][2]);
            _mm512_storeu_ps(cp + 48, r[i][3]);
        }
    }
}

void sgemm(int n, const float *A, const float *B, float *C)
{
    float *Ap = (float *)aligned_alloc(64, sizeof(float) * MC * KC + 64);
    float *Bp = (float *)aligned_alloc(64, sizeof(float) * KC * NC);
    float tmp[MR * NR] __attribute__((aligned(64)));

    for (int jc = 0; jc < n; jc += NC) {
        int nc = n - jc < NC ? n - jc : NC;
        int npan = nc / NR;
        for (int pc = 0; pc < n; pc += KC) {
            int kc = n - pc < KC ? n - pc : KC;
            int acc = pc > 0;
            /* pack B */
            for (int jp = 0; jp < npan; jp++) {
                float *dst = Bp + (size_t)jp * kc * NR;
                const float *src = B + (size_t)pc * n + jc + jp * NR;
                for (int k = 0; k < kc; k++) {
                    const float *s = src + (size_t)k * n;
                    _mm512_store_ps(dst + k * NR,      _mm512_loadu_ps(s));
                    _mm512_store_ps(dst + k * NR + 16, _mm512_loadu_ps(s + 16));
                    _mm512_store_ps(dst + k * NR + 32, _mm512_loadu_ps(s + 32));
                    _mm512_store_ps(dst + k * NR + 48, _mm512_loadu_ps(s + 48));
                }
            }
            for (int ic = 0; ic < n; ic += MC) {
                int mc = n - ic < MC ? n - ic : MC;
                int mpan = (mc + MR - 1) / MR;
                /* pack A */
                for (int ip = 0; ip < mpan; ip++) {
                    int mr = mc - ip * MR < MR ? mc - ip * MR : MR;
                    float *dst = Ap + (size_t)ip * kc * MR;
                    for (int i = 0; i < MR; i++) {
                        if (i < mr) {
                            const float *src = A + (size_t)(ic + ip * MR + i) * n + pc;
                            for (int k = 0; k < kc; k++) dst[k * MR + i] = src[k];
                        } else {
                            for (int k = 0; k < kc; k++) dst[k * MR + i] = 0.0f;
                        }
                    }
                }
                for (int jp = 0; jp < npan; jp++) {
                    const float *bp = Bp + (size_t)jp * kc * NR;
                    for (int ip = 0; ip < mpan; ip++) {
                        int mr = mc - ip * MR < MR ? mc - ip * MR : MR;
                        const float *ap = Ap + (size_t)ip * kc * MR;
                        float *cp = C + (size_t)(ic + ip * MR) * n + jc + jp * NR;
                        if (mr == MR) {
                            kern(kc, ap, bp, cp, n, acc);
                        } else {
                            if (acc) {
                                for (int i = 0; i < mr; i++)
                                    memcpy(tmp + i * NR, cp + (size_t)i * n, NR * sizeof(float));
                            }
                            kern(kc, ap, bp, tmp, NR, acc);
                            for (int i = 0; i < mr; i++)
                                memcpy(cp + (size_t)i * n, tmp + i * NR, NR * sizeof(float));
                        }
                    }
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
