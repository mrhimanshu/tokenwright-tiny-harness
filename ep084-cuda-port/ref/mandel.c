#include <stdio.h>
#define W 320
#define HT 200
#define MAXIT 2000
#ifndef REAL
#define REAL float
#endif
typedef REAL real;
int main(void){for(int py=0;py<HT;py++){for(int px=0;px<W;px++){
 real cx=(real)(-0.7436438f)+(real)(px-W/2)*(real)2.0e-7f, cy=(real)0.1318259f+(real)(py-HT/2)*(real)2.0e-7f;
 real x=0,y=0;int it=0;while(it<MAXIT){real x2=x*x,y2=y*y;if(x2+y2>4)break;real xy=x*y;y=(xy+xy)+cy;x=(x2-y2)+cx;it++;}
 printf(px?" %u":"%u",(unsigned)it);}printf("\n");}}
