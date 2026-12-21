#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* 8 x 32 register tile: 16 zmm accumulators, 2 zmm for B row, broadcasts for A.
   KC = 256: packed B panel per 32 columns is 32 KB (streams from L1/L2).
   MC = 128: packed A block is 128 KB, resident in L2. */
#define MR 8
#define NR 32
#define KC 256
#define MC 128

/* C[MR x NR] (+)= Ap[kc x MR] * Bp[kc x NR]
   a: packed A panel, a[k*MR + i]
   b: packed B panel, b[k*NR + j]  (64-byte aligned)
   c: row-major output, leading dimension ldc
   load: if nonzero, accumulate onto existing C, else start from zero */
static inline void kern(int kc, const float* __restrict a, const float* __restrict b,
                        float* __restrict c, int ldc, int load)
{
    __m512 c00, c01, c10, c11, c20, c21, c30, c31;
    __m512 c40, c41, c50, c51, c60, c61, c70, c71;

    if (load) {
        c00 = _mm512_loadu_ps(c + 0 * (size_t)ldc);      c01 = _mm512_loadu_ps(c + 0 * (size_t)ldc + 16);
        c10 = _mm512_loadu_ps(c + 1 * (size_t)ldc);      c11 = _mm512_loadu_ps(c + 1 * (size_t)ldc + 16);
        c20 = _mm512_loadu_ps(c + 2 * (size_t)ldc);      c21 = _mm512_loadu_ps(c + 2 * (size_t)ldc + 16);
        c30 = _mm512_loadu_ps(c + 3 * (size_t)ldc);      c31 = _mm512_loadu_ps(c + 3 * (size_t)ldc + 16);
        c40 = _mm512_loadu_ps(c + 4 * (size_t)ldc);      c41 = _mm512_loadu_ps(c + 4 * (size_t)ldc + 16);
        c50 = _mm512_loadu_ps(c + 5 * (size_t)ldc);      c51 = _mm512_loadu_ps(c + 5 * (size_t)ldc + 16);
        c60 = _mm512_loadu_ps(c + 6 * (size_t)ldc);      c61 = _mm512_loadu_ps(c + 6 * (size_t)ldc + 16);
        c70 = _mm512_loadu_ps(c + 7 * (size_t)ldc);      c71 = _mm512_loadu_ps(c + 7 * (size_t)ldc + 16);
    } else {
        c00 = c01 = c10 = c11 = c20 = c21 = c30 = c31 = _mm512_setzero_ps();
        c40 = c41 = c50 = c51 = c60 = c61 = c70 = c71 = _mm512_setzero_ps();
    }

#define STEP(K)                                                              \
    {                                                                        \
        __m512 b0 = _mm512_load_ps(b + (K) * NR);                            \
        __m512 b1 = _mm512_load_ps(b + (K) * NR + 16);                       \
        const float* ak = a + (K) * MR;                                      \
        __m512 ai;                                                           \
        ai = _mm512_set1_ps(ak[0]); c00 = _mm512_fmadd_ps(ai, b0, c00); c01 = _mm512_fmadd_ps(ai, b1, c01); \
        ai = _mm512_set1_ps(ak[1]); c10 = _mm512_fmadd_ps(ai, b0, c10); c11 = _mm512_fmadd_ps(ai, b1, c11); \
        ai = _mm512_set1_ps(ak[2]); c20 = _mm512_fmadd_ps(ai, b0, c20); c21 = _mm512_fmadd_ps(ai, b1, c21); \
        ai = _mm512_set1_ps(ak[3]); c30 = _mm512_fmadd_ps(ai, b0, c30); c31 = _mm512_fmadd_ps(ai, b1, c31); \
        ai = _mm512_set1_ps(ak[4]); c40 = _mm512_fmadd_ps(ai, b0, c40); c41 = _mm512_fmadd_ps(ai, b1, c41); \
        ai = _mm512_set1_ps(ak[5]); c50 = _mm512_fmadd_ps(ai, b0, c50); c51 = _mm512_fmadd_ps(ai, b1, c51); \
        ai = _mm512_set1_ps(ak[6]); c60 = _mm512_fmadd_ps(ai, b0, c60); c61 = _mm512_fmadd_ps(ai, b1, c61); \
        ai = _mm512_set1_ps(ak[7]); c70 = _mm512_fmadd_ps(ai, b0, c70); c71 = _mm512_fmadd_ps(ai, b1, c71); \
    }

    int k = 0;
    for (; k + 4 <= kc; k += 4) {
        __builtin_prefetch(a + (k + 16) * MR, 0, 3);
        __builtin_prefetch(b + (k + 8) * NR, 0, 3);
        STEP(k + 0);
        STEP(k + 1);
        STEP(k + 2);
        STEP(k + 3);
    }
    for (; k < kc; k++) {
        STEP(k);
    }
#undef STEP

    _mm512_storeu_ps(c + 0 * (size_t)ldc, c00);  _mm512_storeu_ps(c + 0 * (size_t)ldc + 16, c01);
    _mm512_storeu_ps(c + 1 * (size_t)ldc, c10);  _mm512_storeu_ps(c + 1 * (size_t)ldc + 16, c11);
    _mm512_storeu_ps(c + 2 * (size_t)ldc, c20);  _mm512_storeu_ps(c + 2 * (size_t)ldc + 16, c21);
    _mm512_storeu_ps(c + 3 * (size_t)ldc, c30);  _mm512_storeu_ps(c + 3 * (size_t)ldc + 16, c31);
    _mm512_storeu_ps(c + 4 * (size_t)ldc, c40);  _mm512_storeu_ps(c + 4 * (size_t)ldc + 16, c41);
    _mm512_storeu_ps(c + 5 * (size_t)ldc, c50);  _mm512_storeu_ps(c + 5 * (size_t)ldc + 16, c51);
    _mm512_storeu_ps(c + 6 * (size_t)ldc, c60);  _mm512_storeu_ps(c + 6 * (size_t)ldc + 16, c61);
    _mm512_storeu_ps(c + 7 * (size_t)ldc, c70);  _mm512_storeu_ps(c + 7 * (size_t)ldc + 16, c71);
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

            /* Pack A[ic:ic+mc, pc:pc+kc] into MR-tall panels, layout [k][i].
               Panel ib lives at Ap + ib*kc*MR. Writes are unit-stride. */
            for (int ib = 0; ib < mc / MR; ib++) {
                float* dst = Ap + (size_t)ib * kc * MR;
                const float* src0 = A + (size_t)(ic + ib * MR) * n + pc;
                for (int k = 0; k < kc; k++) {
                    float* d = dst + k * MR;
#pragma GCC unroll 8
                    for (int i = 0; i < MR; i++)
                        d[i] = src0[(size_t)i * n + k];
                }
            }

            /* For each B panel, sweep all A panels (A block is L2 resident) */
            for (int jb = 0; jb < n / NR; jb++) {
                const float* bpanel = Bp + (size_t)jb * kc * NR;
                for (int ib = 0; ib < mc / MR; ib++) {
                    const float* apanel = Ap + (size_t)ib * kc * MR;
                    float* cblk = C + (size_t)(ic + ib * MR) * n + jb * NR;
                    kern(kc, apanel, bpanel, cblk, n, pc != 0);
                }
            }
        }
    }

    free(Bp);
    free(Ap);
}
