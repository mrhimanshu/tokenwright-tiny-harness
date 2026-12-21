#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 8
#define NR 32
#define KC 128
#define MC 128
#define NC 1024

static inline __attribute__((always_inline))
void kernel(int kc, const float *restrict a, const float *restrict b,
            float *restrict C, int ldc, int first)
{
    for (int i = 0; i < MR; i++) {
        _mm_prefetch((const char *)(C + (size_t)i * ldc), _MM_HINT_T0);
        _mm_prefetch((const char *)(C + (size_t)i * ldc + 16), _MM_HINT_T0);
    }
    __m512 c00 = _mm512_setzero_ps(), c01 = c00;
    __m512 c10 = c00, c11 = c00, c20 = c00, c21 = c00, c30 = c00, c31 = c00;
    __m512 c40 = c00, c41 = c00, c50 = c00, c51 = c00, c60 = c00, c61 = c00;
    __m512 c70 = c00, c71 = c00;

#pragma GCC unroll 8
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

/* pack 8 rows x kc cols (src row stride n) into dst[p*8+i]; kc multiple of 8 */
static inline void pack_a_panel(int kc, const float *src, int n, float *dst)
{
    for (int p = 0; p < kc; p += 8) {
        __m256 r0 = _mm256_loadu_ps(src + (size_t)0 * n + p);
        __m256 r1 = _mm256_loadu_ps(src + (size_t)1 * n + p);
        __m256 r2 = _mm256_loadu_ps(src + (size_t)2 * n + p);
        __m256 r3 = _mm256_loadu_ps(src + (size_t)3 * n + p);
        __m256 r4 = _mm256_loadu_ps(src + (size_t)4 * n + p);
        __m256 r5 = _mm256_loadu_ps(src + (size_t)5 * n + p);
        __m256 r6 = _mm256_loadu_ps(src + (size_t)6 * n + p);
        __m256 r7 = _mm256_loadu_ps(src + (size_t)7 * n + p);
        __m256 t0 = _mm256_unpacklo_ps(r0, r1);
        __m256 t1 = _mm256_unpackhi_ps(r0, r1);
        __m256 t2 = _mm256_unpacklo_ps(r2, r3);
        __m256 t3 = _mm256_unpackhi_ps(r2, r3);
        __m256 t4 = _mm256_unpacklo_ps(r4, r5);
        __m256 t5 = _mm256_unpackhi_ps(r4, r5);
        __m256 t6 = _mm256_unpacklo_ps(r6, r7);
        __m256 t7 = _mm256_unpackhi_ps(r6, r7);
        __m256 s0 = _mm256_shuffle_ps(t0, t2, 0x44);
        __m256 s1 = _mm256_shuffle_ps(t0, t2, 0xEE);
        __m256 s2 = _mm256_shuffle_ps(t1, t3, 0x44);
        __m256 s3 = _mm256_shuffle_ps(t1, t3, 0xEE);
        __m256 s4 = _mm256_shuffle_ps(t4, t6, 0x44);
        __m256 s5 = _mm256_shuffle_ps(t4, t6, 0xEE);
        __m256 s6 = _mm256_shuffle_ps(t5, t7, 0x44);
        __m256 s7 = _mm256_shuffle_ps(t5, t7, 0xEE);
        float *d = dst + (size_t)p * 8;
        _mm256_store_ps(d + 0 * 8, _mm256_permute2f128_ps(s0, s4, 0x20));
        _mm256_store_ps(d + 1 * 8, _mm256_permute2f128_ps(s1, s5, 0x20));
        _mm256_store_ps(d + 2 * 8, _mm256_permute2f128_ps(s2, s6, 0x20));
        _mm256_store_ps(d + 3 * 8, _mm256_permute2f128_ps(s3, s7, 0x20));
        _mm256_store_ps(d + 4 * 8, _mm256_permute2f128_ps(s0, s4, 0x31));
        _mm256_store_ps(d + 5 * 8, _mm256_permute2f128_ps(s1, s5, 0x31));
        _mm256_store_ps(d + 6 * 8, _mm256_permute2f128_ps(s2, s6, 0x31));
        _mm256_store_ps(d + 7 * 8, _mm256_permute2f128_ps(s3, s7, 0x31));
    }
}

void sgemm(int n, const float *A, const float *B, float *C)
{
    float *Ap = (float *)aligned_alloc(64, (size_t)MC * KC * sizeof(float));
    float *Bp = (float *)aligned_alloc(64, (size_t)KC * NC * sizeof(float));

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
                }
            }
            for (int ic = 0; ic < n; ic += MC) {
                int mc = n - ic < MC ? n - ic : MC;
                for (int ir = 0; ir < mc; ir += MR) {
                    pack_a_panel(kc, A + (size_t)(ic + ir) * n + pc, n,
                                 Ap + (size_t)ir * kc);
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
