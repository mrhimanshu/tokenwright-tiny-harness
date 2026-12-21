#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

/*
 * Single-threaded SGEMM: C = A * B, row-major n x n float32.
 *  - B panel (KC x NC) packed into NR=32-wide micro-panels (16 KB each at KC=128,
 *    stays in L1 while A tiles stream past).
 *  - A block (MC x KC) packed into row tiles of height 12, 8 or 4 (heights chosen
 *    so that any multiple-of-4 block height is covered exactly).
 *  - Microkernels: 12x32 (24 zmm accumulators), 8x32, 4x32.
 * The first K-block stores directly into C, so no memset is needed.
 */

#define NR 32
#define MC 192
#define KC 128
#define NC 1024

#define MK_KERNEL(NAME, MRV)                                                   \
static inline __attribute__((always_inline))                                   \
void NAME(int kc, const float* restrict a, const float* restrict b,            \
          float* restrict c, int ldc, int first)                               \
{                                                                              \
    __m512 acc[MRV][2];                                                        \
    _Pragma("GCC unroll 16")                                                   \
    for (int i = 0; i < MRV; i++) {                                            \
        acc[i][0] = _mm512_setzero_ps();                                       \
        acc[i][1] = _mm512_setzero_ps();                                       \
    }                                                                          \
    for (int k = 0; k < kc; k++) {                                             \
        __m512 b0 = _mm512_load_ps(b);                                         \
        __m512 b1 = _mm512_load_ps(b + 16);                                    \
        _Pragma("GCC unroll 16")                                               \
        for (int i = 0; i < MRV; i++) {                                        \
            __m512 ai = _mm512_set1_ps(a[i]);                                  \
            acc[i][0] = _mm512_fmadd_ps(ai, b0, acc[i][0]);                    \
            acc[i][1] = _mm512_fmadd_ps(ai, b1, acc[i][1]);                    \
        }                                                                      \
        a += MRV;                                                              \
        b += NR;                                                               \
    }                                                                          \
    if (first) {                                                               \
        _Pragma("GCC unroll 16")                                               \
        for (int i = 0; i < MRV; i++) {                                        \
            float* cr = c + (size_t)i * ldc;                                   \
            _mm512_storeu_ps(cr,      acc[i][0]);                              \
            _mm512_storeu_ps(cr + 16, acc[i][1]);                              \
        }                                                                      \
    } else {                                                                   \
        _Pragma("GCC unroll 16")                                               \
        for (int i = 0; i < MRV; i++) {                                        \
            float* cr = c + (size_t)i * ldc;                                   \
            _mm512_storeu_ps(cr,                                               \
                _mm512_add_ps(_mm512_loadu_ps(cr), acc[i][0]));                \
            _mm512_storeu_ps(cr + 16,                                          \
                _mm512_add_ps(_mm512_loadu_ps(cr + 16), acc[i][1]));           \
        }                                                                      \
    }                                                                          \
}

MK_KERNEL(kern_12, 12)
MK_KERNEL(kern_8, 8)
MK_KERNEL(kern_4, 4)

static inline int tile_h(int r)
{
    return (r >= 12) ? 12 : (r >= 8 ? 8 : 4);
}

static inline void call_kern(int h, int kc, const float* a, const float* b,
                             float* c, int ldc, int first)
{
    if (h == 12)      kern_12(kc, a, b, c, ldc, first);
    else if (h == 8)  kern_8(kc, a, b, c, ldc, first);
    else              kern_4(kc, a, b, c, ldc, first);
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Ap = (float*)aligned_alloc(64, sizeof(float) * (size_t)MC * KC);
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * (size_t)KC * NC);

    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;

        for (int pc = 0; pc < n; pc += KC) {
            int kc = (n - pc < KC) ? (n - pc) : KC;
            int first = (pc == 0);

            /* Pack B: kc x nc into NR-wide micro-panels. */
            for (int q = 0; q < nc / NR; q++) {
                float* dst = Bp + (size_t)q * NR * kc;
                for (int k = 0; k < kc; k++) {
                    memcpy(dst + (size_t)k * NR,
                           B + (size_t)(pc + k) * n + jc + q * NR,
                           sizeof(float) * NR);
                }
            }

            for (int ic = 0; ic < n; ic += MC) {
                int mc = (n - ic < MC) ? (n - ic) : MC;

                /* Pack A: mc x kc into row tiles (height h, layout k*h + i). */
                {
                    size_t off = 0;
                    int ir = 0;
                    while (ir < mc) {
                        int h = tile_h(mc - ir);
                        float* dst = Ap + off;
                        for (int i = 0; i < h; i++) {
                            const float* src =
                                A + (size_t)(ic + ir + i) * n + pc;
                            for (int k = 0; k < kc; k++)
                                dst[(size_t)k * h + i] = src[k];
                        }
                        off += (size_t)h * kc;
                        ir += h;
                    }
                }

                /* Macro-kernel: B micro-panel outer (L1-resident), A tiles inner. */
                for (int q = 0; q < nc / NR; q++) {
                    const float* bp = Bp + (size_t)q * NR * kc;
                    size_t off = 0;
                    int ir = 0;
                    while (ir < mc) {
                        int h = tile_h(mc - ir);
                        float* cp = C + (size_t)(ic + ir) * n + jc + q * NR;
                        call_kern(h, kc, Ap + off, bp, cp, n, first);
                        off += (size_t)h * kc;
                        ir += h;
                    }
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
