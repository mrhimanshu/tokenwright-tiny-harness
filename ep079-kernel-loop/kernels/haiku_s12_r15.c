#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* Register tile: MR rows x NR columns (NR = two zmm vectors).
 * 14 x 32 -> 28 accumulators + 2 B vectors + 1 broadcast = 31 zmm regs.
 * Per k-step: 2 B loads + 14 broadcasts for 28 FMAs. */
#define MR 14
#define NR 32
/* Cache blocking:
 * KC=128: packed B micro-panel (128*32*4 = 16 KB) stays in L1,
 *         packed A micro-strip (128*14*4 = 7 KB) streams from L2.
 * MC=224: packed A block (224*128*4 = 114 KB) in L2 (multiple of MR).
 * NC=512: C block MC x NC stays in L2 across the K-blocks.
 * B is pre-packed once for the whole matrix. */
#define KC 128
#define MC 224
#define NC 512

static inline void kernel_14x32(int kc,
                                const float* restrict a,
                                const float* restrict b,
                                float* restrict c,
                                int ldc, int mr, int first)
{
    __m512 acc[MR][2];
#pragma GCC unroll 14
    for (int i = 0; i < MR; i++) {
        acc[i][0] = _mm512_setzero_ps();
        acc[i][1] = _mm512_setzero_ps();
    }

#pragma GCC unroll 4
    for (int k = 0; k < kc; k++) {
        const float* bk = b + k * NR;
        const __m512 b0 = _mm512_load_ps(bk);
        const __m512 b1 = _mm512_load_ps(bk + 16);
        const float* ak = a + k * MR;
        _mm_prefetch((const char*)(ak + 8 * MR), _MM_HINT_T0);
#pragma GCC unroll 14
        for (int i = 0; i < MR; i++) {
            const __m512 av = _mm512_set1_ps(ak[i]);
            acc[i][0] = _mm512_fmadd_ps(av, b0, acc[i][0]);
            acc[i][1] = _mm512_fmadd_ps(av, b1, acc[i][1]);
        }
    }

    if (first) {
        for (int i = 0; i < mr; i++) {
            float* cr = c + (size_t)i * ldc;
            _mm512_storeu_ps(cr,      acc[i][0]);
            _mm512_storeu_ps(cr + 16, acc[i][1]);
        }
    } else {
        for (int i = 0; i < mr; i++) {
            float* cr = c + (size_t)i * ldc;
            _mm512_storeu_ps(cr,      _mm512_add_ps(_mm512_loadu_ps(cr),      acc[i][0]));
            _mm512_storeu_ps(cr + 16, _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc[i][1]));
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
    float* Ap  = (float*)aligned_alloc(64, sizeof(float) * (size_t)(MC + MR) * KC);
    float* Bpk = (float*)aligned_alloc(64, sizeof(float) * (size_t)n * n);

    /* Pre-pack all of B. jc block at offset jc*n; pc block at offset pc*nc
     * within it; strip t at t*kc*NR; then [k][j], j in [0,NR). */
    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;
        for (int pc = 0; pc < n; pc += KC) {
            int kc = (n - pc < KC) ? (n - pc) : KC;
            float* base = Bpk + (size_t)jc * n + (size_t)pc * nc;
            for (int t = 0; t < nc / NR; t++) {
                float* dst_t = base + (size_t)t * kc * NR;
                for (int k = 0; k < kc; k++) {
                    const float* src = B + (size_t)(pc + k) * n + jc + t * NR;
                    memcpy(dst_t + k * NR, src, sizeof(float) * NR);
                }
            }
        }
    }

    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;

        for (int ic = 0; ic < n; ic += MC) {
            int mc = (n - ic < MC) ? (n - ic) : MC;
            int nstrips = (mc + MR - 1) / MR;

            for (int pc = 0; pc < n; pc += KC) {
                int kc = (n - pc < KC) ? (n - pc) : KC;
                int first = (pc == 0);

                pack_A(mc, kc, n, A + (size_t)ic * n + pc, Ap);

                const float* bbase = Bpk + (size_t)jc * n + (size_t)pc * nc;
                for (int t = 0; t < nc / NR; t++) {
                    const float* bs = bbase + (size_t)t * kc * NR;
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
    free(Bpk);
}
