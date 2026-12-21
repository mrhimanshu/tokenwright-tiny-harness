#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 6
#define NR 64

/* C[0:mr, 0:NR] = Ap (n x MR packed, k-major) * Bp (n x NR packed, k-major)
   Full K accumulation in registers, then one store. */
static inline void kernel_6x64(int kc, const float* restrict Ap,
                               const float* restrict Bp,
                               float* restrict C, int ldc, int mr)
{
    __m512 c[MR][4];
    for (int i = 0; i < MR; i++)
        for (int j = 0; j < 4; j++)
            c[i][j] = _mm512_setzero_ps();

    for (int k = 0; k < kc; k++) {
        const float* b = Bp + (size_t)k * NR;
        __m512 b0 = _mm512_load_ps(b);
        __m512 b1 = _mm512_load_ps(b + 16);
        __m512 b2 = _mm512_load_ps(b + 32);
        __m512 b3 = _mm512_load_ps(b + 48);
        const float* a = Ap + (size_t)k * MR;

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
        for (int j = 0; j < 4; j++)
            _mm512_storeu_ps(p + 16 * j, c[i][j]);
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    int np = (n + MR - 1) / MR;      /* number of 6-row panels of A */
    int nstrip = n / NR;             /* number of 64-col strips of B */

    /* Pack A: panel ir -> [k][MR], rows beyond n zero-padded */
    float* Ap = (float*)aligned_alloc(64, sizeof(float) * (size_t)np * MR * n);
    for (int ir = 0; ir < np; ir++) {
        float* dst = Ap + (size_t)ir * n * MR;
        for (int i = 0; i < MR; i++) {
            int row = ir * MR + i;
            if (row < n) {
                const float* src = A + (size_t)row * n;
                for (int k = 0; k < n; k++)
                    dst[(size_t)k * MR + i] = src[k];
            } else {
                for (int k = 0; k < n; k++)
                    dst[(size_t)k * MR + i] = 0.0f;
            }
        }
    }

    /* Pack B: strip jr -> [k][NR], contiguous n x NR */
    float* Bp = (float*)aligned_alloc(64, sizeof(float) * (size_t)n * n);
    for (int jr = 0; jr < nstrip; jr++) {
        float* dst = Bp + (size_t)jr * n * NR;
        for (int k = 0; k < n; k++)
            memcpy(dst + (size_t)k * NR, B + (size_t)k * n + jr * NR,
                   sizeof(float) * NR);
    }

    /* Compute: strip-major so each B strip (n x 64, ~256 KB) stays in L2,
       and each C tile is written exactly once after full-K accumulation. */
    for (int jr = 0; jr < nstrip; jr++) {
        const float* bp = Bp + (size_t)jr * n * NR;
        for (int ir = 0; ir < np; ir++) {
            int row0 = ir * MR;
            int mr = (n - row0 < MR) ? (n - row0) : MR;
            kernel_6x64(n, Ap + (size_t)ir * n * MR, bp,
                        C + (size_t)row0 * n + jr * NR, n, mr);
        }
    }

    free(Ap);
    free(Bp);
}
