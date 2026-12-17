// VS Code 웹(serve-web) 녹화 제어기. 한 번 실행에 구간 모듈 하나를 녹화한다(기능 구간별 분할 촬영). run.sh rec · dry가 부른다.
// 브라우저: page.mjs가 녹화 브라우저(run.sh up이 띄운 헤드리스 Chromium)에 붙어 준 페이지. opts.pageIndex = 그 브라우저의 몇 번째 페이지인가(0 웹 VS Code, 1 랩 결과 화면), opts.page = 이미 가진 Playwright 페이지(draw_check.mjs의 흉내 화면).
// 녹화는 말 없는 녹화 하나다: 음성을 기다리지 않고 조작만 차례로 하며, 조작이 끝나 화면이 선 뒤 STAND(0.8초)만 쉬고 다음으로 간다(앞 선 자리 뒤에 조작이 없었으면 새로 서지 않는다).
//   말에 맞춘 쉼 · 멈춤은 합칠 때 맞추기(닻셈.py · 맞춤.py)가 아래 닻과 음성 길이 · 말 시각으로 다시 셈해 「맞춘 take」를 만든다. 그래서 녹화한 뒤 대본이 바뀌어도 조작 차례가 같으면 다시 찍지 않는다.
//   큐 글은 큐 파일(opts.cues 폴더 — 기본 촬영/vscode/의 *_큐.json)에서 id로 읽는다(없거나 두 파일에 다른 글로 있으면 멈춤). 음성이 없어도 녹화된다.
// ── 말 없는 take의 꼴(timing.json — 이 머리말이 정본이다. 맞추기 · 얹기 · measure.py · draw_check.mjs가 읽는다) ──
//   {silent: true, start, frames, actions, motions, pointerEnd, highlights, drawings, figures, anchors, textmap, duration, error, result}. 말 없는 take를 encode.py로 바로 굽지 않는다(맞추기를 거친다).
//   viewport = 이 구간을 찍은 화면 값({width, height, dsf | deviceScaleFactor} — config.json viewport, Neo4j Browser처럼 VP로 바꿔 찍으면 그 값. CSS px 칸들은 이 화면의 값이다 — 묶기가 config 값으로 옮긴다).
//   pointerEnd = 녹화가 끝날 때 표시 화살표가 서 있던 자리 {x, y}(CSS px) | null — 다음 구간이 그 자리에서 잇는다(run.sh). 화살표를 한 번도 움직이지 않은 구간(그림만 그리는 06-1 7장)은 motions가 비어 있어 이것만이 자리를 안다.
//   actions[] = {id, text, time(= cue_start의 rec), actionSentence?, actionStart, commit, actionEnd} — 말 길이(duration)가 없다(말이 없는 take).
//   anchors[] = {kind, cue, rec(녹화 시각 ms, 첫 프레임부터), …} 녹화 시각 차례(같은 rec는 적은 차례). 맞추기는 닻 앞에서 멈춰 늘린다(seg_end만 그 뒤에 더한다). kind와 더 붙는 칸:
//     settled {map, rest?, pass?, still?, busy?} — 조작 뒤 화면이 섬(멈춰 늘릴 수 있는 자리): 마지막 프레임 뒤 QUIET(150ms) 새 프레임이 없을 때, QUIET_MAX(1초)까지만 기다리고 그래도 움직이면 still: false.
//       그 뒤 페이지 GC를 미리 돌리고 페이지가 매끄럽게 그리는지 SMOOTH_MAX(3초)까지 보며, 끝내 바쁘면 busy: true(다음 이동이 끊겨 찍힐 수 있는 자리).
//       녹화는 이 뒤 STAND를 쉬고 다음 조작을 한다. map = 그때의 글 지도 파일, rest = 그 자리에서 다음 말 전에 쉴 ms(녹화는 자지 않음 — afterResult 2000 · F5 앞뒤 300 · 600 · 07 pause(ms) ·
//       ran의 after · hold 뒤 2000), pass = 답 굴리기의 몇째 멈춤.
//     cue_start {gap, lead?, overlap?, async?, after_speech?} — 큐 시작(앞 settled 뒤 STAND). gap = 큐 사이 쉼(기본 1300 — 말을 max(앞 말 끝, 앞 조작 끝) + gap에 시작, overlap이면 앞 조작 끝은 안 봄),
//       lead = 구간 첫 큐 앞 쉼(01이 아닌 구간 1900 = segment 2300 − tail 400 — segs/lab-common.mjs PAUSE). after_speech = 앞 말 끝에서는 이만큼 띄운다(gap과 따로 — 06-2 「기다리는 동안(늘)」 말은
//       gap 0 · after_speech 1300: 보낸 조작이 끝나면 바로, 앞 말 끝 + 1.3초보다는 늦게 — segs/wo-common.mjs waitSay).
//     first_op {at?, point_char, commit_char, pointFrac?, commitFrac?, pointDelay, commitLead} — 큐의 첫 조작(rec = cue_start와 같다). 가리킴 = 말 시각(point_char) + pointDelay(250),
//       실행 = 말 시각(commit_char) − commitLead(250). 글자 자리는 큐 text 기준(at이 있으면 at 앞 글자 · at 끝, 없으면 plan()의 조작 동사 문장 머리 · 끝). 모듈이 비율을 직접 준 큐만 pointFrac · commitFrac.
//     commit {commit_char, lead, phrase?, first_op?, commitFrac?, why?} — 큐 · 구절이 정한 실행(누름 · 엔터 · 보냄 — ui.mjs gate, 실행 앞 0.4초는 화살표가 멈춰 있다). 실행 = 말 시각(commit_char) − lead.
//       쓰면서 말하기의 보냄은 commit_char = 큐 글 끝(말 끝 250ms 전).
//     phrase {phrase, point_char, commit_char} — atPhrase 자리(앞 settled 뒤 STAND, 조작은 그 자리에서 바로 함). 가리킴 = 말 시각(point_char) + 250. between(06-1)은 {phrase: null, point_char}.
//     piece {phrase, n, text, rec, rec_end} — askAlong 글 조각 n(1부터)의 쓰기 시작 · 끝(그 앞에 같은 구절의 phrase가 있다).
//     submit {text} — Codex에 부탁 보냄(보낼 때마다, rec = 보낸 때).
//     wait_start {lines, since, term?} — 답이 늦을 때만 하는 기다림 말 후보(녹화는 말하지 않는다 — 넣을지는 맞추기가 정한다). since = 기다림을 세는 처음(보낸 때 · 명령 친 때, 앞 take에서 보냈으면 음수).
//       07 hold의 터미널 기다림은 term.
//     answer_done {seen, since, ms, term?} — 답 끝. rec = 기록(rollout)의 task_complete 때, seen = 녹화가 알아챈 때, ms = 보낸 뒤 걸린 때. 터미널 기다림이면 term과 rec = 알아챈 때.
//     answer_pass {rec_end, steps} — 답이 다 선 뒤 대화 칸을 맨 위로 올렸다가 보이는 칸의 70%씩 맨 아래까지 한 번 굴림(멈출 때마다 settled {pass: n}과 글 지도), 끝나면 처음 자리로 되돌림.
//       답이 한 화면이면 steps 0(segs/lab-common.mjs answerPass).
//     speech_end — 그 큐의 말이 끝난 뒤에 하는 조작 앞(speechEnd · 07 steps의 END · 구간 끝).
//     seg_end {tail, always, still?} — 구간 끝(rec = 앞 화면이 선 때 — 맞추기가 남은 말만큼 이 화면을 멈춰 늘리므로 SEG_STAND까지 화면이 서기를 기다린다. Codex가 일하는 중에 끝나는 구간도 잠깐씩 선다.
//       그래도 서지 않으면 still: false — measure.py가 짚고 맞추기는 이 자리에서 멈춘다). result.cut이 있으면 그 값 = 이 rec. 맞추기는 이 자리 뒤에 tail(400)만큼 더 보인 뒤를 끝으로 한다 — always: true(06-1 seam · 단계조작 끝맺기 — 단계 실행기 · 06-2 · 07 구간 틀)는 늘,
//       always: false(모듈이 끝을 적지 않은 구간 — 아래 run())는 말이 조작보다 늦게 끝났을 때만. 걷는 그림은 이 뒤에 기록된다(화면에 없으므로 자른 뒤).
//   그림 층(highlights · drawings · figures): 녹화는 강조 · 펜 그림 · 글상자 · 그림 한 장(06-1 9장 결과 화면 그림)을 화면에 그리지 않고(층을 visibility:hidden으로 두어 대상 재기 · 시작 · 끝 규칙은
//     그대로 돈다) 기록마다 hidden: true를 달고 다시 그릴 값을 모두 남긴다 — 강조 {cue, shape, rects(CSS px), phrase?, start, end, endBy, faint?}, 펜 {cue, time, pen, op, ids, keep?}과 그 정의 전체
//     figures {id: def}(한 번), 글상자 {cue, time, note(줄 수), lines, title?, at?}, 그림 한 장 {cue, time, image, op: show | hide, file(take 폴더 기준 png), box(CSS px)}.
//     화살표(마우스)는 실제 조작이라 화면에 있다. 다시 그리는 법은 draw.mjs 머리말(replayOps). 리허설(run.sh dry)은 화면에 그린다.
//   textmap [{rec, file, pass?}] — 화면이 설 때마다(settled)와 답 굴리기 동안 <take>/글지도/NNNN.json = {rec, pass?, items: [{text, box: [x, y, w, h], where, line?, …}]}.
//     box는 프레임 px(CSS px × 1920 / innerWidth — draw.mjs와 같은 비율)이고 글자가 차지한 자리를 그 글을 가리는 조상(굴리는 칸 · 프레임 · 편집기 미니맵)으로 자른 것(잘렸으면 clipped: true).
//     where = editor(line = 파일 줄 번호) · terminal(sticky) · explorer(level) · tab(active) · codex(tag — 웹뷰 안까지, codexBoxes와 같은 길) · result(tag) · other. 재는 쪽은 page.mjs p.textMap().
// 출력: <work>/<name>/frames/*.jpg · timing.json(위 꼴) · 글지도/ · 그림/(그림 한 장의 png) · end-state.json(URL·클릭) · end-text.txt(끝 화면 글 — 바깥 문서와 Codex 웹뷰)
// 화면 위 그림 층(강조 · 펜 그림 · 글상자, draw.mjs): 녹화는 그리지 않고(hidden) 다시 그릴 값만 남긴다. 구간마다 빈 층에서 시작하고(ctx.draw), 남은 강조는 구간 끝에 지운다.
// 구간 모듈이 끝났는데 펜 그림이나 글상자가 떠 있으면 멈춘다(다음 구간은 빈 층에서 시작해 이음새에서 그림이 튄다) — 리허설도 같다.
const fs=await import('node:fs/promises');
const HERE=decodeURIComponent(new URL('.',import.meta.url).pathname).replace(/^\/([A-Za-z]:)/,'$1');
const CFG=JSON.parse(await fs.readFile(HERE+'config.json','utf8'));
const abs=r=>new URL(r,'file:///'+HERE).pathname.replace(/^\/([A-Za-z]:)/,'$1').replace(/\/$/,'');
const WORK=decodeURIComponent(abs(CFG.work)),AUDIO=decodeURIComponent(abs(CFG.audio)),CUES=decodeURIComponent(abs('..'));
const {openPage,wrap,folderUrl,NAV,tildes}=await import(new URL('page.mjs',import.meta.url).href);
// 페이지와 화면 값. 화면 값은 config.json viewport(CSS 크기 × 배율)이고, VS Code 밖 화면을 다른 크기로 찍을 때만 opts.viewport({width,height,dsf})로 바꾼다.
// 녹화 브라우저에는 웹 VS Code와 지금 편이 쓰는 둘째 페이지 하나까지만 둔다 — 시험 때 연 페이지가 닫히지 않고 남아 돌면 이동 중 프레임이 끊기고(07 녹화 때 여덟 페이지),
// 페이지 차례가 바뀌어 둘째 페이지가 엉뚱한 페이지로 잡힐 수 있다. 넘으면 주소를 대며 멈춘다(편 되돌리기 resetLab이 웹 VS Code 말고 모두 닫는다).
const pageOf=async opts=>{
 if(opts.page)return{p:await wrap(opts.page),close:async()=>{}};
 const r=await openPage(opts.pageIndex??0),all=r.p.context().pages();
 if(all.length>2){const urls=all.map(q=>q.url().replace(/tkn=[^&]+/,'tkn=REDACTED').slice(0,90));await r.close();throw Error(`녹화 브라우저의 페이지가 ${all.length}개 — 웹 VS Code와 지금 쓰는 둘째 페이지만 둔다(쓰지 않는 페이지를 닫거나 그 편의 되돌리기를 다시 한다): ${urls.join(' · ')} (촬영도구/ctrl.mjs)`);}
 return r;
};
const metrics=(p,opts)=>{const v=opts.viewport||CFG.viewport;return p.cdp('Emulation.setDeviceMetricsOverride',{width:v.width,height:v.height,deviceScaleFactor:v.deviceScaleFactor??v.dsf??1,mobile:false});};
// 화면이 선 뒤 쉼(ms): 그 동안의 프레임이 맞추기의 「멈춰 늘릴 화면」이 된다. QUIET = 마지막 프레임 뒤 이만큼 새 프레임이 없으면 섰다고 본다(커서 깜빡임은 약 0.5초마다 한 장), QUIET_MAX까지만 기다린다(still: false로 남김).
const STAND=800,QUIET=150,QUIET_MAX=1000,SMOOTH_MAX=3000;
// 구간 끝 닻 앞에서 화면이 서기를 기다리는 한도(ms) — 구간이 Codex가 일하는 중에 끝나면(06-2 wo-04d · wo-06d: 보내고 답 전에 끝남) 「Thinking」 · 흐르는 답이 움직여 QUIET_MAX 안에 서지 않을 수 있다.
// 그런 화면도 몇 초 안에 잠깐씩 선다(옛 take r1201d-wo04d: 보낸 뒤 26초에 150ms 넘게 빈 틈 20번, wo06d: 117초에 188번).
const SEG_STAND=20000;

// 큐 글: 큐 파일 폴더의 *_큐.json(꼴 {voice_id, model_id, cues: [{id, segment, text}]})에서 id로 찾는다. 없거나 두 파일에 다른 글로 있으면 멈춘다.
const cueIndex=new Map();
async function cueText(dir,id){
 if(!cueIndex.has(dir)){const m=new Map();
  for(const f of (await fs.readdir(dir)).filter(f=>f.endsWith('_큐.json')))for(const q of JSON.parse(await fs.readFile(dir+'/'+f,'utf8')).cues??[]){const o=m.get(q.id);m.set(q.id,o?{...o,also:[...(o.also??[]),{text:q.text,file:f}]}:{text:q.text,file:f});}
  cueIndex.set(dir,m);}
 const q=cueIndex.get(dir).get(id);
 if(!q)throw Error(`큐 파일(${dir}/*_큐.json)에 없는 큐: ${id} — 대본에서 큐만들기.py로 큐 파일을 다시 만든다 (촬영도구/ctrl.mjs)`);
 if(q.also?.some(x=>x.text!==q.text))throw Error(`큐 ${id}가 큐 파일 여럿에 다른 글로 있음: ${[q.file,...q.also.map(x=>x.file)].join(' · ')} (촬영도구/ctrl.mjs)`);
 return q;
}

function jpegSize(b){let i=2;while(i<b.length){if(b[i]!==255){i++;continue;}const marker=b[i+1];i+=2;if(marker===216||marker===217)continue;const len=b.readUInt16BE(i);if([192,193,194].includes(marker))return {width:b.readUInt16BE(i+5),height:b.readUInt16BE(i+3)};i+=len;}throw Error('JPEG dimensions missing');}
const ACT=/(누르|눌러|누를|클릭|선택|입력|적을|적어|적겠|닫는|닫을|열겠|엔터|가져가)/;
// 큐의 첫 조작 자리(글자 자리): at 구절이 있으면 그 구절(가리킴은 구절 바로 앞 글자, 실행은 구절 끝), 없으면 조작 동사가 있는 마지막 문장(가리킴은 그 문장 머리, 실행은 그 문장 끝).
// 합칠 때 이 글자 자리의 말 시각 + pointDelay에 가리키고, 말 시각 − commitLead에 실행한다(맞추기가 셈한다).
function plan(c,at){
 if(at!=null){const i=c.text.indexOf(at);if(i<0)throw Error(`${c.id}: at 구절 없음 — ${at}`);return {point_char:Math.max(0,i-1),commit_char:i+at.length,sentence:at};}
 const s=c.text.split(/(?<=[.?!])\s+/);const total=c.text.length;let p=0;const spans=s.map(x=>{const a=p;p+=x.length+1;return{a,b:Math.min(total,p-1),x};});
 const k=[...spans].reverse().find(x=>ACT.test(x.x))||spans.at(-1);
 return {point_char:k.a,commit_char:k.b,sentence:k.x};
}

// 리허설(run.sh dry): 녹화 · 프레임 저장 없이 구간 모듈의 조작을 녹화와 같은 화면 크기로 실제로 해 본다(그림 층은 화면에 그린다 — DRY_SHOTS=1의 그림으로 본다).
// 구간 모듈은 ctx.report에 조작마다 검사 결과(fail 포함)를 남긴다(segs/map-common.mjs). 결과 = <work>/<name>/dry.json.
// 첫 실패 조작에서 멈추는 오류(대상 없음 · 화면 밖 · 화면 크기 다름)와 기준을 넘은 값(fail)을 모두 실패로 돌려준다.
async function dryRun(opts,audio,out){
 await fs.mkdir(out,{recursive:true});
 const {p,close}=await pageOf(opts);await metrics(p,opts);await tildes(p);
 let queue=Promise.resolve();const serial=fn=>{const r=queue.then(fn);queue=r.catch(()=>{});return r;};
 const sleep=ms=>new Promise(r=>setTimeout(r,ms));const report=[];let error=null,result=null;
 const {drawLayer}=await import('file:///'+HERE+'draw.mjs?'+Date.now());const t0=Date.now();
 const cues=opts.cues||CUES;
 const ctx={p,serial,sleep,fs,out,audio,rehearsal:true,silent:false,report,commitAt:0,prev:null,recordMotion:()=>{},begin:async()=>{},
  cueText:id=>cueText(cues,id),
  waitFor:async(fn,timeout=12000)=>{const a=Date.now();while(!(await serial(()=>p.evaluate(fn)))){if(Date.now()-a>timeout)throw Error('Expected page state did not appear');await sleep(100);}},
  say:async(id,fn)=>{ctx.cueId=id;await ctx.snap?.('큐');if(fn){ctx.commitAt=0;await fn();}}};
 // DRY_SHOTS=1: 큐가 시작할 때 · 강조 · 펜 그림 · 글상자를 그릴 때 · 부탁 글을 다 써 넣었을 때(단계실행.mjs — 지우기 전) · 구간 끝에 그 화면을 <리허설 폴더>/shots/<차례>-<큐>-<무엇>.jpg로 남긴다.
 //   리허설에는 프레임이 없어, 짚은 자리가 맞는지 이 그림으로 본다. 녹화 전에 대본을 다듬을 때는 큐마다의 화면 재료로도 쓴다(일하는방식 2 — 「대본을 짤때 리허설할때 캡처해서」).
 let shots=0;const snap=process.env.DRY_SHOTS==='1'?async what=>{await fs.mkdir(out+'/shots',{recursive:true});await sleep(250);await serial(()=>p.screenshot({path:out+'/shots/'+String(++shots).padStart(3,'0')+'-'+(ctx.cueId??'큐밖')+'-'+what+'.jpg',type:'jpeg',quality:80,scale:'css'}));}:null;
 ctx.snap=snap;ctx.draw=drawLayer({p,serial,sleep,clock:()=>Date.now()-t0,cue:()=>ctx.cueId,snap});await ctx.draw.reset();
 // 녹화와 같은 조건: screencast를 돌려 프레임은 받는 즉시 ACK만 한다(저장 없음). screencast 없이 두면 도중에 화면 크기 설정이 풀렸다(리허설 d05-8, CSS 1280 → 864).
 // 프레임은 직렬 큐를 거치지 않고 꺼내 ACK한다(아래 run()의 capture와 같은 까닭).
 let live=true;await serial(()=>p.cdp('Page.startScreencast',{format:'jpeg',quality:30,maxWidth:640,maxHeight:360,everyNthFrame:1}));
 const pump=(async()=>{while(live){for(const e of await p.events())if(e.method==='Page.screencastFrame')p.cdp('Page.screencastFrameAck',{sessionId:e.params.sessionId}).catch(()=>{});await sleep(30);}})().catch(()=>{});
 try{const mod=await import((opts.moduleUrl||'file:///'+HERE+'segs/'+opts.module)+'?'+Date.now());result=await mod.default(ctx);
  await snap?.('끝');
  const left=ctx.draw.left();if(left.length)throw Error('구간 끝에 '+left.join(' · ')+'이 떠 있음 — 구간 안에서 걷는다(hide · note(null))');
 }catch(e){error=String(e?.stack||e).slice(0,800);}
 await ctx.draw.reset().catch(()=>{});   // 리허설이 그린 것을 화면에 남기지 않는다
 live=false;await pump;await p.cdp('Page.stopScreencast');await close();
 const fails=report.filter(r=>r.fail);const num=(k,op)=>{const v=report.filter(r=>(!op||r.op===op)&&typeof r[k]==='number').map(r=>r[k]);return v.length?[Math.min(...v),Math.max(...v)]:null;};
 const sum={dry:true,ok:!error&&!fails.length,error,cues:[...new Set(report.map(r=>r.cue))].length,ops:report.length,
  found_inview:report.filter(r=>r.target).length,scrolled:report.filter(r=>r.scrolled).length,overlap_chars:num('overlap','point'),type_ms:num('ms','type'),wait_ms:num('ms','wait'),
  highlights:ctx.draw.marks.length,drawings:ctx.draw.log.length,
  failures:fails.map(r=>({cue:r.cue,op:r.op,why:r.why})),view:result?.view??null};
 await fs.writeFile(out+'/dry.json',JSON.stringify({...sum,report},null,2));
 return sum;
}

// opts: {name, module(segs/ 기준 파일명), pointer:{x,y}|null(앞 구간 끝 포인터), cues(큐 파일 폴더 — 없으면 촬영/vscode/), work, prev, resumeUrl, pageIndex | page, viewport}
export async function run(opts){
 const work=opts.work||WORK,audio=opts.audio||AUDIO,cues=opts.cues||CUES;
 const out=work+'/'+opts.name;
 if(opts.dry)return dryRun(opts,audio,out);
 await fs.mkdir(out+'/frames',{recursive:true});
 if((await fs.readdir(out+'/frames')).length)throw Error('Output folder already has frames: '+out);
 const {p,close}=await pageOf(opts);await metrics(p,opts);await tildes(p);
 let queue=Promise.resolve();const serial=fn=>{const r=queue.then(fn);queue=r.catch(()=>{});return r;};
 const sleep=ms=>new Promise(r=>setTimeout(r,ms));
 let recording=false,done=false,error=null,writeQueue=Promise.resolve(),bufferBytes=0,start=null,lastFrameAt=0;const frames=[],actions=[],motions=[],anchors=[],textmap=[];
 // 받은 프레임은 직렬 큐를 거치지 않고 꺼내 곧바로 ACK한다. 조작(마우스 · evaluate)은 페이지 본 스레드가 바쁘면 그동안 큐를 쥐고 기다리는데, ACK가 그 뒤에 줄 서면
 // 브라우저가 새 프레임을 멈추고, 화살표 애니메이션은 그동안에도 가서 프레임이 다시 올 때 화살표가 멀리 가 있다(r1208-wd-01 · wd-02a: 프레임 둘이 0.57 · 0.68초 늦게 꺼내지고
 // 그 뒤 생성 공백이 같은 길이 — 자가시험 draw_check.mjs ③이 이 꼴을 잰다).
 const capture=(async()=>{while(!done){
  const evs=await p.events();
  for(const e of evs)if(e.method==='Page.screencastFrame'){
   p.cdp('Page.screencastFrameAck',{sessionId:e.params.sessionId}).catch(x=>{error=String(x);});
   lastFrameAt=Date.now();
   if(!recording)continue;const b=Buffer.from(e.params.data,'base64');const d=jpegSize(b);
   if(d.width!==1920||d.height!==1080){if(start===null)continue;throw Error('Capture dimensions '+JSON.stringify(d));}
   if(start===null)start=Date.now();
   const f={file:'frames/'+String(frames.length).padStart(6,'0')+'.jpg',time:Date.now()-start,sourceTimestamp:e.params.metadata.timestamp};frames.push(f);bufferBytes+=b.length;
   if(bufferBytes>64*1024*1024)throw Error('Capture disk queue exceeded 64MiB');
   writeQueue=writeQueue.then(async()=>{await fs.writeFile(out+'/'+f.file,b);await fs.appendFile(out+'/frames.jsonl',JSON.stringify(f)+'\n');bufferBytes-=b.length;});
  }
  await sleep(8);
 }})().catch(e=>{error=String(e);done=true;});
 let actionFree=0,pending=null,lastStand=-1;
 let result=null,draw=null;
 const ctx={p,serial,sleep,fs,out,audio,silent:true,
  recordMotion:m=>motions.push({...m,start:m.start-start,end:m.end-start}),
  waitFor:async(fn,timeout=12000)=>{const a=Date.now();while(!(await serial(()=>p.evaluate(fn)))){if(Date.now()-a>timeout)throw Error('Expected page state did not appear');await sleep(100);}},
  begin:async()=>{await serial(()=>p.evaluate(()=>{window.__ptrStat={held:0,heldAfterFinish:0,applied:0};}));recording=true;await serial(()=>p.cdp('Page.startScreencast',{format:'jpeg',quality:85,maxWidth:1920,maxHeight:1080,everyNthFrame:1}));const t=Date.now();while(!frames.length){if(error)throw Error(error);if(Date.now()-t>12000)throw Error('Initial recording frame missing');await sleep(30);}await fs.writeFile(out+'/recording-start.json',JSON.stringify({start,url:p.url().replace(/tkn=[^&]+/,'tkn=REDACTED')}));actionFree=Date.now();},
  cueText:id=>cueText(cues,id),
 };
 // 녹화 시각(ms, 첫 프레임부터). 벽시계 ms를 주면 그 때의 녹화 시각.
 ctx.rec=(ms=Date.now())=>{if(start===null)throw Error('녹화가 시작되기 전에 녹화 시각을 물음 — c.begin() 뒤에 부른다 (촬영도구/ctrl.mjs)');return ms-start;};
 // 닻 하나: {kind, cue, rec, …}. extra.rec를 주면 그 시각으로 적는다(글 조각의 쓰기 시작처럼 지난 때).
 ctx.anchor=(kind,extra={})=>{const a={kind,cue:ctx.cueId??null,rec:ctx.rec(),...extra};anchors.push(a);return a;};
 // 보이는 글 지도 하나를 <take>/글지도/NNNN.json에 남긴다(꼴은 머리말 textmap)
 let maps=0;
 ctx.textMap=async(extra={})=>{const rec=ctx.rec(),items=await serial(()=>p.textMap());const file='글지도/'+String(++maps).padStart(4,'0')+'.json';
  await fs.mkdir(out+'/글지도',{recursive:true});await fs.writeFile(out+'/'+file,JSON.stringify({rec,...extra,items}));textmap.push({rec,file,...extra});return file;};
 // 화면이 섬: 마지막 프레임 뒤 QUIET ms 새 프레임이 없을 때까지(QUIET_MAX까지만) 기다려 닻 settled와 글 지도를 남기고, 그때부터 STAND ms를 쉰다. 돌려주는 값 = 그 닻(map = 그때의 글 지도 파일).
 // extra.rest = 그 자리에서 다음 말 전에 쉴 ms(녹화 때는 자지 않고 합칠 때 쉰다 — 조작 결과가 뜬 뒤 2초 같은 영상 V-14의 쉼). 방금 선 자리에서 다시 부르면 새로 서지 않고 rest만 더한다.
 // 녹화를 시작하기 전(c.begin() 앞 — 녹화 밖 상태 맞춤)에는 남길 때가 없으므로 아무것도 하지 않는다.
 ctx.settle=async(extra={})=>{
  if(start===null)return null;
  if(Date.now()-lastStand<30){const last=anchors.findLast(a=>a.kind==='settled');if(last&&extra.rest)last.rest=Math.max(last.rest??0,extra.rest);if(last&&extra.pass!=null)Object.assign(last,{pass:extra.pass});return last;}
  const t0=Date.now();let still=true;
  while(Date.now()-lastFrameAt<QUIET){if(Date.now()-t0>QUIET_MAX){still=false;break;}await sleep(15);}
  const a=ctx.anchor('settled',{...extra,...(still?{}:{still:false})});
  a.map=await ctx.textMap(extra.pass!=null?{pass:extra.pass}:{});
  // 선 화면에서 페이지의 메모리 정리(GC)를 미리 한 번 돌린다. 자동 정리가 화살표 이동 중에 돌면 페이지가 그동안 프레임을 내지 않아 화살표가 튄다
  // (06-2 r1208n-wd-03a: 이동 중 580ms 동안 프레임이 없었고 프레임의 브라우저 시각도 같이 건너뜀 — 받는 쪽이 아니라 페이지가 멈춤, 한가할 때 정리 한 번 190ms).
  // 선 화면에서는 그동안 프레임이 오지 않아도 보이는 것이 같고, 정리가 STAND보다 길면 그만큼 선 화면이 늘 뿐이다(맞추기가 줄인다)
  await serial(()=>p.cdp('HeapProfiler.collectGarbage',{}));
  // 페이지가 바쁘면 프레임이 드문드문 와서 QUIET만으로는 「섰다」로 잘못 읽는다(07 r1208n-wn-01b: Browser를 연 직후 · Connect 직후 이동 중 프레임이 0.12~0.2초마다 하나).
  // 다음 조작 앞에 페이지가 매끄럽게 그리는지(그리기 간격 34ms 안이 6번 잇달아)를 SMOOTH_MAX까지 기다리고, 끝내 바쁘면 닻에 busy로 남긴다(measure.py의 이동 중 공백이 판정한다)
  if(!await serial(()=>p.evaluate(max=>new Promise(r=>{const t0=performance.now();let last=t0,ok=0;const f=n=>{ok=n-last<34?ok+1:0;last=n;if(ok>=6)r(true);else if(n-t0>max)r(false);else requestAnimationFrame(f);};requestAnimationFrame(f);}),SMOOTH_MAX)))a.busy=true;
  const w=start+a.rec+STAND-Date.now();if(w>0)await sleep(w);
  lastStand=Date.now();return a;
 };
 // 구간 끝 닻 바로 앞: 화면이 설 때까지(마지막 프레임 뒤 QUIET ms 새 프레임 없음) max ms까지 기다린다 — 그 자리를 맞추기가 멈춰 늘린다(seg_end는 늘 멈춤 자리). 돌려주는 값 = {still, waited}.
 // 녹화 전(c.begin() 앞)에는 기다리지 않는다. 구간 끝 닻은 lab-common segEnd와 아래 run()의 끝이 적는다.
 ctx.stand=async(max=SEG_STAND)=>{const t0=Date.now();if(start===null)return{still:true,waited:0};while(Date.now()-lastFrameAt<QUIET){if(Date.now()-t0>max)return{still:false,waited:Date.now()-t0};await sleep(15);}return{still:true,waited:Date.now()-t0};};
 // 큐 하나: 앞 조작이 끝나 화면이 선 뒤 STAND만 쉬고 시작한다(말을 기다리지 않는다). opt = {at, gap, lead, overlap, async, after_speech, pointFrac, commitFrac, pointDelay, commitLead} —
 // gap(큐 사이 쉼, 기본 1300ms = 영상 V-14) · lead(구간 첫 큐 앞 쉼) · after_speech(앞 말 끝에서 띄울 쉼) · at · pointDelay · commitLead는 그대로 닻에 남긴다(합칠 때 그 값으로 쉼과 조작 시점을 셈한다).
 async function cue(c,fn,opt={}){
  if(error)throw Error(error);
  if(!recording||start===null)throw Error('Cue '+c.id+' before recording began (call c.begin() first)');
  if(await fs.stat(work+'/STOP').then(()=>true).catch(()=>false))throw Error('Stop requested');
  if(!opt.overlap&&pending){await pending;pending=null;}
  if(!opt.overlap)await ctx.settle();
  const s=ctx.anchor('cue_start',{gap:opt.gap??1300,...(opt.lead?{lead:opt.lead}:{}),...(opt.overlap?{overlap:true}:{}),...(opt.async?{async:true}:{}),...(opt.after_speech!=null?{after_speech:opt.after_speech}:{})});
  const a={id:c.id,text:c.text,time:s.rec};actions.push(a);
  if(!fn){actionFree=Math.max(actionFree,Date.now());return;}
  const pl=plan(c,opt.at);
  const f={...(opt.at!=null?{at:opt.at}:{}),point_char:pl.point_char,commit_char:pl.commit_char,...(opt.pointFrac!=null?{pointFrac:opt.pointFrac}:{}),...(opt.commitFrac!=null?{commitFrac:opt.commitFrac}:{}),pointDelay:opt.pointDelay??250,commitLead:opt.commitLead??250};
  ctx.anchor('first_op',f);Object.assign(a,{actionSentence:pl.sentence});
  const go=(async()=>{ctx.commitAt=0;ctx.committed=null;ctx.commitMark={first_op:true,commit_char:f.commit_char,...(f.commitFrac!=null?{commitFrac:f.commitFrac}:{}),lead:f.commitLead};a.actionStart=ctx.rec();
   await fn();ctx.commitMark=null;a.commit=ctx.committed?ctx.rec(ctx.committed):null;a.actionEnd=ctx.rec();actionFree=Date.now();})();
  if(opt.async){pending=go;return;}
  await go;
 }
 try{
  // 앞 take가 남긴 화면 상태(구간 모듈이 돌려준 result). 녹화 밖에서 그 상태(굴린 자리 등)로 되돌릴 때 쓴다. 앞 take를 주었는데 기록이 없으면 멈춘다.
  ctx.prev=opts.prev?JSON.parse(await fs.readFile(work+'/'+opts.prev+'/timing.json','utf8').catch(()=>{throw Error('앞 take 기록 없음: '+work+'/'+opts.prev+'/timing.json (촬영도구/ctrl.mjs)');})).result:null;
  // 화면 위 그림 층: 앞 take가 남긴 것을 녹화 전에 지우고 빈 층에서 시작한다. 녹화는 그리지 않는다(hidden — draw.mjs 머리말).
  const {drawLayer}=await import('file:///'+HERE+'draw.mjs?'+Date.now());
  draw=ctx.draw=drawLayer({p,serial,sleep,clock:()=>Date.now()-start,cue:()=>ctx.cueId,hidden:true});await draw.reset();
  ctx.say=async(id,fn,opt={})=>{ctx.cueId=id;const q=await ctx.cueText(id);await cue({id,text:q.text},fn,opt);};
  // 이어 찍기: 페이지가 앞 구간이 끝난 주소가 아니면 녹화 전에 그 주소를 연다(화면에 남지 않음). 웹 VS Code 주소는 page.mjs folderUrl이 접속 토큰을 붙여 만든다.
  if(opts.resumeUrl&&!p.url().startsWith(opts.resumeUrl.split('?')[0])){const folder=new URL(opts.resumeUrl).searchParams.get('folder');
   if(folder){const u=await folderUrl(folder.replace(/^\//,''));await serial(()=>p.goto(u,NAV));await serial(()=>p.waitForSelector('.monaco-workbench',{state:'visible',timeout:60000}));await sleep(4000);}
   else await serial(()=>p.goto(opts.resumeUrl,{timeout:60000}));}
  // 이어 찍기: 앞 구간 끝 포인터 위치에 표시 · 실제 포인터를 둔다(녹화 전, 화면에 남지 않음).
  // 페이지를 새로 열었으면 화살표가 없으므로 ui.mjs의 설치 함수로 그 자리에 다시 그린다.
  if(opts.pointer){const q=opts.pointer;const {installPointerInPage}=await import('file:///'+HERE+'ui.mjs?'+Date.now());
   await serial(()=>p.evaluate(installPointerInPage,q));await serial(()=>p.evaluate(q=>{const e=document.getElementById('recording-pointer');if(window.__glide?.cancel)window.__glide.cancel();window.__glide=null;e.style.transform=`translate(${q.x}px,${q.y}px)`;},q));await serial(()=>p.mouse.move(q.x,q.y,{steps:1}));}
  const mod=await import((opts.moduleUrl||'file:///'+HERE+'segs/'+opts.module)+'?'+Date.now());
  result=await mod.default(ctx);
  if(pending)await pending;
  const left=draw.left();if(left.length)throw Error('구간 끝에 '+left.join(' · ')+'이 떠 있음 — 구간 안에서 걷는다(hide · note(null))');
  // 구간 끝: 모듈이 끝을 적지 않았으면(seam · 끝맺기 없이 끝나는 구간) 화면이 선 뒤 마지막 큐의 말 끝을 적고, 남은 강조를 지운 뒤 구간 끝을 적는다.
  // 합칠 때: 말이 조작보다 늦게 끝나면 말 끝에서 강조를 지우고 그 뒤 꼬리 400ms를 더 보인 뒤가 끝(tail · always: false), 말이 먼저 끝났으면 조작 끝이 끝이다.
  if(start!==null&&!anchors.some(a=>a.kind==='seg_end')){await ctx.settle();if(actions.length)ctx.anchor('speech_end',{cue:actions.at(-1).id});await draw.end('구간 끝');const st=await ctx.stand();ctx.anchor('seg_end',{tail:400,always:false,...(st.still?{}:{still:false})});}
  else await draw.end('구간 끝');
 }catch(e){error=String(e?.stack||e);}
 finally{
  if(draw)await draw.end(error?'녹화 끝':'구간 끝').catch(()=>{});   // 오류로 끝난 take의 강조도 끝 시각을 남긴다
  recording=false;done=true;await capture;const duration=start===null?0:Date.now()-start;await writeQueue;
  // 끝 상태를 읽지 못하면(페이지가 닫힘 등) 그 까닭을 녹화 오류로 남긴다
  const state={url:p.url().replace(/tkn=[^&]+/,'tkn=REDACTED'),clicks:[],pointer:null};let pointerEnd=null;
  try{await p.cdp('Page.stopScreencast');state.clicks=await p.evaluate(()=>window.__tutorialClicks||[]);state.pointer=await p.evaluate(()=>window.__ptrStat||null);
   pointerEnd=await p.evaluate(()=>{const e=document.getElementById('recording-pointer');if(!e)return null;const m=new DOMMatrix(getComputedStyle(e).transform);return {x:Math.round(m.m41*10)/10,y:Math.round(m.m42*10)/10};});await fs.writeFile(out+'/end-text.txt',await p.text());}
  catch(e){error??='끝 상태 읽기 실패: '+String(e?.message??e);}
  // 녹화 밖으로 숨긴 그림 층을 화면에서 걷는다(다음 실행 · 사람이 보는 화면에 숨은 층이 남지 않게)
  await serial(()=>p.evaluate(()=>document.getElementById('recording-draw')?.remove())).catch(e=>{error??='숨긴 그림 층 걷기 실패: '+String(e?.message??e);});
  await fs.writeFile(out+'/end-state.json',JSON.stringify(state,null,2));
  const ordered=anchors.map((a,i)=>[a,i]).sort((x,y)=>x[0].rec-y[0].rec||x[1]-y[1]).map(x=>x[0]);
  await fs.writeFile(out+'/timing.json',JSON.stringify({silent:true,start,viewport:opts.viewport||CFG.viewport,frames,actions,motions,pointerEnd,highlights:draw?.marks??[],drawings:draw?.log??[],figures:draw?.figures??{},anchors:ordered,textmap,duration,error,result},null,2));
  await close().catch(e=>{error??='녹화 브라우저에서 떨어지지 못함: '+String(e?.message??e);});
  return {duration,frames:frames.length,cues:actions.length,anchors:anchors.length,textmap:textmap.length,error,result,url:state.url};
 }
}
