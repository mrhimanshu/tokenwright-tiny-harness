const W=257,H=131,img=new Uint8Array(W*H*4),tmp=new Float32Array(W*H*4),res=new Uint8Array(W*H*4);
for(let y=0;y<H;y++)for(let x=0;x<W;x++)for(let c=0;c<4;c++)img[(y*W+x)*4+c]=(x*7+y*13+c*31+(x*y)%17)&255;
const cl=(v,a,b)=>v<a?a:v>b?b:v,w=[1,4,6,4,1],F=Math.fround;
const rne=v=>{const f=Math.floor(v),d=v-f;return d>0.5?f+1:d<0.5?f:(f%2===0?f:f+1)};
for(let y=0;y<H;y++)for(let x=0;x<W;x++)for(let c=0;c<4;c++){let s=0;for(let t=0;t<5;t++)s=F(s+F(w[t]*img[(y*W+cl(x+t-2,0,W-1))*4+c]));tmp[(y*W+x)*4+c]=F(s*F(1/16));}
for(let y=0;y<H;y++)for(let x=0;x<W;x++)for(let c=0;c<4;c++){let s=0;for(let t=0;t<5;t++)s=F(s+F(w[t]*tmp[(cl(y+t-2,0,H-1)*W+x)*4+c]));res[(y*W+x)*4+c]=cl(Math.round(F(s*F(1/16))),0,255);}
const o=[];for(let y=0;y<H;y++)o.push(Array.from(res.subarray(y*W*4,(y+1)*W*4)).join(" "));console.log(o.join("\n"));
