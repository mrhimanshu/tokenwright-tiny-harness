const N=1<<20,B=256;const hist=new Uint32Array(256),sums=new Uint32Array(N/B);
const f=h=>{h^=h>>>16;h=Math.imul(h,0x85ebca6b);h^=h>>>13;h=Math.imul(h,0xc2b2ae35);h^=h>>>16;return h>>>0};
for(let i=0;i<N;i++){const h=f(Math.imul(i,0x9E3779B9));hist[h>>>24]++;sums[(i/B)|0]+=h>>>20;}
const o=[];for(let b=0;b<256;b++)o.push(`bin ${b} ${hist[b]}`);for(let b=0;b<N/B;b++)o.push(`block ${b} ${sums[b]}`);console.log(o.join("\n"));
