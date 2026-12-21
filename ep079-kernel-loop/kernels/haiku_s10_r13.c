#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* 12 x 32 register tile: 24 zmm accumulators, 2 zmm for B, broadcasts for A.
   Row panels of 12 (tail panels of 8 or 4, since n is a multiple of 4).
   KC = 256: packed B panel per 32 columns is 32 KB.
   MC = 96: packed A block is 96 KB, resident in L2. */
#define NR 32
#define KC 256
#define MC 96

#define DEFK(NAME, MRV)                                                        \
static void NAME(int kc, const float* __restrict a, const float* __restrict b, \
                 float* __restrict c, int ldc, int load)                       \
{                                                                              \
    __m512 acc[MRV][2];                                                        \
    if (load) {                                                                \
        for (int i = 0; i < MRV; i++) {                                        \
            acc[i][0] = _mm512_loadu_ps(c + (size_t)i * ldc);                  \
            acc[i][1] = _mm512_loadu_ps(c + (size_t)i * ldc + 16);             \
        }                                                                      \
    } else {                                                                   \
        for (int i = 0; i < MRV; i++) {                                        \
            acc[i][0] = _mm512_setzero_ps();                                   \
            acc[i][1] = _mm512_setzero_ps();                                   \
        }                                                                      \
    }                                                                          \
    _Pragma("GCC unroll 4")                                                    \
    for (int k = 0; k < kc; k++) {                                             \
        __builtin_prefetch(b + (k + 8) * NR, 0, 3);                            \
        __m512 b0 = _mm512_load_ps(b + k * NR);                                \
        __m512 b1 = _mm512_load_ps(b + k * NR + 16);                           \
        const float* ak = a + k * MRV;                                         \
        for (int i = 0; i < MRV; i++) {                                        \
            __m512 ai = _mm512_set1_ps(ak[i]);                                 \
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);                    \
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);                    \
        }                                                                      \
    }                                                                          \
    for (int i = 0; i < MRV; i++) {                                            \
        _mm512_storeu_ps(c + (size_t)i * ldc, acc[i][0]);                      \
        _mm512_storeu_ps(c + (size_t)i * ldc + 16, acc[i][1]);                 \
    }                                                                          \
}

DEFK(kern12, 12)
DEFK(kern8, 8)
DEFK(kern4, 4)

static inline void kern_dispatch(int mr, int kc, const float* a, const float* b,
                                 float* c, int ldc, int load)
{
    switch (mr) {
        case 12: kern12(kc, a, b, c, ldc, load); break;
        case 8:  kern8(kc, a, b, c, ldc, load);  break;
        default: kern4(kc, a, b, c, ldc, load);  break;
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * n * sizeof(float));
    float* Ap = (float*)aligned_alloc(64, (size_t)MC * KC * sizeof(float));

    for (int pc = 0; pc < n; pc += KC) {
        int kc = (n - pc < KC) ? (n - pc) : KC;

        /* Pack B[pc:pc+kc, :] into NR-wide panels, layout [k][j] */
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

            /* Pack A[ic:ic+mc, pc:pc+kc] into row panels of height mr
               (12, or 8/4 for the tail). Panel starting at row r lives at
               Ap + r*kc, layout [k][i] with stride mr. */
            for (int r = 0; r < mc; ) {
                int mr = (mc - r < 12) ? (mc - r) : 12;
                float* dst = Ap + (size_t)r * kc;
                for (int i = 0; i < mr; i++) {
                    const float* src = A + (size_t)(ic + r + i) * n + pc;
                    for (int k = 0; k < kc; k++)
                        dst[k * mr + i] = src[k];
                }
                r += mr;
            }

            /* For each B panel (L1 resident), sweep all A panels */
            for (int jb = 0; jb < n / NR; jb++) {
                const float* bpanel = Bp + (size_t)jb * kc * NR;
                for (int r = 0; r < mc; ) {
                    int mr = (mc - r < 12) ? (mc - r) : 12;
                    const float* apanel = Ap + (size_t)r * kc;
                    float* cblk = C + (size_t)(ic + r) * n + jb * NR;
                    kern_dispatch(mr, kc, apanel, bpanel, cblk, n, pc != 0);
                    r += mr;
                }
            }
        }
    }

    free(Bp);
    free(Ap);
}
