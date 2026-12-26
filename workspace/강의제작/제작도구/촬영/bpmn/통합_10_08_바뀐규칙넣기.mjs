// 10회차 실습 5 「바뀐 규칙을 그려 넣고 다시 돌려 보기」의 조작. 1 ~ 3절은 bpmn.io, 4절은 토큰 페이지, 5 ~ 8절은 포털이다. 그리기는 길뚫기에서 말대로 눌러 본 자리 셈(말대로.mjs te), 포털은 촬영도구/포털화면.mjs와 업무화면.mjs의 묶음을 쓴다(본보기 통합_10_05 · 통합_10_07).
// 큐 파일은 `node 촬영도구/큐만들기.mjs 통합_10_08_바뀐규칙넣기`. 사진은 사진_10_08.py: 4절에서 쓰는 다운로드 폴더와 토큰 페이지 — 3절까지 리허설하고 `rec.sh rehearse … 4`가 예비품구매_2.bpmn을 받은 뒤에 찍는다(사진이 없으면 4절이 그 자리에서 멈춘다. 파일은 준비에서 먼저 받아 둔다).
// 여는 그림은 받은파일/예비품구매.bpmn(10_06이 받아 10_07에서 판본 1로 넣은 바로 그 파일)이어야 한다 — 다른 파일이면 포털에서 정해 둔 아홉 단계가 이어지지 않는다. 고친 그림은 받은파일/예비품구매_2.bpmn으로 받는다.
// 5절부터는 10_07을 끝까지 녹화한 바로 그 포털에서 이어 찍는다: 「내 예비품 구매」 판본 1이 운영 중이고 3호기에 열린 건이 없어야 한다(5절 준비가 본다).
//
// 때가 정해진 자리는 하나다 — 7절에서 A정밀로 승인하면 24초 뒤에 물건이 온다. te0705의 말(12초쯤)은 그 안에 끝나고, 그 큐의 끝에서 올 때까지 기다린다. 길은 물건이 온 뒤에 따라간다
//
// 다시 찍을 때 되돌릴 것(시험용 포털 18088에서만)
//   1 · 2 · 3절   포털을 바꾸지 않는다. 그림은 구간 사이에 이어지므로 2절이나 3절부터 다시 찍으려면 1절부터 리허설로 다시 그린다
//   4절          포털을 바꾸지 않는다. 받은 예비품구매_2.bpmn이 있으면 그것을 쓴다(그림을 다시 그렸으면 파일을 지우고 돌린다)
//   5절부터       등록 전이면 「…」 › [고친 그림 가져오기]로 예비품구매.bpmn을 다시 넣으면 새 단계의 설정이 빠져 처음과 같아진다. 판본 2를 등록한 뒤에는 판본 하나만 지우는 길이 없다 — 흐름을 지우고(「…」 › [경보에서 내리기] → [이 흐름 지우기]) 10_07의 2 · 3절을 리허설로 다시 돌린다
//   6절부터       열린 건을 반려로 끝낸다. 3호기 초기화가 이 절의 첫 조작이라 그대로 다시 찍는다
//   7절부터       6절이 반려로 끝난 바로 뒤와 같은 화면이어야 한다: 열린 건을 끝내고 3호기 [업무 데이터 초기화](POST /api/scenario/{key}/reset) → 「재고 보충 필요」. 2호기는 초기화하지 않는다
//   8절          포털을 바꾸지 않는다. 끝난 뒤에는 아무것도 초기화하지 않는다 — 11회차가 2호기 정비 요청과 A정밀 입고 기록을 다시 연다. 다시 찍느라 3호기를 초기화한 횟수만큼 「취소」된 발주 줄이 기록에 더 남는다
import fs from 'node:fs'; import { 보며 } from './촬영도구/포털화면.mjs'; import { 업무 } from './촬영도구/업무화면.mjs'; import { 시험포털 } from './촬영도구/포털판.mjs'; import { 선길 } from './촬영도구/선길.mjs';
export const 대본 = '10회차/대본/08_실습_바뀐규칙넣기.md', 사진 = '통합_10_08';
export const 쉼 = { te0103: '결과 뒤', te0201: '결과 뒤', te0204: '결과 뒤', te0208: '결과 뒤', te0304: '결과 뒤', te0307: '결과 뒤', te0403: '결과 뒤', te0404: '결과 뒤', te0405: '결과 뒤', te0406: '결과 뒤', te0502: '결과 뒤', te0509: '결과 뒤', te0602: '잇기', te0603: '결과 뒤', te0604: '결과 뒤', te0606: '결과 뒤', te0704: '잇기', te0706: '결과 뒤', te0707: '결과 뒤', te0708: '결과 뒤', te0709: '결과 뒤' };
const 이름 = '내 예비품 구매', 정비흐름 = '내 정기 정비', 파일 = '예비품구매.bpmn', 고친 = '예비품구매_2.bpmn', 삼호기 = 'HYD-03';
const 담당승인 = '구매 담당 승인', 팀장승인 = '구매팀장 승인', 금액 = '300만 원 이하?', 발주 = '발주 넣기', 입고 = '입고 확인', 지연 = '구매 담당에게 지연 알림', 부족 = '부족 보고';
const 순정 = '순정(OEM) 공급사 표준 발주', 대체 = '대체 승인 공급사 발주', 비오 = 'B-OEM (순정)';
const 중 = r => ({ x: r.x + r.w / 2, y: r.y + r.h / 2 }), 프 = (x, y, w, h) => ({ 프레임: { x, y, w, h } }), 주의 = 글 => console.warn('[주의] ' + 글);
const 아이콘 = 이름 => ({ css: `.djs-palette .entry[data-action="${이름}"]` }), 옆 = 이름 => ({ css: `.djs-context-pad .entry[data-action="${이름}"]` }), 폴더 = { css: '[title="open BPMN diagram from local file system"]' }, 받기 = { css: '[title="Download as BPMN 2.0 file"]' }, 빼기 = { css: '[title*="oom out" i]' }, 더하기 = { css: '[title*="oom in" i]' };
const 토큰단추 = (id, 제목) => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-context-pad[title="${제목}"]` });
const 길칠 = async (g, id, 옵) => g.강조({ 줄들: await 선길(g, id) }, 'band', 옵), 크기 = async (g, 둠) => (await g.판.자리(둠.u)).w / 100, 화면폭 = g => g.손.진짜.evaluate(() => innerWidth);
const 골라 = async (g, 글) => { const b = await (await g.판.목록줄(글)).boundingBox(); await g.강조({ x: b.x, y: b.y, w: b.width, h: b.height }, 'box', { 둘레: 2 }); await g.쉼(450); await g.판.고르기(글); };      // 목록에서 그 줄을 두른 뒤 고른다
const 빈데 = [74, 700];      // 도구 줄과 큰 상자 사이의 빈 종이. 그림을 키운 뒤에는 화면 오른쪽 아래도 상자 안이라, 거기를 누르면 시스템 줄이 골라져 파란 선이 뜬다
const 선두번 = async (g, id, 몫) => { const m = await g.판.선가운데(id, 몫); await g.손.p.mouse.dblclick(m.x, m.y); await g.판.이름칸(); };
const 빗금칸 = async (g, id) => { const r = await g.판.자리(id), B = r.w / 50; return { x: 중(r).x - 40 * B, y: r.y + r.h - 18 * B, w: 80 * B, h: 50 * B }; };
const 사진자리 = (g, 이름) => { const r = JSON.parse(fs.readFileSync(g.파일(`../사진/${사진}/자리.json`), 'utf8'))[이름]; if (!r) throw Error(`사진 속 자리가 없다 ${이름} — 사진_10_08.py를 먼저 돌린다`); return 프(...r); };
const 규칙 = (g, n) => g.층.글상자('구매팀장이 부탁한 규칙', ['300만 원이 넘으면   →   구매팀장에게도 물어본다', '딱 300만 원까지는   →   지금처럼 구매 담당만 승인한다'].slice(0, n), { x: 760, y: 880, 새줄: n > 1 ? n - 1 : null });
const 그릴것 = (g, n) => g.층.글상자('그 자리에 그릴 것', ['① 300만 원이 넘는지 보는 마름모', '② 구매팀장 승인 네모', '③ 구매팀장이 승인했을 때 · 반려했을 때 갈 길', '④ 답이 늦을 때 알리는 시계'].slice(0, n), { x: 110, y: 630, 새줄: n > 1 ? n - 1 : null });      // 시스템 줄 왼쪽의 빈 데 — 그림을 가리지 않는다

// 페이지를 바꾸는 절은 녹화 밖에서 열고, 앞 절의 끝 화면으로 덮어 이어 보이게 한다
export const 준비 = {
  1: async g => { await g.판.열기(); await g.판.쿠키걷기(); await g.판.새그림(); },
  4: async g => { if (/demo\.bpmn\.io/.test(await g.손.진짜.url())) await g.판.내려받기(g.파일(고친)); await g.토큰.열기(); await g.층.끝화면(3); },
  5: async g => {
    await g.포털.열기('#/instances', { 비움: false }); const U = 업무(g), 길 = (await U.묻기('/api/flows/deployments')).routes.find(r => r.name === 이름), s = 시험포털 ? {} : await U.사건상태(삼호기); if (String(길?.version) !== '1') throw Error(`시작 상태가 아니다: 「${이름}」 판본 1이 운영 중이어야 한다(지금 ${길 ? '판본 ' + 길.version : '없음'}) — 머리말의 「5절부터」`);
    if (s.running) throw Error('시작 상태가 아니다: 3호기에 열린 처리 건이 있다 — 끝낸 뒤 다시 한다'); await g.층.끝화면(4);
  },
};

export const 큐 = {
  // ── 1. 바뀐 규칙을 그림의 말로 바꾼다
  te0101: async (g, 때, 둠) => {
    await 때('‘예비품구매’ 파일을'); await g.강조(폴더, 'box', { 둘레: 7 }); await g.쉼(300); await g.판.파일열기(g.파일(파일)); for (const [k, 글] of Object.entries({ s: '재고가 부족하다는 알림', u: 담당승인, g: '승인?', p: 발주, i: 입고, k: '모두 합격?', r: '완료 보고', q: 부족, l: '구매 담당에게 알림', j: '반려 보고', n0: '구매팀장에게 알림', b0: '하루', a1: '입고 완료', e2: '반려 종결' })) 둠[k] = await g.판.찾기(글); 둠.P = await g.판.상자(); 둠.gp = await g.판.선찾기(둠.g, 둠.p); 둠.gj = await g.판.선찾기(둠.g, 둠.j);
    await 때('300만 원이 넘을 때예요'); await 규칙(g, 1); await 때('딱 300만 원이면'); await 규칙(g, 2);
  },
  te0102: async (g, 때, 둠) => { await 때('구매 담당 승인 바로 다음에'); await g.강조(둠.u); await 때('‘승인?’이라고 적힌'); await g.강조({ 이름까지: 둠.g }); await 때('오른쪽으로 나가는 화살표를'); await 길칠(g, 둠.gp); await 때('발주 넣기가 나와요'); await g.강조(둠.p); await 때('그사이에 넣을'); await 길칠(g, 둠.gp); await 때('어느 안을 골랐는지'); await g.강조(둠.u); await 때('아직 주문은 안'); await g.강조(둠.p); },
  te0103: async (g, 때, 둠) => { await g.층.글상자끄기(); await 때('그 자리에 무엇을'); await 길칠(g, 둠.gp); await 때('첫 번째, 300만'); await 그릴것(g, 1); await 때('두 번째, 구매팀장이'); await 그릴것(g, 2); await 때('세 번째, 구매팀장이'); await 그릴것(g, 3); await 때('네 번째, 구매팀장이'); await 그릴것(g, 4); },

  // ── 2. 금액을 보는 마름모와 구매팀장 승인을 넣는다
  te0201: async (g, 때, 둠) => {
    await g.층.글상자끄기(); await 때('오른쪽 아래에 있는 빼기를'); await g.강조(빼기); await 때('오른쪽 끝까지 보이게'); await g.판.크기단추('줄임', 2); await 때('가운데 있는 담당자 줄에'); let L = await g.판.줄들(); await g.강조({ x: L[1].x, y: L[1].y, w: L[1].w, h: L[1].h }, 'box', { 둘레: -1 }); await 때('사이 벌리기를 누르세요'); await g.강조(아이콘('space-tool')); await g.판.도구('벌리기');
    const B = await 크기(g, 둠), x = 중(await g.판.자리(둠.p)).x + 60 * B, y = L[1].y + L[1].h * .7; await 때('거기로 가서'); await g.손.가기(x, L[1].y + L[1].h * .5); await 때('조금 아래에 마우스를'); await g.손.가기(x, y); await 때('누른 채로 아래로'); await g.판.잡아끌기({ x, y }, 0, 140 * B); const 뒤 = await g.판.줄들(); if (뒤[1].h < L[1].h + 100 * B) throw Error('담당자 줄이 넓어지지 않았다'); await 때('두 배쯤 넓어졌네요'); L = 뒤; await g.강조({ x: L[1].x, y: L[1].y, w: L[1].w, h: L[1].h }, 'box', { 둘레: -1 });
  },
  te0202: async (g, 때, 둠) => {
    await 때('사이 벌리기를 한 번 더'); await g.강조(아이콘('space-tool')); await g.판.도구('벌리기'); const B = await 크기(g, 둠), r = await g.판.자리(둠.g), P = await g.판.자리(둠.P), x = r.x + r.w + 20 * B, y = r.y - 20 * B, 폭 = await 화면폭(g); await 때('마름모 바로 오른쪽에'); await g.손.가기(x, y); await 때('오른쪽으로 쭉 끌어'); const dx = Math.min(520 * B, 폭 - 20 - P.x - P.w); if (dx < 400 * B) throw Error(`벌릴 자리가 모자란다(${Math.round(dx / B)}) — 그림이 너무 오른쪽에 있다`); await g.판.잡아끌기({ x, y }, dx, 0);
    await 때('발주 넣기하고 그 뒤에'); await g.강조({ 묶음: [둠.p, 둠.i, 둠.k, 둠.r, 둠.q, 둠.l] });
    // 벌리고 나면 글자를 읽을 수 없게 작다(네모 속 글자가 프레임에서 8px). 말이 끝난 뒤 더하기를 한 번 눌러 키운다 — 오른쪽 끝 이벤트 셋만 화면 밖으로 나가고 2 · 3절에서 쓰는 기호는 모두 남는다
    await 때('밀려났죠'); await g.쉼(900); await g.층.글상자(null, ['글자가 작으면 더하기를 눌러 키우고, 종이를 끌어 가며 보세요'], { x: 560, y: 998 }); await g.강조(더하기); await g.쉼(350); await g.판.크기단추('키움', 1);
    const x0 = (await g.판.자리(둠.P)).x; await g.손.가기(700, 770); await g.손.p.mouse.wheel(x0 - 74, 0); await g.쉼(300);      // 종이를 왼쪽으로 조금 민다 — 구매 담당에게 알림이 오른쪽 아래 단추에 가리지 않게
    const x1 = (await g.판.자리(둠.P)).x; if (x1 < 64 || x1 > 100) throw Error(`종이가 민 만큼 가지 않았다(${Math.round(x0)} → ${Math.round(x1)})`);
  },
  te0203: async (g, 때, 둠) => {
    await 때('마름모를 누르세요'); await g.강조(아이콘('create.exclusive-gateway')); await g.판.도구('마름모'); await g.층.글상자끄기(); await 때('방금 길어진 화살표에서'); const r = await g.판.자리(둠.g), B = r.w / 50, x = r.x + r.w + 130 * B, y = 중(r).y; await g.손.가기(x, y); await 때('떨어진 자리에 놓습니다'); 둠.x = await g.판.놓기('마름모', x, y, true); await 때('새 마름모를 두 번'); await g.판.두번(둠.x); await g.판.이름칸(); await 때('‘300만 원 이하’라고'); await g.판.쓰기('300만 원 이하'); await 때('물음표를 붙여'); await g.판.쓰기('?'); await g.판.엔터(); 둠.gx = await g.판.선찾기(둠.g, 둠.x); 둠.xp = await g.판.선찾기(둠.x, 둠.p);
    await 때('그런데 아까 화살표에'); await g.판.빈곳(...빈데); await 때('‘승인’이라는 글자가'); const a = await g.판.글자('승인'); await g.강조(a, 'box', { 둘레: 6 }); await 때('글자만 잡아서'); const m = await g.판.자리(둠.x); await g.판.글자옮기기('승인', (r.x + r.w + m.x) / 2 - 중(a).x, 0);
  },
  te0204: async (g, 때, 둠) => { await 때('첫 번째 마름모에서는'); await g.판.빈곳(...빈데); await g.강조({ 이름까지: 둠.g }); await 때('반려했으면 여기서'); await 길칠(g, 둠.gj); await 때('승인한 건만 오른쪽으로'); await 길칠(g, 둠.gx); await 때('두 번째 마름모에서'); await g.강조({ 이름까지: 둠.x }); await 때('그래서 처음에 있던'); await g.강조({ 줄들: [{ 이름까지: 둠.g }, { 이름까지: 둠.x }] }); },
  te0205: async (g, 때, 둠) => { await 때('발주 넣기까지 이어져'); await 길칠(g, 둠.xp); await 때('화살표를 두 번'); await 선두번(g, 둠.xp, .3); await 때('‘300만 원 이하’라고'); await g.판.쓰기('300만 원 이하'); await g.판.엔터(); await 때('물음표를 붙이지'); await g.강조(await g.판.글자('300만 원 이하'), 'box', { 둘레: 6 }); },
  te0206: async (g, 때, 둠) => {
    const m = await g.판.자리(둠.x), B = m.w / 50, L = await g.판.줄들(), x = 중(m).x + 150 * B, y = L[1].y + L[1].h - 68 * B; await 때('300만 원이 넘을 때'); await g.판.빈곳(...빈데); await g.강조({ 이름까지: 둠.x }); await 때('둥근 네모를 누르세요'); await g.강조(아이콘('create.task')); await g.판.도구('작업'); await 때('마름모에서 바로 붙이면'); await 길칠(g, 둠.xp, { 짚지않음: true }); await 때('아까 넓혀 둔 담당자'); g.강조끄기(); await g.손.가기(x, y); await 때('조금 오른쪽에 놓습니다'); 둠.v = await g.판.놓기('작업', x, y, true); await 때('‘구매팀장 승인’이라고'); await g.판.쓰기(팀장승인); await 때('엔터를 치세요'); await g.판.엔터(); await 때('스패너에서 User task를'); await g.판.스패너열기(둠.v); await 골라(g, 'User task');
    await 때('사람 모양도 붙입니다'); const r = await g.판.자리(둠.v); await g.강조({ x: r.x + 1, y: r.y + 1, w: r.w * .27, h: r.h * .33 }, 'box', { 둘레: 3 });
  },
  te0207: async (g, 때, 둠) => { await 때('마름모를 한 번 누르고'); await g.판.누르고(둠.x); await 때('비스듬한 화살표를'); await g.강조(옆('connect')); await g.쉼(300); await g.판.옆누르기('잇기'); await 때('구매팀장 승인 네모를'); 둠.xv = await g.판.이을곳(둠.v); await 때('마름모에서 아래로'); await 길칠(g, 둠.xv); },
  te0208: async (g, 때, 둠) => { await 때('방금 그은 화살표 옆에'); await g.강조(옆('replace')); await g.쉼(250); await g.판.스패너열기(둠.xv); await 때('Default flow를 고르세요'); await 골라(g, 'Default flow'); await 때('마름모 밑에 빗금이'); { const c = await 빗금칸(g, 둠.x); await g.강조(둠.x, 'box', { 짚지않음: true }); await g.층.확대(c, { 배: 3.6, x: 1130, y: 60 }); } await 때('이제 300만 원 이하인'); await 길칠(g, 둠.xp); await 때('300만 원이 넘거나'); await 길칠(g, 둠.xv); await 때('물어보는 쪽으로'); await g.강조(둠.v); },

  // ── 3. 구매팀장이 반려하거나 늦을 때를 그린다
  te0301: async (g, 때, 둠) => { await g.층.확대끄기(); await 때('작은 그림들이'); await g.강조(둠.v, 'box', { 짚지않음: true }); await 때('종이의 빈 데를'); await g.판.빈곳(...빈데); await 때('구매팀장 승인 네모를 누르고'); await g.판.누르고(둠.v); await 때('마름모를 하나 붙이세요'); 둠.y = await g.판.붙여(둠.v, '마름모'); await 때('마름모를 두 번'); await g.판.두번(둠.y); await g.판.이름칸(); await 때('‘승인’이라고 적은'); await g.판.쓰기('승인'); await 때('물음표를 붙입니다'); await g.판.쓰기('?'); await g.판.엔터(); },
  te0302: async (g, 때, 둠) => {
    await 때('‘반려 보고’가 벌써'); await g.강조(둠.j); await 때('구매 담당이 반려했을 때'); await 길칠(g, 둠.gj); await 때('비스듬한 화살표를'); await g.강조(옆('connect')); await g.쉼(250); await g.판.옆(둠.y, '잇기'); await 때('반려 보고를 누르세요'); 둠.yj = await g.판.이을곳(둠.j); await 때('스패너가 나와'); await g.강조(옆('replace')); await g.쉼(200); await g.판.스패너열기(둠.yj); await 때('Default flow를'); await 골라(g, 'Default flow'); await 때('여기도 빗금을'); { const c = await 빗금칸(g, 둠.y); await g.강조(둠.y, 'box', { 짚지않음: true }); await g.층.확대(c, { 배: 3.6, x: 1130, y: 60 }); }
  },
  te0303: async (g, 때, 둠) => {
    await g.층.확대끄기(); await 때('‘발주 넣기’가 있죠'); await g.강조(둠.p); await 때('다음에 있는 마름모를'); await g.판.누르고(둠.y); await 때('비스듬한 화살표를'); await g.판.옆누르기('잇기'); await 때('발주 넣기를 누르세요'); 둠.yp = await g.판.이을곳(둠.p); const a = await g.판.자리(둠.y), p = await g.판.자리(둠.p), B = p.w / 100, x = 중(a).x, y = (a.y + a.h + p.y) / 2; await 때('두 화살표가 겹쳐'); await g.강조({ x: x - 9, y: a.y + a.h + 2, w: 18, h: p.y - a.y - a.h - 4 }); await 때('겹친 세로선을'); await g.판.잡아끌기({ x, y }, 중(p).x - 24 * B - x, 0);
    if (Math.abs((await g.판.선가운데(둠.yj, .3)).x - x) > 12) throw Error('겹친 세로선을 끌었더니 반려 보고로 가는 화살표가 따라왔다'); await 때('방금 이은 화살표가'); await 길칠(g, 둠.yp); await 때('오른쪽으로 나가는 화살표에는'); await 선두번(g, 둠.yp, .3); await 때('‘승인’이라고 적어'); await g.판.쓰기('승인'); await g.판.엔터();
  },
  te0304: async (g, 때, 둠) => { await g.판.빈곳(...빈데); await 때('화살표가 두 개 들어오죠'); await g.강조({ 줄들: [...await 선길(g, 둠.xp), ...await 선길(g, 둠.yp)] }, 'band', { 짚지않음: true }); await 때('금액을 보는 마름모로'); await g.강조({ 이름까지: 둠.x }); await 때('위에 있는 길로'); await 길칠(g, 둠.xp); await 때('아래로 내려가서'); await 길칠(g, 둠.xv); await 때('구매팀장이 승인해야'); await 길칠(g, 둠.yp); await 때('한 건이 두 길'); await g.강조(둠.p); },
  te0305: async (g, 때, 둠) => {
    const r = await g.판.자리(둠.v); await 때('테두리가 두 줄인'); await g.강조(아이콘('create.intermediate-event')); await g.판.도구('두줄동그라미'); await 때('아래쪽 테두리에'); 둠.b = await g.판.놓기('두줄동그라미', r.x + r.w * .4, r.y + r.h, true); await 때('‘하루’라고'); await g.판.쓰기('하루'); await 때('엔터를 칩니다'); await g.판.엔터(); await 때('스패너를 누르고'); await g.강조(옆('replace')); await g.쉼(200); await g.판.스패너열기(둠.b); await 때('timer를 찾아'); await g.판.찾기칸('timer'); await 때('이번에는 뒤에'); const 줄 = 'Timer boundary event (non-interrupting)', q = await (await g.판.목록줄(줄)).boundingBox(); await g.강조({ x: q.x, y: q.y, w: q.width, h: q.height }, 'box', { 둘레: 2 }); await 때('점선 시계를 고릅니다'); await g.판.고르기(줄);
  },
  te0306: async (g, 때, 둠) => {
    const B = await 크기(g, 둠), r = await g.판.자리(둠.v); await 때('오른쪽으로 조금 옮기고'); await g.판.글자옮기기('하루', 30 * B, -8 * B, 1); await 때('시계를 눌러서'); await g.판.누르고(둠.b); await 때('네모를 하나 붙일게요'); 둠.n = await g.판.붙여(둠.b, '작업'); await 때('‘구매 담당에게 지연 알림’이라고'); await g.판.쓰기(지연); await g.판.엔터(); await 때('시스템 줄로 내려서'); await g.판.옮겨놓기(둠.n, 중(r).x - 40 * B, 중(await g.판.자리(둠.p)).y); await 때('Service task로'); await g.판.스패너열기(둠.n); await 골라(g, 'Service task'); await 때('굵은 동그라미를'); 둠.e = await g.판.붙여(둠.n, '끝'); await 때('‘알림 보냄’이라고'); await g.판.쓰기('알림 보냄'); await g.판.엔터();
    await 때('그림 오른쪽 아래에도'); await g.강조(둠.l); await 때('방금 붙인 건'); await g.강조(둠.n);
  },
  te0307: async (g, 때, 둠) => {
    await g.판.빈곳(...빈데); await 때('왼쪽에 있는 시계하고'); await g.강조({ 줄들: [둠.b0, 둠.b] }, 'box', { 둘레: 6 }); await 때('구매팀장에게 알리고'); await g.강조(둠.n0); await 때('이번에는 구매 담당에게'); await g.강조(둠.n); await 때('승인을 한 번 더'); await g.강조(둠.v); await 때('반려했을 때 갈'); await 길칠(g, 둠.yj); await 때('답이 늦을 때 알리는'); await g.강조({ 묶음: [둠.b, 둠.n, { 이름까지: 둠.e }] }); await 때('이렇게 같이'); await g.강조({ 묶음: [{ 이름까지: 둠.x }, 둠.v, { 이름까지: 둠.y }, 둠.n, { 이름까지: 둠.e }] }); 둠.받기단추 = await g.상자(받기);      // 받기 단추의 자리는 4절이 이 화면의 그림 위에서 짚는다
  },

  // ── 4. 길을 확인하고 저장한다. 받기와 페이지 열기는 준비에서 했고, 첫 큐는 3절 끝 화면 사진 위에서 간다. 기호 번호는 파일에 그대로 들어 있어 bpmn.io에서 적어 둔 것을 쓴다(같은 이름이 둘씩 있어 이름으로는 찾지 못한다)
  te0401: async (g, 때, 둠) => {
    await 때('내려받기 화살표를'); await g.강조(둠.받기단추, 'box', { 둘레: 7 }); await 때('처음에 받은 예비품구매'); await g.층.사진('폴더_숫자', { 녹임: 200 }); await g.강조(사진자리(g, '숫자 예비품구매')); await 때('이름 뒤에 숫자가'); await g.강조(사진자리(g, '숫자 예비품구매 (1)')); await 때('‘예비품구매 2’로'); await g.층.사진('폴더_2'); await g.강조(사진자리(g, '이름바꿈 예비품구매 2'));
    await 때('토큰을 움직이는 페이지에'); await g.층.사진('나란히_앞', { 녹임: 200 }); await 때('이 파일을 끌어다'); { const r = 사진자리(g, '나란히 예비품구매 2').프레임, b = g.층.배; await g.손.가기((r.x + 90) / b, (r.y + 20) / b); await g.쉼(200); await g.손.가기(480 / b, 760 / b, { ms: 900 }); } await g.토큰.놓기(g.파일(고친)); await g.층.사진('나란히_뒤'); await 때('시작 이벤트가 잘'); await g.강조(프(50, 158, 204, 58), 'box', { 둘레: 0 }); await 때('종이의 빈 데를'); g.강조끄기(); await g.층.사진끄기(); await g.토큰.내리기(140, 700, 690, -34); await g.층.글상자(null, ['도구 줄에 가린 시작 이벤트는 Token Simulation을 켜면 보여요'], { x: 250, y: 62 });      // 왼쪽으로 조금 함께 민다(오른쪽 끝 이벤트에 뜨는 Finished가 잘리지 않게). 좁은 창에서는 시작 이벤트가 왼쪽 위 단추에 가려 있다 — 그 자리를 두른 뒤 넓은 화면에서 끌어 내린다
  },
  te0402: async (g, 때, 둠) => { await 때('Token Simulation을 켜세요'); await g.강조({ css: '.bts-toggle-mode' }); await g.토큰.켜고끄기(); await g.쉼(300); await g.층.글상자끄기(); await g.강조(둠.s, 'box', { 짚지않음: true }); await 때('구매 담당 승인에 일시정지를'); await g.토큰.단추(둠.u, 'Add pause point'); await g.강조(둠.u, 'box', { 짚지않음: true }); await 때('새로 그린 구매팀장'); await g.토큰.단추(둠.v, 'Add pause point'); await g.강조(둠.v, 'box', { 짚지않음: true }); await 때('시스템 줄의 입고'); await g.토큰.단추(둠.i, 'Add pause point'); await g.강조(둠.i, 'box', { 짚지않음: true }); await 때('모두 세 군데'); await g.강조({ 줄들: [둠.u, 둠.v, 둠.i] }, 'box', { 짚지않음: true }); },
  te0403: async (g, 때, 둠) => {
    await 때('첫 번째 마름모에서는'); await g.강조(토큰단추(둠.g, 'Set Sequence Flow')); await g.토큰.길(둠.g, 둠.x); await 길칠(g, 둠.gx); await 때('두 번째 마름모에서는'); await g.강조(토큰단추(둠.x, 'Set Sequence Flow')); await g.토큰.길(둠.x, 둠.p); await 길칠(g, 둠.xp); await g.토큰.길(둠.k, 둠.r); await 때('시작 이벤트에서 출발하고'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await g.강조(토큰단추(둠.u, 'Trigger Event')); await 때('재생을 누르세요'); await g.토큰.단추(둠.u, 'Trigger Event'); g.강조끄기(); await g.토큰.멈춤(둠.i);      // 네모에 재생이 둘(왼쪽 위 · 시계 옆)이라 누를 것만 두른다. 토큰이 가는 동안에는 아무것도 두르지 않는다
    await 때('입고 확인까지 왔네요'); await g.강조(둠.i); await 때('구매팀장 승인에서는'); await g.강조(둠.v); await 때('입고 확인에서도 재생을'); await g.강조(토큰단추(둠.i, 'Trigger Event')); await g.쉼(300); await g.토큰.단추(둠.i, 'Trigger Event');
  },
  te0404: async (g, 때, 둠) => { await g.토큰.끝남(둠.a1); await 때('금액을 보는 두 번째'); await g.강조(토큰단추(둠.x, 'Set Sequence Flow')); await g.토큰.길(둠.x, 둠.v); await 길칠(g, 둠.xv); await 때('시작 이벤트에서 다시'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('구매 담당 승인에서 재생을'); await g.토큰.단추(둠.u, 'Trigger Event'); await g.토큰.멈춤(둠.v); await 때('구매팀장 승인에 와서'); await g.강조(둠.v); },
  te0405: async (g, 때, 둠) => { await 때('구매팀장 승인 옆에'); await g.강조(토큰단추(둠.y, 'Set Sequence Flow')); await g.토큰.길(둠.y, 둠.p); await 길칠(g, 둠.yp); await 때('구매팀장 승인에서 재생을'); await g.토큰.단추(둠.v, 'Trigger Event'); await g.토큰.멈춤(둠.i); await 때('발주 넣기를 지나서'); await g.강조(둠.p); await 때('입고 확인까지 갔네요'); await g.강조(둠.i); await 때('여기서도 재생을'); await g.강조(토큰단추(둠.i, 'Trigger Event')); await g.쉼(300); await g.토큰.단추(둠.i, 'Trigger Event'); },
  te0406: async (g, 때, 둠) => {
    await g.토큰.끝남(둠.a1); await 때('팀장 승인 옆에 있는'); await g.강조(토큰단추(둠.y, 'Set Sequence Flow')); await g.토큰.길(둠.y, 둠.j); await 길칠(g, 둠.yj); await 때('시작 이벤트에서 한 번'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('구매 담당 승인에서 재생을'); await g.토큰.단추(둠.u, 'Trigger Event'); await g.토큰.멈춤(둠.v); await 때('구매팀장 승인에서도 재생을'); await g.토큰.단추(둠.v, 'Trigger Event'); g.강조끄기(); const 끝 = await g.끝본(둠.e2); await 때('‘반려 종결’에 Finished가'); await g.강조(끝); await 때('발주 넣기는 지나가지'); await g.강조(둠.p); await 때('구매팀장이 늦을 때는'); await g.강조(둠.b, 'box', { 둘레: 6 }); await 때('그럼 이번에는 이'); g.강조끄기();
  },

  // ── 5. 새 판본으로 배포한다
  te0501: async (g, 때) => {
    const { 흐름 } = g.포털, 줄 = 흐름.메뉴줄('점셋', '고친 그림 가져오기'); await g.층.사진끄기(); await 때('포털 왼쪽에서'); await g.포털.메뉴(null, 'flows'); await g.포털.기다림(흐름.줄(이름), 15); await 때('‘내 예비품 구매’를 여세요'); await 보며(g, 흐름.줄(이름)); await g.쉼(250); await 흐름.열기(이름); await 때('이 이름이 적힌 줄'); await 보며(g, 흐름.단추('점셋')); await 때('점 세 개를'); await 흐름.메뉴열기('점셋', '고친 그림 가져오기'); await 보며(g, 줄); await 때('골라서 방금 받은'); await 흐름.메뉴고르기('점셋', '고친 그림 가져오기'); await g.포털.기다림(흐름.파일칸(), 5); await 흐름.파일고르기(g.파일(고친)); await 때('‘가져오기’를 누르세요'); await 흐름.가져오기();
    await 때('이 흐름을 열어 놓고'); await g.포털.맨위로(); await 보며(g, 흐름.이름(이름), 'box');
  },
  te0502: async (g, 때) => {
    const { 흐름, 그림 } = g.포털, 다섯 = [금액, 팀장승인, '「구매팀장 승인」이 늦으면', '승인? — 「구매팀장 승인」 다음', 지연].map(n => 흐름.정할줄(n)); await 때('단계 아홉 개는'); await 보며(g, 흐름.알림('단계 9개는 앞서 정한 그대로입니다.')); await 때('새 단계 두 개를'); await 보며(g, 흐름.알림('새 단계 2개를 정하세요.')); await 때('우리가 새로 그린'); await 그림.둘레(팀장승인, 지연); await g.강조({ 줄들: [await 그림.기호(팀장승인), await 그림.기호(지연)] }); await 때('‘단계 정하기’를 보시면'); await g.포털.맨위로(); await 보며(g, { css: '#flowSteps .phase', 글: '단계 정하기 14 / 19' });
    await 때('네모 두 개 말고도'); await g.포털.보이기(다섯[0], .3, { 꼭: true }); await 보며(g, 다섯[0]); await 때('그 다섯 군데만'); await g.포털.보이기(다섯.at(-1), .7, { 꼭: true }); await 보며(g, { 묶음: 다섯.slice(1) }); await g.층.글상자(null, ['새로 정할 것 5  =  위에 있는 ‘300만 원 이하?’ 1  +  여기 4'], { x: 776, y: 896 });      // 금액 마름모만 위에 따로 있고 나머지 넷은 목록 아래쪽에 붙어 있다
  },
  te0503: async (g, 때) => { const { 흐름, 창 } = g.포털; await 때('오른쪽 위에 있는 다음'); await g.층.글상자끄기(); await 보며(g, 흐름.단추('다음')); await g.쉼(300); await 창.다음(금액 + ' 정하기', 금액); await 보며(g, 창.제목(금액)); await 때('무엇에 따라 길이'); await 보며(g, 창.물음('무엇에 따라 갈리나요?')); await 때('‘승인한 금액’을 고르세요'); await 창.고르기('fork.var', '승인한 금액'); await 보며(g, 창.칸('fork.var')); await 때('불량이 나면 얼마나'); g.강조끄기(); },
  te0504: async (g, 때) => {
    const U = 업무(g), 단위 = U.길단위(발주); await 때('발주 넣기로 가는'); await 보며(g, g.포털.창.길(발주)); await 때('‘이하일 때’를'); await g.포털.고르기(U.길비교(발주), '이하일 때'); await 보며(g, U.길비교(발주)); await 때('숫자를 적는 칸 옆을'); await 보며(g, 단위); await 때('단위가 만 원이죠'); await g.포털.자리(단위); await g.층.칸확대({ 배: 4, x: 860, y: 420 }); await 때('이렇게 300이라고'); await g.포털.쓰기(U.길수(발주), '300', { 지움: true }); await 보며(g, U.길수(발주)); await 때('0을 여섯 개'); g.강조끄기(); await 때('뒤에 있는 단위까지'); await g.층.확대끄기(); await 보며(g, { 묶음: [U.길수(발주), 단위] });
  },
  te0505: async (g, 때) => { const { 창 } = g.포털; await 때('구매팀장 승인으로 가는'); await 보며(g, 창.길(팀장승인)); await 때('이쪽 화살표에 빗금을'); await 보며(g, { css: '#flowStepBody .flow-road small', 구절: '그림에서 빗금 그은 길' }); await 때('이 창을 닫아'); await 보며(g, 창.닫기단추('위')); await g.쉼(250); await 창.닫기('위'); },
  te0506: async (g, 때) => { const { 흐름, 창 } = g.포털; await 때('화면 오른쪽 위에'); await 보며(g, 흐름.단추('다음')); await g.쉼(300); await 창.다음(팀장승인 + ' 정하기', 팀장승인); await 때('구매팀장 승인으로 바로'); await 보며(g, 창.제목(팀장승인)); await 때('‘조치 후보 승인 · 반려’를'); await 창.하는일('조치 후보 승인 · 반려'); await 때('이 일을 맡을 역할은'); await 보며(g, 창.칸('role')); await 때('‘구매팀장’이에요'); await 창.고르기('role', '구매팀장'); await 보며(g, 창.칸('role')); await g.층.글상자(null, ['‘… 모두 구매팀장으로’는 누르지 않아요', '누르면 구매 담당 승인까지 구매팀장이 맡게 돼요'], { x: 560, y: 384 }); },      // 사람이 하는 네모가 둘이라 역할을 바꾸면 그 칸 바로 밑에 밑줄 글이 새로 생긴다. 다음 큐의 [다른 것으로 바꾸기]와 모양이 같아 잘못 누르기 쉽다
  te0507: async (g, 때) => {      // 하나를 고르면 그것만 남는다. 말이 가리키는 목록을 보이려고 [다른 것으로 바꾸기]를 눌러 편다
    const { 창 } = g.포털; await 때('방금 고른 일 바로'); await 보며(g, { css: '#flowStepBody [data-kinds-open]' }); await 때('목록이 다시 펴져요'); await g.층.글상자끄기(); await g.포털.누르기({ css: '#flowStepBody [data-kinds-open]' }); const 입력 = { css: '#flowStepBody .flow-opt', 글: '담당자 입력', 제목: ['b', '담당자 입력'] }; await g.포털.기다림(입력, 5); await 때('‘담당자 입력’이라는'); await 보며(g, 입력); await 때('반려를 누를 자리가'); g.강조끄기(); await 때('‘조치 후보 승인 · 반려’가'); await 보며(g, 창.고른일('조치 후보 승인 · 반려'));
  },
  te0508: async (g, 때) => {
    const { 흐름, 창 } = g.포털, U = 업무(g); await 때('‘다음’을 눌러서'); await 창.다음('구매팀장 승인 기한', '「구매팀장 승인」이 늦으면'); await 때('붙인 시계는'); await U.기한(1, '일'); await 보며(g, U.기한칸()); await 때('그다음에 나오는 ‘승인?’'); await 창.다음('승인?', '승인? — 「구매팀장 승인」 다음'); await 때('‘승인 결과’를 고르고'); await 창.고르기('fork.var', '승인 결과'); await 때('‘승인’이면 발주'); await 창.길고르기(발주, '「승인」일 때'); await 보며(g, 창.길(발주)); await 때('반려 보고로 가고요'); await 보며(g, 창.길('반려 보고'));
    await 때('‘구매 담당에게 지연 알림’에서는'); await 창.다음(지연); await 때('하는 일을 ‘결과 보고’'); await 창.하는일('결과 보고'); await 때('처리 결과를 ‘승인 지연’으로'); await 창.고르기('cfg.outcome', '승인 지연'); await 보며(g, 창.칸('cfg.outcome')); await 때('‘더 알릴 사람’은 그대로'); await 보며(g, U.칸이름('더 알릴 사람')); await 때('창을 닫고 나면'); await 창.닫기('위'); await g.포털.보이기(흐름.정할것(), .16, { 꼭: true }); await g.포털.쉼(600); await g.포털.보이기(흐름.정할것(), .16, { 꼭: true });      // 창을 닫으면 위의 안내 칸이 사라지며 한 번 밀린다 — 멈춘 뒤 다시 맞춘다
    await 때('열아홉 가지가'); await 보며(g, 흐름.정할것()); await 때('다 ‘정함’으로'); await g.강조({ 모두: '#flowPlan .row > .tag' });
  },
  te0509: async (g, 때) => { const { 흐름 } = g.포털; await 때('‘판본 2 등록’을'); await 보며(g, 흐름.단추('등록')); await g.쉼(250); await 흐름.등록(); await 때('‘판본 2 배포’를'); await 보며(g, 흐름.단추('배포')); await g.쉼(250); await 흐름.배포창(); await 때('왜 배포하는지'); await 보며(g, 흐름.사유칸()); await 때('‘300만 원이 넘으면'); await g.포털.쓰기(흐름.사유칸(), '300만 원이 넘으면 구매팀장 승인을 받으려고'); await 때('‘배포’를 누릅니다'); await 흐름.배포(); await 때('이제부터 새로 여는'); await g.포털.맨위로(); await g.포털.기다림({ css: '#flowHead', 글: '결함 시뮬레이션에서 경보 내기' }, 10); await g.포털.쉼(400); await 보며(g, 흐름.알림('판본 2를 배포했습니다')); },

  // ── 6. 385만 원짜리를 올려 본다
  te0601: async (g, 때) => {
    const { 설비 } = g.포털, U = 업무(g); await 때('‘유압 설비’에서'); await g.포털.누르기(g.포털.메뉴묶음('유압 설비')); await 때('‘결함 시뮬레이션’을'); await g.포털.메뉴('유압 설비', 'scenario'); await g.포털.기다림(설비.단추('초기화', 삼호기), 15); await 때('아직 들어올 걸로'); const 발주중 = U.사실(삼호기, '발주 중 7개 포함'); if (await g.포털.보이나(발주중)) await 보며(g, 발주중); else 주의('te0601: 3호기 카드에 「발주 중 7개 포함」이 없다 — 앞 편이 물건이 늦은 건으로 끝나지 않았다');
    await 때('3호기 카드에서 ‘업무'); await 보며(g, 설비.단추('초기화', 삼호기)); await g.쉼(300); await U.되돌리기열기(삼호기); await 때('3호기 카드에서만'); await U.되돌리기(삼호기); await g.포털.기다림(U.사실(삼호기, '가용 0개'), 10); await 보며(g, U.사실(삼호기, '가용 0개'));
  },
  te0602: async (g, 때) => {
    const { 설비, 건 } = g.포털, U = 업무(g); await 때('‘예비품 구매 시작’을'); await 보며(g, 설비.단추('시작', 삼호기)); await g.쉼(200); await U.시작(삼호기); await 때('‘처리 건에서 보기’를'); await U.건열기(); await 건.할일기다림(90); await 때('B-OEM에 일곱 개를'); await 보며(g, 건.할일(비오)); await 때('발주 금액이 385만'); await 보며(g, 건.값칸('발주 금액'), 'box', { 둘레: 0 }); await 때('‘승인하면 구매팀장 승인으로'); await 보며(g, 건.할일('승인하면 구매팀장 승인으로 넘어갑니다.')); await 때('그 승인까지 끝나야'); await 보며(g, 건.할일('그 승인까지 끝나면')); await 때('추천받은 안을 그대로'); await 보며(g, 건.승인단추()); await U.넘김();
  },
  te0603: async (g, 때) => { const { 건, 그림 } = g.포털; await 건.할일기다림(60); await 때('‘흐름 그림’을 열어'); await 건.진행으로(); await 건.보기('흐름 그림'); await 그림.상태기다림(팀장승인, ['지금'], 30); await 때('금액을 보는 마름모에서'); await g.강조(await 그림.화살표(금액, 팀장승인), 'band'); await 때('구매팀장 승인에 멈췄'); await g.강조(await 그림.지금표(팀장승인)); await 때('아직 주문은'); await g.강조(await 그림.기호(발주)); },
  te0604: async (g, 때) => {
    const { 건 } = g.포털, U = 업무(g); await 때('이제 위로 올라가서'); await g.포털.맨위로(); await 때('아까와 똑같이'); await 보며(g, U.제목(순정)); await 때('‘앞 단계의 승인’이라는'); await 보며(g, U.앞승인()); await 때('구매 담당이 어느 안을'); await 보며(g, U.앞승인(순정)); await 때('위에 발주 금액도'); await 보며(g, 건.값칸('발주 금액'), 'box', { 둘레: 0 }); await 때('제가 누르는 승인은'); await 보며(g, 건.승인단추()); await 때('줄 오른쪽 끝을'); await 보며(g, { css: '#todoPanel .turn-foot' }); await 때('‘구매팀장 역할로'); await 보며(g, U.역할글());
  },
  te0605: async (g, 때) => { const U = 업무(g); await 때('이 발주안을 반려'); await 보며(g, U.반려단추()); await 때('‘반려’를 누르고'); await U.반려열기(); await 보며(g, U.사유칸()); await 때('‘이번 달 예산이'); await g.포털.쓰기(U.사유칸(), '이번 달 예산이 모자라니 싼 쪽으로 해 주세요'); await 때('‘반려 확정’을'); await 보며(g, U.반려확정()); await g.쉼(300); await U.넘김('반려'); },
  te0606: async (g, 때) => {
    const { 건, 그림 } = g.포털, U = 업무(g); await 건.끝나기(60); await 때('처리 결과가 ‘반려’로'); await 보며(g, 건.결과표()); await 때('구매 담당이 승인한 안이'); await 보며(g, await U.결과칸(담당승인)); await 때('구매팀장이 반려한 사유가'); await 보며(g, await U.결과칸(팀장승인)); await 때('‘흐름 그림’도'); await 건.진행으로(); await 건.보기('흐름 그림'); await 때('아래로 내려가서 반려'); await g.강조(await 그림.기호('반려 보고')); await 때('하고 끝났어요'); await g.강조(await 그림.기호('반려 종결', { 밑이름: true })); await 때('발주 넣기는 지나가지'); await g.강조(await 그림.기호(발주)); await 때('주문이 나가기 전에'); await g.강조(await 그림.기호(팀장승인));
  },

  // ── 7. 이번에는 싼 공급사로 올려 본다
  te0701: async (g, 때) => { const { 설비, 건 } = g.포털, U = 업무(g); await 때('‘결함 시뮬레이션’으로'); await g.포털.메뉴('유압 설비', 'scenario'); await U.켜짐('시작', 삼호기); await 때('‘재고 보충 필요’가'); await 보며(g, U.알약(삼호기)); await 때('들어올 걸로 잡힌'); await 보며(g, U.사실(삼호기, '가용 0개')); await 때('‘예비품 구매 시작’을'); await 보며(g, 설비.단추('시작', 삼호기)); await g.쉼(200); await U.시작(삼호기); await 때('‘처리 건에서 보기’를'); await U.건열기(); await 건.할일기다림(90); },
  te0702: async (g, 때) => { const { 건 } = g.포털; await g.포털.맨위로(); await 때('B-OEM에서 사자고'); await 보며(g, 건.할일(비오)); await 때('구매팀장이 이번 달'); g.강조끄기(); await 때('이번 달 예산으로는'); await 보며(g, 건.값칸('발주 금액'), 'box', { 둘레: 0 }); },
  te0703: async (g, 때) => {
    const { 건 } = g.포털, U = 업무(g); await 보며(g, U.다른안단추()); await 때('‘다른 안 고르기’를'); await U.다른안(); await U.안접펴기(순정, false); await 때('‘대체 승인 공급사 발주’를'); await 보며(g, U.안이름(대체)); await g.쉼(250); await U.안고르기(대체); await 때('A정밀이에요'); await 보며(g, U.안구절(대체, 'A정밀 (저가)')); await 때('이쪽이 더 많이'); await 보며(g, { 줄들: [U.안점수(순정, '420만 원'), U.안점수(대체, '475만 원')] }); await 때('공급사에 내야 하는'); await 보며(g, await U.안칸(대체, '발주 금액')); await 때('이 안으로 사 보겠습니다'); await g.포털.맨위로(); await 보며(g, U.제목(대체));
    if ((await U.글(건.할일())).includes('구매팀장 승인으로 넘어갑니다')) 주의('te0703: 245만 원짜리를 골랐는데 승인 카드가 아직 구매팀장 이야기를 한다');
  },
  te0704: async (g, 때) => { const { 건 } = g.포털, U = 업무(g); await 때('왜 바꿨는지도'); await 보며(g, U.사유칸()); await 때('‘구매팀장이 이번'); await g.포털.쓰기(U.사유칸(), '구매팀장이 이번 달 예산에 맞추라고 해서'); await 때('이제 ‘승인’을'); await 보며(g, 건.승인단추()); await U.넘김(); },      // 여기서부터 24초
  te0705: async (g, 때) => { const { 건 } = g.포털, U = 업무(g), 줄 = 건.줄(입고); await 건.진행으로(); await 건.보기('목록'); await 때('24초쯤 기다리면'); if (await g.포털.보이나(줄) && !await g.포털.보이나(U.줄표(입고))) await 보며(g, 줄); else 주의('te0705: 물건이 말보다 먼저 왔다'); await 때('어느 길로 갔는지는'); g.강조끄기(); await 건.끝나기(60); },
  te0706: async (g, 때) => { const { 건 } = g.포털, U = 업무(g); await g.포털.맨위로(); await 때('‘미달’이라고'); await 보며(g, 건.결과표()); await 때('‘입고 수량’을 보세요'); await 보며(g, await U.결과칸('입고 수량')); await 때('나머지 한 개는'); g.강조끄기(); await 때('‘검수 불합격 · 반품’이라고'); await 보며(g, await U.결과칸('검수 불합격 · 반품')); await 때('이론에서 A공급사'); g.강조끄기(); },
  te0707: async (g, 때) => {
    const { 건, 그림 } = g.포털, U = 업무(g); await 때('‘흐름 그림’을 열고'); await 건.진행으로(); await 건.보기('흐름 그림'); await 때('‘전체 흐름’을 누르세요'); await 그림.전체(); await 때('금액을 보는 마름모에서'); await g.강조(await 그림.화살표(금액, 발주), 'band'); await 때('구매팀장 승인에는'); await g.강조(await 그림.기호(팀장승인)); await 때('에이전트가 추천한 안은'); await g.층.글상자(null, ['에이전트가 추천한 안   385만 원'], { x: 720, y: 930 }); await 때('구매 담당이 승인한 안은'); await g.층.글상자(null, ['에이전트가 추천한 안   385만 원', '구매 담당이 승인한 안   245만 원   →   300만 원 이하'], { x: 720, y: 930, 새줄: 1 }); await g.강조(await 그림.화살표(금액, 발주), 'band'); await 때('같은 판본 2로'); await g.강조({ 줄들: [await 그림.기호(팀장승인), await 그림.기호(발주)] });
  },
  te0708: async (g, 때) => {
    const { 건, 그림 } = g.포털, U = 업무(g); await g.층.글상자끄기(); await 때('입고 확인을 지나서'); await g.강조(await 그림.기호(입고)); await 때('부족 보고로 내려갔고'); await g.강조(await 그림.화살표('모두 합격?', 부족), 'band'); await 때('‘부족 종결’에서'); await g.강조(await 그림.기호('부족 종결', { 밑이름: true })); await 때('‘닫기’를 누르고'); await 보며(g, U.그림닫기()); await g.쉼(250); await 그림.전체닫기(); await 때('‘목록’으로 바꿔서'); await 건.보기('목록'); await 때('일곱 개를 발주했는데'); await 보며(g, 건.줄글(부족, '7개를 발주했지만 6개만 입고됐습니다')); await 때('불합격해서 반품했다고'); await 보며(g, 건.줄글(부족, '1개는 검수에서 불합격해 반품했습니다')); await 때('만들어 둔 자리에'); await 보며(g, 건.줄(부족));
  },
  te0709: async (g, 때) => { const { 건 } = g.포털, U = 업무(g); await 때('지금 다시 발주할'); await 보며(g, 건.줄글(부족, '지금 다시 발주할 것은 없습니다')); await 때('위에 있는 가용 재고를'); await g.포털.맨위로(); await 보며(g, await U.결과칸('가용 재고')); await 때('두 개였어요'); await 보며(g, U.결과구절('재주문점 2개 이상')); await 때('그래도 우리가 돈을'); await 보며(g, await U.결과칸('입고 수량')); await 때('구매 담당에게 한 개가'); await 보며(g, await U.결과칸('검수 불합격 · 반품')); await 때('어떻게 마저 받을지는'); g.강조끄기(); },

  // ── 8. 10회차를 마치며
  te0801: async (g, 때) => {
    const { 흐름, 그림 } = g.포털, 그림칸 = { css: '#flowPicture .flow-canvas' }; g.강조끄기(); await 때('정기 정비도 예비품'); await g.포털.메뉴(null, 'flows'); await 흐름.열기(정비흐름); await 때('들은 대로 한번'); await 보며(g, 그림칸); await 때('부품도 사 봤고요'); await 흐름.열기(이름); await 보며(g, 그림칸); await 때('나중에 구매팀장 승인도'); await 그림.전체(); await 때('그 자리를 찾아서'); await g.강조({ 묶음: [await 그림.기호(금액, { 밑이름: true }), await 그림.기호(팀장승인), await 그림.기호('승인?', { 곁: 팀장승인, 밑이름: true }), await 그림.기호(지연), await 그림.기호('알림 보냄', { 곁: 지연, 밑이름: true })] });
  },
  te0802: async (g, 때) => {      // 접힌 「처리 완료」에는 세 건만 보여, 2호기 건을 보이려면 더 보기를 편다
    const { 건, 그림 } = g.포털, U = 업무(g), 더 = { css: '#instList [data-done-more]' }; await 때('‘처리 완료’ 밑에'); await 그림.전체닫기(); await g.포털.메뉴(null, 'instances'); await g.포털.기다림(건.목록줄(이름, 0), 15); if (await g.포털.보이나(더)) await g.포털.누르기(더); await 보며(g, U.묶음머리('처리 완료')); await 때('2호기 정기 정비도'); await 보며(g, 건.목록줄(정비흐름, 0)); await 때('방금 한 예비품'); await 보며(g, 건.목록줄(이름, 0)); await 때('2호기는 이제 정비팀이'); await g.포털.메뉴('유압 설비', 'process'); await U.지금기록(); await 보며(g, U.기록칸('정기 점검', 5)); await 때('한 개가 불량이라'); await 보며(g, U.기록칸('검수 1개 불합격', 6));
  },
  te0803: async (g, 때) => { const 자 = { x: 900, y: 640 }; await 때('그 일은 정비팀하고'); g.강조끄기(); await 때('그 사람도 몇 시부터'); await g.층.글상자('다음 근무조가 알고 있어야 할 것', ['2호기를 몇 시부터 네 시간 동안 세우는지'], 자); await 때('뭘 골라서'); await g.층.글상자('다음 근무조가 알고 있어야 할 것', ['2호기를 몇 시부터 네 시간 동안 세우는지', '그 밖에는 무엇을 골라서, 어떻게 알려 줄까?'], { ...자, 새줄: 1 }); },
  te0804: async (g, 때) => { const 자 = { x: 900, y: 640 }, 상 = ['1. 일하는 순서를 그림으로 그리기', '2. 에이전트가 찾아볼 지식 넣기', '3. 그 일을 맡을 에이전트를 만들어서 돌려 보기'], 띄움 = (n, 새줄 = null) => g.층.글상자('다음 시간 · 11회차 교대 인수인계', 상.slice(0, n), { ...자, 새줄 }); await 때('일하는 순서를 그림으로'); await 띄움(1); await 때('에이전트가 찾아볼'); await 띄움(2, 1); await 때('그 일을 맡을 에이전트를'); await 띄움(3, 2); },
  te0805: async (g, 때) => { const U = 업무(g), 자 = { x: 900, y: 640 }, 상 = ['포털을 지금 그대로 두기', '‘업무 데이터 초기화’를 누르지 않기']; await g.층.글상자끄기(); await 때('이번에는 포털을'); await g.층.글상자('11회차까지', 상.slice(0, 1), 자); await 때('‘업무 데이터 초기화’도'); await g.층.글상자('11회차까지', 상, { ...자, 새줄: 1 }); await 때('우리가 처리한 이'); await g.층.글상자끄기(); await U.여럿([U.기록줄('정기 점검'), U.기록줄('검수 1개 불합격')]); },
  te0806: null,
};
