#include <stdio.h>
#include <stdint.h>
#define THREADS (1<<16)
typedef struct{uint64_t state,inc;}pcg32;
static uint32_t nx(pcg32*r){uint64_t o=r->state;r->state=o*6364136223846793005ULL+r->inc;uint32_t xs=(uint32_t)(((o>>18u)^o)>>27u);uint32_t rot=(uint32_t)(o>>59u);return (xs>>rot)|(xs<<((-rot)&31));}
static void sd(pcg32*r,uint64_t s,uint64_t q){r->state=0;r->inc=(q<<1u)|1u;nx(r);r->state+=s;nx(r);}
static unsigned hist[100],tot[THREADS];
int main(void){for(int t=0;t<THREADS;t++){pcg32 r;sd(&r,0x853c49e6748fea9bULL^(uint64_t)t,(uint64_t)t*2654435761ULL);unsigned s=0;
 for(int k=0;k<64;k++){unsigned f=(unsigned)(((uint64_t)nx(&r)*100u)>>32);hist[f]++;s+=f;}tot[t]=s;}
 for(unsigned f=0;f<100;f++)printf("face %u %u\n",f,hist[f]);for(int t=0;t<THREADS;t++)printf("thread %d %u\n",t,tot[t]);}
