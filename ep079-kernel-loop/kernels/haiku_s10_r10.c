#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/* Register tiles: MRV x 32 (2 zmm per row). 12x32 = 24 accumulators.
   Edge tiles 8x32 and 4x32 cover the row remainder (n mod 12 is 0, 4 or 8).
   KC = 128 keeps a B micro-panel (16 KB) resident in L1.
   MC = 192 (multiple of 12, 8 and 4) keeps the A block (96 KB) in L2. */
#define NR 32
#define KC 128
#define MC 192

#define DEFKERN(NAME, MRV)                                                    \
static void NAME(int kc, const float* __restrict a, const float* __restrict b, \
                 float* __restrict c, int ldc, int load)                      \
{                                                                             \
    __m512 acc[MRV][2];                                                       \
    if (load) {                                                               \
        for (int i = 0; i < MRV; i++) {                                       \
            acc[i][0] = _mm512_loadu_ps(c + (size_t)i * ldc);                 \
            acc[i][1] = _mm512_loadu_ps(c + (size_t)i * ldc + 16);            \
        }                                                                     \
    } else {                                                                  \
        for (int i = 0; i < MRV; i++) {                                       \
            acc[i][0] = _mm512_setzero_ps();                                  \
            acc[i][1] = _mm512_setzero_ps();                                  \
        }                                                                     \
    }                                                                         \
    for (int k = 0; k < kc; k++) {                                            \
        __m512 b0 = _mm512_load_ps(b + k * NR);                               \
        __m512 b1 = _mm512_load_ps(b + k * NR + 16);                          \
        const float* ak = a + k * MRV;                                        \
        for (int i = 0; i < MRV; i++) {                                       \
            __m512 ai = _mm512_set1_ps(ak[i]);                                \
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);                   \
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);                   \
        }                                                                     \
    }                                                                         \
    for (int i = 0; i < MRV; i++) {                                           \
        _mm512_storeu_ps(c + (size_t)i * ldc, acc[i][0]);                     \
        _mm512_storeu_ps(c + (size_t)i * ldc + 16, acc[i][1]);                \
    }                                                                         \
}

DEFKERN(kern12, 12)
DEFKERN(kern8, 8)
DEFKERN(kern4, 4)

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * n * sizeof(float));
    float* Ap = (float*)aligned_alloc(64, (size_t)MC * KC * sizeof(float));

    for (int pc = 0; pc < n; pc += KC) {
        int kc = (n - pc < KC) ? (n - pc) : KC;

        /* Pack B[pc:pc+kc, :] into 32-wide column panels, layout [k][j] */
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

            /* Pack A[ic:ic+mc, pc:pc+kc] into row panels of height h
               (12, then 8 or 4 for the remainder). The panel starting at
               row r is stored at Ap + r*kc, layout [k][i] with stride h. */
            int r = 0;
            while (r < mc) {
                int h = (mc - r >= 12) ? 12 : (mc - r);
                float* dst = Ap + (size_t)r * kc;
                for (int i = 0; i < h; i++) {
                    const float* src = A + (size_t)(ic + r + i) * n + pc;
                    for (int k = 0; k < kc; k++)
                        dst[k * h + i] = src[k];
                }
                r += h;
            }

            /* For each B panel (L1-resident), sweep all A panels (L2) */
            for (int jb = 0; jb < n / NR; jb++) {
                const float* bpanel = Bp + (size_t)jb * kc * NR;
                r = 0;
                while (r < mc) {
                    int h = (mc - r >= 12) ? 12 : (mc - r);
                    const float* apanel = Ap + (size_t)r * kc;
                    float* cblk = C + (size_t)(ic + r) * n + jb * NR;
                    int load = (pc != 0);
                    if (h == 12)      kern12(kc, apanel, bpanel, cblk, n, load);
                    else if (h == 8) kern8(kc, apanel, bpanel, cblk, n, load);
                    else              kern4(kc, apanel, bpanel, cblk, n, load);
                    r += h;
                }
            }
        }
    }

    free(Bp);
    free(Ap);
}
