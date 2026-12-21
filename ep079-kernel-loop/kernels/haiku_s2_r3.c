#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 6
#define NR 64
#define KC 64      /* B micro-panel = KC*NR*4 = 16 KB, lives in L1 */
#define MC 192     /* A block = MC*KC*4 = 48 KB, lives in L2 */

/* C[0:mr, 0:NR] += Ap (kc x MR packed) * Bp (kc x NR packed) */
static inline void kernel_6x64(int kc, const float* restrict Ap,
                               const float* restrict Bp,
                               float* restrict C, int ldc, int mr)
{
    __m512 c[MR][4];
    for (int i = 0; i < MR; i++)
        for (int j = 0; j < 4; j++)
            c[i][j] = _mm512_setzero_ps();

    for (int k = 0; k < kc; k++) {
        const float* b = Bp + k * NR;
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
        __m512 b2 = _mm512_load_ps(b + 32);
        __m512 b3 = _mm512_load_ps(b + 48);
        const float* a = Ap + k * MR;

        __m512 a0;
        a0 = _mm512_set1_ps(a[0]);
        c[0][0] = _mm512_fmadd_ps(a0, b0, c[0][0]);
        c[0][1] = _mm512_fmadd_ps(a0, b1, c[0][1]);
        c[0][2] = _mm512_fmadd_ps(a0, b2, c[0][2]);
        c[0][3] = _mm512_fmadd_ps(a0, b3, c[0][3]);

        a0 = _mm512_set1_ps(a[1]);
        c[1][0] = _mm512_fmadd_ps(a0, b0, c[1][0]);
        c[1][1] = _mm512_fmadd_ps(a0, b1, c[1][1]);
        c[1][2] = _mm512_fmadd_ps(a0, b2, c[1][2]);
        c[1][3] = _mm512_fmadd_ps(a0, b3, c[1][3]);

        a0 = _mm512_set1_ps(a[2]);
        c[2][0] = _mm512_fmadd_ps(a0, b0, c[2][0]);
        c[2][1] = _mm512_fmadd_ps(a0, b1, c[2][1]);
        c[2][2] = _mm512_fmadd_ps(a0, b2, c[2][2]);
        c[2][3] = _mm512_fmadd_ps(a0, b3, c[2][3]);

        a0 = _mm512_set1_ps(a[3]);
        c[3][0] = _mm512_fmadd_ps(a0, b0, c[3][0]);
        c[3][1] = _mm512_fmadd_ps(a0, b1, c[3][1]);
        c[3][2] = _mm512_fmadd_ps(a0, b2, c[3][2]);
        c[3][3] = _mm512_fmadd_ps(a0, b3, c[3][3]);

        a0 = _mm512_set1_ps(a[4]);
        c[4][0] = _mm512_fmadd_ps(a0, b0, c[4][0]);
        c[4][1] = _mm512_fmadd_ps(a0, b1, c[4][1]);
        c[4][2] = _mm512_fmadd_ps(a0, b2, c[4][2]);
        c[4][3] = _mm512_fmadd_ps(a0, b3, c[4][3]);

        a0 = _mm512_set1_ps(a[5]);
        c[5][0] = _mm512_fmadd_ps(a0, b0, c[5][0]);
        c[5][1] = _mm512_fmadd_ps(a0, b1, c[5][1]);
        c[5][2] = _mm512_fmadd_ps(a0, b2, c[5][2]);
        c[5][3] = _mm512_fmadd_ps(a0, b3, c[5][3]);
    }

    for (int i = 0; i < mr; i++) {
        float* p = C + (size_t)i * ldc;
        for (int j = 0; j < 4; j++) {
            _mm512_storeu_ps(p + 16 * j,
                _mm512_add_ps(_mm512_loadu_ps(p + 16 * j), c[i][j]));
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    memset(C, 0, sizeof(float) * (size_t)n * n);

    float* Ap = (float*)aligned_alloc(64, sizeof(float) * MC * KC);
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * (size_t)KC * n);

    for (int pc = 0; pc < n; pc += KC) {
        int kc = (n - pc < KC) ? (n - pc) : KC;

        /* Pack the whole kc x n slab of B into panels of NR columns:
           layout [panel][k][NR] */
        for (int jr = 0; jr < n / NR; jr++) {
            float* dst = Bp + (size_t)jr * kc * NR;
            for (int k = 0; k < kc; k++) {
                const float* src = B + (size_t)(pc + k) * n + jr * NR;
                memcpy(dst + k * NR, src, sizeof(float) * NR);
            }
        }

        for (int ic = 0; ic < n; ic += MC) {
            int mc = (n - ic < MC) ? (n - ic) : MC;
            int np = (mc + MR - 1) / MR;

            /* Pack A block: panels of MR rows, layout [panel][k][MR],
               rows beyond n are zero-padded. */
            for (int ir = 0; ir < np; ir++) {
                float* dst = Ap + (size_t)ir * kc * MR;
                for (int k = 0; k < kc; k++) {
                    for (int i = 0; i < MR; i++) {
                        int row = ic + ir * MR + i;
                        dst[k * MR + i] = (row < n)
                            ? A[(size_t)row * n + pc + k] : 0.0f;
                    }
                }
            }

            for (int jr = 0; jr < n / NR; jr++) {
                const float* bp = Bp + (size_t)jr * kc * NR;
                for (int ir = 0; ir < np; ir++) {
                    int row0 = ic + ir * MR;
                    int mr = (n - row0 < MR) ? (n - row0) : MR;
                    kernel_6x64(kc, Ap + (size_t)ir * kc * MR, bp,
                                C + (size_t)row0 * n + jr * NR, n, mr);
                }
            }
        }
    }

    free(Ap);
    free(Bp);
}
