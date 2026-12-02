// VS Code 웹(serve-web) 조작 층. 포인터·이동·gate는 Notion v10(../../notion/촬영도구/ui.mjs)에서 검증된 코드를 그대로 옮겼다.
// - 표시 포인터: 페이지에 그린 흰 화살표를 컴포지터 애니메이션으로 움직이고, 실제 입력은 같은 경로 8단계(순간이동 없음).
// - gate(): 클릭·키·입력은 모두 gate를 거친다. 말 없는 녹화(ctrl.mjs rec)는 말을 기다리지 않고, 큐 · 구절이 정한 실행(누름 · 엔터)이 남아 있으면(ctx.commitMark)
//   화살표가 멈춘 뒤 0.4초를 두고 그 실행의 닻 commit을 남긴다(합칠 때 그 자리를 멈춰 늘려 「행동 문장 끝 약 250ms 전」에 누르게 한다 — 닻의 꼴은 ctrl.mjs 머리말).
// - Codex 채팅은 웹뷰 iframe이라 DOM으로 찾지 않는다. 바깥 문서의 웹뷰 영역 좌표로 누르고 키보드로 입력한다.
// - 좌표는 CSS 픽셀이다(화면 값은 config.json viewport — CSS 1843×1037 × 배율 1.2497 → 실제 픽셀 2304×1296 → 프레임 1920×1080).
// - 강조 · 펜 그림 · 글상자(draw.mjs, ctrl.mjs가 ctx.draw로 넘긴다): c.emph(대상, {shape, phrase, keep}) · c.clearEmph() · c.pen(정의) · c.note(줄 목록 | null).
//   강조는 다음 강조가 시작할 때, 화살표가 다른 곳으로 떠날 때, 누르기 · 입력 · 굴리기가 시작할 때, 구간이 끝날 때 지워진다(포털 hl.mjs의 규칙).

export function installPointerInPage(pos){
  document.removeEventListener('mousemove',window.__tutorialMove,true);document.removeEventListener('mousedown',window.__tutorialDown,true);
  const old=document.getElementById('recording-pointer');const keep=old?old.style.transform:pos?`translate(${pos.x}px,${pos.y}px)`:'translate(760px,430px)';old?.remove();
  const e=document.createElement('div');e.id='recording-pointer';e.setAttribute('aria-hidden','true');
  e.style.cssText='position:fixed;left:0;top:0;width:20px;height:27px;pointer-events:none;z-index:2147483647;will-change:transform;transform:'+keep;
  e.innerHTML='<svg xmlns="http://www.w3.org/2000/svg" width="20" height="27" viewBox="0 0 25 34"><path d="M1 1 L1 25 L7 20 L12 31 L17 29 L12 18 L22 18 Z" fill="white" stroke="#111" stroke-width="1.7" stroke-linejoin="round"/></svg>';
  document.documentElement.append(e);window.__tutorialClicks??=[];window.__glide=null;
  window.__ptrStat??={held:0,heldAfterFinish:0,applied:0};
  window.__tutorialMove=ev=>{if(window.__glide){window.__ptrStat.held++;if(window.__glide==='hold')window.__ptrStat.heldAfterFinish++;return;}window.__ptrStat.applied++;e.style.transform=`translate(${ev.clientX}px,${ev.clientY}px)`;};
  window.__tutorialDown=ev=>{const r=e.getBoundingClientRect();window.__tutorialClicks.push({x:ev.clientX,y:ev.clientY,px:r.x,py:r.y,trusted:ev.isTrusted,gliding:!!window.__glide,time:performance.now(),url:location.pathname});};
  document.addEventListener('mousemove',window.__tutorialMove,true);document.addEventListener('mousedown',window.__tutorialDown,true);
  window.__startGlide=(ax,ay,x,y,ms)=>{if(window.__glide?.cancel)window.__glide.cancel();const kf=[];for(let i=0;i<=20;i++){const t=i/20,u=t*t*(3-2*t);kf.push({transform:`translate(${ax+(x-ax)*u}px,${ay+(y-ay)*u}px)`,offset:t});}
   const a=e.animate(kf,{duration:ms,easing:'linear',fill:'forwards'});window.__glide=a;
   a.onfinish=()=>{e.style.transform=`translate(${x}px,${y}px)`;a.cancel();if(window.__glide===a)window.__glide='hold';};};
}

// c.typeFast가 글자 하나를 넣는 데 걸리는 실제 시간(ms) — 적은 쉼 30~45ms에 Windows 타이머와 호출이 얹힌 값(리허설 기록 17개의 중앙값 51.4). 글이 말 안에 다 들어가는지 셈하는 데 쓴다(segs/lab-common.mjs askAlong).
export const TYPE_MS=52;
export async function vscode(ctx){
 const raw=ctx.p,sleep=ctx.sleep,q1=fn=>ctx.serial(fn);
 const gs={lastMoveEnd:0};
 // 실행 닻 앞 0.4초는 화살표가 멈춰 있다 — 합칠 때 그 앞 화면이 선 자리에서 멈춰 늘릴 수 있게(맞춤.py는 멈출 자리 바로 앞 프레임들이 서 있어야 멈춰 늘린다)
 const gate=async()=>{const until=Math.max(ctx.commitAt||0,gs.lastMoveEnd+(ctx.commitMark?400:150));const w=until-Date.now();if(w>0)await sleep(w);
  if(ctx.commitMark){ctx.anchor('commit',ctx.commitMark);ctx.commitMark=null;}ctx.committed??=Date.now();};
 const pointerPos=()=>raw.evaluate(()=>{const r=document.getElementById('recording-pointer')?.getBoundingClientRect();if(!r)throw Error('Recording pointer missing');return{x:r.x,y:r.y};});
 const c={gate,serial:ctx.serial};
 const draw=ctx.draw||null,hlEnd=async why=>{if(draw)await draw.end(why);};
 const needDraw=()=>{if(!draw)throw Error('강조 · 펜 그림 · 글상자는 녹화 제어(ctrl.mjs의 rec · dry)로 돌릴 때만 쓴다');return draw;};
 c.installPointer=async at=>q1(()=>raw.evaluate(installPointerInPage,at||null));
 const moveCore=async(x,y)=>{
  const a=await q1(pointerPos);const dist=Math.hypot(x-a.x,y-a.y);if(dist<1){gs.lastMoveEnd=Date.now();return;}
  const ms=Math.round(Math.max(260,Math.min(620,200+dist*0.4)));const t0=Date.now();
  await q1(()=>raw.evaluate(({ax,ay,x,y,ms})=>window.__startGlide(ax,ay,x,y,ms),{ax:a.x,ay:a.y,x,y,ms}));
  for(let i=1;i<=8;i++){const t=i/8,u=t*t*(3-2*t);const w=t0+ms*t-Date.now();if(w>0)await sleep(w);await q1(()=>raw.mouse.move(a.x+(x-a.x)*u,a.y+(y-a.y)*u,{steps:1}));}
  for(let n=0;n<60&&await q1(()=>raw.evaluate(()=>window.__glide&&window.__glide!=='hold'));n++)await sleep(20);
  await q1(()=>raw.evaluate(()=>{window.__glide=null;}));
  ctx.recordMotion?.({start:t0,end:Date.now(),x,y,from:a,planned_ms:ms});gs.lastMoveEnd=Date.now();
 };
 c.move=async(x,y)=>{await hlEnd('커서 이동');await moveCore(x,y);};
 // 강조(영상 V-14): 대상을 재고, 화살표를 그 옆(글을 덮지 않는 자리)으로 옮긴 뒤 닿은 때 그린다. 대상 꼴 · 모양은 draw.mjs 머리말과 촬영준비 「길」 6.
 c.emph=async(target,o={})=>needDraw().emph(target,o,moveCore);
 c.clearEmph=async()=>{needDraw();await hlEnd('지움');};
 // 펜 그림 · 글상자. 그림의 point는 c.move로 옮긴다(조작 층을 감싼 쪽의 화면 안 검사를 그대로 받는다).
 c.pen=def=>needDraw().pen(def,(x,y)=>c.move(x,y));
 c.note=async(lines,o)=>needDraw().note(lines,o);
 // 바깥 문서의 대상 중심 좌표. 보이는 대상이 정확히 하나여야 한다(여러 개면 멈춘다).
 c.point=async(selector,text)=>{
  const r=await q1(()=>raw.evaluate(({selector,text})=>{
   const vis=e=>{const b=e.getBoundingClientRect();return b.width>0&&b.height>0&&e.checkVisibility({checkVisibilityCSS:true});};
   let es=[...document.querySelectorAll(selector)].filter(vis);
   if(text!=null)es=es.filter(e=>(e.getAttribute('aria-label')||e.textContent||'').trim()===text);
   if(es.length!==1)return{error:`${selector} ${text??''} matched ${es.length}`};
   const b=es[0].getBoundingClientRect();return{x:b.x+b.width/2,y:b.y+b.height/2};
  },{selector,text}));
  if(r.error)throw Error(r.error);return r;
 };
 c.hoverSel=async(selector,text)=>{const q=await c.point(selector,text);await c.move(q.x,q.y);return q;};
 c.clickSel=async(selector,text)=>{const q=await c.hoverSel(selector,text);await gate();await q1(()=>raw.mouse.click(q.x,q.y));await sleep(150);};
 c.clickAt=async(x,y)=>{await c.move(x,y);await gate();await q1(()=>raw.mouse.click(x,y));await sleep(150);};
 // 탐색기의 파일·폴더(이름이 정확히 같은 줄). 접힌 폴더 안의 파일은 먼저 폴더를 연다.
 c.explorer=async name=>c.clickSel('.explorer-folders-view .monaco-list-row .label-name',name);
 // 열린 편집기 탭
 c.tab=async name=>c.clickSel('.tabs-container .tab .label-name',name);
 // Codex 웹뷰 영역(보조 사이드바) 안의 상대 위치. fx·fy는 0~1 비율 — 이름도 글도 없는 자리(답의 빈 곳)를 짚을 때만 쓴다. 입력칸과 단추는 segs/lab-common.mjs의 codexEl · codexFocus가 잰다.
 c.codexArea=async()=>q1(()=>raw.evaluate(()=>{const b=document.querySelector('.part.auxiliarybar')?.getBoundingClientRect();if(!b||!b.width)throw Error('Codex 패널이 열려 있지 않음');return{x:b.x,y:b.y,w:b.width,h:b.height};}));
 c.codexPoint=async(fx,fy)=>{const a=await c.codexArea();return{x:a.x+a.w*fx,y:a.y+a.h*fy};};
 // 입력: 완성형 글자 단위(IME 조합 시연 아님). 입력 중 포인터는 입력칸 위 여백으로 비킨다.
 c.type=async(text,aside)=>{if(aside)await c.move(aside.x,aside.y);await gate();await hlEnd('입력');let i=0;for(const ch of text){await q1(()=>raw.keyboard.insertText(ch));await sleep([70,85,60,95,75][i++%5]);}};
 c.key=async k=>{await gate();await hlEnd('입력');await q1(()=>raw.keyboard.press(k));await sleep(200);};
 // 터미널: 열려 있지 않으면 Ctrl+` 로 연다. 명령은 typeKeys 뒤 Enter(터미널은 insertText로 넣은 글자를 받지 않는다).
 // before를 주면 글자마다 치기 직전에 그것을 부른다(초점 검사 — Codex가 일하는 동안 웹뷰가 초점을 가져가면 남은 글자가 Codex 입력칸으로 간다).
 c.typeKeys=async(text,before)=>{await gate();await hlEnd('입력');if(!before)return q1(()=>raw.keyboard.type(text,{delay:45}));for(const ch of text){await before();await q1(()=>raw.keyboard.type(ch));await sleep(30);}};
 c.terminalOpen=async()=>{const open=await q1(()=>raw.evaluate(()=>!!document.querySelector('.terminal-wrapper')?.checkVisibility()));if(!open)await c.key('Control+Backquote');await sleep(1500);};
 // 오른쪽 버튼(VS Code 탐색기 Copy·Paste 메뉴). 메뉴 항목은 clickSel('.context-view .action-label','Copy')로 누른다.
 c.rightClickSel=async(selector,text)=>{const q=await c.hoverSel(selector,text);await gate();await q1(()=>raw.mouse.click(q.x,q.y,{button:'right'}));await sleep(400);};
 // 오른쪽 버튼 메뉴 항목(VS Code 웹 메뉴는 shadow DOM 안에 그려질 수 있어 둘 다 찾는다). 글이 정확히 같은 항목 하나.
 c.menuItem=async text=>{const q=await q1(()=>raw.evaluate(text=>{const roots=[document];document.querySelectorAll('.context-view, .context-view *').forEach(e=>{if(e.shadowRoot)roots.push(e.shadowRoot);});
  const hits=roots.flatMap(r=>[...r.querySelectorAll('.context-view .action-label, .monaco-menu .action-label')]).filter(e=>e.textContent.trim()===text&&e.getBoundingClientRect().width>0);
  if(hits.length!==1)return{error:`menu ${text} matched ${hits.length}`};const b=hits[0].getBoundingClientRect();return{x:b.x+b.width/2,y:b.y+b.height/2};},text));
  if(q.error)throw Error(q.error);await c.move(q.x,q.y);await sleep(250);await q1(()=>raw.mouse.click(q.x,q.y));await sleep(300);};
 // 탐색기에서 같은 이름이 여러 줄일 때 폴더 깊이(aria-level)로 고른다.
 c.explorerRow=async(name,level)=>q1(()=>raw.evaluate(({name,level})=>{const r=[...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].filter(e=>e.getAttribute('aria-level')===String(level)&&e.querySelector('.label-name')?.textContent.trim()===name);if(r.length!==1)return{error:`explorer ${name} level ${level} matched ${r.length}`};const b=r[0].querySelector('.label-name').getBoundingClientRect();return{x:b.x+b.width/2,y:b.y+b.height/2};},{name,level})).then(r=>{if(r.error)throw Error(r.error);return r;});
 // 편집기에서 글이 정확히 text로 시작하는 줄의 끝(글 오른쪽 6px)을 누른다 — 그 줄 끝에 커서가 놓인다.
 c.lineEnd=async text=>{const q=await q1(()=>raw.evaluate(text=>{const ls=[...document.querySelectorAll('.editor-instance .view-lines .view-line')].filter(e=>e.textContent.replace(/ /g,' ').startsWith(text));if(ls.length!==1)return{error:`line ${text} matched ${ls.length}`};const sp=ls[0].querySelector('span');const b=sp.getBoundingClientRect();return{x:b.right+6,y:b.y+b.height/2};},text));if(q.error)throw Error(q.error);await c.clickAt(q.x,q.y);};
 // 빠른 입력(표 행처럼 긴 기록). 글자당 쉼 30~45ms, 실제로는 TYPE_MS. before는 typeKeys와 같다.
 c.typeFast=async(text,before)=>{await gate();await hlEnd('입력');let i=0;for(const ch of text){if(before)await before();await q1(()=>raw.keyboard.insertText(ch));await sleep([32,40,36,45][i++%4]);}};
 // 스크롤 영역을 부드럽게 굴린다(브라우저 smooth 스크롤). 화살표는 그 영역 안 빈 곳(at)으로 먼저 옮긴다.
 c.scrollBy=async(selector,dy,at)=>{if(at)await c.move(at.x,at.y);await hlEnd('굴리기');await q1(()=>raw.evaluate(({selector,dy})=>document.querySelector(selector).scrollBy({top:dy,behavior:'smooth'}),{selector,dy}));await sleep(900);};
 c.scrollTo=async(selector,top,at)=>{if(at)await c.move(at.x,at.y);await hlEnd('굴리기');await q1(()=>raw.evaluate(({selector,top})=>document.querySelector(selector).scrollTo({top,behavior:'smooth'}),{selector,top}));await sleep(900);};
 // 선택 상자: 대상을 가리킨 뒤 실행 시점에 값을 바꾸고 change를 보낸다(운영체제 목록 창은 녹화에 안 찍힌다).
 c.selectValue=async(selector,value)=>{await c.hoverSel(selector);await gate();await q1(()=>raw.evaluate(({selector,value})=>{const s=document.querySelector(selector);if(![...s.options].some(o=>o.value===value))throw Error('option '+value+' 없음');s.value=value;s.dispatchEvent(new Event('change',{bubbles:true}));},{selector,value}));await sleep(300);};
 c.waitFor=ctx.waitFor;
 return c;
}
