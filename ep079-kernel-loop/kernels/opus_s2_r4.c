#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 12
#define NR 32
#define KC 256
#define NC 512

static void pack_B(int n, const float* B, float* Bp, int p0, int kc, int j0, int nc)
{
    for (int j = 0; j < nc; j += NR) {
        float* dst = Bp + (size_t)j * kc;
        for (int k = 0; k < kc; k++) {
            const float* src = B + (size_t)(p0 + k) * n + j0 + j;
            _mm512_store_ps(dst + k * NR, _mm512_loadu_ps(src));
            _mm512_store_ps(dst + k * NR + 16, _mm512_loadu_ps(src + 16));
        }
    }
}

static void pack_A_all(int n, int mpad, const float* A, float* Ap)
{
    for (int p0 = 0; p0 < n; p0 += KC) {
        int kc = n - p0 < KC ? n - p0 : KC;
        float* base = Ap + (size_t)p0 * mpad;
        for (int i = 0; i < mpad; i += MR) {
            float* dst = base + (size_t)i * kc;
            int mr = n - i < MR ? n - i : MR;
            int r;
            for (r = 0; r < mr; r++) {
                const float* src = A + (size_t)(i + r) * n + p0;
                for (int k = 0; k < kc; k++)
                    dst[k * MR + r] = src[k];
            }
            for (; r < MR; r++)
                for (int k = 0; k < kc; k++)
                    dst[k * MR + r] = 0.0f;
        }
    }
}

static inline __attribute__((always_inline))
void kernel(int kc, const float* __restrict Ap, const float* __restrict Bp,
            float* C, int ldc, int accum, const float* Cnext, int ldn)
{
    __m512 c00, c01, c10, c11, c20, c21, c30, c31, c40, c41, c50, c51;
    __m512 c60, c61, c70, c71, c80, c81, c90, c91, ca0, ca1, cb0, cb1;
    __m512 z = _mm512_setzero_ps();
    c00=c01=c10=c11=c20=c21=c30=c31=c40=c41=c50=c51=z;
    c60=c61=c70=c71=c80=c81=c90=c91=ca0=ca1=cb0=cb1=z;
    if (Cnext) {
        for (int r = 0; r < MR; r++) {
            _mm_prefetch((const char*)(Cnext + (size_t)r * ldn), _MM_HINT_T0);
            _mm_prefetch((const char*)(Cnext + (size_t)r * ldn + 16), _MM_HINT_T0);
        }
    }
#pragma GCC unroll 4
    for (int k = 0; k < kc; k++) {
        __m512 b0 = _mm512_load_ps(Bp);
        __m512 b1 = _mm512_load_ps(Bp + 16);
        _mm_prefetch((const char*)(Bp + 16 * NR), _MM_HINT_T0);
        _mm_prefetch((const char*)(Bp + 16 * NR + 16), _MM_HINT_T0);
        __m512 a;
#define FM(r) a = _mm512_set1_ps(Ap[0x##r]); c##r##0 = _mm512_fmadd_ps(a, b0, c##r##0); c##r##1 = _mm512_fmadd_ps(a, b1, c##r##1);
        FM(0) FM(1) FM(2) FM(3) FM(4) FM(5) FM(6) FM(7) FM(8) FM(9) FM(a) FM(b)
#undef FM
        Ap += MR;
        Bp += NR;
    }
    if (accum) {
#define ST(r) _mm512_storeu_ps(C + (size_t)0x##r * ldc, _mm512_add_ps(c##r##0, _mm512_loadu_ps(C + (size_t)0x##r * ldc))); \
              _mm512_storeu_ps(C + (size_t)0x##r * ldc + 16, _mm512_add_ps(c##r##1, _mm512_loadu_ps(C + (size_t)0x##r * ldc + 16)));
        ST(0) ST(1) ST(2) ST(3) ST(4) ST(5) ST(6) ST(7) ST(8) ST(9) ST(a) ST(b)
#undef ST
    } else {
#define ST(r) _mm512_storeu_ps(C + (size_t)0x##r * ldc, c##r##0); _mm512_storeu_ps(C + (size_t)0x##r * ldc + 16, c##r##1);
        ST(0) ST(1) ST(2) ST(3) ST(4) ST(5) ST(6) ST(7) ST(8) ST(9) ST(a) ST(b)
#undef ST
    }
}

void sgemm(int n, const float* A, const float* B, float* C)
{
    int mpad = ((n + MR - 1) / MR) * MR;
    float* Bp = (float*)aligned_alloc(64, (size_t)KC * NC * sizeof(float));
    float* Apall = (float*)aligned_alloc(64, (size_t)mpad * n * sizeof(float));
    float tmp[MR * NR] __attribute__((aligned(64)));

    pack_A_all(n, mpad, A, Apall);

    for (int p0 = 0; p0 < n; p0 += KC) {
        int kc = n - p0 < KC ? n - p0 : KC;
        int accum = p0 > 0;
        const float* Ablk = Apall + (size_t)p0 * mpad;
        for (int j0 = 0; j0 < n; j0 += NC) {
            int nc = n - j0 < NC ? n - j0 : NC;
            pack_B(n, B, Bp, p0, kc, j0, nc);
            for (int i = 0; i < n; i += MR) {
                int mr = n - i < MR ? n - i : MR;
                const float* Ap = Ablk + (size_t)i * kc;
                if (mr == MR) {
                    float* crow = C + (size_t)i * n + j0;
                    for (int j = 0; j < nc; j += NR) {
                        const float* nxt = (j + NR < nc) ? crow + j + NR : NULL;
                        kernel(kc, Ap, Bp + (size_t)j * kc, crow + j, n, accum, nxt, n);
                    }
                } else {
                    for (int j = 0; j < nc; j += NR) {
                        float* cp = C + (size_t)i * n + j0 + j;
                        if (accum)
                            for (int r = 0; r < mr; r++)
                                memcpy(tmp + r * NR, cp + (size_t)r * n, NR * sizeof(float));
                        kernel(kc, Ap, Bp + (size_t)j * kc, tmp, NR, accum, NULL, 0);
                        for (int r = 0; r < mr; r++)
                            memcpy(cp + (size_t)r * n, tmp + r * NR, NR * sizeof(float));
                    }
                }
            }
        }
    }
    free(Apall);
    free(Bp);
}
