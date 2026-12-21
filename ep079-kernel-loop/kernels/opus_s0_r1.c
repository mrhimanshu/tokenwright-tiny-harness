#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 14
#define NR 32
#define KC 192
#define MC 168

static void kernel(int kc, const float* __restrict Ap, const float* __restrict Bp,
                   float* __restrict C, int ldc, int first, int mrows)
{
    __m512 c00=_mm512_setzero_ps(),c01=_mm512_setzero_ps();
    __m512 c10=_mm512_setzero_ps(),c11=_mm512_setzero_ps();
    __m512 c20=_mm512_setzero_ps(),c21=_mm512_setzero_ps();
    __m512 c30=_mm512_setzero_ps(),c31=_mm512_setzero_ps();
    __m512 c40=_mm512_setzero_ps(),c41=_mm512_setzero_ps();
    __m512 c50=_mm512_setzero_ps(),c51=_mm512_setzero_ps();
    __m512 c60=_mm512_setzero_ps(),c61=_mm512_setzero_ps();
    __m512 c70=_mm512_setzero_ps(),c71=_mm512_setzero_ps();
    __m512 c80=_mm512_setzero_ps(),c81=_mm512_setzero_ps();
    __m512 c90=_mm512_setzero_ps(),c91=_mm512_setzero_ps();
    __m512 cA0=_mm512_setzero_ps(),cA1=_mm512_setzero_ps();
    __m512 cB0=_mm512_setzero_ps(),cB1=_mm512_setzero_ps();
    __m512 cC0=_mm512_setzero_ps(),cC1=_mm512_setzero_ps();
    __m512 cD0=_mm512_setzero_ps(),cD1=_mm512_setzero_ps();

#define ROW(r, idx) { __m512 a = _mm512_set1_ps(Ap[idx]); \
    c##r##0 = _mm512_fmadd_ps(a, b0, c##r##0); \
    c##r##1 = _mm512_fmadd_ps(a, b1, c##r##1); }

    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(Bp);
        __m512 b1 = _mm512_load_ps(Bp + 16);
        _mm_prefetch((const char*)(Bp + 256), _MM_HINT_T0);
        ROW(0,0) ROW(1,1) ROW(2,2) ROW(3,3) ROW(4,4) ROW(5,5) ROW(6,6)
        ROW(7,7) ROW(8,8) ROW(9,9) ROW(A,10) ROW(B,11) ROW(C,12) ROW(D,13)
        Ap += MR;
        Bp += NR;
    }
#undef ROW

#define STORE(r, idx) if (idx < mrows) { float* cp = C + (size_t)(idx) * ldc; \
    if (first) { _mm512_storeu_ps(cp, c##r##0); _mm512_storeu_ps(cp + 16, c##r##1); } \
    else { _mm512_storeu_ps(cp, _mm512_add_ps(_mm512_loadu_ps(cp), c##r##0)); \
           _mm512_storeu_ps(cp + 16, _mm512_add_ps(_mm512_loadu_ps(cp + 16), c##r##1)); } }

    STORE(0,0) STORE(1,1) STORE(2,2) STORE(3,3) STORE(4,4) STORE(5,5) STORE(6,6)
    STORE(7,7) STORE(8,8) STORE(9,9) STORE(A,10) STORE(B,11) STORE(C,12) STORE(D,13)
#undef STORE
}

static void packB(int n, int kc, int pc, const float* B, float* Bp)
{
    /* Bp layout: for each 32-col sliver j: kc rows of 32 floats */
    for (int j = 0; j < n; j += NR) {
        float* dst = Bp + (size_t)(j / NR) * kc * NR;
        const float* src = B + (size_t)pc * n + j;
        for (int p = 0; p < kc; p++) {
            _mm512_store_ps(dst, _mm512_loadu_ps(src));
            _mm512_store_ps(dst + 16, _mm512_loadu_ps(src + 16));
            dst += NR;
            src += n;
        }
    }
}

static void packA(int n, int mc, int kc, int ic, int pc, const float* A, float* Ap)
{
    int nblk = (mc + MR - 1) / MR;
    for (int b = 0; b < nblk; b++) {
        float* dst = Ap + (size_t)b * kc * MR;
        for (int i = 0; i < MR; i++) {
            int row = b * MR + i;
            if (row < mc) {
                const float* src = A + (size_t)(ic + row) * n + pc;
                for (int p = 0; p < kc; p++) dst[p * MR + i] = src[p];
            } else {
                for (int p = 0; p < kc; p++) dst[p * MR + i] = 0.0f;
            }
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * n * sizeof(float));
    int mcpad = ((MC + MR - 1) / MR) * MR;
    float* Ap = (float*)aligned_alloc(64, (size_t)mcpad * KC * sizeof(float) + 64);

    for (int pc = 0; pc < n; pc += KC) {
        int kc = n - pc < KC ? n - pc : KC;
        int first = (pc == 0);
        packB(n, kc, pc, B, Bp);
        for (int ic = 0; ic < n; ic += MC) {
            int mc = n - ic < MC ? n - ic : MC;
            packA(n, mc, kc, ic, pc, A, Ap);
            int nblk = (mc + MR - 1) / MR;
            for (int j = 0; j < n; j += NR) {
                const float* bp = Bp + (size_t)(j / NR) * kc * NR;
                for (int b = 0; b < nblk; b++) {
                    int mrows = mc - b * MR;
                    if (mrows > MR) mrows = MR;
                    kernel(kc, Ap + (size_t)b * kc * MR, bp,
                           C + (size_t)(ic + b * MR) * n + j, n, first, mrows);
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
