#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define NR 32
#define KC 128
#define MC 192

#define KSTEP(q)                                                          \
    {                                                                     \
        __m512 b0 = _mm512_load_ps(Bp + (q) * NR);                        \
        __m512 b1 = _mm512_load_ps(Bp + (q) * NR + 16);                   \
        const float *a = Ap + (q) * mr;                                   \
        _Pragma("GCC unroll 12")                                          \
        for (int i = 0; i < mr; i++) {                                    \
            __m512 av = _mm512_set1_ps(a[i]);                             \
            acc0[i] = _mm512_fmadd_ps(av, b0, acc0[i]);                   \
            acc1[i] = _mm512_fmadd_ps(av, b1, acc1[i]);                   \
        }                                                                 \
    }

static inline __attribute__((always_inline))
void ukernel(const int mr, int kc, const float *restrict Ap, const float *restrict Bp,
             float *restrict C, int ldc, int first)
{
    __m512 acc0[12], acc1[12];
#pragma GCC unroll 12
    for (int i = 0; i < mr; i++) {
        acc0[i] = _mm512_setzero_ps();
        acc1[i] = _mm512_setzero_ps();
    }
    int p = 0;
    int pe = kc - 16;
    for (; p < pe; p += 4) {
        KSTEP(0) KSTEP(1) KSTEP(2) KSTEP(3)
        Ap += 4 * mr;
        Bp += 4 * NR;
    }
#pragma GCC unroll 12
    for (int i = 0; i < mr; i++) {
        _mm_prefetch((const char *)(C + (size_t)i * ldc), _MM_HINT_T0);
        _mm_prefetch((const char *)(C + (size_t)i * ldc + 16), _MM_HINT_T0);
    }
    for (; p < kc; p += 4) {
        KSTEP(0) KSTEP(1) KSTEP(2) KSTEP(3)
        Ap += 4 * mr;
        Bp += 4 * NR;
    }
#pragma GCC unroll 12
    for (int i = 0; i < mr; i++) {
        float *c = C + (size_t)i * ldc;
        if (first) {
            _mm512_storeu_ps(c, acc0[i]);
            _mm512_storeu_ps(c + 16, acc1[i]);
        } else {
            _mm512_storeu_ps(c, _mm512_add_ps(_mm512_loadu_ps(c), acc0[i]));
            _mm512_storeu_ps(c + 16, _mm512_add_ps(_mm512_loadu_ps(c + 16), acc1[i]));
        }
    }
}

static void uk12(int kc, const float *Ap, const float *Bp, float *C, int ldc, int first)
{ ukernel(12, kc, Ap, Bp, C, ldc, first); }
static void uk8(int kc, const float *Ap, const float *Bp, float *C, int ldc, int first)
{ ukernel(8, kc, Ap, Bp, C, ldc, first); }
static void uk4(int kc, const float *Ap, const float *Bp, float *C, int ldc, int first)
{ ukernel(4, kc, Ap, Bp, C, ldc, first); }

void sgemm(int n, const float *A, const float *B, float *C)
{
    float *Ap = (float *)aligned_alloc(64, (size_t)(MC + 16) * KC * sizeof(float));
    float *Bp = (float *)aligned_alloc(64, (size_t)KC * n * sizeof(float));

    for (int pc = 0; pc < n; pc += KC) {
        int kc = n - pc < KC ? n - pc : KC;
        int first = (pc == 0);

        /* pack all of B[pc:pc+kc, :] into NR-wide panels */
        for (int jp = 0; jp < n; jp += NR) {
            float *dst = Bp + (size_t)jp * kc;
            for (int p = 0; p < kc; p++) {
                const float *src = B + (size_t)(pc + p) * n + jp;
                _mm512_store_ps(dst + p * NR, _mm512_loadu_ps(src));
                _mm512_store_ps(dst + p * NR + 16, _mm512_loadu_ps(src + 16));
            }
        }

        for (int ic = 0; ic < n; ic += MC) {
            int mc = n - ic < MC ? n - ic : MC;

            /* pack A block */
            for (int ir = 0; ir < mc; ir += 12) {
                int rem = mc - ir;
                int mr = rem >= 12 ? 12 : rem;
                float *dst = Ap + (size_t)ir * kc;
                const float *src = A + (size_t)(ic + ir) * n + pc;
                if (mr == 12) {
                    for (int p = 0; p < kc; p++) {
                        float *d = dst + p * 12;
#pragma GCC unroll 12
                        for (int i = 0; i < 12; i++)
                            d[i] = src[(size_t)i * n + p];
                    }
                } else {
                    for (int p = 0; p < kc; p++) {
                        float *d = dst + p * mr;
                        for (int i = 0; i < mr; i++)
                            d[i] = src[(size_t)i * n + p];
                    }
                }
            }

            for (int jr = 0; jr < n; jr += NR) {
                const float *bp = Bp + (size_t)jr * kc;
                for (int ir = 0; ir < mc; ir += 12) {
                    int rem = mc - ir;
                    const float *ap = Ap + (size_t)ir * kc;
                    float *c = C + (size_t)(ic + ir) * n + jr;
                    if (rem >= 12)
                        uk12(kc, ap, bp, c, n, first);
                    else if (rem == 8)
                        uk8(kc, ap, bp, c, n, first);
                    else
                        uk4(kc, ap, bp, c, n, first);
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
