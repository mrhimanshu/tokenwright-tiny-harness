#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 12
#define NR 32
#define KC 128
#define MC 192   /* multiple of MR */
#define NC 512   /* multiple of NR */

__attribute__((noinline))
static void kern(int kc, const float *restrict a, const float *restrict b,
                 float *restrict c, int ldc, int acc)
{
    __m512 r[MR][2];
    if (acc) {
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            const char *cp = (const char *)(c + (size_t)i * ldc);
            _mm_prefetch(cp, _MM_HINT_T0);
            _mm_prefetch(cp + 64, _MM_HINT_T0);
        }
    }
#pragma GCC unroll 12
    for (int i = 0; i < MR; i++) {
        r[i][0] = _mm512_setzero_ps();
        r[i][1] = _mm512_setzero_ps();
    }
#pragma GCC unroll 2
    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            __m512 av = _mm512_set1_ps(a[i]);
            r[i][0] = _mm512_fmadd_ps(av, b0, r[i][0]);
            r[i][1] = _mm512_fmadd_ps(av, b1, r[i][1]);
        }
        a += MR;
        b += NR;
    }
    if (acc) {
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            float *cp = c + (size_t)i * ldc;
            _mm512_storeu_ps(cp, _mm512_add_ps(r[i][0], _mm512_loadu_ps(cp)));
            _mm512_storeu_ps(cp + 16, _mm512_add_ps(r[i][1], _mm512_loadu_ps(cp + 16)));
        }
    } else {
#pragma GCC unroll 12
        for (int i = 0; i < MR; i++) {
            float *cp = c + (size_t)i * ldc;
            _mm512_storeu_ps(cp, r[i][0]);
            _mm512_storeu_ps(cp + 16, r[i][1]);
        }
    }
}

static void pack_a_full(const float *src, int n, int kc, float *dst)
{
    for (int k = 0; k < kc; k += 4) {
#pragma GCC unroll 3
        for (int g = 0; g < 3; g++) {
            const float *s = src + (size_t)(g * 4) * n + k;
            __m128 x0 = _mm_loadu_ps(s);
            __m128 x1 = _mm_loadu_ps(s + n);
            __m128 x2 = _mm_loadu_ps(s + 2 * (size_t)n);
            __m128 x3 = _mm_loadu_ps(s + 3 * (size_t)n);
            _MM_TRANSPOSE4_PS(x0, x1, x2, x3);
            float *d = dst + (size_t)k * MR + g * 4;
            _mm_storeu_ps(d, x0);
            _mm_storeu_ps(d + MR, x1);
            _mm_storeu_ps(d + 2 * MR, x2);
            _mm_storeu_ps(d + 3 * MR, x3);
        }
    }
}

void sgemm(int n, const float *A, const float *B, float *C)
{
    float *Ap = (float *)aligned_alloc(64, sizeof(float) * MC * KC);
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
                    _mm512_store_ps(dst + k * NR, _mm512_loadu_ps(src + (size_t)k * n));
                    _mm512_store_ps(dst + k * NR + 16, _mm512_loadu_ps(src + (size_t)k * n + 16));
                }
            }
            for (int ic = 0; ic < n; ic += MC) {
                int mc = n - ic < MC ? n - ic : MC;
                int mpan = (mc + MR - 1) / MR;
                /* pack A */
                for (int ip = 0; ip < mpan; ip++) {
                    int mr = mc - ip * MR < MR ? mc - ip * MR : MR;
                    float *dst = Ap + (size_t)ip * kc * MR;
                    if (mr == MR) {
                        pack_a_full(A + (size_t)(ic + ip * MR) * n + pc, n, kc, dst);
                    } else {
                        for (int i = 0; i < MR; i++) {
                            if (i < mr) {
                                const float *src = A + (size_t)(ic + ip * MR + i) * n + pc;
                                for (int k = 0; k < kc; k++) dst[k * MR + i] = src[k];
                            } else {
                                for (int k = 0; k < kc; k++) dst[k * MR + i] = 0.0f;
                            }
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
