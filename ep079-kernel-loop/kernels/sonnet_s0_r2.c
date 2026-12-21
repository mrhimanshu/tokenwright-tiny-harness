#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 6
#define NR 64
#define KC 64
#define MC 192
#define NC 1024

static inline __attribute__((always_inline))
void kernel(int kc, const float *restrict a, const float *restrict b,
            float *restrict C, int ldc, int first)
{
    __m512 c[MR][4];
    for (int i = 0; i < MR; i++)
        for (int j = 0; j < 4; j++)
            c[i][j] = _mm512_setzero_ps();

#pragma GCC unroll 2
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
        __m512 b2 = _mm512_load_ps(b + 32);
        __m512 b3 = _mm512_load_ps(b + 48);
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            __m512 x = _mm512_set1_ps(a[i]);
            c[i][0] = _mm512_fmadd_ps(x, b0, c[i][0]);
            c[i][1] = _mm512_fmadd_ps(x, b1, c[i][1]);
            c[i][2] = _mm512_fmadd_ps(x, b2, c[i][2]);
            c[i][3] = _mm512_fmadd_ps(x, b3, c[i][3]);
        }
        a += MR;
        b += NR;
    }

    if (first) {
        for (int i = 0; i < MR; i++) {
            float *cp = C + (size_t)i * ldc;
            for (int j = 0; j < 4; j++)
                _mm512_storeu_ps(cp + 16 * j, c[i][j]);
        }
    } else {
        for (int i = 0; i < MR; i++) {
            float *cp = C + (size_t)i * ldc;
            for (int j = 0; j < 4; j++)
                _mm512_storeu_ps(cp + 16 * j,
                    _mm512_add_ps(_mm512_loadu_ps(cp + 16 * j), c[i][j]));
        }
    }
}

void sgemm(int n, const float *A, const float *B, float *C)
{
    float *Ap = (float *)aligned_alloc(64, (size_t)MC * KC * sizeof(float));
    float *Bp = (float *)aligned_alloc(64, (size_t)KC * NC * sizeof(float));
    float *tmp = (float *)aligned_alloc(64, (size_t)MR * NR * sizeof(float));

    for (int jc = 0; jc < n; jc += NC) {
        int nc = n - jc < NC ? n - jc : NC;
        for (int pc = 0; pc < n; pc += KC) {
            int kc = n - pc < KC ? n - pc : KC;
            for (int js = 0; js < nc; js += NR) {
                float *dst = Bp + (size_t)js * kc;
                for (int p = 0; p < kc; p++) {
                    const float *src = B + (size_t)(pc + p) * n + jc + js;
                    _mm512_store_ps(dst + p * NR, _mm512_loadu_ps(src));
                    _mm512_store_ps(dst + p * NR + 16, _mm512_loadu_ps(src + 16));
                    _mm512_store_ps(dst + p * NR + 32, _mm512_loadu_ps(src + 32));
                    _mm512_store_ps(dst + p * NR + 48, _mm512_loadu_ps(src + 48));
                }
            }
            for (int ic = 0; ic < n; ic += MC) {
                int mc = n - ic < MC ? n - ic : MC;
                for (int ir = 0; ir < mc; ir += MR) {
                    int rows = mc - ir < MR ? mc - ir : MR;
                    float *dst = Ap + (size_t)ir * kc;
                    const float *src = A + (size_t)(ic + ir) * n + pc;
                    if (rows == MR) {
                        for (int p = 0; p < kc; p++)
                            for (int i = 0; i < MR; i++)
                                dst[p * MR + i] = src[(size_t)i * n + p];
                    } else {
                        for (int p = 0; p < kc; p++)
                            for (int i = 0; i < MR; i++)
                                dst[p * MR + i] = i < rows ? src[(size_t)i * n + p] : 0.0f;
                    }
                }
                for (int js = 0; js < nc; js += NR) {
                    const float *bp = Bp + (size_t)js * kc;
                    for (int ir = 0; ir < mc; ir += MR) {
                        int rows = mc - ir < MR ? mc - ir : MR;
                        float *cdst = C + (size_t)(ic + ir) * n + jc + js;
                        if (rows == MR) {
                            kernel(kc, Ap + (size_t)ir * kc, bp, cdst, n, pc == 0);
                        } else {
                            kernel(kc, Ap + (size_t)ir * kc, bp, tmp, NR, 1);
                            for (int i = 0; i < rows; i++) {
                                float *cp = cdst + (size_t)i * n;
                                const float *tp = tmp + i * NR;
                                if (pc == 0) {
                                    for (int j = 0; j < NR; j++) cp[j] = tp[j];
                                } else {
                                    for (int j = 0; j < NR; j++) cp[j] += tp[j];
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
    free(tmp);
}
