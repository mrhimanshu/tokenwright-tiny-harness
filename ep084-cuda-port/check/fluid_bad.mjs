const N=2048,S=12,H=0.04,REST=3,STIFF=0.002,DT=0.004,G=-0.5;
let x=new Float64Array(N),y=new Float64Array(N),vx=new Float64Array(N),vy=new Float64Array(N);const rng=new Uint32Array(N),rho=new Float64Array(N),p=new Float64Array(N);
for(let i=0;i<N;i++){x[i]=0.1+(i%64)*0.012;y[i]=0.05+Math.floor(i/64)*0.012;rng[i]=(Math.imul(i,2654435761)+12345)>>>0;}
for(let s=0;s<S;s++){const h2=H*H;
 for(let i=0;i<N;i++){let d=0;for(let j=0;j<N;j++){const dx=x[i]-x[j],dy=y[i]-y[j],r2=dx*dx+dy*dy;if(r2<h2){const q=1-r2/h2;d+=q*q*q}}rho[i]=d;p[i]=STIFF*(d-REST)}
 const nx=new Float64Array(N),ny=new Float64Array(N),nvx=new Float64Array(N),nvy=new Float64Array(N);
 for(let i=0;i<N;i++){let ax=0,ay=G;for(let j=0;j<N;j++){if(j===i)continue;const dx=x[i]-x[j],dy=y[i]-y[j],r2=dx*dx+dy*dy;if(r2<H*H&&r2>1e-12){const r=Math.sqrt(r2),q=1-r/H,f=0.5*(p[i]+p[j])*q*q/rho[j];ax+=f*dx/r;ay+=f*dy/r}}
  let t=rng[i];t^=t<<13;t>>>=0;t^=(t|0)>>17;t^=t<<5;t>>>=0;rng[i]=t;const kick=((t&0xFFFF)/65535-0.5)*0.1;
  let u=(vx[i]+ax*DT)*0.999+kick,v=(vy[i]+ay*DT)*0.999,px=x[i]+u*DT,py=y[i]+v*DT;
  if(px<0){px=-px;u=-0.5*u}if(px>1){px=2-px;u=-0.5*u}if(py<0){py=-py;v=-0.5*v}if(py>1){py=2-py;v=-0.5*v}nx[i]=px;ny[i]=py;nvx[i]=u;nvy[i]=v}
 x=nx;y=ny;vx=nvx;vy=nvy}
const o=[];for(let i=0;i<N;i++)o.push(`${i} ${x[i].toFixed(6)} ${y[i].toFixed(6)}`);console.log(o.join("\n"));
