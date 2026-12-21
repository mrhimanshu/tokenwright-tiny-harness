#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 6
#define NR 64
#define KC 256
#define NC 512

static void kernel6(int kc, const float* __restrict Ap, const float* __restrict Bp,
                    float* __restrict C, int ldc, int first, int mrows,
                    const float* An)
{
    for (int r = 0; r < mrows; r++) {
        const char* cp = (const char*)(C + (size_t)r * ldc);
        _mm_prefetch(cp, _MM_HINT_T0);
        _mm_prefetch(cp + 64, _MM_HINT_T0);
        _mm_prefetch(cp + 128, _MM_HINT_T0);
        _mm_prefetch(cp + 192, _MM_HINT_T0);
    }

    __m512 c00=_mm512_setzero_ps(),c01=_mm512_setzero_ps(),c02=_mm512_setzero_ps(),c03=_mm512_setzero_ps();
    __m512 c10=_mm512_setzero_ps(),c11=_mm512_setzero_ps(),c12=_mm512_setzero_ps(),c13=_mm512_setzero_ps();
    __m512 c20=_mm512_setzero_ps(),c21=_mm512_setzero_ps(),c22=_mm512_setzero_ps(),c23=_mm512_setzero_ps();
    __m512 c30=_mm512_setzero_ps(),c31=_mm512_setzero_ps(),c32=_mm512_setzero_ps(),c33=_mm512_setzero_ps();
    __m512 c40=_mm512_setzero_ps(),c41=_mm512_setzero_ps(),c42=_mm512_setzero_ps(),c43=_mm512_setzero_ps();
    __m512 c50=_mm512_setzero_ps(),c51=_mm512_setzero_ps(),c52=_mm512_setzero_ps(),c53=_mm512_setzero_ps();

#define ROW(r) { __m512 a = _mm512_set1_ps(Ap[r]); \
    c##r##0 = _mm512_fmadd_ps(a, b0, c##r##0); \
    c##r##1 = _mm512_fmadd_ps(a, b1, c##r##1); \
    c##r##2 = _mm512_fmadd_ps(a, b2, c##r##2); \
    c##r##3 = _mm512_fmadd_ps(a, b3, c##r##3); }

#pragma GCC unroll 2
    for (int p = 0; p < kc; p++) {
        __m512 b0 = _mm512_load_ps(Bp);
        __m512 b1 = _mm512_load_ps(Bp + 16);
        __m512 b2 = _mm512_load_ps(Bp + 32);
        __m512 b3 = _mm512_load_ps(Bp + 48);
        _mm_prefetch((const char*)(Bp + 512), _MM_HINT_T0);
        _mm_prefetch((const char*)(Bp + 528), _MM_HINT_T0);
        _mm_prefetch((const char*)(Bp + 544), _MM_HINT_T0);
        _mm_prefetch((const char*)(Bp + 560), _MM_HINT_T0);
        _mm_prefetch((const char*)An, _MM_HINT_T0);
        ROW(0) ROW(1) ROW(2) ROW(3) ROW(4) ROW(5)
        Ap += MR;
        Bp += NR;
        An += MR;
    }
#undef ROW

#define STORE(r) if (r < mrows) { float* cp = C + (size_t)(r) * ldc; \
    if (first) { _mm512_storeu_ps(cp, c##r##0); _mm512_storeu_ps(cp + 16, c##r##1); \
                 _mm512_storeu_ps(cp + 32, c##r##2); _mm512_storeu_ps(cp + 48, c##r##3); } \
    else { _mm512_storeu_ps(cp, _mm512_add_ps(_mm512_loadu_ps(cp), c##r##0)); \
           _mm512_storeu_ps(cp + 16, _mm512_add_ps(_mm512_loadu_ps(cp + 16), c##r##1)); \
           _mm512_storeu_ps(cp + 32, _mm512_add_ps(_mm512_loadu_ps(cp + 32), c##r##2)); \
           _mm512_storeu_ps(cp + 48, _mm512_add_ps(_mm512_loadu_ps(cp + 48), c##r##3)); } }

    STORE(0) STORE(1) STORE(2) STORE(3) STORE(4) STORE(5)
#undef STORE
}

static void packB(int n, int kc, int nc, int pc, int jc, const float* B, float* Bp)
{
    for (int j = 0; j < nc; j += NR) {
        float* dst = Bp + (size_t)(j / NR) * kc * NR;
        const float* src = B + (size_t)pc * n + jc + j;
        for (int p = 0; p < kc; p++) {
            _mm512_store_ps(dst,      _mm512_loadu_ps(src));
            _mm512_store_ps(dst + 16, _mm512_loadu_ps(src + 16));
            _mm512_store_ps(dst + 32, _mm512_loadu_ps(src + 32));
            _mm512_store_ps(dst + 48, _mm512_loadu_ps(src + 48));
            dst += NR;
            src += n;
        }
    }
}

static void packA(int n, int kc, int pc, int r0, int mrows, const float* A, float* dst)
{
    const float* s[MR];
    for (int i = 0; i < MR; i++)
        s[i] = A + (size_t)(r0 + (i < mrows ? i : 0)) * n + pc;
    if (mrows == MR) {
        for (int p = 0; p < kc; p++) {
            dst[0] = s[0][p]; dst[1] = s[1][p]; dst[2] = s[2][p];
            dst[3] = s[3][p]; dst[4] = s[4][p]; dst[5] = s[5][p];
            dst += MR;
        }
    } else {
        for (int p = 0; p < kc; p++) {
            for (int i = 0; i < MR; i++) dst[i] = i < mrows ? s[i][p] : 0.0f;
            dst += MR;
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    int np = (n + MR - 1) / MR;
    float* Ap = (float*)aligned_alloc(64, (size_t)(np + 1) * MR * KC * sizeof(float) + 64);
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * NC * sizeof(float));

    for (int pc = 0; pc < n; pc += KC) {
        int kc = n - pc < KC ? n - pc : KC;
        int first = (pc == 0);
        for (int jc = 0; jc < n; jc += NC) {
            int nc = n - jc < NC ? n - jc : NC;
            packB(n, kc, nc, pc, jc, B, Bp);
            for (int i = 0; i < np; i++) {
                int r0 = i * MR;
                int m = n - r0 < MR ? n - r0 : MR;
                float* ap = Ap + (size_t)i * MR * kc;
                if (jc == 0)
                    packA(n, kc, pc, r0, m, A, ap);
                float* cbase = C + (size_t)r0 * n + jc;
                for (int j = 0; j < nc; j += NR) {
                    const float* an = ap;
                    if (jc != 0 && j + NR >= nc && i + 1 < np)
                        an = ap + (size_t)MR * kc;
                    kernel6(kc, ap, Bp + (size_t)(j / NR) * kc * NR,
                            cbase + j, n, first, m, an);
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
