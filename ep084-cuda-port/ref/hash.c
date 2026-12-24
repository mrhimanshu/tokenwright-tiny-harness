#include <stdio.h>
#include <stdint.h>
#define N (1<<20)
#define BLOCK 256
static uint32_t f(uint32_t h){h^=h>>16;h*=0x85ebca6bu;h^=h>>13;h*=0xc2b2ae35u;h^=h>>16;return h;}
static unsigned hist[256],sums[N/BLOCK];
int main(void){for(int i=0;i<N;i++){uint32_t h=f((uint32_t)i*0x9E3779B9u);hist[h>>24]++;sums[i/BLOCK]+=h>>20;}
 for(int b=0;b<256;b++)printf("bin %d %u\n",b,hist[b]);for(int b=0;b<N/BLOCK;b++)printf("block %d %u\n",b,sums[b]);}
