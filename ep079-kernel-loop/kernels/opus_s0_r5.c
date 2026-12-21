#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 6
#define NR 64
#define KC 256
#define NC 512

#define FM(off, t, c) "vfmadd231ps " #off "(%[a])%{1to16%}, %[" #t "], %[" #c "]\n\t"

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

#pragma GCC unroll 2
    for (int p = 0; p < kc; p++) {
        __m512 t0, t1, t2, t3;
        _mm_prefetch((const char*)An, _MM_HINT_T0);
        __asm__ (
            "vmovaps (%[b]), %[t0]\n\t"
            "vmovaps 64(%[b]), %[t1]\n\t"
            "vmovaps 128(%[b]), %[t2]\n\t"
            "vmovaps 192(%[b]), %[t3]\n\t"
            "prefetcht0 2048(%[b])\n\t"
            "prefetcht0 2112(%[b])\n\t"
            "prefetcht0 2176(%[b])\n\t"
            "prefetcht0 2240(%[b])\n\t"
            FM(0, t0, c00) FM(0, t1, c01) FM(0, t2, c02) FM(0, t3, c03)
            FM(4, t0, c10) FM(4, t1, c11) FM(4, t2, c12) FM(4, t3, c13)
            FM(8, t0, c20) FM(8, t1, c21) FM(8, t2, c22) FM(8, t3, c23)
            FM(12, t0, c30) FM(12, t1, c31) FM(12, t2, c32) FM(12, t3, c33)
            FM(16, t0, c40) FM(16, t1, c41) FM(16, t2, c42) FM(16, t3, c43)
            FM(20, t0, c50) FM(20, t1, c51) FM(20, t2, c52) FM(20, t3, c53)
            : [c00]"+v"(c00), [c01]"+v"(c01), [c02]"+v"(c02), [c03]"+v"(c03),
              [c10]"+v"(c10), [c11]"+v"(c11), [c12]"+v"(c12), [c13]"+v"(c13),
              [c20]"+v"(c20), [c21]"+v"(c21), [c22]"+v"(c22), [c23]"+v"(c23),
              [c30]"+v"(c30), [c31]"+v"(c31), [c32]"+v"(c32), [c33]"+v"(c33),
              [c40]"+v"(c40), [c41]"+v"(c41), [c42]"+v"(c42), [c43]"+v"(c43),
              [c50]"+v"(c50), [c51]"+v"(c51), [c52]"+v"(c52), [c53]"+v"(c53),
              [t0]"=&v"(t0), [t1]"=&v"(t1), [t2]"=&v"(t2), [t3]"=&v"(t3)
            : [a]"r"(Ap), [b]"r"(Bp)
            : "memory");
        Ap += MR;
        Bp += NR;
        An += MR;
    }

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
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * NC * sizeof(float) + 4096);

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
