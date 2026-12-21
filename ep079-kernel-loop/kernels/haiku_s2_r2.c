#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 8
#define NR 32
#define KC 128      /* B micro-panel = KC*NR*4 = 16 KB, fits L1 with A panel */
#define MC 128
#define NC 512

/* C[0:MR, 0:NR] += Ap (kc x MR packed) * Bp (kc x NR packed) */
static inline void kernel_8x32(int kc, const float* restrict Ap,
                               const float* restrict Bp,
                               float* restrict C, int ldc)
{
    __m512 c00 = _mm512_setzero_ps(), c01 = _mm512_setzero_ps();
    __m512 c10 = _mm512_setzero_ps(), c11 = _mm512_setzero_ps();
    __m512 c20 = _mm512_setzero_ps(), c21 = _mm512_setzero_ps();
    __m512 c30 = _mm512_setzero_ps(), c31 = _mm512_setzero_ps();
    __m512 c40 = _mm512_setzero_ps(), c41 = _mm512_setzero_ps();
    __m512 c50 = _mm512_setzero_ps(), c51 = _mm512_setzero_ps();
    __m512 c60 = _mm512_setzero_ps(), c61 = _mm512_setzero_ps();
    __m512 c70 = _mm512_setzero_ps(), c71 = _mm512_setzero_ps();

    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(Bp + k * NR);
        __m512 b1 = _mm512_load_ps(Bp + k * NR + 16);
        const float* a = Ap + k * MR;
        __m512 a0;
        a0 = _mm512_set1_ps(a[0]); c00 = _mm512_fmadd_ps(a0, b0, c00); c01 = _mm512_fmadd_ps(a0, b1, c01);
        a0 = _mm512_set1_ps(a[1]); c10 = _mm512_fmadd_ps(a0, b0, c10); c11 = _mm512_fmadd_ps(a0, b1, c11);
        a0 = _mm512_set1_ps(a[2]); c20 = _mm512_fmadd_ps(a0, b0, c20); c21 = _mm512_fmadd_ps(a0, b1, c21);
        a0 = _mm512_set1_ps(a[3]); c30 = _mm512_fmadd_ps(a0, b0, c30); c31 = _mm512_fmadd_ps(a0, b1, c31);
        a0 = _mm512_set1_ps(a[4]); c40 = _mm512_fmadd_ps(a0, b0, c40); c41 = _mm512_fmadd_ps(a0, b1, c41);
        a0 = _mm512_set1_ps(a[5]); c50 = _mm512_fmadd_ps(a0, b0, c50); c51 = _mm512_fmadd_ps(a0, b1, c51);
        a0 = _mm512_set1_ps(a[6]); c60 = _mm512_fmadd_ps(a0, b0, c60); c61 = _mm512_fmadd_ps(a0, b1, c61);
        a0 = _mm512_set1_ps(a[7]); c70 = _mm512_fmadd_ps(a0, b0, c70); c71 = _mm512_fmadd_ps(a0, b1, c71);
    }

#define STORE_ROW(i, x0, x1) do {                                      \
        float* p = C + (i) * ldc;                                      \
        _mm512_storeu_ps(p,      _mm512_add_ps(_mm512_loadu_ps(p),      x0)); \
        _mm512_storeu_ps(p + 16, _mm512_add_ps(_mm512_loadu_ps(p + 16), x1)); \
    } while (0)

    STORE_ROW(0, c00, c01);
    STORE_ROW(1, c10, c11);
    STORE_ROW(2, c20, c21);
    STORE_ROW(3, c30, c31);
    STORE_ROW(4, c40, c41);
    STORE_ROW(5, c50, c51);
    STORE_ROW(6, c60, c61);
    STORE_ROW(7, c70, c71);
#undef STORE_ROW
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    memset(C, 0, sizeof(float) * (size_t)n * n);

    float* Ap = (float*)aligned_alloc(64, sizeof(float) * MC * KC);
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * KC * NC);

    for (int jc = 0; jc < n; jc += NC) {
        int nc = (n - jc < NC) ? (n - jc) : NC;
        for (int pc = 0; pc < n; pc += KC) {
            int kc = (n - pc < KC) ? (n - pc) : KC;

            /* Pack B block: panels of NR columns, layout [panel][k][NR] */
            for (int jr = 0; jr < nc / NR; jr++) {
                float* dst = Bp + (size_t)jr * kc * NR;
                for (int k = 0; k < kc; k++) {
                    const float* src = B + (size_t)(pc + k) * n + jc + jr * NR;
                    memcpy(dst + k * NR, src, sizeof(float) * NR);
                }
            }

            for (int ic = 0; ic < n; ic += MC) {
                int mc = (n - ic < MC) ? (n - ic) : MC;

                /* Pack A block: panels of MR rows, layout [panel][k][MR] */
                for (int ir = 0; ir < mc / MR; ir++) {
                    float* dst = Ap + (size_t)ir * kc * MR;
                    for (int k = 0; k < kc; k++) {
                        for (int i = 0; i < MR; i++) {
                            dst[k * MR + i] =
                                A[(size_t)(ic + ir * MR + i) * n + pc + k];
                        }
                    }
                }

                for (int jr = 0; jr < nc / NR; jr++) {
                    const float* bp = Bp + (size_t)jr * kc * NR;
                    for (int ir = 0; ir < mc / MR; ir++) {
                        const float* ap = Ap + (size_t)ir * kc * MR;
                        float* cp = C + (size_t)(ic + ir * MR) * n + jc + jr * NR;
                        kernel_8x32(kc, ap, bp, cp, n);
                    }
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
