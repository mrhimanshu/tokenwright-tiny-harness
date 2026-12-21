#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* Register tile: MR rows x NR columns (NR = two zmm vectors).
 * 14 x 32 -> 28 accumulators + 2 B vectors + 1 broadcast = 31 zmm regs. */
#define MR 14
#define NR 32
/* Cache blocking:
 * KC=128: packed B micro-panel (16 KB) stays in L1,
 *         A micro-strip (7 KB) streams from L2.
 * MC=224: packed A block (112 KB) lives in L2.
 * NC=512: packed B panel (256 KB) lives in L2. */
#define KC 128
#define MC 224   /* 16 * MR */
#define NC 512   /* 16 * NR */

/*
 * Microkernel: C[0:mr, 0:32] (=|+=) Apanel * Bpanel
 *   a: packed A strip, a[k*MR + i]   (zero-padded rows beyond mr)
 *   b: packed B strip, b[k*NR + j]   (64-byte aligned)
 *   first: nonzero -> overwrite C, zero -> accumulate into C
 */
static inline void kernel_14x32(int kc,
                                const float* restrict a,
                                const float* restrict b,
                                float* restrict c,
                                int ldc, int mr, int first)
{
    __m512 acc0[MR], acc1[MR];
#pragma GCC unroll 14
    for (int i = 0; i < MR; i++) {
        acc0[i] = _mm512_setzero_ps();
        acc1[i] = _mm512_setzero_ps();
    }

    int k = 0;
    for (; k + 1 < kc; k += 2) {
        _mm_prefetch((const char*)(a + (k + 8) * MR), _MM_HINT_T0);
        {
            const __m512 b0 = _mm512_load_ps(b + k * NR);
            const __m512 b1 = _mm512_load_ps(b + k * NR + 16);
            const float* ak = a + k * MR;
#pragma GCC unroll 14
            for (int i = 0; i < MR; i++) {
                const __m512 av = _mm512_set1_ps(ak[i]);
                acc0[i] = _mm512_fmadd_ps(av, b0, acc0[i]);
                acc1[i] = _mm512_fmadd_ps(av, b1, acc1[i]);
            }
        }
        {
            const __m512 b0 = _mm512_load_ps(b + (k + 1) * NR);
            const __m512 b1 = _mm512_load_ps(b + (k + 1) * NR + 16);
            const float* ak = a + (k + 1) * MR;
#pragma GCC unroll 14
            for (int i = 0; i < MR; i++) {
                const __m512 av = _mm512_set1_ps(ak[i]);
                acc0[i] = _mm512_fmadd_ps(av, b0, acc0[i]);
                acc1[i] = _mm512_fmadd_ps(av, b1, acc1[i]);
            }
        }
    }
    if (k < kc) {
        const __m512 b0 = _mm512_load_ps(b + k * NR);
        const __m512 b1 = _mm512_load_ps(b + k * NR + 16);
        const float* ak = a + k * MR;
#pragma GCC unroll 14
        for (int i = 0; i < MR; i++) {
            const __m512 av = _mm512_set1_ps(ak[i]);
            acc0[i] = _mm512_fmadd_ps(av, b0, acc0[i]);
            acc1[i] = _mm512_fmadd_ps(av, b1, acc1[i]);
        }
    }

    if (first) {
        for (int i = 0; i < mr; i++) {
            float* cr = c + (size_t)i * ldc;
            _mm512_storeu_ps(cr,      acc0[i]);
            _mm512_storeu_ps(cr + 16, acc1[i]);
        }
    } else {
        for (int i = 0; i < mr; i++) {
            float* cr = c + (size_t)i * ldc;
            _mm512_storeu_ps(cr,      _mm512_add_ps(_mm512_loadu_ps(cr),      acc0[i]));
            _mm512_storeu_ps(cr + 16, _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc1[i]));
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Ap = (float*)aligned_alloc(64, sizeof(float) * MC * KC);
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * KC * NC);

    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;

        for (int pc = 0; pc < n; pc += KC) {
            int kc = (n - pc < KC) ? (n - pc) : KC;
            int first = (pc == 0);

            /* Pack B panel: kc x nc into strips of NR columns, layout [t][k][j]. */
            for (int t = 0; t < nc / NR; t++) {
                float* dst_t = Bp + (size_t)t * kc * NR;
                for (int k = 0; k < kc; k++) {
                    const float* src = B + (size_t)(pc + k) * n + jc + t * NR;
                    memcpy(dst_t + k * NR, src, sizeof(float) * NR);
                }
            }

            for (int ic = 0; ic < n; ic += MC) {
                int mc = (n - ic < MC) ? (n - ic) : MC;
                int nstrips = (mc + MR - 1) / MR;

                /* Pack A block: mc x kc into strips of MR rows, layout [s][k][i]. */
                for (int s = 0; s < nstrips; s++) {
                    float* dst_s = Ap + (size_t)s * MR * kc;
                    for (int i = 0; i < MR; i++) {
                        int r = s * MR + i;
                        if (r < mc) {
                            const float* src = A + (size_t)(ic + r) * n + pc;
                            for (int k = 0; k < kc; k++)
                                dst_s[k * MR + i] = src[k];
                        } else {
                            for (int k = 0; k < kc; k++)
                                dst_s[k * MR + i] = 0.0f;
                        }
                    }
                }

                /* Macro-kernel: B micro-panel outer (stays in L1),
                 * A micro-strips stream from L2. */
                for (int t = 0; t < nc / NR; t++) {
                    const float* bs = Bp + (size_t)t * kc * NR;
                    for (int s = 0; s < nstrips; s++) {
                        int mr = (mc - s * MR < MR) ? (mc - s * MR) : MR;
                        const float* as = Ap + (size_t)s * MR * kc;
                        float* cs = C + (size_t)(ic + s * MR) * n + jc + t * NR;
                        kernel_14x32(kc, as, bs, cs, n, mr, first);
                    }
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
