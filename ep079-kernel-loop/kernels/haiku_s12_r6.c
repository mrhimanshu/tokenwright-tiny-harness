#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* Register tile: MR rows x NR columns (NR = four zmm vectors).
 * 6 x 64 -> 24 accumulators + 4 B vectors + 1 broadcast = 29 zmm regs. */
#define MR 6
#define NR 64
/* Cache blocking:
 * KC=96: packed B micro-panel (96*64*4 = 24 KB) stays in L1,
 *        packed A micro-strip (96*6*4 = 2.3 KB) streams from L2.
 * MC=192: packed A block (192*96*4 = 72 KB) lives in L2.
 * NC=512: packed B panel (96*512*4 = 192 KB) lives in L2. */
#define KC 96
#define MC 192   /* multiple of MR */
#define NC 512   /* multiple of NR */

/*
 * Microkernel: C[0:mr, 0:64] (=|+=) Apanel * Bpanel
 *   a: packed A strip, a[k*MR + i]   (zero-padded rows beyond mr)
 *   b: packed B strip, b[k*NR + j]   (64-byte aligned)
 *   first: nonzero -> overwrite C, zero -> accumulate into C
 */
static inline void kernel_6x64(int kc,
                               const float* restrict a,
                               const float* restrict b,
                               float* restrict c,
                               int ldc, int mr, int first)
{
    __m512 acc[MR][4];
#pragma GCC unroll 6
    for (int i = 0; i < MR; i++) {
        acc[i][0] = _mm512_setzero_ps();
        acc[i][1] = _mm512_setzero_ps();
        acc[i][2] = _mm512_setzero_ps();
        acc[i][3] = _mm512_setzero_ps();
    }

#pragma GCC unroll 4
    for (int k = 0; k < kc; k++) {
        const float* bk = b + k * NR;
        const __m512 b0 = _mm512_load_ps(bk);
        const __m512 b1 = _mm512_load_ps(bk + 16);
        const __m512 b2 = _mm512_load_ps(bk + 32);
        const __m512 b3 = _mm512_load_ps(bk + 48);
        const float* ak = a + k * MR;
        /* Prefetch the A strip a few k-steps ahead (it streams from L2). */
        _mm_prefetch((const char*)(ak + 8 * MR), _MM_HINT_T0);
#pragma GCC unroll 6
        for (int i = 0; i < MR; i++) {
            const __m512 av = _mm512_set1_ps(ak[i]);
            acc[i][0] = _mm512_fmadd_ps(av, b0, acc[i][0]);
            acc[i][1] = _mm512_fmadd_ps(av, b1, acc[i][1]);
            acc[i][2] = _mm512_fmadd_ps(av, b2, acc[i][2]);
            acc[i][3] = _mm512_fmadd_ps(av, b3, acc[i][3]);
        }
    }

    if (first) {
        for (int i = 0; i < mr; i++) {
            float* cr = c + (size_t)i * ldc;
            _mm512_storeu_ps(cr,      acc[i][0]);
            _mm512_storeu_ps(cr + 16, acc[i][1]);
            _mm512_storeu_ps(cr + 32, acc[i][2]);
            _mm512_storeu_ps(cr + 48, acc[i][3]);
        }
    } else {
        for (int i = 0; i < mr; i++) {
            float* cr = c + (size_t)i * ldc;
            _mm512_storeu_ps(cr,      _mm512_add_ps(_mm512_loadu_ps(cr),      acc[i][0]));
            _mm512_storeu_ps(cr + 16, _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc[i][1]));
            _mm512_storeu_ps(cr + 32, _mm512_add_ps(_mm512_loadu_ps(cr + 32), acc[i][2]));
            _mm512_storeu_ps(cr + 48, _mm512_add_ps(_mm512_loadu_ps(cr + 48), acc[i][3]));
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
                        kernel_6x64(kc, as, bs, cs, n, mr, first);
                    }
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
