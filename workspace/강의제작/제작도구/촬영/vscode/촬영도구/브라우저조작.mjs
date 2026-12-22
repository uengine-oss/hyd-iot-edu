// Neo4j Browser 조작 — 그래프 랩(07 · 실전반 07 덧붙임)의 단계표가 둘째 페이지(PAGE=1)에서 Neo4j Browser를 열고 쿼리를 넣어 돌리고 결과를 짚는다(단계실행.mjs가 부른다).
// 언제: 단계표 구간 머리 「- Browser 화면: 열기」와 단계 「Browser 연결」 · 「Browser 넣기」 · 「Browser 되부르기」 · 「Browser 고치기」 · 「Browser 실행」, 짚을 대상 「Browser 입력칸 | 실행 단추 | 결과 [「든 글」] | 그림」.
// 쓰는 법은 단계실행.mjs 머리말(표 낱말)과 vscode 촬영준비 길 6 「Neo4j Browser」. 선택자는 Neo4j Browser 5(neo4j:5.26-community 이미지의 Browser)의 것이고
//   Neo4j 녹화기(촬영/neo4j/record_graph_lesson.mjs · mark_targets.mjs)가 쓰는 것과 같다: 입력칸 [aria-label="Cypher Editor"](CodeMirror의 .cm-content 그 자체 — 2026-12-08 실측) · 실행 단추 [data-testid="run-button"] ·
//   결과 카드 [data-testid="frame"](맨 위가 방금 돌린 것) · 그 카드의 쿼리 줄 [data-testid="frame-command"] · 표 [role="table"] · 그림 [data-testid="nvl-c2d-canvas"].
// 넣기는 학생처럼 전부 고른 뒤(Ctrl+A) 그 위에 붙여 넣은 것과 같은 화면(insertText 한 번 — 한 글자씩 치지 않는다, 영상 V-14)으로 바꾼다. 이 판 Browser는 실행하면 입력칸을 비우므로
//   물을 값을 바꿔 다시 물을 때는 되부르기(빈 입력칸에서 위 화살표)로 방금 돌린 쿼리를 다시 부른 뒤 고친다(2026-12-08 실측).
// 이 판 Browser는 쿼리를 몇 번 돌리면 탭 기능 소개 투어(「New — Work in tabs」 1/3)를 입력칸 위에 띄우고 화면 전체를 막으로 덮는다. 투어는 Browser 주소(랩 DB 포트)마다
//   localStorage의 queryPinnedTabsTourShown으로만 기억하므로, 녹화 전에 Browser를 열 때 그 값을 미리 둔다(웹 VS Code의 확장 추천 알림을 끄는 것과 같은 까닭 — 녹화 중에 튀어나와 조작을 막는다).
//   다른 안내 창(.ndl-spotlight)이 떠 있으면 조작마다 그 글을 대며 멈춘다.
import fs from 'node:fs';

const ED = '[aria-label="Cypher Editor"]', RUN = '[data-testid="run-button"]', FRAME = '[data-testid="frame"]';
const fail = (ctx, why) => { throw Error((ctx.cueId ?? '') + ': ' + why + ' (촬영도구/브라우저조작.mjs)'); };

// 랩 폴더의 연결 파일(.lab_connection.json — 랩 app/utils/db.py가 쓴다)에서 Browser 주소(connectURL이 붙은 것)를 읽는다
export function Browser주소(labDir) {
 const f = labDir + '/.lab_connection.json';
 if (!fs.existsSync(f)) throw Error('랩 DB 연결 파일이 없음 — 랩 DB를 먼저 켠다(python run.py db): ' + f + ' (촬영도구/브라우저조작.mjs)');
 const s = JSON.parse(fs.readFileSync(f, 'utf8'));
 if (!/^http:\/\/127\.0\.0\.1:\d+\/browser\//.test(s.browser ?? '')) throw Error('연결 파일의 browser 주소 꼴이 다름: ' + s.browser + ' (촬영도구/브라우저조작.mjs)');
 return s.browser;
}
export const Browser페이지 = url => /^http:\/\/127\.0\.0\.1:\d+\/browser\//.test(url ?? '');

// 녹화 전(조작 기록 밖): 둘째 페이지를 Browser 주소로 새로 연다 — 학생이 python run.py db를 처음 쳤을 때 뜨는 연결 창(Connect 단추가 보이는 화면)까지.
export async function Browser열기(c, ctx, labDir, again = false) {
 const url = Browser주소(labDir);
 if (again) {   // 「- Browser 화면: 이어서」 — 저장소를 비우지 않아 연결과 지난 결과 카드가 남는다(학생이 열어 둔 탭으로 돌아온 화면)
  await c.serial(() => ctx.p.goto(url));
  for (let n = 0; ; n++) {
   const v = await c.serial(() => ctx.p.evaluate(ed => ({ed: [...document.querySelectorAll(ed)].some(e => e.getBoundingClientRect().height > 0), connect: [...document.querySelectorAll('button')].some(e => e.textContent.trim() === 'Connect' && e.getBoundingClientRect().width > 0)}), ED));
   if (v.ed && !v.connect) break;
   if (n > 100) fail(ctx, v.connect ? '이어서 연 Browser가 연결 창에서 섬 — 앞 구간의 연결이 이 주소에 남아 있지 않음' : '이어서 연 Browser에 입력칸이 뜨지 않음 — ' + url);
   await ctx.sleep(150);
  }
  await 데이터베이스선택(c, ctx); await ctx.sleep(600); return;
 }
 // 학생이 처음 여는 화면(연결 창)에서 시작한다 — 같은 랩 DB 주소로 앞서 연 Browser는 연결과 지난 결과 카드를 그 주소의 저장소에 기억해, 다시 열면 연결 창 없이 곧바로 붙었다(07 r1208n-wn-01b2)
 // 쿠키는 지우지 않는다 — 쿠키는 포트를 가리지 않고 호스트(127.0.0.1)에 묶여, 「all」로 지우면 웹 VS Code(같은 호스트 다른 포트)의 접속 쿠키 vscode-tkn까지 지워졌다.
 //   그 뒤 같은 폴더를 새로 고치는 되돌리기(resetLab reload)가 「Forbidden: missing or invalid connection token」 화면에서 멈췄다(4회차 iu-07c 뒤 iu-reset, 2026-12-19). Browser의 연결 기억은 쿠키가 아니라 아래 저장소에 있다
 await c.serial(() => ctx.p.cdp('Storage.clearDataForOrigin', {origin: new URL(url).origin, storageTypes: 'local_storage,indexeddb,cache_storage,service_workers,file_systems,websql'}));
 await c.serial(() => ctx.p.goto(url));
 await c.serial(() => ctx.p.evaluate(() => localStorage.setItem('queryPinnedTabsTourShown', 'true')));   // 탭 기능 소개 투어를 띄우지 않는다(머리말)
 await c.serial(() => ctx.p.goto(url));
 for (let n = 0; ; n++) {
  const v = await c.serial(() => ctx.p.evaluate(() => { const b = [...document.querySelectorAll('button')].find(e => e.textContent.trim() === 'Connect' && e.getBoundingClientRect().width > 0); return {connect: !!b, sw: document.documentElement.scrollWidth, w: innerWidth}; }));
  if (v.connect) { if (v.sw > v.w + 1) fail(ctx, 'Browser 화면이 옆으로 넘침(' + v.sw + ' > ' + v.w + ')'); break; }
  if (n > 100) fail(ctx, 'Browser 연결 창(Connect 단추)이 뜨지 않음 — ' + url);
  await ctx.sleep(150);
 }
 await ctx.sleep(600);
}

// 페이지 안에서 실행: 짚을 대상 하나의 상자 · 글자 상자. s = {kind: '입력칸' | '실행 단추' | '연결 단추' | '결과' | '그림', has?}
//   결과 — 맨 위 결과 카드(방금 돌린 것). has가 있으면 그 카드 안에서 그 글을 품은 가장 작은 요소(표 칸 · 오류 글 · 쿼리 줄), 없으면 카드 전체.
export const Browser찾기 = s => {
 const norm = t => (t ?? '').replace(/ /g, ' ').replace(/\s+/g, ' ').trim();
 const vis = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.checkVisibility({checkVisibilityCSS: true}); };
 const box = e => { const b = e.getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; };
 let es = [];
 if (s.kind === '입력칸') es = [...document.querySelectorAll('[aria-label="Cypher Editor"]')].filter(vis);
 else if (s.kind === '실행 단추') es = [...document.querySelectorAll('[data-testid="run-button"]')].filter(vis);
 else if (s.kind === '연결 단추') es = [...document.querySelectorAll('button')].filter(e => vis(e) && norm(e.textContent) === 'Connect');
 else if (s.kind === '결과' || s.kind === '그림') {
  const top = [...document.querySelectorAll('[data-testid="frame"]')].filter(vis)[0];
  if (!top) return {n: 0, why: '결과 카드가 없음'};
  if (s.kind === '그림') es = [...top.querySelectorAll('[data-testid="nvl-c2d-canvas"]')].filter(vis);
  else if (s.has == null) es = [top];
  else { const want = norm(s.has); es = [...top.querySelectorAll('*')].filter(e => vis(e) && !e.closest('[data-testid="frame-command"]') && norm(e.textContent).includes(want) && ![...e.children].some(k => norm(k.textContent).includes(want)));
   if (es.length > 1) { const ex = es.filter(e => norm(e.textContent).replace(/^"(.*)"$/, '$1') === want); if (ex.length === 1) es = ex; } }   // 든 글이 여러 칸에 있으면 글이 꼭 맞는 칸 하나 — 표는 글 값을 따옴표로 감싸 보인다(VS3 iu-02c — 절 칸 「"HM-8.6 회복 판정"」과 그 말이 든 단계 글)   // 결과 쪽에서만 — 카드 머리의 쿼리 줄은 빼고(4회차 VS3 리허설 iu-02c — RETURN의 별칭 「근거_문장」이 쿼리 줄과 표 머리에 둘)
 }
 if (es.length !== 1) return {n: es.length};
 const e = es[0], g = document.createRange(); g.selectNodeContents(e);
 const rects = [...g.getClientRects()].filter(q => q.width > 0 && q.height > 0).map(q => [q.x, q.y, q.width, q.height]);
 return {n: 1, box: box(e), rects: rects.length ? rects : [box(e)], vh: innerHeight};
};
const 지금 = (c, ctx, s) => c.serial(() => ctx.p.evaluate(Browser찾기, s));
// 안내 창(투어 · spotlight)이 떠 있으면 그 막이 입력칸 · 단추를 덮어 누르기 · 끌기가 엉뚱하게 빗나가므로 먼저 멈춘다
async function 안내창없음(c, ctx) {
 const t = await c.serial(() => ctx.p.evaluate(() => [...document.querySelectorAll('.ndl-spotlight')].filter(e => e.getBoundingClientRect().width > 0).map(e => e.innerText.replace(/\s+/g, ' ').trim().slice(0, 80))));
 if (t.length) fail(ctx, 'Browser에 안내 창이 떠 있음(「' + t.join(' / ') + '」) — 그 안내를 기억하는 localStorage 값을 Browser열기에 더한다');
}
async function 하나(c, ctx, s) {
 await 안내창없음(c, ctx);
 const r = await 지금(c, ctx, s);
 if (r.n !== 1) fail(ctx, 'Browser 화면에 보이는 「' + s.kind + (s.has ? ' ' + s.has : '') + '」이 ' + r.n + '개' + (r.why ? '(' + r.why + ')' : ''));
 const [x, y, w, h] = r.box;
 if (y < 0 || y + h > r.vh) fail(ctx, 'Browser 「' + s.kind + (s.has ? ' ' + s.has : '') + '」이 화면 밖(위 ' + Math.round(y) + ' · 높이 ' + Math.round(h) + ')');
 return {...r, x: x + w / 2, y: y + h / 2};
}

// 짚기: 테두리 · 동그라미는 요소 상자, 띠 · 밑줄은 글자 상자. o = {keep, point}(단계실행.mjs 짚기 모양)
export async function Browser짚기(c, ctx, s, shape, o = {}) {
 const r = await 하나(c, ctx, s), boxy = shape === 'box' || shape === 'circle';
 await c.emph(boxy ? {box: r.box} : {rects: r.rects}, {shape, ...(o.keep ? {keep: true} : {}), ...(o.point === false ? {point: false} : {})});
}

// Connect 단추를 눌러 연결한다(주소 · 사용자는 학생 화면과 같이 그대로 — 랩 DB는 암호가 없다). 연결 표시가 서고 연결 창이 사라질 때까지.
export async function Browser연결(c, ctx) {
 const b = await 하나(c, ctx, {kind: '연결 단추'});
 await c.clickAt(b.x, b.y);
 for (let n = 0; ; n++) {
  const ok = await c.serial(() => ctx.p.evaluate(() => !!document.querySelector('[data-testid="connection-status-indicator-success"]') && ![...document.querySelectorAll('button')].some(e => e.textContent.trim() === 'Connect' && e.getBoundingClientRect().width > 0)));
  if (ok) break;
  if (n > 150) fail(ctx, 'Connect를 눌러도 연결되지 않음');
  await ctx.sleep(100);
 }
 await 데이터베이스선택(c, ctx); await ctx.sleep(800);
}
// 연결 표시가 먼저 켜지고 데이터베이스는 조금 뒤 골라진다 — 그 사이에 실행한 쿼리는 「No active database」로 끝난다(5회차 리허설 2026-12-22). 위쪽 줄에 「Database: <이름>」이 서고 왼쪽 판이 노드 수를 읽을 때까지 기다린다
async function 데이터베이스선택(c, ctx) {
 for (let n = 0; ; n++) {
  const ok = await c.serial(() => ctx.p.evaluate(() => /Database:\s*neo4j/.test(document.body.innerText) && /Nodes \(\d/.test(document.body.innerText)));
  if (ok) return;
  if (n > 300) fail(ctx, '연결했는데 데이터베이스가 골라지지 않음(위쪽 줄 「Database: neo4j」 · 왼쪽 「Nodes (N)」)');
  await ctx.sleep(100);
 }
}

// 입력칸에 글을 넣는다: 입력칸을 누르고 Ctrl+A로 앞 글을 고른 뒤 붙여 넣은 것처럼 한 번에 넣고, 화살표는 입력칸 오른쪽 빈 곳으로 비킨다. 들어간 글이 넣은 글과 다르면 멈춘다.
const 입력글 = () => { const e = [...document.querySelectorAll('[aria-label="Cypher Editor"]')].find(e => e.getBoundingClientRect().height > 0); return (e?.querySelector('.cm-content')?.innerText ?? e?.innerText ?? '').replace(/ /g, ' '); };
const 한줄 = t => t.replace(/\s+/g, ' ').trim();
// 키 누르기 — ui.mjs c.key는 웹 VS Code의 입력 초점 자리(터미널 · 편집기 …)를 보고 막으므로, Browser 입력칸(CodeMirror)에서는 초점이 입력칸인지 여기서 보고 누른다
async function 누름(c, ctx, k) {
 await c.gate(); await c.clearEmph();
 if (!(await c.serial(() => ctx.p.evaluate(() => !!document.activeElement?.closest('[aria-label="Cypher Editor"]'))))) fail(ctx, 'Browser 입력칸에 초점이 없음 — 「' + k + '」를 누르지 않고 멈춤');
 await c.serial(() => ctx.p.keyboard.press(k)); await ctx.sleep(200);
}
export async function Browser넣기(c, ctx, text) {
 const e = await 하나(c, ctx, {kind: '입력칸'});
 await c.clickAt(e.box[0] + Math.min(e.box[2] * 0.5, 600), e.y);
 await 누름(c, ctx, 'Control+a');
 await c.serial(() => ctx.p.keyboard.insertText(text));
 const got = await c.serial(() => ctx.p.evaluate(입력글));
 if (한줄(got) !== 한줄(text)) fail(ctx, 'Browser 입력칸에 넣은 글이 다름 — 넣은 「' + 한줄(text).slice(0, 80) + '」 / 입력칸 「' + 한줄(got).slice(0, 80) + '」');
 // Escape는 누르지 않는다 — 붙여 넣은 글에는 자동 완성 창이 뜨지 않고, 실행 앞에 Escape를 누르면 이 판 Browser는 실행 뒤 입력칸을 비워 다음 「Browser 고치기」가 고칠 글을 잃는다(실측)
 await c.move(e.box[0] + e.box[2] - 40, e.box[1] + e.box[3] + 30);
}

// 입력칸 글 안의 old를 끌어 골라 neu로 바꿔 친다(물을 값을 바꿔 한 번 더 묻기). old는 입력칸 글에 한 번만 있어야 한다.
export async function Browser고치기(c, ctx, old, neu) {
 await 안내창없음(c, ctx);
 const r = await c.serial(() => ctx.p.evaluate(old => {
  const ed = [...document.querySelectorAll('[aria-label="Cypher Editor"]')].find(e => e.getBoundingClientRect().height > 0);
  if (!ed) return {why: '입력칸 없음'};
  const map = []; let flat = '';
  for (let w = document.createTreeWalker(ed, NodeFilter.SHOW_TEXT), n; (n = w.nextNode());) for (let i = 0; i < n.data.length; i++) { flat += n.data[i]; map.push([n, i]); }
  const at = flat.indexOf(old);
  if (at < 0 || flat.indexOf(old, at + 1) >= 0) return {why: '「' + old + '」이 입력칸 글에 ' + (at < 0 ? '없음' : '여러 번')};
  const g = document.createRange(), a = map[at], z = map[at + old.length - 1];
  g.setStart(a[0], a[1]); g.setEnd(a[0], a[1] + 1); const s = g.getBoundingClientRect();
  g.setStart(z[0], z[1]); g.setEnd(z[0], z[1] + 1); const e = g.getBoundingClientRect();
  return {x0: s.left + 1, x1: e.right - 1, y: s.top + s.height / 2};
 }, old));
 if (r.why) fail(ctx, 'Browser 고치기 — ' + r.why);
 await c.move(r.x0, r.y); await c.gate();
 await c.serial(async () => { await ctx.p.mouse.down(); });
 await c.move(r.x1, r.y);
 await c.serial(async () => { await ctx.p.mouse.up(); });
 await ctx.sleep(300);
 const chosen = await c.serial(() => ctx.p.evaluate(() => String(getSelection())));
 if (chosen !== old) fail(ctx, 'Browser 고치기 — 끌어 고른 글이 「' + old + '」이 아니라 「' + chosen + '」');
 await c.clearEmph();
 for (const ch of neu) { await c.serial(() => ctx.p.keyboard.insertText(ch)); await ctx.sleep(70); }
 const got = await c.serial(() => ctx.p.evaluate(입력글));
 if (!got.includes(neu) || got.includes(old)) fail(ctx, 'Browser 고치기 — 바꾼 뒤 입력칸 글이 맞지 않음: 「' + 한줄(got).slice(0, 80) + '」');
}

// 이 판 Browser는 실행하면 입력칸을 비운다. 물을 값을 바꿔 한 번 더 물을 때는 학생처럼 빈 입력칸을 누르고 위 화살표로 방금 돌린 쿼리를 다시 부른다(Browser의 실행 기록).
// 입력칸에 글이 있으면 위 화살표가 기록 대신 커서를 옮기므로 멈추고, 불러온 글이 맨 위 결과 카드의 쿼리 줄과 같은지 본다.
export async function Browser되부르기(c, ctx) {
 const want = 한줄(await c.serial(() => ctx.p.evaluate(() => document.querySelector('[data-testid="frame"] [data-testid="frame-command"]')?.innerText ?? ''))).replace(/^(?:neo4j)?\$\s*/, '')   /* 카드 쿼리 줄 머리는 「neo4j$」 · 「$」 둘 다 나온다(4회차 VS3 리허설 iu-02c — 「$ MATCH …」) */;
 if (!want) fail(ctx, 'Browser 되부르기 — 결과 카드가 없어 다시 부를 쿼리가 없음');
 const now = 한줄(await c.serial(() => ctx.p.evaluate(입력글)));
 if (now) fail(ctx, 'Browser 되부르기 — 입력칸이 비어 있지 않음(「' + now.slice(0, 60) + '」) — 위 화살표가 기록을 부르지 않고 커서를 옮긴다');
 const e = await 하나(c, ctx, {kind: '입력칸'});
 await c.clickAt(e.box[0] + Math.min(e.box[2] * 0.5, 600), e.y);
 await 누름(c, ctx, 'ArrowUp');
 const got = 한줄(await c.serial(() => ctx.p.evaluate(입력글)));
 if (got !== want) fail(ctx, 'Browser 되부르기 — 불러온 글이 맨 위 결과 카드의 쿼리와 다름: 「' + got.slice(0, 60) + '」 / 「' + want.slice(0, 60) + '」');
 const e2 = await 하나(c, ctx, {kind: '입력칸'});   // 불러온 쿼리만큼 입력칸이 늘어난 뒤의 자리
 await c.move(e2.box[0] + e2.box[2] - 40, e2.box[1] + e2.box[3] + 30);
}

// 실행 단추를 누르고, 결과 카드가 하나 늘어 그 카드의 쿼리 줄이 입력칸 글과 같고 불러오는 표시가 사라질 때까지 기다린다(오류 카드도 결과다 — 유일 제약에 막힌 CREATE).
export async function Browser실행(c, ctx, timeout = 30000) {
 const before = await c.serial(() => ctx.p.evaluate(() => document.querySelectorAll('[data-testid="frame"]').length)), text = 한줄(await c.serial(() => ctx.p.evaluate(입력글)));
 const b = await 하나(c, ctx, {kind: '실행 단추'});
 await c.clickAt(b.x, b.y);
 const t0 = Date.now();
 for (;;) {
  const v = await c.serial(() => ctx.p.evaluate(({before}) => {
   const fs = [...document.querySelectorAll('[data-testid="frame"]')], top = fs[0];
   const busy = !!top && !!top.querySelector('[data-testid="spinner"], .spinner, [aria-busy="true"]');
   return {n: fs.length, cmd: (top?.querySelector('[data-testid="frame-command"]')?.innerText ?? '').replace(/ /g, ' '), busy, more: fs.length > before};
  }, {before}));
  if (v.more && !v.busy && 한줄(v.cmd).replace(/^(?:neo4j)?\$\s*/, '') === text) break;
  if (Date.now() - t0 > timeout) fail(ctx, 'Browser 실행 뒤 결과 카드가 서지 않음(카드 ' + before + ' → ' + v.n + ', 맨 위 쿼리 「' + 한줄(v.cmd).slice(0, 60) + '」)');
  await ctx.sleep(150);
 }
 await ctx.sleep(1200);   // 그림 카드는 원 배치가 멎을 때까지 조금 더 움직인다 — 화면이 선 뒤 말한다
}
