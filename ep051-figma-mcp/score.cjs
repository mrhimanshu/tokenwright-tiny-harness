// Score every output: pixel match vs reference at design width, overflow at 360px, absolute-positioned elements, hardcoded colors, token use, missing text.
const {chromium}=require('/usr/local/lib/node_modules/@playwright/mcp/node_modules/playwright');
const fs=require('fs'),path=require('path');const {PNG}=(()=>{try{return require('pngjs')}catch(e){return {}}})();
(async()=>{
 const b=await chromium.launch();const lab=path.resolve('.');
 const files=[];for(const m of fs.readdirSync('outputs'))for(const d of fs.readdirSync('outputs/'+m))for(const f of fs.readdirSync(`outputs/${m}/${d}`))if(f.endsWith('.html'))files.push([m,d,f]);
 const done=new Set();if(fs.existsSync('scores.jsonl'))for(const l of fs.readFileSync('scores.jsonl','utf8').trim().split('\n').filter(Boolean)){const r=JSON.parse(l);done.add(`${r.model}/${r.design}/${r.file}`);}
 const refText={};
 for(const [m,d,f] of files){
  if(done.has(`${m}/${d}/${f}`))continue;
  const fr=JSON.parse(fs.readFileSync(`inputs/${d}/frame.json`));
  // place the output next to tokens.css + fonts (like the codebase)
  const tmp=path.join(lab,'render',m,d);fs.mkdirSync(tmp,{recursive:true});
  for(const x of ['tokens.css'])fs.copyFileSync('designs/'+x,path.join(tmp,x));
  if(!fs.existsSync(path.join(tmp,'fonts')))fs.cpSync('designs/fonts',path.join(tmp,'fonts'),{recursive:true});
  const html=fs.readFileSync(`outputs/${m}/${d}/${f}`,'utf8');fs.writeFileSync(path.join(tmp,f),html);
  const p=await b.newPage({viewport:{width:fr.w,height:fr.h},deviceScaleFactor:1});
  await p.goto('file://'+path.join(tmp,f));await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(150);
  const shot=path.join(tmp,f.replace('.html','.png'));await p.screenshot({path:shot,fullPage:true});
  const info=await p.evaluate(()=>{const all=[...document.querySelectorAll('body *')];
    return {abs:all.filter(e=>getComputedStyle(e).position==='absolute').length,n:all.length,text:document.body.innerText.replace(/\s+/g,' ').trim(),docH:document.documentElement.scrollHeight};});
  await p.setViewportSize({width:360,height:800});await p.waitForTimeout(100);
  const narrow=await p.evaluate(()=>{const W=360;const sw=document.documentElement.scrollWidth;
    // text clipped or overlapping: count text leaves whose box exceeds the viewport or overlaps a sibling text leaf
    const leaves=[...document.querySelectorAll('body *')].filter(e=>!e.children.length&&e.textContent.trim());
    const rs=leaves.map(e=>e.getBoundingClientRect());let over=0;
    for(let i=0;i<rs.length;i++)for(let j=i+1;j<rs.length;j++){const a=rs[i],c=rs[j];const ix=Math.min(a.right,c.right)-Math.max(a.left,c.left),iy=Math.min(a.bottom,c.bottom)-Math.max(a.top,c.top);if(ix>2&&iy>2)over++;}
    return {scrollW:sw,overflow:sw>W+1,overlaps:over};});
  const nshot=path.join(tmp,f.replace('.html','_360.png'));await p.screenshot({path:nshot,fullPage:true});
  await p.close();
  // code metrics
  const noFallback=html.replace(/var\(\s*--[\w-]+\s*,[^()]*(\([^()]*\)[^()]*)*\)/g,'var()');
  const colorLits=(noFallback.replace(/tokens\.css/g,'').match(/#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)/g)||[]).filter(c=>!/^#(0{3,6}|f{3,6})$/i.test(c)||true);
  const varUses=(html.match(/var\(--/g)||[]).length;
  const pxLits=(noFallback.match(/\b\d+(\.\d+)?px\b/g)||[]).length;
  const rec={model:m,design:d,file:f,arm:f.replace(/_\d+\.html$/,''),rep:+f.match(/_(\d+)\.html$/)[1],abs:info.abs,elements:info.n,docH:info.docH,refH:fr.h,
    hardcoded_colors:colorLits.length,var_uses:varUses,px_literals:pxLits,overflow360:narrow.overflow,scrollW360:narrow.scrollW,overlaps360:narrow.overlaps,text:info.text,shot,nshot};
  fs.appendFileSync('scores.jsonl',JSON.stringify(rec)+'\n');console.log(m,d,f,'abs',info.abs,'hex',colorLits.length,'vars',varUses,'ovf',narrow.overflow,narrow.overlaps);
 }
 await b.close();console.log('SCOREDONE');
})();
