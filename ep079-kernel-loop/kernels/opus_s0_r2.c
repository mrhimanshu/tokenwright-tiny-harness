#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define NR 32
#define KC 256
#define NC 512

static void kernel14(int kc, const float* __restrict Ap, const float* __restrict Bp,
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

#pragma GCC unroll 2
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(Bp);
        __m512 b1 = _mm512_load_ps(Bp + 16);
        _mm_prefetch((const char*)(Bp + 384), _MM_HINT_T0);
        _mm_prefetch((const char*)(Bp + 400), _MM_HINT_T0);
        ROW(0,0) ROW(1,1) ROW(2,2) ROW(3,3) ROW(4,4) ROW(5,5) ROW(6,6)
        ROW(7,7) ROW(8,8) ROW(9,9) ROW(A,10) ROW(B,11) ROW(C,12) ROW(D,13)
        Ap += 14;
        Bp += NR;
    }
#undef ROW

#define STORE(r, idx) if (idx < mrows) { float* cp = C + (size_t)(idx) * ldc; \
    if (first) { _mm512_storeu_ps(cp, c##r##0); _mm512_storeu_ps(cp + 16, c##r##1); } \
    else { _mm512_storeu_ps(cp, _mm512_add_ps(_mm512_loadu_ps(cp), c##r##0)); \
           _mm512_storeu_ps(cp + 16, _mm512_add_ps(_mm512_loadu_ps(cp + 16), c##r##1)); } }

    STORE(0,0) STORE(1,1) STORE(2,2) STORE(3,3) STORE(4,4) STORE(5,5) STORE(6,6)
    STORE(7,7) STORE(8,8) STORE(9,9) STORE(A,10) STORE(B,11) STORE(C,12) STORE(D,13)
}

static void kernel8(int kc, const float* __restrict Ap, const float* __restrict Bp,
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
#define ROW(r, idx) { __m512 a = _mm512_set1_ps(Ap[idx]); \
    c##r##0 = _mm512_fmadd_ps(a, b0, c##r##0); \
    c##r##1 = _mm512_fmadd_ps(a, b1, c##r##1); }
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(Bp);
        __m512 b1 = _mm512_load_ps(Bp + 16);
        _mm_prefetch((const char*)(Bp + 384), _MM_HINT_T0);
        _mm_prefetch((const char*)(Bp + 400), _MM_HINT_T0);
        ROW(0,0) ROW(1,1) ROW(2,2) ROW(3,3) ROW(4,4) ROW(5,5) ROW(6,6) ROW(7,7)
        Ap += 8;
        Bp += NR;
    }
#undef ROW
    STORE(0,0) STORE(1,1) STORE(2,2) STORE(3,3) STORE(4,4) STORE(5,5) STORE(6,6) STORE(7,7)
#undef STORE
}

static void packB(int n, int kc, int nc, int pc, int jc, const float* B, float* Bp)
{
    for (int j = 0; j < nc; j += NR) {
        float* dst = Bp + (size_t)(j / NR) * kc * NR;
        const float* src = B + (size_t)pc * n + jc + j;
        for (int p = 0; p < kc; p++) {
            _mm512_store_ps(dst, _mm512_loadu_ps(src));
            _mm512_store_ps(dst + 16, _mm512_loadu_ps(src + 16));
            dst += NR;
            src += n;
        }
    }
}

static void packA(int n, int kc, int pc, int r0, int H, int mrows,
                  const float* A, float* dst)
{
    for (int i = 0; i < H; i++) {
        if (i < mrows) {
            const float* src = A + (size_t)(r0 + i) * n + pc;
            for (int p = 0; p < kc; p++) dst[p * H + i] = src[p];
        } else {
            for (int p = 0; p < kc; p++) dst[p * H + i] = 0.0f;
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    /* build panel list */
    int maxp = n / 8 + 4;
    int* pr0 = (int*)malloc(sizeof(int) * maxp);
    int* pH = (int*)malloc(sizeof(int) * maxp);
    int* pm = (int*)malloc(sizeof(int) * maxp);
    int np = 0;
    int p14 = n / 14, rem = n % 14;
    if (rem > 0 && rem < 8 && p14 > 0) { p14--; rem += 14; }
    int r = 0;
    for (int i = 0; i < p14; i++) { pr0[np] = r; pH[np] = 14; pm[np] = 14; np++; r += 14; }
    while (rem > 0) {
        int h = rem >= 14 && rem > 16 ? 14 : 8;
        int m = rem < h ? rem : h;
        pr0[np] = r; pH[np] = h; pm[np] = m; np++; r += m; rem -= m;
    }
    size_t apsize = 0;
    for (int i = 0; i < np; i++) apsize += (size_t)pH[i];
    float* Ap = (float*)aligned_alloc(64, apsize * KC * sizeof(float) + 64);
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * NC * sizeof(float));
    size_t* poff = (size_t*)malloc(sizeof(size_t) * maxp);

    for (int pc = 0; pc < n; pc += KC) {
        int kc = n - pc < KC ? n - pc : KC;
        int first = (pc == 0);
        size_t off = 0;
        for (int i = 0; i < np; i++) {
            poff[i] = off;
            packA(n, kc, pc, pr0[i], pH[i], pm[i], A, Ap + off);
            off += (size_t)pH[i] * kc;
        }
        for (int jc = 0; jc < n; jc += NC) {
            int nc = n - jc < NC ? n - jc : NC;
            packB(n, kc, nc, pc, jc, B, Bp);
            for (int i = 0; i < np; i++) {
                const float* ap = Ap + poff[i];
                float* cbase = C + (size_t)pr0[i] * n + jc;
                if (pH[i] == 14) {
                    for (int j = 0; j < nc; j += NR)
                        kernel14(kc, ap, Bp + (size_t)(j / NR) * kc * NR,
                                 cbase + j, n, first, pm[i]);
                } else {
                    for (int j = 0; j < nc; j += NR)
                        kernel8(kc, ap, Bp + (size_t)(j / NR) * kc * NR,
                                cbase + j, n, first, pm[i]);
                }
            }
        }
    }
    free(poff);
    free(Ap);
    free(Bp);
    free(pr0); free(pH); free(pm);
}
