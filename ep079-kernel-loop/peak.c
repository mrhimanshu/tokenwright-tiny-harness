// single-core fp32 FMA peak: 16 independent AVX-512 accumulator chains
#include <immintrin.h>
#include <stdio.h>
#include <time.h>
static double now(){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
int main(){
  __m512 a[16]; __m512 x=_mm512_set1_ps(0.999999f), y=_mm512_set1_ps(1e-7f);
  for(int i=0;i<16;i++) a[i]=_mm512_set1_ps((float)i);
  long iters=200000000L/4; double best=0;
  for(int rep=0;rep<7;rep++){
    double t=now();
    for(long k=0;k<iters;k++){
      #pragma GCC unroll 16
      for(int i=0;i<16;i++) a[i]=_mm512_fmadd_ps(a[i],x,y);
    }
    t=now()-t; double g=iters*16.0*16*2/t/1e9; if(g>best)best=g;
  }
  float s=0; for(int i=0;i<16;i++) s+=_mm512_reduce_add_ps(a[i]);
  printf("{\"peak_gflops\": %.2f, \"chk\": %g}\n",best,s);
}
