#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* Micro-tile: MR rows x NR columns (NR = 4 zmm vectors). */
#define MR 6
#define NR 64
#define KC 128
#define MC 120   /* multiple of MR */
#define NC 512   /* multiple of NR */

/* Pack A[0..mc, 0..kc] (row stride lda) into MR-row strips:
   strip s -> kc blocks of MR floats, zero-padded rows. */
static void pack_A(int mc, int kc, const float* __restrict A, int lda,
                   float* __restrict Ap)
{
    for (int r0 = 0; r0 < mc; r0 += MR) {
        int mr = mc - r0 < MR ? mc - r0 : MR;
        float* dst = Ap + (size_t)(r0 / MR) * kc * MR;
        for (int k = 0; k < kc; k++) {
            for (int r = 0; r < MR; r++) {
                dst[k * MR + r] = (r < mr) ? A[(size_t)(r0 + r) * lda + k] : 0.0f;
            }
        }
    }
}

/* Pack B[0..kc, 0..nc] (row stride ldb) into NR-column strips:
   strip t -> kc blocks of NR floats. nc is a multiple of NR. */
static void pack_B(int kc, int nc, const float* __restrict B, int ldb,
                   float* __restrict Bp)
{
    for (int c0 = 0; c0 < nc; c0 += NR) {
        float* dst = Bp + (size_t)(c0 / NR) * kc * NR;
        for (int k = 0; k < kc; k++) {
            const float* src = B + (size_t)k * ldb + c0;
            float* d = dst + k * NR;
            _mm512_store_ps(d,      _mm512_loadu_ps(src));
            _mm512_store_ps(d + 16, _mm512_loadu_ps(src + 16));
            _mm512_store_ps(d + 32, _mm512_loadu_ps(src + 32));
            _mm512_store_ps(d + 48, _mm512_loadu_ps(src + 48));
        }
    }
}

/* C[mr x NR] (=|+=) Ap_strip (kc x MR) * Bp_strip (kc x NR) */
static void kernel(int kc, const float* __restrict a, const float* __restrict b,
                   float* __restrict c, int ldc, int mr, int accumulate)
{
    __m512 acc0[MR], acc1[MR], acc2[MR], acc3[MR];
#pragma GCC unroll 6
    for (int i = 0; i < MR; i++) {
        acc0[i] = _mm512_setzero_ps();
        acc1[i] = _mm512_setzero_ps();
        acc2[i] = _mm512_setzero_ps();
        acc3[i] = _mm512_setzero_ps();
    }

    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
        __m512 b2 = _mm512_load_ps(b + 32);
        __m512 b3 = _mm512_load_ps(b + 48);
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            __m512 av = _mm512_set1_ps(a[i]);
            acc0[i] = _mm512_fmadd_ps(av, b0, acc0[i]);
            acc1[i] = _mm512_fmadd_ps(av, b1, acc1[i]);
            acc2[i] = _mm512_fmadd_ps(av, b2, acc2[i]);
            acc3[i] = _mm512_fmadd_ps(av, b3, acc3[i]);
        }
        a += MR;
        b += NR;
    }

    if (mr == MR) {
        if (accumulate) {
#pragma GCC unroll 6
            for (int i = 0; i < MR; i++) {
                float* cr = c + (size_t)i * ldc;
                _mm512_storeu_ps(cr,      _mm512_add_ps(_mm512_loadu_ps(cr),      acc0[i]));
                _mm512_storeu_ps(cr + 16, _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc1[i]));
                _mm512_storeu_ps(cr + 32, _mm512_add_ps(_mm512_loadu_ps(cr + 32), acc2[i]));
                _mm512_storeu_ps(cr + 48, _mm512_add_ps(_mm512_loadu_ps(cr + 48), acc3[i]));
            }
        } else {
#pragma GCC unroll 6
            for (int i = 0; i < MR; i++) {
                float* cr = c + (size_t)i * ldc;
                _mm512_storeu_ps(cr,      acc0[i]);
                _mm512_storeu_ps(cr + 16, acc1[i]);
                _mm512_storeu_ps(cr + 32, acc2[i]);
                _mm512_storeu_ps(cr + 48, acc3[i]);
            }
        }
    } else {
        float tmp[MR * NR] __attribute__((aligned(64)));
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            _mm512_store_ps(tmp + i * NR,      acc0[i]);
            _mm512_store_ps(tmp + i * NR + 16, acc1[i]);
            _mm512_store_ps(tmp + i * NR + 32, acc2[i]);
            _mm512_store_ps(tmp + i * NR + 48, acc3[i]);
        }
        for (int i = 0; i < mr; i++) {
            float* cr = c + (size_t)i * ldc;
            if (accumulate) {
                for (int j = 0; j < NR; j++) cr[j] += tmp[i * NR + j];
            } else {
                for (int j = 0; j < NR; j++) cr[j] = tmp[i * NR + j];
            }
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Ap = (float*)aligned_alloc(64, sizeof(float) * MC * KC);
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * KC * NC);

    for (int jc = 0; jc < n; jc += NC) {
        int nc = n - jc < NC ? n - jc : NC;
        for (int pc = 0; pc < n; pc += KC) {
            int kc = n - pc < KC ? n - pc : KC;
            int first = (pc == 0);
            pack_B(kc, nc, B + (size_t)pc * n + jc, n, Bp);
            for (int ic = 0; ic < n; ic += MC) {
                int mc = n - ic < MC ? n - ic : MC;
                pack_A(mc, kc, A + (size_t)ic * n + pc, n, Ap);
                for (int jr = 0; jr < nc; jr += NR) {
                    const float* bstrip = Bp + (size_t)(jr / NR) * kc * NR;
                    for (int ir = 0; ir < mc; ir += MR) {
                        int mr = mc - ir < MR ? mc - ir : MR;
                        const float* astrip = Ap + (size_t)(ir / MR) * kc * MR;
                        kernel(kc, astrip, bstrip,
                               C + (size_t)(ic + ir) * n + jc + jr, n,
                               mr, !first);
                    }
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
