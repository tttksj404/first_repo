const nf=(s)=>s.normalize('NFC'), T=window.__T={err:[],lay:[]}; 
if(!window.__Tcatch){window.__Tcatch=1; const o=console.error; console.error=(...a)=>{(window.__T?.err||[]).push(a.map(String).join(' ').slice(0,200)); o(...a);};}
T.leaf=app.workspace.getLeavesOfType('leet-sandbag-view')[0]; await app.workspace.revealLeaf(T.leaf); app.workspace.setActiveLeaf(T.leaf,{focus:true}); T.v=T.leaf.view; T.root=app.vault.getFiles().find(f=>nf(f.path).endsWith('LEET 200일 읽기/00. 오늘 읽기.md')).path.split('/').slice(0,-1).join('/');
T.w=(n)=>new Promise(z=>setTimeout(z,n)); T.el=()=>T.v.contentEl;
T.bs=(root)=>[...(root||T.el()).querySelectorAll('button')].filter(b=>!b.disabled&&b.offsetParent);
T.tap=async(t,root,n=500)=>{const b=T.bs(root).find(b=>b.textContent===t); if(!b) throw new Error('단추 없음: '+t+' / 있는 것 '+T.bs().slice(-6).map(b=>b.textContent.slice(0,12)).join('|')); b.click(); await T.w(n);};
T.h=()=>[...T.el().querySelectorAll('h2,h3,h4')].map(x=>x.textContent).join(' | ');
T.look=(name)=>{ // 비율: 옆으로 넘침, 작은 단추, 글자 잘림, 맨 아래 단추가 떠 있는 메뉴에 가림
  const e=T.el(), W=e.clientWidth, p=[]; if(e.scrollWidth>W+1) p.push(`옆으로 ${e.scrollWidth-W} 넘침`); const c=e.getBoundingClientRect();
  for(const x of e.querySelectorAll('button,select,textarea,input,table,img,.lsb-box,.lsb-para,.lsb-unit,p')){ if(!x.offsetParent) continue; const r=x.getBoundingClientRect(), t=(x.textContent||x.tagName).slice(0,14); if(r.right>c.right+1||r.left<c.left-1) p.push('밖으로 나감 '+x.tagName+' '+t); if(x.tagName==='BUTTON'){ if(r.height<36) p.push(`단추 낮음 ${Math.round(r.height)} ${t}`); if(x.scrollWidth>x.clientWidth+1||x.scrollHeight>x.clientHeight+2) p.push('글자 잘림 '+t);} }
  const s=e.scrollTop; e.scrollTop=1e7; const L=T.bs().filter(b=>e.contains(b)).pop(); if(L){ const r=L.getBoundingClientRect(); for(const [x,y] of [[r.left+8,r.top+r.height/2],[r.left+r.width/2,r.top+r.height/2],[r.right-8,r.top+r.height/2]]){ const q=document.elementFromPoint(x,y); if(!q||!(L===q||L.contains(q))) {p.push(`맨 아래 '${L.textContent.slice(0,10)}' 가림: ${q?.className||q?.tagName}`); break;} } } e.scrollTop=s;
  T.lay.push([name,[...new Set(p)].slice(0,6)]); };
T.snap={}; T.keep=async(f)=>{T.snap[f.path]=await app.vault.read(f);}; T.back=async()=>{for(const p in T.snap){await app.vault.adapter.write(p,T.snap[p]);} };
T.find=(d,day)=>app.vault.getMarkdownFiles().find(f=>f.path.startsWith(T.root)&&nf(f.path).includes(d+'/')&&f.name.includes(day));
await T.v.home(); await T.w(800); T.look('첫 화면'); return T.h()+' '+JSON.stringify(T.lay)+T.err.join(';');
