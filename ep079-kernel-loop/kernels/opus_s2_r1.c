#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 12
#define NR 32
#define KC 256
#define MC 144

static void pack_A(int n, const float* A, float* Ap, int i0, int mc, int p0, int kc)
{
    for (int ib = 0; ib < mc; ib += MR) {
        int mr = mc - ib < MR ? mc - ib : MR;
        float* dst = Ap + (size_t)ib * kc;
        for (int k = 0; k < kc; k++) {
            int r;
            for (r = 0; r < mr; r++)
                dst[k * MR + r] = A[(size_t)(i0 + ib + r) * n + p0 + k];
            for (; r < MR; r++)
                dst[k * MR + r] = 0.0f;
        }
    }
}

static void pack_B(int n, const float* B, float* Bp, int p0, int kc)
{
    for (int j = 0; j < n; j += NR) {
        float* dst = Bp + (size_t)j * kc;
        for (int k = 0; k < kc; k++) {
            const float* src = B + (size_t)(p0 + k) * n + j;
            _mm512_store_ps(dst + k * NR, _mm512_loadu_ps(src));
            _mm512_store_ps(dst + k * NR + 16, _mm512_loadu_ps(src + 16));
        }
    }
}

static inline void kernel(int kc, const float* __restrict Ap, const float* __restrict Bp,
                          float* C, int ldc, int accum)
{
    __m512 c00, c01, c10, c11, c20, c21, c30, c31, c40, c41, c50, c51;
    __m512 c60, c61, c70, c71, c80, c81, c90, c91, ca0, ca1, cb0, cb1;
    if (accum) {
#define LD(r) c##r##0 = _mm512_loadu_ps(C + (size_t)0x##r * ldc); c##r##1 = _mm512_loadu_ps(C + (size_t)0x##r * ldc + 16);
        LD(0) LD(1) LD(2) LD(3) LD(4) LD(5) LD(6) LD(7) LD(8) LD(9) LD(a) LD(b)
#undef LD
    } else {
        __m512 z = _mm512_setzero_ps();
        c00=c01=c10=c11=c20=c21=c30=c31=c40=c41=c50=c51=z;
        c60=c61=c70=c71=c80=c81=c90=c91=ca0=ca1=cb0=cb1=z;
    }
    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(Bp);
        __m512 b1 = _mm512_load_ps(Bp + 16);
        __m512 a;
#define FM(r) a = _mm512_set1_ps(Ap[0x##r]); c##r##0 = _mm512_fmadd_ps(a, b0, c##r##0); c##r##1 = _mm512_fmadd_ps(a, b1, c##r##1);
        FM(0) FM(1) FM(2) FM(3) FM(4) FM(5) FM(6) FM(7) FM(8) FM(9) FM(a) FM(b)
#undef FM
        Ap += MR;
        Bp += NR;
    }
#define ST(r) _mm512_storeu_ps(C + (size_t)0x##r * ldc, c##r##0); _mm512_storeu_ps(C + (size_t)0x##r * ldc + 16, c##r##1);
    ST(0) ST(1) ST(2) ST(3) ST(4) ST(5) ST(6) ST(7) ST(8) ST(9) ST(a) ST(b)
#undef ST
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * n * sizeof(float));
    float* Ap = (float*)aligned_alloc(64, (size_t)(MC + MR) * KC * sizeof(float));
    float tmp[MR * NR] __attribute__((aligned(64)));

    for (int p0 = 0; p0 < n; p0 += KC) {
        int kc = n - p0 < KC ? n - p0 : KC;
        int accum = p0 > 0;
        pack_B(n, B, Bp, p0, kc);
        for (int i0 = 0; i0 < n; i0 += MC) {
            int mc = n - i0 < MC ? n - i0 : MC;
            pack_A(n, A, Ap, i0, mc, p0, kc);
            for (int j = 0; j < n; j += NR) {
                const float* bp = Bp + (size_t)j * kc;
                for (int ib = 0; ib < mc; ib += MR) {
                    int mr = mc - ib < MR ? mc - ib : MR;
                    const float* ap = Ap + (size_t)ib * kc;
                    float* cp = C + (size_t)(i0 + ib) * n + j;
                    if (mr == MR) {
                        kernel(kc, ap, bp, cp, n, accum);
                    } else {
                        if (accum)
                            for (int r = 0; r < mr; r++)
                                memcpy(tmp + r * NR, cp + (size_t)r * n, NR * sizeof(float));
                        kernel(kc, ap, bp, tmp, NR, accum);
                        for (int r = 0; r < mr; r++)
                            memcpy(cp + (size_t)r * n, tmp + r * NR, NR * sizeof(float));
                    }
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
