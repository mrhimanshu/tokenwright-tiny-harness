You are writing a high-performance compute kernel. You only get this document and measurements from the real machine: you cannot run code yourself; after each version you send, it is compiled, checked and timed, and you get the result.

# Task
Write sgemm.c that defines exactly:

    void sgemm(int n, const float* A, const float* B, float* C);

C = A x B for n x n float32 matrices, row-major (element (i,j) at index i*n+j). Overwrite C (its old contents are garbage). n is a multiple of 64 between 64 and 2048. A, B and C are 64-byte aligned and do not overlap.

# Rules
- ONE thread only: no pthreads, OpenMP, fork or any other parallelism across cores. SIMD is allowed and expected.
- No external libraries (no BLAS). Standard C, <immintrin.h> intrinsics and GCC builtins are fine. You may use malloc/aligned_alloc for scratch buffers (free them).
- Compiled with: gcc 12.2 -O3 -march=native (one file, linked with a test driver and -lm).
- Correctness: checked in full at n = 64, 192, 448 and on 4,000 random entries at n = 1024; relative error must be below 1e-4.
- Speed: best of 5 calls at n = 1024, reported in GFLOPS (2*n^3 / seconds).

# Machine
- AMD EPYC 9354P (Zen 4), one core used. AVX2, FMA, AVX-512 (F, DQ, BW, VL, VNNI, BF16) supported; Zen 4 runs 512-bit ops as two 256-bit halves.
- Caches per core: L1d 32 KiB, L2 1 MiB; shared L3 32 MiB per CCD.
- Measured single-core float32 FMA peak (the roofline for this compute-bound kernel): 271 GFLOPS.
- Cloud VM: timings are real but can vary by a few percent.

Goal: get as close to 271 GFLOPS as you can.
