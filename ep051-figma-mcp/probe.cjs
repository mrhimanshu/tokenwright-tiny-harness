// For every output: (1) screenshot with its own @media rules removed (isolates the input from breakpoint choices),
// (2) value probes: for each expected text, font-size/weight/colour/line-height of the text, and background/radius/padding/border of its nearest boxed ancestor.
const {chromium}=require('/usr/local/lib/node_modules/@playwright/mcp/node_modules/playwright');
const fs=require('fs'),path=require('path');
const EXPECT=JSON.parse(fs.readFileSync('expect.json'));
const PROBE=(exp)=>{for(const ss of document.styleSheets){let cr;try{cr=ss.cssRules}catch(e){continue}for(let i=cr.length-1;i>=0;i--)if(cr[i].type===4)ss.deleteRule(i);}
  const leaves=[...document.querySelectorAll('body *')];const res={};
  for(const t of exp){let best=null;for(const e of leaves){const own=[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join('').replace(/\s+/g,' ').trim();
      const ph=e.getAttribute('placeholder')||e.value||'';if((own&&own.toUpperCase().includes(t.toUpperCase()))||(ph&&ph.toUpperCase().includes(t.toUpperCase()))){best=e;break;}}
    if(!best){res[t]=null;continue;}
    const cs=getComputedStyle(best);let box=best;while(box&&box!==document.body){const c=getComputedStyle(box);if(c.backgroundColor!=='rgba(0, 0, 0, 0)'||c.borderTopStyle!=='none'||c.boxShadow!=='none')break;box=box.parentElement;}
    const bc=box?getComputedStyle(box):null;
    res[t]={fs:cs.fontSize,fw:cs.fontWeight,col:cs.color,lh:cs.lineHeight,
      bg:bc&&bc.backgroundColor,rad:bc&&bc.borderTopLeftRadius,pad:bc&&(bc.paddingTop+' '+bc.paddingLeft),bord:bc&&(bc.borderTopWidth+' '+bc.borderTopColor)};}
  return res;};
(async()=>{
 const b=await chromium.launch();const lab=path.resolve('.');const out=[];
 const refs={};
 for(const d of Object.keys(EXPECT)){const fr=JSON.parse(fs.readFileSync(`inputs/${d}/frame.json`));const p=await b.newPage({viewport:{width:fr.w,height:fr.h}});
   await p.goto('file://'+path.resolve('designs',d+'.html'));await p.evaluate(()=>document.fonts.ready);refs[d]=await p.evaluate(PROBE,EXPECT[d]);await p.close();}
 fs.writeFileSync('ref_probes.json',JSON.stringify(refs,null,1));
 for(const m of fs.readdirSync('outputs'))for(const d of fs.readdirSync('outputs/'+m))for(const f of fs.readdirSync(`outputs/${m}/${d}`)){
  if(!f.endsWith('.html'))continue;const fr=JSON.parse(fs.readFileSync(`inputs/${d}/frame.json`));
  const tmp=path.join(lab,'render',m,d);fs.mkdirSync(tmp,{recursive:true});fs.copyFileSync('designs/tokens.css',path.join(tmp,'tokens.css'));
  if(!fs.existsSync(path.join(tmp,'fonts')))fs.cpSync('designs/fonts',path.join(tmp,'fonts'),{recursive:true});
  fs.writeFileSync(path.join(tmp,f),fs.readFileSync(`outputs/${m}/${d}/${f}`));
  const p=await b.newPage({viewport:{width:fr.w,height:fr.h}});await p.goto('file://'+path.join(tmp,f));await p.evaluate(()=>document.fonts.ready);
  const pr=await p.evaluate(PROBE,EXPECT[d]);await p.waitForTimeout(80);
  const shot=path.join(tmp,f.replace('.html','_nomq.png'));await p.screenshot({path:shot,fullPage:true});await p.close();
  let ok=0,n=0;const wrong=[];
  for(const t of EXPECT[d]){const r=refs[d][t],o=pr[t];if(!r)continue;for(const k of Object.keys(r)){n++;if(o&&o[k]===r[k])ok++;else wrong.push(`${t}.${k}: ${r[k]} -> ${o?o[k]:'MISSING'}`);}}
  out.push({model:m,design:d,arm:f.replace(/_\d+\.html$/,''),rep:+f.match(/_(\d+)\.html$/)[1],values_exact:ok,values_total:n,shot_nomq:shot,wrong});
 }
 fs.writeFileSync('probes.jsonl',out.map(x=>JSON.stringify(x)).join('\n')+'\n');await b.close();console.log('PROBEDONE',out.length);
})();
