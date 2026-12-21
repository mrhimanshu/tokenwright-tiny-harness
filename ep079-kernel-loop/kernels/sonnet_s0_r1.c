#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 8
#define NR 32
#define KC 128
#define MC 128
#define NC 512

static inline void kernel(int kc, const float *restrict a, const float *restrict b,
                          float *restrict C, int ldc, int first)
{
    __m512 c00 = _mm512_setzero_ps(), c01 = c00;
    __m512 c10 = c00, c11 = c00, c20 = c00, c21 = c00, c30 = c00, c31 = c00;
    __m512 c40 = c00, c41 = c00, c50 = c00, c51 = c00, c60 = c00, c61 = c00;
    __m512 c70 = c00, c71 = c00;

#pragma GCC unroll 4
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
        __m512 x;
        x = _mm512_set1_ps(a[0]); c00 = _mm512_fmadd_ps(x, b0, c00); c01 = _mm512_fmadd_ps(x, b1, c01);
        x = _mm512_set1_ps(a[1]); c10 = _mm512_fmadd_ps(x, b0, c10); c11 = _mm512_fmadd_ps(x, b1, c11);
        x = _mm512_set1_ps(a[2]); c20 = _mm512_fmadd_ps(x, b0, c20); c21 = _mm512_fmadd_ps(x, b1, c21);
        x = _mm512_set1_ps(a[3]); c30 = _mm512_fmadd_ps(x, b0, c30); c31 = _mm512_fmadd_ps(x, b1, c31);
        x = _mm512_set1_ps(a[4]); c40 = _mm512_fmadd_ps(x, b0, c40); c41 = _mm512_fmadd_ps(x, b1, c41);
        x = _mm512_set1_ps(a[5]); c50 = _mm512_fmadd_ps(x, b0, c50); c51 = _mm512_fmadd_ps(x, b1, c51);
        x = _mm512_set1_ps(a[6]); c60 = _mm512_fmadd_ps(x, b0, c60); c61 = _mm512_fmadd_ps(x, b1, c61);
        x = _mm512_set1_ps(a[7]); c70 = _mm512_fmadd_ps(x, b0, c70); c71 = _mm512_fmadd_ps(x, b1, c71);
        a += MR;
        b += NR;
    }

#define ST(i, v0, v1)                                                         \
    do {                                                                      \
        float *cp = C + (size_t)(i) * ldc;                                    \
        if (first) {                                                          \
            _mm512_storeu_ps(cp, v0);                                         \
            _mm512_storeu_ps(cp + 16, v1);                                    \
        } else {                                                              \
            _mm512_storeu_ps(cp, _mm512_add_ps(_mm512_loadu_ps(cp), v0));     \
            _mm512_storeu_ps(cp + 16, _mm512_add_ps(_mm512_loadu_ps(cp + 16), v1)); \
        }                                                                     \
    } while (0)
    ST(0, c00, c01); ST(1, c10, c11); ST(2, c20, c21); ST(3, c30, c31);
    ST(4, c40, c41); ST(5, c50, c51); ST(6, c60, c61); ST(7, c70, c71);
#undef ST
}

void sgemm(int n, const float *A, const float *B, float *C)
{
    float *Ap = (float *)aligned_alloc(64, (size_t)MC * KC * sizeof(float));
    float *Bp = (float *)aligned_alloc(64, (size_t)KC * NC * sizeof(float));

    for (int jc = 0; jc < n; jc += NC) {
        int nc = n - jc < NC ? n - jc : NC;
        for (int pc = 0; pc < n; pc += KC) {
            int kc = n - pc < KC ? n - pc : KC;
            /* pack B: strips of NR columns, kc x NR each */
            for (int js = 0; js < nc; js += NR) {
                float *dst = Bp + (size_t)js * kc;
                for (int p = 0; p < kc; p++) {
                    const float *src = B + (size_t)(pc + p) * n + jc + js;
                    _mm512_store_ps(dst + p * NR, _mm512_loadu_ps(src));
                    _mm512_store_ps(dst + p * NR + 16, _mm512_loadu_ps(src + 16));
                }
            }
            for (int ic = 0; ic < n; ic += MC) {
                int mc = n - ic < MC ? n - ic : MC;
                /* pack A: panels of MR rows, kc x MR each */
                for (int ir = 0; ir < mc; ir += MR) {
                    float *dst = Ap + (size_t)ir * kc;
                    const float *src = A + (size_t)(ic + ir) * n + pc;
                    for (int p = 0; p < kc; p++)
                        for (int i = 0; i < MR; i++)
                            dst[p * MR + i] = src[(size_t)i * n + p];
                }
                for (int js = 0; js < nc; js += NR) {
                    const float *bp = Bp + (size_t)js * kc;
                    for (int ir = 0; ir < mc; ir += MR) {
                        kernel(kc, Ap + (size_t)ir * kc, bp,
                               C + (size_t)(ic + ir) * n + jc + js, n, pc == 0);
                    }
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
