#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* Register tile: MR rows x NR columns (NR = one zmm vector).
 * 16 x 16 -> 16 accumulators + 1 B vector + 1 broadcast = 18 zmm regs.
 * KC=256 halves the number of passes over C compared with KC=128,
 * which halves the C read/modify/write traffic per flop.
 * Cache blocking:
 *   B micro-panel: 256*16*4 = 16 KB  -> L1
 *   A micro-strip: 256*16*4 = 16 KB  -> streams from L2
 *   A block:       128*256*4 = 128 KB -> L2
 *   B panel:       256*256*4 = 256 KB -> L2
 */
#define MR 16
#define NR 16
#define KC 256
#define MC 128   /* multiple of MR */
#define NC 256   /* multiple of NR */

static inline void kernel_16x16(int kc,
                                const float* restrict a,
                                const float* restrict b,
                                float* restrict c,
                                int ldc, int mr, int first)
{
    __m512 acc[MR];
#pragma GCC unroll 16
    for (int i = 0; i < MR; i++)
        acc[i] = _mm512_setzero_ps();

#pragma GCC unroll 4
    for (int k = 0; k < kc; k++) {
        const __m512 bv = _mm512_load_ps(b + k * NR);
        const float* ak = a + k * MR;
        _mm_prefetch((const char*)(ak + 4 * MR), _MM_HINT_T0);
#pragma GCC unroll 16
        for (int i = 0; i < MR; i++) {
            const __m512 av = _mm512_set1_ps(ak[i]);
            acc[i] = _mm512_fmadd_ps(av, bv, acc[i]);
        }
    }

    if (first) {
        for (int i = 0; i < mr; i++)
            _mm512_storeu_ps(c + (size_t)i * ldc, acc[i]);
    } else {
        for (int i = 0; i < mr; i++) {
            float* cr = c + (size_t)i * ldc;
            _mm512_storeu_ps(cr, _mm512_add_ps(_mm512_loadu_ps(cr), acc[i]));
        }
    }
}

/* Pack an mc x kc block of A (row stride n) into strips of MR rows,
 * layout [s][k][i], zero-padding the last partial strip. */
static void pack_A(int mc, int kc, int n, const float* A, float* Ap)
{
    int nstrips = (mc + MR - 1) / MR;
    for (int s = 0; s < nstrips; s++) {
        float* dst_s = Ap + (size_t)s * MR * kc;
        const float* rows[MR];
        int valid[MR];
        for (int i = 0; i < MR; i++) {
            int r = s * MR + i;
            valid[i] = (r < mc);
            rows[i] = valid[i] ? A + (size_t)r * n : A;
        }
        for (int k = 0; k < kc; k++) {
            float* d = dst_s + k * MR;
            for (int i = 0; i < MR; i++)
                d[i] = valid[i] ? rows[i][k] : 0.0f;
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

                pack_A(mc, kc, n, A + (size_t)ic * n + pc, Ap);

                /* Macro-kernel: B micro-panel outer (stays in L1),
                 * A micro-strips stream from L2. */
                for (int t = 0; t < nc / NR; t++) {
                    const float* bs = Bp + (size_t)t * kc * NR;
                    for (int s = 0; s < nstrips; s++) {
                        int mr = (mc - s * MR < MR) ? (mc - s * MR) : MR;
                        const float* as = Ap + (size_t)s * MR * kc;
                        float* cs = C + (size_t)(ic + s * MR) * n + jc + t * NR;
                        kernel_16x16(kc, as, bs, cs, n, mr, first);
                    }
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
