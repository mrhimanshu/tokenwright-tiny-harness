// Build the inputs for each arm from a reference design: screenshot, clean design context, messy design context, variables.
const {chromium}=require('/usr/local/lib/node_modules/@playwright/mcp/node_modules/playwright');
const fs=require('fs'),path=require('path');
const designs=process.argv.slice(2);
(async()=>{
 const b=await chromium.launch();
 for(const d of designs){
  const p=await b.newPage({viewport:{width:1000,height:1200},deviceScaleFactor:1});
  await p.goto('file://'+path.resolve('designs',d+'.html'));await p.evaluate(()=>document.fonts.ready);
  const frame=await p.$('[data-name=Frame]');
  fs.mkdirSync('inputs/'+d,{recursive:true});
  await frame.screenshot({path:'inputs/'+d+'/screenshot.png'});
  const out=await p.evaluate(()=>{
   const toHex=c=>{const m=c.match(/rgba?\(([^)]+)\)/);if(!m)return c;const v=m[1].split(',').map(s=>parseFloat(s));
     const h='#'+v.slice(0,3).map(x=>Math.round(x).toString(16).padStart(2,'0')).join('').toUpperCase();
     return (v.length>3&&v[3]<1)?`rgba(${v[0]},${v[1]},${v[2]},${v[3]})`:h;};
   const rules=[];for(const ss of document.styleSheets){let cr;try{cr=ss.cssRules}catch(e){continue}for(const r of cr){if(r.selectorText&&!r.selectorText.startsWith(':root')&&!['body','*'].includes(r.selectorText))rules.push(r);}}
   const rootCS=getComputedStyle(document.documentElement);
   const used={};
   const twMap={'display:flex':'flex','flex-direction:column':'flex-col','justify-content:space-between':'justify-between','align-items:center':'items-center','align-items:baseline':'items-baseline','justify-content:center':'justify-center','text-align:center':'text-center','flex:1':'flex-1','flex:none':'shrink-0','text-transform:uppercase':'uppercase','align-self:flex-start':'self-start','margin:0':'m-0'};
   const pref={gap:'gap',padding:'p','padding-top':'pt',background:'bg',color:'text','font-size':'text','font-weight':'font','line-height':'leading','border-radius':'rounded',width:'w',height:'h','box-shadow':'shadow','letter-spacing':'tracking'};
   function cleanCls(el){const cls=[];for(const r of rules){if(!el.matches(r.selectorText)||r.selectorText==='.Frame'&&el.dataset.name!=='Frame')continue;
     for(const decl of r.style.cssText.split(';').map(s=>s.trim()).filter(Boolean)){
       const i=decl.indexOf(':');const prop=decl.slice(0,i).trim();let val=decl.slice(i+1).trim();
       if(twMap[prop+':'+val]){cls.push(twMap[prop+':'+val]);continue;}
       // resolve var() -> var(--x,fallback)
       val=val.replace(/var\((--[a-z0-9-]+)\)/g,(m,n)=>{const v=rootCS.getPropertyValue(n).trim();used[n]=v;return `var(${n},${v})`;});
       const v=val.replace(/ /g,'_');
       if(prop==='border'||prop==='border-top'){cls.push(prop==='border'?'border':'border-t');cls.push(`border-[${v.replace(/^1px_solid_/,'')}]`);continue;}
       if(prop==='padding'&&val.includes(' ')){const [a,c]=val.split(/ (?![^(]*\))/);cls.push(`py-[${a}]`,`px-[${c}]`);continue;}
       if(pref[prop]){const tp=(prop==='font-size')?'length:':(prop==='color'?'color:':'');cls.push(`${pref[prop]}-[${tp}${v}]`);continue;}
       cls.push(`[${prop}:${v}]`);}}
     return cls.join(' ');}
   let gc=1;const genName=(el,isText)=>isText?el.textContent.trim().slice(0,40):(el.children.length?(gc%3?'Frame ':'Group ')+(gc++):'Rectangle '+(gc++));
   function messyCls(el,parent){const cs=getComputedStyle(el),r=el.getBoundingClientRect();const cls=[];
     if(parent){const pr=parent.getBoundingClientRect();cls.push('absolute',`left-[${Math.round(r.left-pr.left)}px]`,`top-[${Math.round(r.top-pr.top)}px]`);}else cls.push('relative');
     const isText=![...el.children].length&&el.textContent.trim();
     const boxed=isText&&(cs.backgroundColor!=='rgba(0, 0, 0, 0)'||cs.borderTopStyle!=='none');
     if(!isText||boxed||el.textContent.trim().length>30)cls.push(`w-[${Math.round(r.width)}px]`);
     if(!isText||boxed)cls.push(`h-[${Math.round(r.height)}px]`);
     if(boxed){const ctr=cs.textAlign==='center'||cs.justifyContent==='center';cls.push('flex','items-center',ctr?'justify-center':'justify-start');if(!ctr)cls.push(`pl-[${cs.paddingLeft}]`);}
     const bg=cs.backgroundColor;if(bg!=='rgba(0, 0, 0, 0)')cls.push(`bg-[${toHex(bg)}]`);
     if(cs.borderTopWidth!=='0px'&&cs.borderTopStyle!=='none'){if(cs.borderLeftStyle==='none')cls.push('border-t');else cls.push('border');cls.push(`border-[${toHex(cs.borderTopColor)}]`);}
     if(cs.borderTopLeftRadius!=='0px')cls.push(`rounded-[${cs.borderTopLeftRadius}]`);
     if(cs.boxShadow!=='none')cls.push(`shadow-[${cs.boxShadow.replace(/, (?![^(]*\))/g,',').replace(/ /g,'_')}]`);
     if(isText){cls.push(`font-['Inter:${['','','','','Regular','Medium','SemiBold','Bold'][+cs.fontWeight/100]}',sans-serif]`,`text-[${cs.fontSize}]`,`text-[${toHex(cs.color)}]`,`leading-[${cs.lineHeight}]`);
       if(cs.textAlign==='center')cls.push('text-center');if(cs.textTransform==='uppercase')cls.push('uppercase');if(cs.letterSpacing!=='normal')cls.push(`tracking-[${cs.letterSpacing}]`);
       if(el.textContent.trim().length<=30)cls.push('whitespace-nowrap');}
     return cls.join(' ');}
   function ser(el,ind,mode,parent){const mixed=[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());const kids=mixed?[]:[...el.children].filter(c=>c.dataset.name);const isText=!kids.length&&el.textContent.trim();
     const sp='  '.repeat(ind);const name=mode==='clean'?el.dataset.name:genName(el,isText);
     const cls=mode==='clean'?cleanCls(el):messyCls(el,parent);
     const tag=mode==='clean'&&el.tagName==='P'?'p':'div';
     if(isText&&!kids.length){
       // mixed inline content (e.g. Footer with link)
       if(el.children.length&&mode==='clean'){let inner='';for(const n of el.childNodes){if(n.nodeType===3)inner+=n.textContent;else inner+=`<span data-name="${n.dataset.name}" className="${cleanCls(n)}">${n.textContent}</span>`;}return `${sp}<${tag} data-name="${name}" className="${cls}">${inner}</${tag}>`;}
       if(el.children.length&&mode==='messy'){let inner='';for(const n of el.childNodes){if(n.nodeType===3)inner+=n.textContent;else{const cs=getComputedStyle(n);inner+=`<span className="font-['Inter:${['','','','','Regular','Medium','SemiBold','Bold'][+cs.fontWeight/100]}',sans-serif] text-[${toHex(cs.color)}]">${n.textContent}</span>`;}}return `${sp}<div data-name="${el.textContent.trim().slice(0,40)}" className="${cls}"><p>${inner}</p></div>`;}
       return mode==='clean'?`${sp}<${tag} data-name="${name}" className="${cls}">${el.textContent.trim()}</${tag}>`:`${sp}<div data-name="${name}" className="${cls}"><p>${el.textContent.trim()}</p></div>`;}
     return `${sp}<div data-name="${name}" className="${cls}">\n${kids.map(k=>ser(k,ind+1,mode,el)).join('\n')}\n${sp}</div>`;}
   const fr=document.querySelector('[data-name=Frame]');const rr=fr.getBoundingClientRect();
   const clean=ser(fr,2,'clean',null);for(const k in used);const usedClean={...used};
   gc=1;const messy=ser(fr,2,'messy',null);
   return {clean,messy,vars:usedClean,w:Math.round(rr.width),h:Math.round(rr.height)};
  });
  const wrap=(body,nm)=>`export default function ${nm}() {\n  return (\n${body}\n  );\n}\n`;
  fs.writeFileSync(`inputs/${d}/clean_design_context.jsx`,wrap(out.clean,d[0].toUpperCase()+d.slice(1)));
  fs.writeFileSync(`inputs/${d}/messy_design_context.jsx`,wrap(out.messy,'Frame'));
  fs.writeFileSync(`inputs/${d}/variable_defs.json`,JSON.stringify(out.vars,null,2));
  fs.writeFileSync(`inputs/${d}/frame.json`,JSON.stringify({w:out.w,h:out.h}));
  console.log(d,out.w,out.h,Object.keys(out.vars).length,'vars');
  await p.close();
 }
 await b.close();
})();
