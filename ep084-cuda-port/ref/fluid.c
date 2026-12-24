#include <stdio.h>
#include <stdint.h>
#include <math.h>
#define N 2048
#define STEPS 12
#define H 0.04f
#define REST 3.0f
#define STIFF 0.002f
#define DT 0.004f
#define GRAV (-0.5f)
#ifndef REAL
#define REAL float
#endif
typedef REAL real;
static real x[N],y[N],vx[N],vy[N],nx[N],ny[N],nvx[N],nvy[N],rho[N],pres[N]; static uint32_t rng[N];
int main(void){
  for(int i=0;i<N;i++){x[i]=0.1f+(i%64)*0.012f;y[i]=0.05f+(i/64)*0.012f;vx[i]=vy[i]=0;rng[i]=(uint32_t)i*2654435761u+12345u;}
  for(int st=0;st<STEPS;st++){
    real h2=H*H;
    for(int i=0;i<N;i++){real d=0;for(int j=0;j<N;j++){real dx=x[i]-x[j],dy=y[i]-y[j];real r2=dx*dx+dy*dy;if(r2<h2){real q=1.0f-r2/h2;d+=q*q*q;}}rho[i]=d;pres[i]=STIFF*(d-REST);}
    for(int i=0;i<N;i++){real ax=0,ay=GRAV;
      for(int j=0;j<N;j++){if(j==i)continue;real dx=x[i]-x[j],dy=y[i]-y[j];real r2=dx*dx+dy*dy;
        if(r2<H*H&&r2>1e-12f){real r=sqrt(r2);real q=1.0f-r/H;real f=0.5f*(pres[i]+pres[j])*q*q/rho[j];ax+=f*dx/r;ay+=f*dy/r;}}
      uint32_t s=rng[i];s^=s<<13;s^=s>>17;s^=s<<5;rng[i]=s;
      real kick=((real)(s&0xFFFF)/65535.0f-0.5f)*0.1f;
      real u=(vx[i]+ax*DT)*0.999f+kick, v=(vy[i]+ay*DT)*0.999f;
      real px=x[i]+u*DT, py=y[i]+v*DT;
      if(px<0){px=-px;u=-0.5f*u;} if(px>1){px=2-px;u=-0.5f*u;}
      if(py<0){py=-py;v=-0.5f*v;} if(py>1){py=2-py;v=-0.5f*v;}
      nx[i]=px;ny[i]=py;nvx[i]=u;nvy[i]=v;}
    for(int i=0;i<N;i++){x[i]=nx[i];y[i]=ny[i];vx[i]=nvx[i];vy[i]=nvy[i];}
  }
  for(int i=0;i<N;i++)printf("%d %.6f %.6f\n",i,(double)x[i],(double)y[i]);
}
