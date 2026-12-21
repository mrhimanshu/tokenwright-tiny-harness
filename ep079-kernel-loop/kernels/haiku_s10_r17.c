#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* 6 x 64 register tile: 24 zmm accumulators, 4 zmm for a B row,
   6 broadcasts of A per k-step -> 24 FMAs per 10 loads.
   KC = 96 : packed B micro-panel = 96*64*4 = 24 KB (L1 resident).
   MC = 96 : packed A block = 96*96*4 = 36 KB (L2 resident), multiple of MR. */
#define MR 6
#define NR 64
#define KC 96
#define MC 96

/* C[MR x NR] (+)= Ap[kc x MR] * Bp[kc x NR]
   a: a[k*MR + i]   (zero-padded rows allowed)
   b: b[k*NR + j]   (64-byte aligned)
   c: row-major, leading dimension ldc
   load: nonzero -> accumulate onto C; zero -> start from zero */
static inline void kern(int kc, const float* __restrict a, const float* __restrict b,
                        float* __restrict c, int ldc, int load)
{
    __m512 acc[MR][4];

    if (load) {
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
#pragma GCC unroll 4
            for (int j = 0; j < 4; j++)
                acc[i][j] = _mm512_loadu_ps(c + (size_t)i * ldc + 16 * j);
        }
    } else {
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
#pragma GCC unroll 4
            for (int j = 0; j < 4; j++)
                acc[i][j] = _mm512_setzero_ps();
        }
    }

    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(b + k * NR);
        __m512 b1 = _mm512_load_ps(b + k * NR + 16);
        __m512 b2 = _mm512_load_ps(b + k * NR + 32);
        __m512 b3 = _mm512_load_ps(b + k * NR + 48);
        const float* ak = a + k * MR;
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            __m512 ai = _mm512_set1_ps(ak[i]);
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);
            acc[i][2] = _mm512_fmadd_ps(ai, b2, acc[i][2]);
            acc[i][3] = _mm512_fmadd_ps(ai, b3, acc[i][3]);
        }
    }

#pragma GCC unroll 6
    for (int i = 0; i < MR; i++) {
#pragma GCC unroll 4
        for (int j = 0; j < 4; j++)
            _mm512_storeu_ps(c + (size_t)i * ldc + 16 * j, acc[i][j]);
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * n * sizeof(float));
    float* Ap = (float*)aligned_alloc(64, (size_t)MC * KC * sizeof(float));
    alignas(64) float tmp[MR * NR];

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
            int npan = (mc + MR - 1) / MR;

            /* Pack A[ic:ic+mc, pc:pc+kc] into MR-tall panels, layout [k][i],
               zero-padding missing rows of the last panel. */
            for (int ib = 0; ib < npan; ib++) {
                int valid = (mc - ib * MR < MR) ? (mc - ib * MR) : MR;
                float* dst = Ap + (size_t)ib * kc * MR;
                const float* src0 = A + (size_t)(ic + ib * MR) * n + pc;
                for (int k = 0; k < kc; k++) {
                    float* d = dst + k * MR;
                    for (int i = 0; i < MR; i++)
                        d[i] = (i < valid) ? src0[(size_t)i * n + k] : 0.0f;
                }
            }

            /* For each B panel, sweep all A panels (A block is L2 resident) */
            for (int jb = 0; jb < n / NR; jb++) {
                const float* bpanel = Bp + (size_t)jb * kc * NR;
                for (int ib = 0; ib < npan; ib++) {
                    const float* apanel = Ap + (size_t)ib * kc * MR;
                    int valid = (mc - ib * MR < MR) ? (mc - ib * MR) : MR;
                    float* cblk = C + (size_t)(ic + ib * MR) * n + jb * NR;
                    int load = (pc != 0);
                    if (valid == MR) {
                        kern(kc, apanel, bpanel, cblk, n, load);
                    } else {
                        /* partial panel: work in a full-size temporary tile */
                        if (load) {
                            for (int i = 0; i < MR; i++) {
                                if (i < valid)
                                    memcpy(tmp + i * NR, cblk + (size_t)i * n,
                                           NR * sizeof(float));
                                else
                                    memset(tmp + i * NR, 0, NR * sizeof(float));
                            }
                        }
                        kern(kc, apanel, bpanel, tmp, NR, load);
                        for (int i = 0; i < valid; i++)
                            memcpy(cblk + (size_t)i * n, tmp + i * NR,
                                   NR * sizeof(float));
                    }
                }
            }
        }
    }

    free(Bp);
    free(Ap);
}
