#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define NR 32
#define KC 256
#define MC 192
#define NC 512

#define DECL(i) __m512 c##i##_0 = _mm512_setzero_ps(); __m512 c##i##_1 = _mm512_setzero_ps();
#define FM(i)                                                    \
    x = _mm512_set1_ps(a[i]);                                    \
    c##i##_0 = _mm512_fmadd_ps(x, b0, c##i##_0);                 \
    c##i##_1 = _mm512_fmadd_ps(x, b1, c##i##_1);
#define STO(i)                                                                \
    do {                                                                      \
        float *cp = C + (size_t)(i) * ldc;                                    \
        if (first) {                                                          \
            _mm512_storeu_ps(cp, c##i##_0);                                   \
            _mm512_storeu_ps(cp + 16, c##i##_1);                              \
        } else {                                                              \
            _mm512_storeu_ps(cp, _mm512_add_ps(_mm512_loadu_ps(cp), c##i##_0));       \
            _mm512_storeu_ps(cp + 16, _mm512_add_ps(_mm512_loadu_ps(cp + 16), c##i##_1)); \
        }                                                                     \
    } while (0)

static inline void prefetch_tile(const float *Cn, int ldc, int rows)
{
    for (int i = 0; i < rows; i++) {
        _mm_prefetch((const char *)(Cn + (size_t)i * ldc), _MM_HINT_T1);
        _mm_prefetch((const char *)(Cn + (size_t)i * ldc + 16), _MM_HINT_T1);
    }
}

static inline __attribute__((always_inline))
void k12(int kc, const float *restrict a, const float *restrict b,
         float *restrict C, int ldc, int first)
{
    prefetch_tile(C + NR, ldc, 12);
    DECL(0) DECL(1) DECL(2) DECL(3) DECL(4) DECL(5)
    DECL(6) DECL(7) DECL(8) DECL(9) DECL(10) DECL(11)
#pragma GCC unroll 4
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
        __m512 x;
        FM(0) FM(1) FM(2) FM(3) FM(4) FM(5)
        FM(6) FM(7) FM(8) FM(9) FM(10) FM(11)
        a += 12;
        b += NR;
    }
    STO(0); STO(1); STO(2); STO(3); STO(4); STO(5);
    STO(6); STO(7); STO(8); STO(9); STO(10); STO(11);
}

static inline __attribute__((always_inline))
void k8(int kc, const float *restrict a, const float *restrict b,
        float *restrict C, int ldc, int first)
{
    prefetch_tile(C + NR, ldc, 8);
    DECL(0) DECL(1) DECL(2) DECL(3) DECL(4) DECL(5) DECL(6) DECL(7)
#pragma GCC unroll 4
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
        __m512 x;
        FM(0) FM(1) FM(2) FM(3) FM(4) FM(5) FM(6) FM(7)
        a += 8;
        b += NR;
    }
    STO(0); STO(1); STO(2); STO(3); STO(4); STO(5); STO(6); STO(7);
}

static inline __attribute__((always_inline))
void k4(int kc, const float *restrict a, const float *restrict b,
        float *restrict C, int ldc, int first)
{
    DECL(0) DECL(1) DECL(2) DECL(3)
#pragma GCC unroll 4
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
        __m512 x;
        FM(0) FM(1) FM(2) FM(3)
        a += 4;
        b += NR;
    }
    STO(0); STO(1); STO(2); STO(3);
}

/* 8 rows x kc cols -> dst[p*ld + i]; kc multiple of 8 */
static inline void pack8(int kc, const float *src, int n, float *dst, int ld)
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
        float *d = dst + (size_t)p * ld;
        _mm256_storeu_ps(d + 0 * ld, _mm256_permute2f128_ps(s0, s4, 0x20));
        _mm256_storeu_ps(d + 1 * ld, _mm256_permute2f128_ps(s1, s5, 0x20));
        _mm256_storeu_ps(d + 2 * ld, _mm256_permute2f128_ps(s2, s6, 0x20));
        _mm256_storeu_ps(d + 3 * ld, _mm256_permute2f128_ps(s3, s7, 0x20));
        _mm256_storeu_ps(d + 4 * ld, _mm256_permute2f128_ps(s0, s4, 0x31));
        _mm256_storeu_ps(d + 5 * ld, _mm256_permute2f128_ps(s1, s5, 0x31));
        _mm256_storeu_ps(d + 6 * ld, _mm256_permute2f128_ps(s2, s6, 0x31));
        _mm256_storeu_ps(d + 7 * ld, _mm256_permute2f128_ps(s3, s7, 0x31));
    }
}

/* 4 rows x kc cols -> dst[p*ld + i]; kc multiple of 4 */
static inline void pack4(int kc, const float *src, int n, float *dst, int ld)
{
    for (int p = 0; p < kc; p += 4) {
        __m128 r0 = _mm_loadu_ps(src + (size_t)0 * n + p);
        __m128 r1 = _mm_loadu_ps(src + (size_t)1 * n + p);
        __m128 r2 = _mm_loadu_ps(src + (size_t)2 * n + p);
        __m128 r3 = _mm_loadu_ps(src + (size_t)3 * n + p);
        _MM_TRANSPOSE4_PS(r0, r1, r2, r3);
        float *d = dst + (size_t)p * ld;
        _mm_storeu_ps(d + 0 * ld, r0);
        _mm_storeu_ps(d + 1 * ld, r1);
        _mm_storeu_ps(d + 2 * ld, r2);
        _mm_storeu_ps(d + 3 * ld, r3);
    }
}

static inline int tile_rows(int rem)
{
    return rem >= 12 ? 12 : (rem >= 8 ? 8 : 4);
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
            int first = (pc == 0);
            for (int ic = 0; ic < n; ic += MC) {
                int mc = n - ic < MC ? n - ic : MC;
                for (int ir = 0; ir < mc;) {
                    int mr = tile_rows(mc - ir);
                    const float *src = A + (size_t)(ic + ir) * n + pc;
                    float *dst = Ap + (size_t)ir * kc;
                    if (mr == 12) {
                        pack8(kc, src, n, dst, 12);
                        pack4(kc, src + (size_t)8 * n, n, dst + 8, 12);
                    } else if (mr == 8) {
                        pack8(kc, src, n, dst, 8);
                    } else {
                        pack4(kc, src, n, dst, 4);
                    }
                    ir += mr;
                }
                for (int ir = 0; ir < mc;) {
                    int mr = tile_rows(mc - ir);
                    const float *ap = Ap + (size_t)ir * kc;
                    float *crow = C + (size_t)(ic + ir) * n + jc;
                    for (int js = 0; js < nc; js += NR) {
                        const float *bp = Bp + (size_t)js * kc;
                        float *cp = crow + js;
                        if (mr == 12)
                            k12(kc, ap, bp, cp, n, first);
                        else if (mr == 8)
                            k8(kc, ap, bp, cp, n, first);
                        else
                            k4(kc, ap, bp, cp, n, first);
                    }
                    ir += mr;
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
