#include <stdio.h>
#include <math.h>
#define W 257
#define HT 131
static unsigned char img[W*HT*4],res[W*HT*4]; static float tmp[W*HT*4];
static int cl(int v,int lo,int hi){return v<lo?lo:(v>hi?hi:v);}
int main(void){
  for(int y=0;y<HT;y++)for(int x=0;x<W;x++)for(int c=0;c<4;c++)img[(y*W+x)*4+c]=(unsigned char)((x*7+y*13+c*31+(x*y)%17)&255);
  const float w[5]={1,4,6,4,1};
  for(int y=0;y<HT;y++)for(int x=0;x<W;x++)for(int c=0;c<4;c++){float s=0;for(int t=0;t<5;t++)s+=w[t]*img[(y*W+cl(x+t-2,0,W-1))*4+c];tmp[(y*W+x)*4+c]=s*(1.0f/16.0f);}
  for(int y=0;y<HT;y++)for(int x=0;x<W;x++)for(int c=0;c<4;c++){float s=0;for(int t=0;t<5;t++)s+=w[t]*tmp[(cl(y+t-2,0,HT-1)*W+x)*4+c];int v=(int)roundf(s*(1.0f/16.0f));res[(y*W+x)*4+c]=(unsigned char)cl(v,0,255);}
  for(int y=0;y<HT;y++){for(int x=0;x<W*4;x++)printf(x?" %d":"%d",res[y*W*4+x]);printf("\n");}
}
