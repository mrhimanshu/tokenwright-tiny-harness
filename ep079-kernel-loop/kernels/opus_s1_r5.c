#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 14
#define NR 32
#define KC 128
#define MC 280   /* multiple of MR */
#define PFD (MR*10)

static inline __attribute__((always_inline))
void kernel(int kc, const float* __restrict Ap, const float* __restrict Bp,
            float* __restrict C, int ldc, int first, const float* Cn, int ldn)
{
    __m512 c00,c01,c10,c11,c20,c21,c30,c31,c40,c41,c50,c51,c60,c61,
           c70,c71,c80,c81,c90,c91,ca0,ca1,cb0,cb1,cc0,cc1,cd0,cd1;
    c00=c01=c10=c11=c20=c21=c30=c31=c40=c41=c50=c51=c60=c61=_mm512_setzero_ps();
    c70=c71=c80=c81=c90=c91=ca0=ca1=cb0=cb1=cc0=cc1=cd0=cd1=_mm512_setzero_ps();

#define STEP(r, x0, x1) { __m512 a = _mm512_set1_ps(Ap[r]); \
        x0 = _mm512_fmadd_ps(a, b0, x0); x1 = _mm512_fmadd_ps(a, b1, x1); }
#define BODY { \
        __m512 b0 = _mm512_load_ps(Bp); \
        __m512 b1 = _mm512_load_ps(Bp + 16); \
        STEP(0,c00,c01) STEP(1,c10,c11) STEP(2,c20,c21) STEP(3,c30,c31) \
        STEP(4,c40,c41) STEP(5,c50,c51) STEP(6,c60,c61) STEP(7,c70,c71) \
        STEP(8,c80,c81) STEP(9,c90,c91) STEP(10,ca0,ca1) STEP(11,cb0,cb1) \
        STEP(12,cc0,cc1) STEP(13,cd0,cd1) \
        Ap += MR; Bp += NR; }
#define BODYP { _mm_prefetch((const char*)(Ap + PFD), _MM_HINT_T0); BODY }

    int k = 0;
    for (; k < MR; k++) {
        const float* p = Cn + (size_t)k*ldn;
        __builtin_prefetch(p, 1, 2);
        __builtin_prefetch(p + 16, 1, 2);
        BODY
    }
#pragma GCC unroll 2
    for (; k + 2 <= kc; k += 2) { BODYP BODYP }
    for (; k < kc; k++) BODY
#undef BODYP
#undef BODY
#undef STEP

#define ST(r, x0, x1) { float* p = C + (size_t)(r)*ldc; \
        if (first) { _mm512_storeu_ps(p, x0); _mm512_storeu_ps(p+16, x1); } \
        else { _mm512_storeu_ps(p, _mm512_add_ps(_mm512_loadu_ps(p), x0)); \
               _mm512_storeu_ps(p+16, _mm512_add_ps(_mm512_loadu_ps(p+16), x1)); } }
    ST(0,c00,c01) ST(1,c10,c11) ST(2,c20,c21) ST(3,c30,c31)
    ST(4,c40,c41) ST(5,c50,c51) ST(6,c60,c61) ST(7,c70,c71)
    ST(8,c80,c81) ST(9,c90,c91) ST(10,ca0,ca1) ST(11,cb0,cb1)
    ST(12,cc0,cc1) ST(13,cd0,cd1)
#undef ST
}

static void pack_A(int mc, int kc, const float* A, int lda, float* Ap)
{
    for (int i0 = 0; i0 < mc; i0 += MR) {
        int mr = mc - i0 < MR ? mc - i0 : MR;
        for (int i = 0; i < MR; i++) {
            float* d = Ap + i;
            if (i < mr) {
                const float* s = A + (size_t)(i0+i)*lda;
                for (int k = 0; k < kc; k++) d[(size_t)k*MR] = s[k];
            } else {
                for (int k = 0; k < kc; k++) d[(size_t)k*MR] = 0.0f;
            }
        }
        Ap += (size_t)kc*MR;
    }
}

static void pack_B(int kc, int nc, const float* B, int ldb, float* Bp)
{
    for (int k = 0; k < kc; k++) {
        const float* s = B + (size_t)k*ldb;
        float* d = Bp + (size_t)k*NR;
        for (int j0 = 0; j0 < nc; j0 += NR) {
            float* dd = d + (size_t)j0*kc;
            _mm512_store_ps(dd, _mm512_loadu_ps(s + j0));
            _mm512_store_ps(dd+16, _mm512_loadu_ps(s + j0 + 16));
        }
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    float* Bp = (float*)aligned_alloc(64, (size_t)KC*n*sizeof(float));
    float* Ap = (float*)aligned_alloc(64, (size_t)KC*(MC+MR)*sizeof(float) + 4096);
    float tmp[MR*NR] __attribute__((aligned(64)));

    for (int k0 = 0; k0 < n; k0 += KC) {
        int kc = n - k0 < KC ? n - k0 : KC;
        int first = (k0 == 0);
        pack_B(kc, n, B + (size_t)k0*n, n, Bp);
        for (int i0 = 0; i0 < n; i0 += MC) {
            int mc = n - i0 < MC ? n - i0 : MC;
            pack_A(mc, kc, A + (size_t)i0*n + k0, n, Ap);
            for (int j0 = 0; j0 < n; j0 += NR) {
                const float* bp = Bp + (size_t)j0*kc;
                for (int ii = 0; ii < mc; ii += MR) {
                    const float* ap = Ap + (size_t)ii*kc;
                    int mr = mc - ii < MR ? mc - ii : MR;
                    float* c = C + (size_t)(i0+ii)*n + j0;
                    const float* cn;
                    int jn = j0 + NR < n ? j0 + NR : j0;
                    if (ii + MR < mc) cn = c + (size_t)MR*n;
                    else cn = C + (size_t)i0*n + jn;
                    int nrows_next = (ii + MR < mc) ? (mc - ii - MR) : mc;
                    int ldn = n;
                    if (nrows_next < MR) { ldn = 0; }
                    if (mr == MR) {
                        kernel(kc, ap, bp, c, n, first, cn, ldn);
                    } else {
                        kernel(kc, ap, bp, tmp, NR, 1, cn, ldn);
                        for (int i = 0; i < mr; i++) {
                            float* cr = c + (size_t)i*n;
                            const float* t = tmp + i*NR;
                            if (first) {
                                _mm512_storeu_ps(cr, _mm512_load_ps(t));
                                _mm512_storeu_ps(cr+16, _mm512_load_ps(t+16));
                            } else {
                                _mm512_storeu_ps(cr, _mm512_add_ps(_mm512_loadu_ps(cr), _mm512_load_ps(t)));
                                _mm512_storeu_ps(cr+16, _mm512_add_ps(_mm512_loadu_ps(cr+16), _mm512_load_ps(t+16)));
                            }
                        }
                    }
                }
            }
        }
    }
    free(Ap);
    free(Bp);
}
