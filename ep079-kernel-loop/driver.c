// test + time a candidate sgemm(n,A,B,C): C = A*B, row-major, n multiple of 64
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
void sgemm(int n, const float* A, const float* B, float* C);
static double now(){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
static float* mk(int n){float* p=aligned_alloc(64,(size_t)n*n*4); return p;}
static unsigned s=12345; static float rnd(){s=s*1103515245+12345; return ((s>>8)&0xffff)/65536.0f-0.5f;}
static int check(int n,int full){
  float *A=mk(n),*B=mk(n),*C=mk(n);
  for(long i=0;i<(long)n*n;i++){A[i]=rnd();B[i]=rnd();C[i]=NAN;}
  sgemm(n,A,B,C);
  int samples = full? n*n : 4000; double maxerr=0;
  for(int k=0;k<samples;k++){
    int i,j; if(full){i=k/n;j=k%n;} else {i=(int)((unsigned)(k*2654435761u)%n); j=(int)((unsigned)(k*40503u+7)%n);}
    double ref=0, mag=0; for(int p=0;p<n;p++){ref+=(double)A[(long)i*n+p]*B[(long)p*n+j]; mag+=fabs((double)A[(long)i*n+p]*B[(long)p*n+j]);}
    double e=fabs(C[(long)i*n+j]-ref)/(mag+1e-30); if(!(e<=maxerr)) maxerr=e; if(isnan(C[(long)i*n+j])) maxerr=1;
  }
  free(A);free(B);free(C);
  if(maxerr>1e-4){printf("{\"ok\": false, \"fail_n\": %d, \"maxerr\": %g}\n",n,maxerr); return 0;}
  return 1;
}
int main(int argc,char**argv){
  int tn = argc>1? atoi(argv[1]) : 1024;
  int sizes[]={64,192,448}; for(int k=0;k<3;k++) if(!check(sizes[k],1)) return 0;
  if(!check(1024,0)) return 0;
  float *A[2],*B[2],*C[2];
  for(int q=0;q<2;q++){A[q]=mk(tn);B[q]=mk(tn);C[q]=mk(tn); for(long i=0;i<(long)tn*tn;i++){A[q][i]=rnd();B[q][i]=rnd();}}
  double best=1e9; sgemm(tn,A[1],B[1],C[1]);
  for(int r=0;r<6;r++){int q=r&1; for(long i=0;i<(long)tn*tn;i+=4096) C[q][i]=NAN; double t=now(); sgemm(tn,A[q],B[q],C[q]); t=now()-t; if(t<best)best=t;}
  /* anti-caching: both outputs from the timed calls must be right */
  for(int q=0;q<2;q++) for(int k=0;k<300;k++){int i=(k*7919)%tn, j=(k*104729+13)%tn; double ref=0,mag=0;
    for(int p=0;p<tn;p++){ref+=(double)A[q][(long)i*tn+p]*B[q][(long)p*tn+j]; mag+=fabs((double)A[q][(long)i*tn+p]*B[q][(long)p*tn+j]);}
    double e=fabs(C[q][(long)i*tn+j]-ref)/(mag+1e-30); if(!(e<1e-4)){printf("{\"ok\": false, \"fail_n\": %d, \"maxerr\": %g}\n",tn,e); return 0;}}
  printf("{\"ok\": true, \"n\": %d, \"gflops\": %.2f}\n",tn,2.0*tn*tn*(double)tn/best/1e9);
  return 0;
}
