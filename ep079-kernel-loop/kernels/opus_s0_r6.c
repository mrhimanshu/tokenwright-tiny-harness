#include <immintrin.h>
#include <stdlib.h>
#include <string.h>

#define MR 6
#define NR 64
#define KC 256
#define NC 512

#define FMA(ao, t, c) "vfmadd231ps " #ao "(%[a])%{1to16%}, %%zmm" #t ", %%zmm" #c "\n\t"
#define ROWF(ao, c0, c1, c2, c3, t0, t1, t2, t3) \
    FMA(ao, t0, c0) FMA(ao, t1, c1) FMA(ao, t2, c2) FMA(ao, t3, c3)
#define ITER(a0,a1,a2,a3,a4,a5, b0,b1,b2,b3, pf0,pf1,pf2,pf3, t0,t1,t2,t3) \
    "vmovaps " #b0 "(%[b]), %%zmm" #t0 "\n\t" \
    "vmovaps " #b1 "(%[b]), %%zmm" #t1 "\n\t" \
    "vmovaps " #b2 "(%[b]), %%zmm" #t2 "\n\t" \
    "vmovaps " #b3 "(%[b]), %%zmm" #t3 "\n\t" \
    "prefetcht0 " #pf0 "(%[b])\n\t" \
    "prefetcht0 " #pf1 "(%[b])\n\t" \
    "prefetcht0 " #pf2 "(%[b])\n\t" \
    "prefetcht0 " #pf3 "(%[b])\n\t" \
    ROWF(a0, 0, 1, 2, 3, t0,t1,t2,t3) \
    ROWF(a1, 4, 5, 6, 7, t0,t1,t2,t3) \
    ROWF(a2, 8, 9,10,11, t0,t1,t2,t3) \
    ROWF(a3,12,13,14,15, t0,t1,t2,t3) \
    ROWF(a4,16,17,18,19, t0,t1,t2,t3) \
    ROWF(a5,20,21,22,23, t0,t1,t2,t3)

#define ZR(r) "vpxord %%zmm" #r ", %%zmm" #r ", %%zmm" #r "\n\t"
#define SR(r, off) "vmovaps %%zmm" #r ", " #off "(%[o])\n\t"

static void kernel6(int kc, const float* __restrict Ap, const float* __restrict Bp,
                    float* __restrict C, int ldc, int first, int mrows,
                    const float* An)
{
    float acc[MR * NR] __attribute__((aligned(64)));
    for (int r = 0; r < mrows; r++) {
        const char* cp = (const char*)(C + (size_t)r * ldc);
        _mm_prefetch(cp, _MM_HINT_T0);
        _mm_prefetch(cp + 64, _MM_HINT_T0);
        _mm_prefetch(cp + 128, _MM_HINT_T0);
        _mm_prefetch(cp + 192, _MM_HINT_T0);
    }
    long k = kc >> 1;
    const float* a = Ap;
    const float* b = Bp;
    const float* an = An;
    __asm__ volatile (
        ZR(0) ZR(1) ZR(2) ZR(3) ZR(4) ZR(5) ZR(6) ZR(7)
        ZR(8) ZR(9) ZR(10) ZR(11) ZR(12) ZR(13) ZR(14) ZR(15)
        ZR(16) ZR(17) ZR(18) ZR(19) ZR(20) ZR(21) ZR(22) ZR(23)
        ".p2align 5\n\t"
        "1:\n\t"
        "prefetcht0 (%[an])\n\t"
        ITER(0,4,8,12,16,20, 0,64,128,192, 2048,2112,2176,2240, 24,25,26,27)
        ITER(24,28,32,36,40,44, 256,320,384,448, 2304,2368,2432,2496, 28,29,30,31)
        "addq $48, %[a]\n\t"
        "addq $512, %[b]\n\t"
        "addq $48, %[an]\n\t"
        "decq %[k]\n\t"
        "jnz 1b\n\t"
        SR(0,0) SR(1,64) SR(2,128) SR(3,192)
        SR(4,256) SR(5,320) SR(6,384) SR(7,448)
        SR(8,512) SR(9,576) SR(10,640) SR(11,704)
        SR(12,768) SR(13,832) SR(14,896) SR(15,960)
        SR(16,1024) SR(17,1088) SR(18,1152) SR(19,1216)
        SR(20,1280) SR(21,1344) SR(22,1408) SR(23,1472)
        : [a]"+r"(a), [b]"+r"(b), [an]"+r"(an), [k]"+r"(k)
        : [o]"r"(acc)
        : "xmm0","xmm1","xmm2","xmm3","xmm4","xmm5","xmm6","xmm7",
          "xmm8","xmm9","xmm10","xmm11","xmm12","xmm13","xmm14","xmm15",
          "xmm16","xmm17","xmm18","xmm19","xmm20","xmm21","xmm22","xmm23",
          "xmm24","xmm25","xmm26","xmm27","xmm28","xmm29","xmm30","xmm31",
          "memory", "cc");

    for (int r = 0; r < mrows; r++) {
        float* cp = C + (size_t)r * ldc;
        const float* s = acc + r * NR;
        if (first) {
            _mm512_storeu_ps(cp,      _mm512_load_ps(s));
            _mm512_storeu_ps(cp + 16, _mm512_load_ps(s + 16));
            _mm512_storeu_ps(cp + 32, _mm512_load_ps(s + 32));
            _mm512_storeu_ps(cp + 48, _mm512_load_ps(s + 48));
        } else {
            _mm512_storeu_ps(cp,      _mm512_add_ps(_mm512_loadu_ps(cp),      _mm512_load_ps(s)));
            _mm512_storeu_ps(cp + 16, _mm512_add_ps(_mm512_loadu_ps(cp + 16), _mm512_load_ps(s + 16)));
            _mm512_storeu_ps(cp + 32, _mm512_add_ps(_mm512_loadu_ps(cp + 32), _mm512_load_ps(s + 32)));
            _mm512_storeu_ps(cp + 48, _mm512_add_ps(_mm512_loadu_ps(cp + 48), _mm512_load_ps(s + 48)));
        }
    }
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
    float* Ap = (float*)aligned_alloc(64, (size_t)(np + 2) * MR * KC * sizeof(float) + 4096);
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
