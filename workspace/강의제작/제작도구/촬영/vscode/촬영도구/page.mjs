// 녹화 브라우저 연결 한 곳. 녹화 · 리허설(ctrl.mjs) · 되돌리기(segs/lab-common.mjs resetLab) · 화면 준비(prep.mjs) · 자가시험(draw_check.mjs)이 모두 여기서 페이지를 받는다.
// 녹화 브라우저는 포털 촬영도구 browser.mjs를 이 폴더 config.json(cdp · viewport · profile · locale)으로 띄운 헤드리스 Chromium이고(run.sh up),
// 여기서는 CDP로 붙었다 떨어지기만 하므로 구간 사이에 같은 페이지 · 열린 폴더 · 터미널 · Codex 대화가 그대로 남는다.
// 받는 것은 Playwright Page에 아래 넷을 더한 것이다.
//   p.cdp(명령, 인자)   그 페이지의 CDP 세션으로 보낸다(화면 값 · screencast · ACK)
//   p.events()          그동안 온 Page.screencastFrame 이벤트를 꺼낸다
//   p.text()            화면 글 전체 — 바깥 문서와 그 안 모든 프레임(Codex 채팅은 웹뷰 iframe 안의 iframe이다)의 보이는 글 · 입력칸 안내 글 · aria-label
//   p.clickText(글)     글이 정확히 같은 보이는 요소 하나를 프레임을 따라 들어가 누른다(Codex 웹뷰 안의 단추). 없거나 여럿이면 멈춘다
//   p.textMap()         보이는 글 지도 — 화면에 보이는 글 조각마다 {text, box: [x, y, w, h] 프레임 px(1920×1080), where, line?, …}. 바깥 문서와 그 안 모든 프레임(Codex 웹뷰)을 본다.
//                       where = editor(편집기 줄 — line = 파일의 줄 번호, 꺾여 이어진 화면 줄은 같은 번호) · terminal(터미널 줄) · explorer(탐색기 행 — level = 깊이) · tab(편집기 탭 — active) ·
//                       codex(Codex 웹뷰 안 — tag = 요소 이름) · result(랩 결과 화면 output/result.html) · other(그 밖 — 상태 줄 · 메뉴 줄 · 칸 머리 · 다른 문서).
//                       상자는 글자가 차지한 자리이고, 그 글을 가리는 조상(넘침을 숨기는 칸 · 굴리는 칸 · 프레임)으로 자른다(잘렸으면 clipped: true). 그림 층(#recording-draw)과 화살표는 넣지 않는다.
//                       녹화 제어(ctrl.mjs)가 화면이 설 때마다 불러 <take>/글지도/NNNN.json에 남긴다(꼴은 ctrl.mjs 머리말 textmap).
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const HERE=fileURLToPath(new URL('.',import.meta.url)).replace(/\\/g,'/');
export const CFG=JSON.parse(await fs.readFile(HERE+'config.json','utf8'));
export const WORK=path.resolve(HERE,CFG.work).replace(/\\/g,'/');
export const VIEW=CFG.viewport;
// 웹 VS Code를 열거나 새로 고칠 때의 기다림: 문서가 읽힌 데까지만 기다리고(그 뒤는 부르는 쪽이 .monaco-workbench를 기다린다) — 기본값(load)은 창을 새로 고칠 때 1분 가까이 돌아오지 않았다.
export const NAV={timeout:60000,waitUntil:'domcontentloaded'};

// 떠나는 중인 프레임(웹뷰가 다시 그려지는 순간)만 건너뛴다. 그 밖의 오류는 그대로 올린다.
const gone=e=>/detached|destroyed|closed|navigat/i.test(String(e?.message??e));
// Codex 답의 물결표 — Codex 칸은 물결표 하나도 취소선 표시로 읽어, 범위가 둘 든 글(「8~9개, 센서는 9~10개」)을 물결표를 지운 채 줄을 그어 「89개, 센서는 910개」로 그린다.
// 답에 적힌 글 그대로 보이게, 그 요소의 줄을 걷고 앞뒤에 물결표를 다시 보인다. 모양(CSS)만 바꾸고 요소는 건드리지 않는다(Codex 화면이 제 요소를 다시 그릴 때 어긋나지 않게).
// 녹화 · 리허설이 구간을 시작할 때마다 부른다 — 웹뷰가 새로 뜨면 사라지므로(ctrl.mjs). 2026-12-17 2회차 06-1 8장에서 본 일.
export async function tildes(p){
 for(const f of p.frames()){if(f===p.mainFrame())continue;
  try{await f.evaluate(()=>{if(document.getElementById('recording-tildes'))return;const s=document.createElement('style');s.id='recording-tildes';
   s.textContent='del{text-decoration:none!important}del::before,del::after{content:"~"}';(document.head??document.documentElement).append(s);});}
  catch(e){if(!gone(e))throw e;}}
}

const readText=()=>{
 let body=document.body?.innerText??'';
 for(const e of document.querySelectorAll('script,style'))if(e.textContent)body=body.replace(e.textContent,'');   // 확장 호스트 프레임은 스크립트 글이 본문 글로 읽힌다
 const out=[body];
 for(const e of document.querySelectorAll('[placeholder],[data-placeholder],[aria-label],[aria-placeholder]'))
  for(const k of ['placeholder','data-placeholder','aria-label','aria-placeholder']){const v=e.getAttribute(k);if(v&&e.getClientRects().length)out.push(v);}
 return out.join('\n');
};

// 페이지(또는 프레임) 안에서 돈다: 보이는 글 조각과 그 상자(그 문서의 CSS px). frame = true면 웹뷰 안 문서(where codex).
const readTextMap=frame=>{
 const R=v=>Math.round(v*10)/10,norm=s=>(s??'').replace(/ /g,' ').replace(/\s+/g,' ').trim();
 const skip=e=>!!e.closest('#recording-draw, #recording-pointer, script, style, noscript, template');
 const vis=e=>{const b=e.getBoundingClientRect();return b.width>0&&b.height>0&&e.checkVisibility({checkVisibilityCSS:true,opacityProperty:true});};
 // 글자가 차지한 자리(줄이 꺾이면 모두를 두르는 상자) — 글자가 없으면 요소 상자
 const glyph=e=>{const g=document.createRange();g.selectNodeContents(e);let l=Infinity,t=Infinity,r=-Infinity,b=-Infinity;
  for(const q of g.getClientRects()){if(q.width<=0||q.height<=0)continue;l=Math.min(l,q.left);t=Math.min(t,q.top);r=Math.max(r,q.right);b=Math.max(b,q.bottom);}
  if(r===-Infinity){const q=e.getBoundingClientRect();return [q.left,q.top,q.right,q.bottom];}return [l,t,r,b];};
 // 그 글을 가리는 조상(넘침을 숨기거나 굴리는 칸)과 문서 화면으로 자른다
 const clip=(e,[l,t,r,b],right=Infinity)=>{let L=0,T=0,Rr=Math.min(innerWidth,right),B=innerHeight;
  for(let a=e.parentElement;a&&a!==document.documentElement;a=a.parentElement){const s=getComputedStyle(a);
   if(/(hidden|auto|scroll|clip)/.test(s.overflowX+s.overflowY)){const q=a.getBoundingClientRect();L=Math.max(L,q.left);T=Math.max(T,q.top);Rr=Math.min(Rr,q.right);B=Math.min(B,q.bottom);}}
  const x0=Math.max(l,L),y0=Math.max(t,T),x1=Math.min(r,Rr),y1=Math.min(b,B);
  if(x1-x0<1||y1-y0<1)return null;return {box:[R(x0),R(y0),R(x1-x0),R(y1-y0)],clipped:x0>l+0.5||y0>t+0.5||x1<r-0.5||y1<b-0.5};};
 const out=[],seen=new Set();
 const add=(e,where,text,extra={},right)=>{if(seen.has(e)||skip(e)||!vis(e))return;text=norm(text);if(!text)return;const c=clip(e,glyph(e),right);if(!c)return;seen.add(e);
  out.push({text,box:c.box,where,...(c.clipped?{clipped:true}:{}),...extra});};
 const ownText=e=>[...e.childNodes].some(n=>n.nodeType===3&&n.data.trim());
 if(frame){   // 웹뷰 안(Codex): 글 덩어리(제목 · 문단 · 목록 · 표 칸 · 코드 · 입력칸)와 그 안의 굵은 글 · 코드 · 링크, 그리고 덩어리 밖의 낱 글(단추 · 「Worked for …」)
  const BLOCK='h1,h2,h3,h4,h5,h6,p,li,th,td,pre,blockquote,summary,[contenteditable=true]';
  for(const e of document.querySelectorAll(BLOCK))add(e,'codex',e.matches('[contenteditable=true]')?(e.textContent||e.querySelector('[data-placeholder]')?.getAttribute('data-placeholder')):e.textContent,{tag:e.tagName.toLowerCase()});
  for(const e of document.querySelectorAll('strong,b,em,code,a,span.break-words'))add(e,'codex',e.textContent,{tag:e.tagName.toLowerCase()});
  for(const e of document.querySelectorAll('body *'))if(ownText(e)&&!e.closest(BLOCK))add(e,'codex',e.textContent,{tag:e.tagName.toLowerCase()});
  return {vw:innerWidth,vh:innerHeight,items:out};
 }
 if(!document.querySelector('.monaco-workbench')){   // 웹 VS Code가 아닌 문서(결과 화면 · 그림 한 장): 글을 가진 낱 요소마다
  const where=/\/output\/result\.html$/.test(decodeURIComponent(location.pathname))?'result':'other';
  for(const e of document.querySelectorAll('body *'))if(ownText(e)||e.matches('svg text'))add(e,where,e.textContent,{tag:e.tagName.toLowerCase()});
  return {vw:innerWidth,vh:innerHeight,items:out};
 }
 // 웹 VS Code: 편집기 줄(줄 번호를 붙인다). 오른쪽 미니맵 · 세로 굴림 막대가 덮은 글은 읽을 수 없으므로 그 왼쪽 끝에서 자른다
 for(const ed of document.querySelectorAll('.part.editor .editor-instance')){
  const nums=[...ed.querySelectorAll('.margin-view-overlays .line-numbers')].filter(vis).map(e=>({k:Number(e.textContent.trim()),t:e.getBoundingClientRect().top})).filter(x=>x.k>0).sort((a,b)=>a.t-b.t);
  const right=Math.min(...[...ed.querySelectorAll('.minimap, .scrollbar.vertical')].map(e=>e.getBoundingClientRect()).filter(b=>b.width>0&&b.height>0).map(b=>b.left),Infinity);
  for(const e of ed.querySelectorAll('.view-lines .view-line')){const t=e.getBoundingClientRect().top,n=nums.filter(x=>x.t<=t+2).at(-1);add(e,'editor',e.textContent,n?{line:n.k}:{},right);}
 }
 for(const e of document.querySelectorAll('.terminal-wrapper .xterm-rows > div'))add(e,'terminal',e.textContent,e.closest('.terminal-sticky-scroll')?{sticky:true}:{});
 for(const r of document.querySelectorAll('.explorer-folders-view .monaco-list-row')){const e=r.querySelector('.label-name');if(e)add(e,'explorer',e.textContent,{level:Number(r.getAttribute('aria-level'))||null});}
 for(const e of document.querySelectorAll('.tabs-container .tab .label-name'))add(e,'tab',e.textContent,e.closest('.tab.active')?{active:true}:{});
 for(const e of document.querySelectorAll('.statusbar-item, .menubar-menu-button, .pane-header .title, .composite.title .title-label, .monaco-breadcrumb-item, .quick-input-widget .label-name, .monaco-menu .action-label, .notification-list-item-message, .monaco-dialog-box .dialog-message-text'))add(e,'other',e.textContent);
 return {vw:innerWidth,vh:innerHeight,items:out};
};

export async function wrap(page){
 if(page.cdp)return page;
 const s=await page.context().newCDPSession(page),got=[];
 s.on('Page.screencastFrame',params=>got.push({method:'Page.screencastFrame',params}));
 page.cdp=(m,a)=>s.send(m,a);
 page.events=async()=>got.splice(0);
 page.text=async()=>{const out=[];for(const f of page.frames()){try{out.push(await f.evaluate(readText));}catch(e){if(!gone(e))throw e;}}return out.join('\n');};
 page.clickText=async text=>{
  const hits=[];
  for(const f of page.frames()){try{const l=f.getByText(text,{exact:true});const n=await l.count();for(let i=0;i<n;i++)if(await l.nth(i).isVisible())hits.push(l.nth(i));}catch(e){if(!gone(e))throw e;}}
  if(hits.length!==1)throw Error(`화면 글 「${text}」인 보이는 요소가 ${hits.length}개 (촬영도구/page.mjs clickText)`);
  await hits[0].click({timeout:5000});
 };
 // 글 지도: 바깥 문서는 그대로, 프레임 안 문서는 그 프레임 상자(바깥 문서 CSS px — Playwright boundingBox)만큼 옮기고 프레임 겹겹의 상자로 자른다. 끝에 프레임 px로 바꾼다(× 1920 / innerWidth — draw.mjs와 같은 비율).
 page.textMap=async()=>{
  const main=await page.evaluate(readTextMap,false),k=1920/main.vw,items=main.items;
  for(const f of page.frames()){
   if(f===page.mainFrame())continue;
   try{
    let box=null;   // 이 프레임이 바깥 화면에 보이는 자리 = 프레임 요소 상자들의 겹침
    for(let g=f;g&&g!==page.mainFrame();g=g.parentFrame()){const b=await (await g.frameElement()).boundingBox();if(!b||b.width<1||b.height<1){box=null;break;}
     const q=[b.x,b.y,b.x+b.width,b.y+b.height];box=box?[Math.max(box[0],q[0]),Math.max(box[1],q[1]),Math.min(box[2],q[2]),Math.min(box[3],q[3])]:q;}
    if(!box||box[2]-box[0]<1||box[3]-box[1]<1)continue;
    const at=await (await f.frameElement()).boundingBox(),r=await f.evaluate(readTextMap,true);
    for(const it of r.items){const [x,y,w,h]=it.box,x0=Math.max(x+at.x,box[0]),y0=Math.max(y+at.y,box[1]),x1=Math.min(x+w+at.x,box[2]),y1=Math.min(y+h+at.y,box[3]);
     if(x1-x0<1||y1-y0<1)continue;items.push({...it,box:[x0,y0,x1-x0,y1-y0],...(it.clipped||x0>x+at.x+0.5||y0>y+at.y+0.5||x1<x+w+at.x-0.5||y1<y+h+at.y-0.5?{clipped:true}:{})});}
   }catch(e){if(!gone(e))throw e;}
  }
  for(const it of items)it.box=it.box.map(v=>Math.round(v*k*10)/10);
  return items;
 };
 page.detach=()=>s.detach();
 return page;
}

// n = 녹화 브라우저의 몇 번째 페이지인가(0 = 웹 VS Code, 1 = 랩 결과 화면). 바로 다음 번호까지만 새로 연다.
export async function openPage(n=0){
 const {playwright}=await import(new URL('../../포털/촬영도구/env.mjs',import.meta.url).href);
 const browser=await playwright().chromium.connectOverCDP(`http://127.0.0.1:${CFG.cdp}`).catch(e=>{throw Error(`녹화 브라우저(CDP ${CFG.cdp})에 붙지 못함 — ./run.sh up으로 먼저 띄운다 (촬영도구/page.mjs): ${String(e.message).split('\n')[0]}`);});
 const ctx=browser.contexts()[0];if(!ctx)throw Error('녹화 브라우저에 문맥이 없음 — ./run.sh down 뒤 up (촬영도구/page.mjs)');
 // 첫 페이지(0)는 늘 웹 VS Code를 띄운 페이지다 — 브라우저가 알려 주는 페이지 차례는 연 차례와 다를 수 있어서(2026-12-03 06-1 1장의 그림 화면을 둘째 페이지로 연 뒤
 // 그 페이지가 0번으로 잡혀 3장 리허설이 「첫 페이지(웹 VS Code) 구간 — PAGE 없이」로 멈춤), 웹 VS Code 페이지를 앞에 두고 나머지는 브라우저 차례대로 둔다. 웹 VS Code가 둘이면 멈춘다
 const all=ctx.pages(),web=all.filter(q=>q.url().startsWith(CFG.server));
 if(web.length>1)throw Error(`녹화 브라우저에 웹 VS Code 페이지가 ${web.length}개 — ./run.sh down 뒤 up으로 다시 띄운다 (촬영도구/page.mjs)`);
 const pages=[...web,...all.filter(q=>!web.includes(q))];
 if(!Number.isInteger(n)||n<0||n>pages.length)throw Error(`녹화 브라우저의 페이지는 ${pages.length}개 — ${n}번 페이지를 열 수 없음(0부터, 바로 다음 번호까지만 새로 연다) (촬영도구/page.mjs)`);
 const p=await wrap(pages[n]??await ctx.newPage());
 return {p,close:async()=>{await p.detach();await browser.close();}};
}

// 웹 VS Code에서 그 폴더를 여는 주소. 접속 토큰은 config.json의 token_file에서 읽고, 값을 로그 · 화면에 남기지 않는다.
export async function folderUrl(dir){
 const f=path.resolve(HERE,CFG.token_file);
 const tkn=(await fs.readFile(f,'utf8').catch(()=>{throw Error('접속 토큰 파일 없음: '+f+' — 촬영준비 길 1의 --connection-token-file과 같은 파일을 config.json token_file에 둔다 (촬영도구/page.mjs)');})).trim();
 return CFG.server+'?tkn='+tkn+'&folder='+encodeURIComponent('/'+dir);
}
