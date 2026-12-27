// 9회차 실습 5 「빠진 일을 그려 넣고 다시 돌려 보기」의 조작. 포털은 촬영도구/포털화면.mjs의 묶음으로 다루고(본보기 통합_09_07_내그림으로돌리기.mjs), 그리기는 길뚫기에서 말대로 눌러 본 자리 셈(말대로.mjs ne)을 쓴다.
// 큐 파일은 `node 촬영도구/큐만들기.mjs 통합_09_08_빠진일그려넣기`, 사진은 사진_09_08.py(3구간에서 쿨러경보_2.bpmn을 받은 뒤, 31구간 앞에. 폴더_숫자 · 폴더_2는 3구간 앞에 한 번 찍어 둔다).
// 09_07을 끝까지 녹화한 바로 그 포털에서 이어 찍는다: 「내 쿨러 경보」 판본 1이 운영 중이고, 그 흐름으로 끝난 처리 건이 하나뿐이어야 한다(1절 준비가 본다 — 7절이 세 건을 센다). 2절은 09_07이 판본 1로 등록한 받은파일/쿨러경보.bpmn을 열어 고친다 — 다른 파일이면 포털이 새 흐름이냐고 묻고 정해 둔 단계가 이어지지 않는다.
//
// 다시 찍을 때 되돌릴 것(시험용 포털 18088에서만)
//   1 · 2 · 3 · 31구간  포털을 바꾸지 않는다. 그대로 다시 찍는다(3절에서 받는 쿨러경보_2.bpmn은 덮어쓴다)
//   4절부터          고친 그림을 가져오고 판본 2를 등록 · 배포한다. 판본 하나만 지우는 길이 없다. 등록 전이면 「…」 › [고친 그림 가져오기]로 쿨러경보.bpmn을 다시 넣으면 새 단계의 설정이 빠져 처음과 같아진다. 등록한 뒤면 흐름을 지우고(「…」 › [경보에서 내리기] → [이 흐름 지우기]) 업무 DB의 숨은 건 · 배포 기록까지 지운 다음(까닭은 09_07 머리 — 남으면 판본 번호가 밀린다) 09_07 2~8절을 리허설로 다시 돌린다
//   5절부터 · 6절부터  열린 건을 끝내고 1호기 [쿨러 복구](설비.복구됨). 끝난 건은 목록에 남아 7절의 「세 건」이 네 건이 되므로, 그때는 위처럼 흐름부터 다시 만든다. 5 · 6 · 7절은 한 번에 이어 찍는 편이 싸다
//   7 · 8절부터       경보에서 내린 뒤면 흐름 화면에서 「내 쿨러 경보」 판본 2를 [배포]하면 7절 첫 화면으로 돌아온다(배포 기록에 한 줄이 더 남는다)
import { 보며, 글찾기 } from './촬영도구/포털화면.mjs'; import { 선길 } from './촬영도구/선길.mjs';
export const 대본 = '09회차/대본/08_실습_빠진일그려넣기.md', 사진 = '통합_09_08';
export const 나눔 = { ne0310: 31 };      // 3절은 bpmn.io에서 그린 뒤 토큰 페이지로 건너간다
export const 쉼 = { ne0202: '결과 뒤', ne0303: '결과 뒤', ne0308: '결과 뒤', ne0311: '결과 뒤', ne0312: '결과 뒤', ne0402: '결과 뒤', ne0504: '결과 뒤', ne0507: '결과 뒤', ne0605: '결과 뒤', ne0608: '결과 뒤', ne0706: '결과 뒤' };
const 이름 = '내 쿨러 경보', 파일 = '쿨러경보.bpmn', 고친 = '쿨러경보_2.bpmn', 유온칸 = '조치 뒤 예측 평형 유온';
const 프 = (x, y, w, h) => ({ 프레임: { x, y, w, h } }), 폴더줄 = k => 프(452, 408 + 37 * k, 752, 36), 나란히줄 = [1108, 408, 750, 36];      // 사진 속 자리(폴더창을 (410, 200) · (1066, 200)에 놓은 것)
const 아이콘 = 이름 => ({ css: `.djs-palette .entry[data-action="${이름}"]` }), 옆 = 이름 => ({ css: `.djs-context-pad .entry[data-action="${이름}"]` }), 폴더 = { css: '[title="open BPMN diagram from local file system"]' }, 받기 = { css: '[title="Download as BPMN 2.0 file"]' }, 빼기 = { css: '[title*="oom out" i]' };
const 사이 = async (g, a, c) => { const r = await g.판.선상자(await g.판.선찾기(a, c)); return { x: r.x + 8, y: r.y - 12, w: r.w - 16, h: r.h + 24 }; }, 가운데 = r => ({ x: r.x + r.w / 2, y: r.y + r.h / 2 }), 길칠 = async (g, id, 옵) => g.강조({ 줄들: await 선길(g, id) }, 'band', 옵);
const 목록칸 = async (g, 글) => { const b = await (await g.판.목록줄(글)).boundingBox(); return { x: b.x, y: b.y, w: b.width, h: b.height }; };
const 시스템일 = async (g, id) => { await g.판.스패너열기(id); await g.강조(await 목록칸(g, 'Service task'), 'box', { 둘레: -3 }); };      // 스패너를 열고 고를 줄을 짚는 데까지
const 더할일 = (g, n) => g.층.글상자('그림에 더할 일', ['1. 냉각 명령 다음에, 온도를 다시 재기', '2. 쿨러를 점검해 달라고 정비 요청 등록하기'].slice(0, n), { x: 860, y: 800, 새줄: n > 1 ? n - 1 : null });
const 주의 = 글 => console.warn('[주의] ' + 글);

export const 준비 = {
  1: async g => {
    await g.포털.열기('#/instances', { 비움: false }); await g.포털.기다림(g.포털.건.목록줄(이름), 20); const n = await g.손.진짜.evaluate(t => [...document.querySelectorAll('#instList .row .row-title')].filter(e => e.textContent.trim() === t).length, 이름); if (n !== 1) throw Error(`시작 상태가 아니다: 「${이름}」 처리 건이 ${n}건이다(09_07이 끝낸 한 건만 있어야 7절에서 세 건이 된다)`);
    await g.포털.건.고르기(이름); await g.포털.맨위로();
  },
  2: async g => { await g.판.열기(); await g.판.쿠키걷기(); await g.판.새그림(); await g.층.끝화면(1); },
  31: async g => { await g.토큰.열기(); await g.층.끝화면(3); },
  4: async g => { await g.포털.열기('#/instances', { 비움: false }); await g.층.끝화면(31); },
};

export const 큐 = {
  // ── 1. 어디를 고칠지 찾는다
  ne0101: async (g, 때) => { const { 건 } = g.포털; await 때('기름이 식었는지는'); await 보며(g, 건.결과글('효과는 확인하지 않고 끝났습니다')); await 때('우리가 골라 둔 대로'); await 보며(g, 건.결과표()); await 때('이번 시간에는'); g.강조끄기(); await g.층.글상자('이번 시간에 할 일', ['기름이 정말 식었을 때만 ‘정상’이라고 보고하게 그림 고치기'], { x: 900, y: 640 }); },
  ne0102: async (g, 때) => {
    const { 건 } = g.포털; await 때('왼쪽에서 ‘처리 건’을'); await g.층.글상자끄기(); await g.포털.메뉴(null, 'instances'); await 때('그때 끝난'); await 건.고르기(이름); await 때('진행 상황의 ‘목록’에서'); await 건.진행으로(); await 보며(g, 건.보기단추('목록')); await 때('냉각 명령 밑에 적힌'); await 보며(g, 건.줄('냉각 명령'));
    await 때('쿨러 팬 속도를'); await 보며(g, 건.줄글('냉각 명령', '쿨러 팬 속도 100 %')); await 때('설비에서 그 명령을'); await 보며(g, 건.줄글('냉각 명령', '설비가 실행했다고 답했습니다')); await 때('냉각 명령하고 바로 밑에'); await 보며(g, { 묶음: [건.줄('냉각 명령'), 건.줄('결과 보고')] });
  },
  ne0103: async (g, 때) => {
    const { 그림 } = g.포털, 흐름보기 = { css: '#instDetail .case-progress > footer .go' }; await 때('맨 아래 오른쪽에'); await 보며(g, 흐름보기); await 때('눌러서 우리 그림도'); await g.포털.누르기(흐름보기); await g.포털.기다림({ css: '#flowHead h2', 글: 이름 }, 15); await 그림.그려짐();
    await 때('냉각 명령에서 나간'); await 보며(g, await 그림.화살표('냉각 명령', '결과 보고'), 'band'); await 때('온도를 다시 재는 일을'); await 보며(g, { 줄들: [await 그림.기호('냉각 명령'), await 그림.기호('결과 보고')] }); await 때('일이 끝났다고 해서'); g.강조끄기();
  },
  ne0104: async (g, 때) => { const { 그림 } = g.포털; await 때('쿨러 핀에 때가'); await 보며(g, await 그림.기호('진단 · 조치 제안')); await 때('팬을 세게 돌려서'); await 보며(g, await 그림.기호('냉각 명령')); await 때('그 일도 그림에'); await 보며(g, await 그림.기호('시스템')); },
  ne0105: async (g, 때) => { g.강조끄기(); await 때('첫 번째는'); await 더할일(g, 1); await 때('두 번째는'); await 더할일(g, 2); },

  // ── 2. 온도를 다시 재고 길을 나눈다
  ne0201: async (g, 때, 둠) => {
    await 때('demo.bpmn.io에서'); await g.층.사진끄기(); await g.강조(폴더, 'box', { 둘레: 7 }); await 때('파일을 열어 주세요'); await g.판.파일열기(g.파일(파일)); for (const [k, 글] of Object.entries({ s: '쿨러 성능 저하 경보', u: '운전원 승인', g: '승인?', c: '냉각 명령', r: '결과 보고', j: '반려 보고', e1: '처리 완료', e2: '반려 종결' })) 둠[k] = await g.판.찾기(글);
    await 때('사이에 작업이 몇 개'); await g.강조(await 사이(g, 둠.c, 둠.r), 'box', { 둘레: 0 }); await 때('오른쪽 아래에 있는 빼기를'); await g.강조(빼기); await 때('눌러서 조금'); await g.판.크기단추('줄임');
    // 벌린 뒤에도 큰 상자가 화면에 다 들어오게: 한 번으로 모자라면 한 번 더 줄이고, 오른쪽으로 넘치면 종이를 왼쪽으로 옮긴다
    const 잰 = async () => { const P = await g.판.자리(await g.판.상자()), B = (await g.판.자리(둠.c)).w / 100; return { 폭: P.w + 380 * B, 오른: P.x + P.w + 380 * B }; }; let z = await 잰(); if (z.폭 > 1430) { await g.판.크기단추('줄임'); z = await 잰(); } if (z.오른 > 1516) await g.판.종이옮기기(1506 - z.오른, 0);
    await 때('사이 벌리기를 누르고'); await g.판.도구('벌리기'); const rc = await g.판.자리(둠.c), B = rc.w / 100, x = rc.x + rc.w + 12, y = rc.y - 20; await 때('두 네모 사이에서'); await g.손.가기(x, y); await 때('쭉 끌어'); await g.판.잡아끌기({ x, y }, 380 * B, 0); await 때('네모 세 개쯤'); await g.강조(await 사이(g, 둠.c, 둠.r), 'box', { 둘레: 0 });
  },
  ne0202: async (g, 때, 둠) => { await 때('둥근 네모를 누르세요'); await g.판.도구('작업'); const B = (await g.판.자리(둠.c)).w / 100, p = await g.판.선가운데(await g.판.선찾기(둠.c, 둠.r), .22); await 때('방금 늘려 놓은'); await g.손.가기(p.x + 40 * B, p.y); await 때('자리에 놓습니다'); 둠.o = await g.판.놓기('작업', p.x + 40 * B, p.y, true); await 때('‘효과 확인’이라고'); await g.판.쓰기('효과 확인'); await 때('엔터를 쳐'); await g.판.엔터(); },
  ne0203: async (g, 때, 둠) => { await 때('정말 기름이 식었는지'); await g.강조(둠.o); await 때('1회차에서 재관측'); g.강조끄기(); await 때('네모에도 같은 이름을'); await g.강조(둠.o); },
  ne0204: async (g, 때, 둠) => { await 때('시스템이 센서에서'); await g.강조(둠.o); await 때('네모 옆에 나온'); await g.강조(옆('replace')); await 때('누르고, Service'); await 시스템일(g, 둠.o); await 때('골라서 톱니바퀴를'); await g.판.고르기('Service task'); const r = await g.판.자리(둠.o); await g.층.확대({ x: r.x - 6, y: r.y - 6, w: r.w + 12, h: r.h + 12 }, { 배: 3.6, x: 1240, y: 60 }); await g.강조(둠.o); },
  ne0205: async (g, 때, 둠) => {
    await g.층.확대끄기(); await 때('다시 재 보면'); await g.강조(둠.o); await 때('여기서 길을 한번 더'); await g.강조(await 사이(g, 둠.o, 둠.r), 'box', { 둘레: 0 }); await 때('효과 확인 다음에 있는'); await g.판.도구('마름모'); const p = await g.판.선가운데(await g.판.선찾기(둠.o, 둠.r), .28); await g.손.가기(p.x, p.y); await 때('하나 놓으세요'); 둠.k = await g.판.놓기('마름모', p.x, p.y, true);
    await 때('마름모를 두 번'); await g.판.두번(둠.k); await g.판.이름칸(); await 때('‘식었나’라고'); await g.판.쓰기('식었나'); await 때('물음표를'); await g.판.쓰기('?'); await g.쉼(300); await g.판.엔터();
  },
  ne0206: async (g, 때, 둠) => { await 때('식었는지 확인하는'); await g.강조(둠.o); await 때('마름모는 그때 나온'); await g.강조({ 이름까지: 둠.k }); await 때('운전원이 승인할지'); await g.강조(둠.u); await 때('‘승인?’이라고'); await g.강조({ 이름까지: 둠.g }); },

  // ── 3. 식었을 때와 안 식었을 때의 길을 그린다
  ne0301: async (g, 때, 둠) => { await 때('기름이 식었을 때 갈'); await 길칠(g, await g.판.선찾기(둠.k, 둠.r)); await 때('이제 정상이라고'); await g.강조(둠.r); await 때('결과를 보고하기 전에'); await g.강조(await 사이(g, 둠.k, 둠.r), 'box', { 둘레: 0 }); },
  ne0302: async (g, 때, 둠) => { await 때('화살표 위에'); await g.판.도구('작업'); const p = await g.판.선가운데(await g.판.선찾기(둠.k, 둠.r), .5); await g.손.가기(p.x, p.y); await 때('하나 놓으세요'); 둠.w = await g.판.놓기('작업', p.x, p.y, true); await 때('‘정비 요청 등록’이라고'); await g.판.쓰기('정비 요청 등록'); await 때('엔터를 칩니다'); await g.판.엔터(); await 때('스패너에서'); await 시스템일(g, 둠.w); await 때('를 고를게요'); await g.판.고르기('Service task'); await g.강조(둠.w); },
  ne0303: async (g, 때, 둠) => { const kw = await g.판.선찾기(둠.k, 둠.w); await 때('마름모에서 정비 요청'); await 길칠(g, kw); await 때('두 번 누르고'); const p = await g.판.선가운데(kw, .5); await g.손.p.mouse.dblclick(p.x, p.y); await g.판.이름칸(); await 때('‘예’라고 적으세요'); await g.판.쓰기('예'); await g.판.엔터(); await 때('이 길로 가는'); await g.강조({ 묶음: [둠.k, 둠.w] }); },
  ne0304: async (g, 때, 둠) => {
    await 때('반려 보고에서 반려'); await 길칠(g, await g.판.선찾기(둠.j, 둠.e2)); await 때('오른쪽 끝에 있는'); await g.강조({ 이름까지: 둠.e2 }); await 때('왼쪽으로 쭉'); const rj = await g.판.자리(둠.j), B = rj.w / 100; await g.판.옮겨놓기(둠.e2, rj.x + rj.w + 70 * B, 가운데(rj).y);
    await 때('그 뒤로 자리가'); const e = await g.판.자리(둠.e2), w = await g.판.자리(둠.w); await g.강조({ x: e.x + e.w + 26 * B, y: rj.y - 6 * B, w: w.x + w.w + 150 * B - e.x - e.w - 26 * B, h: rj.h + 12 * B });      // 비게 된 자리
  },
  ne0305: async (g, 때, 둠) => { await 때('목표한 만큼'); await g.강조({ 이름까지: 둠.k }); await 때('마름모를 누르고'); await g.판.누르고(둠.k); await 때('네모를 하나 더'); 둠.x = await g.판.붙여(둠.k, '작업'); await 때('‘미달 보고’라고'); await g.판.쓰기('미달 보고'); await g.판.엔터(); await 때('시스템이 맡을'); await 시스템일(g, 둠.x); await 때('로 바꿉니다'); await g.판.고르기('Service task'); await g.강조(둠.x); },
  ne0306: async (g, 때, 둠) => { await 때('테두리가 굵은'); 둠.e3 = await g.판.붙여(둠.x, '끝'); await 때('‘회복 안 됨’이라고'); await g.판.쓰기('회복 안 됨'); await g.판.엔터(); },
  ne0307: async (g, 때, 둠) => { await 때('여기서 끝내도'); await g.강조({ 이름까지: 둠.e3 }); await 때('점검해 달라는 요청만'); await g.강조(둠.w); await 때('그래서 미달 보고를'); await g.강조(둠.x); await 때('거기까지 맡는'); await g.강조({ 묶음: [둠.x, { 이름까지: 둠.e3 }] }); },
  ne0308: async (g, 때, 둠) => {
    const kw = await g.판.선찾기(둠.k, 둠.w), kx = await g.판.선찾기(둠.k, 둠.x); await 때('기름이 식었다는 게'); await 길칠(g, kw); await 때('그 밖의 경우에는'); await 길칠(g, kx); await 때('아래로 내려가는 화살표를'); await g.판.선누르고(kx, .6); await 때('스패너에서'); await g.강조(옆('replace')); await g.판.스패너열기(kx); await g.강조(await 목록칸(g, 'Default flow'), 'box', { 둘레: -3 }); await 때('를 골라 주세요'); await g.판.고르기('Default flow');
    const r = await g.판.자리(둠.k); await g.층.확대({ x: r.x - 34, y: r.y - 5, w: r.w + 68, h: r.h + 32 }, { 배: 3.4, x: 1240, y: 60 });
  },
  ne0309: async (g, 때) => { await g.층.확대끄기(); await 때('왼쪽 아래에 있는'); await g.강조(받기, 'box', { 둘레: 7 }); await 때('누르세요'); await g.판.내려받기(g.파일(고친)); await 때('처음 그린 파일은'); await g.층.사진('폴더_숫자', { 녹임: 200 }); await g.강조(폴더줄(2), 'box', { 둘레: -3 }); await 때('숫자가 붙은 새 파일을'); await g.강조(폴더줄(0), 'box', { 둘레: -3 }); await 때('‘쿨러경보 2’로'); await g.층.사진('폴더_2'); await g.강조(폴더줄(0), 'box', { 둘레: -3 }); },
  ne0310: async (g, 때, 둠) => {      // 토큰 페이지
    await 때('토큰을 움직이는 페이지에'); await g.층.사진('나란히_앞', { 녹임: 200 }); await g.강조(프(...나란히줄), 'box', { 둘레: -3 }); await 때('쿨러경보 2 파일을'); await g.손.가기((나란히줄[0] + 90) / g.층.배, (나란히줄[1] + 20) / g.층.배); await g.손.가기(480 / g.층.배, 560 / g.층.배, { ms: 1100 }); await g.토큰.놓기(g.파일(고친)); await g.층.사진('나란히_뒤');
    await 때('시작 이벤트가 잘'); await g.층.사진끄기(); const T = 둠.T = {}; for (const [k, 글] of Object.entries({ s: '쿨러 성능 저하 경보', g: '승인?', c: '냉각 명령', o: '효과 확인', k: '식었나?', w: '정비 요청 등록', r: '결과 보고', x: '미달 보고', e1: '처리 완료', e3: '회복 안 됨' })) T[k] = await g.토큰.찾기(글); await g.강조({ 이름까지: T.s }); await 때('종이의 빈 데를'); await g.토큰.내리기(60, 700, 740, -18);      // 왼쪽으로도 조금 — 「처리 완료」에 뜨는 Finished가 오른쪽 끝에서 잘리지 않게
    await 때('Token Simulation을'); await g.강조({ css: '.bts-toggle-mode' }); await g.토큰.켜고끄기(); await 때('첫 번째 마름모는'); await g.토큰.길(T.g, T.c); await 길칠(g, (await g.토큰.선(T.g, T.c)).id); await 때('이번에는 길만'); g.강조끄기();
  },
  ne0311: async (g, 때, 둠) => { const T = 둠.T; await 때('두 번째 마름모는'); await g.토큰.길(T.k, T.w); await 길칠(g, (await g.토큰.선(T.k, T.w)).id); await 때('시작 이벤트에서 출발'); await g.토큰.단추(T.s, 'Trigger Event'); await 때('처리 완료까지'); await g.강조(await g.끝본(T.e1)); },
  ne0312: async (g, 때, 둠) => {
    const T = 둠.T; await 때('두 번째 마름모만'); await g.층.사진끄기(); await g.토큰.길(T.k, T.x); await 길칠(g, (await g.토큰.선(T.k, T.x)).id); await 때('다시 출발해'); await g.토큰.단추(T.s, 'Trigger Event'); await 때('‘회복 안 됨’까지'); await g.강조(await g.끝본(T.e3));
    await 때('두 길 다'); await g.층.사진끄기(); await g.강조({ 줄들: [{ 이름까지: T.e1 }, { 이름까지: T.e3 }] });
  },

  // ── 4. 새로 그린 것만 정하고, 새 판본을 배포한다
  ne0401: async (g, 때) => {
    const { 흐름 } = g.포털, 줄 = 흐름.메뉴줄('점셋', '고친 그림 가져오기'); await 때('포털로 돌아와서'); await g.층.사진끄기(); await 때('을 누르고 ‘내 쿨러'); await g.포털.메뉴(null, 'flows'); await 때('를 여세요'); await 흐름.열기(이름); await 때('이름이 적힌 줄'); await 보며(g, 흐름.단추('점셋')); await 때('점 세 개를'); await 흐름.메뉴열기('점셋', '고친 그림 가져오기'); await 보며(g, 줄);
    await 때('골라서 쿨러경보 2'); await 흐름.메뉴고르기('점셋', '고친 그림 가져오기'); await g.포털.기다림(흐름.파일칸(), 5); await 흐름.파일고르기(g.파일(고친)); await 때('넣어 주세요'); await 흐름.가져오기();
  },
  ne0402: async (g, 때) => {
    const { 흐름 } = g.포털; await 때('단계 여섯 개는'); await 보며(g, 흐름.알림('단계 6개는 앞서 정한 그대로입니다.')); await 때('새 단계 세 개를'); await 보며(g, 흐름.알림('새 단계 3개를 정하세요.')); await 때('효과 확인, 정비'); await g.포털.보이기({ css: '#flowPlan' }, .05, { 꼭: true }); await 보며(g, { 줄들: ['효과 확인', '정비 요청 등록', '미달 보고'].map(n => 흐름.정할줄(n)) }); await 때('마름모도 하나 더'); await 보며(g, 흐름.정할줄('식었나?'));
    await 때('위에 있는 ‘단계 정하기’'); await 보며(g, { css: '#flowSteps .phase', 구절: '단계 정하기 9 / 13' }, 'box');
  },
  ne0403: async (g, 때) => {
    const { 흐름, 창 } = g.포털; await 때('오른쪽 위에 있는'); await 보며(g, 흐름.단추('다음')); await 때('누르세요'); await 창.다음('효과 확인 정하기', '효과 확인'); await 때('그걸 고릅니다'); await 창.하는일('효과 확인'); await 때('설비 시간으로 15분'); await 보며(g, { ...창.고른일('효과 확인'), 구절: '설비 시간으로 15분 동안 값을 지켜보고 회복했는지 판정합니다.' }); await 때('지금은 가상 설비'); g.강조끄기(); await 때('1분쯤 됩니다'); await 보며(g, 창.다음단추());
  },
  ne0404: async (g, 때) => {
    const { 창 } = g.포털; await 때('그다음은 ‘식었나?’'); await 창.다음('식었나?'); await 보며(g, 창.제목('식었나?'), 'box'); await 때('무엇에 따라 길이'); await 보며(g, 창.물음('무엇에 따라 갈리나요?')); await 때('‘설비가 회복했는가’를'); await 창.고르기('fork.var', '설비가 회복했는가'); await 보며(g, 창.칸('fork.var')); await 때('답이 ‘예’일 때'); await 창.길고르기('정비 요청 등록', '「예」일 때'); await 보며(g, 창.길('정비 요청 등록')); await 때('가게 해 주세요'); await g.쉼(700); await 보며(g, 창.다음단추());
  },
  ne0405: async (g, 때) => { const { 창 } = g.포털; await 때('다음은 정비 요청'); await 창.다음('정비 요청 등록'); await 때('하는 일에서'); await 창.하는일('정비 요청 등록'); await 보며(g, 창.고른일('정비 요청 등록')); await g.쉼(300); await g.층.글상자('', ['정비 시각이 담긴 값은 비워 둬도 됩니다'], { x: 640, y: 420 }); await 때('그 뒤에 있는'); await 보며(g, 창.다음단추()); await 때('첫 번째 판본을'); await g.층.글상자끄기(); await 창.다음('결과 보고'); await 때('벌써 ‘정상’으로'); await 보며(g, 창.칸('cfg.outcome')); await 때('다음으로 넘어갑니다'); await 창.다음('미달 보고'); },
  ne0406: async (g, 때) => {
    const { 창 } = g.포털; await 때('이제 미달 보고예요'); await 보며(g, 창.제목('미달 보고'), 'box'); await 때('하는 일은'); await 창.하는일('결과 보고'); await 때('‘미달’로 정합니다'); await 창.고르기('cfg.outcome', '미달'); await 보며(g, 창.칸('cfg.outcome')); await 때('이 소식을 받아야'); await 보며(g, { css: '#flowStepBody .flow-config .field > label', 꼭: '더 알릴 사람' }); await 때('있는 ‘역할 더하기’'); const n = await 창.역할더하기(); await 때('‘설비보전팀장’을'); await 창.고르기(`cfg.notify.${n}.role`, '설비보전팀장'); await 보며(g, 창.칸(`cfg.notify.${n}.role`));
  },
  ne0407: async (g, 때) => { const { 흐름, 창 } = g.포털; await 때('이제 창을'); await 보며(g, 창.닫기단추('위')); await 때('닫아 볼게요'); await 창.닫기('위'); await 때('열세 가지가'); await 보며(g, 흐름.정할것()); await 때('오른쪽 위에 있는'); await 보며(g, 흐름.단추('등록')); await 때('을 누릅니다'); await 흐름.등록(); await 때('처음에 등록했던'); await 보며(g, 흐름.밑글('운영 판본 1')); await 때('판본 2로 하나 더'); await 보며(g, 흐름.알림('판본 2를 등록했습니다')); },
  ne0408: async (g, 때) => { const { 흐름 } = g.포털; await 때('아직 등록만 했으니까'); await 보며(g, 흐름.알림('아직 경보를 받지 않습니다.')); await 때('눌러 보세요'); await 흐름.배포창(); await 때('지금 판본 1이 받는'); await 보며(g, 흐름.창글('지금 판본 1이 받는 쿨러 성능 저하 경보를 판본 2가 받습니다.'), 'band'); },
  ne0409: async (g, 때) => { const { 흐름 } = g.포털; await 때('왜 배포하느냐는'); await 보며(g, 흐름.사유칸()); await 때('‘조치가 통했는지'); await g.포털.쓰기(흐름.사유칸(), '조치가 통했는지 확인하려고'); await 때('배포를 누를게요'); await 흐름.배포(); await 보며(g, 흐름.알림('판본 2를 배포했습니다')); },

  // ── 5. 똑같은 고장을 다시 낸다
  ne0501: async (g, 때) => {
    const { 설비 } = g.포털; await 때('‘유압 설비’에서'); await g.포털.누르기(g.포털.메뉴묶음('유압 설비')); await 때('을 여세요'); await g.포털.메뉴('유압 설비', 'scenario'); await g.포털.기다림(설비.단추('복구'), 15); await 때('먼저 1호기의'); await 보며(g, 설비.단추('복구')); await 때('눌러서 앞 실습에서'); await 설비.복구();
    await 때('쿨러 성능이 100퍼센트로'); await 보며(g, 설비.값줄()); await 때('위에 ‘운전 중’이라고'); await 보며(g, { 묶음: [설비.상태(), 설비.값줄()] }); await 설비.복구됨();      // 앞 건의 경보가 꺼지고 쿨러가 돌아올 때까지
  },
  ne0502: async (g, 때) => { const { 설비, 건 } = g.포털; await 때('돌아왔네요'); await 보며(g, { 묶음: [설비.상태(), 설비.값줄()] }); await 때('‘쿨러 열화 주입’을'); await 설비.고장넣기(); await 때('아래에 ‘처리 건이'); await 보며(g, 설비.과정()); await g.쉼(1500); g.강조끄기(); await 설비.건열림(); await 보며(g, 설비.과정줄('처리 건이 열렸습니다')); await 때('‘처리 건에서 보기’를'); await 설비.건보기(); await 건.할일기다림(); },
  ne0503: async (g, 때) => {
    const { 건 } = g.포털; await 때('팬 최대 운전을'); await 보며(g, 건.AI판단()); await 때('승인하면 어떻게'); await 보며(g, 건.할일('승인하면 쿨러 팬 속도를 100 %로 올립니다.')); await 때('효과가 확인되면'); await 보며(g, 건.할일('효과가 확인되면 오일 쿨러 점검 요청도 남깁니다')); await 때('운전원이 여기서'); await 보며(g, 건.승인단추()); await 때('바로 승인을 누르겠습니다'); await 건.빨리읽기(); await 건.승인(); await 건.단계끝남('냉각 명령');      // 3~8초. 다음 말이 「냉각 명령을 보냈는데」라, 보낸 것을 본 뒤에 넘어간다
  },
  ne0504: async (g, 때) => {
    const { 건, 그림 } = g.포털; await 때('아래로 내려가서'); await 건.진행으로(); await 때('‘흐름 그림’을 눌러'); await 건.보기('흐름 그림'); await 때('냉각 명령을 보냈는데'); await 보며(g, await 그림.기호('냉각 명령')); await 때('효과 확인에서 멈춰'); await 그림.상태기다림('효과 확인', ['지금'], 30); await 보며(g, await 그림.지금표('효과 확인')); await 때('지금은 시스템이'); await 보며(g, await 그림.기호('효과 확인')); await 때('1분쯤 기다려'); g.강조끄기(); await 건.끝나기(240);      // 끝나면 결과 카드가 끼어들며 그림이 밀린다 — 네모를 걷고 기다린다
  },
  ne0505: async (g, 때) => {
    const { 건 } = g.포털; await 때('진행 상황을 ‘목록’으로'); await 건.진행으로(); await 건.보기('목록'); await 때('효과 확인 밑에'); await 보며(g, 건.줄('효과 확인')); await 때('마지막으로 읽은'); await 보며(g, 건.줄글('효과 확인', await 글찾기(g, '#instRecord', /유온의 마지막 값\([^)]*\)/))); await 때('기준인 55도'); await 보며(g, 건.줄글('효과 확인', '기준(55 ℃ 아래) 안이고')); await 때('경보도 꺼져서'); await 보며(g, 건.줄글('효과 확인', '경보도 꺼져 회복된 것으로 판정했습니다'));
  },
  ne0506: async (g, 때) => { const { 건 } = g.포털; g.강조끄기(); await 때('그다음 줄에'); await 보며(g, 건.줄('정비 요청 등록')); await 때('그 아래에 결과'); await 보며(g, 건.줄('결과 보고')); await 때('등록된 요청에'); await 보며(g, 건.줄글('정비 요청 등록', await 글찾기(g, '#instRecord', /WO-[\w-]+/))); },
  ne0507: async (g, 때) => { const { 건 } = g.포털; await 때('위로 올라가서'); await g.포털.맨위로(); await 때('이번에도 ‘정상’'); await 보며(g, 건.결과표()); await 때('효과는 확인하지 않고'); g.강조끄기(); await 때('‘효과 확인에서 회복을'); await 보며(g, 건.결과글('효과 확인에서 회복을 확인하고 끝냈습니다')); await 때('유온이 몇 도인지'); await 보며(g, { 묶음: [{ css: '#caseTop .case-result dl.kv dt', 째: 0 }, { css: '#caseTop .case-result dl.kv dd', 째: 1 }] }); },

  // ── 6. 이번에는 안 식게 해 본다
  ne0601: async (g, 때) => { const { 건 } = g.포털; await 때('두 번 다 결과는'); await 보며(g, { 줄들: [건.목록표(이름, 0), 건.목록표(이름, 1)] }); await 때('기름이 충분히'); g.강조끄기(); },
  ne0602: async (g, 때) => {
    const { 설비, 건 } = g.포털; await 때('다시 ‘결함'); await g.포털.메뉴('유압 설비', 'scenario'); await g.포털.기다림(설비.단추('복구'), 15); await 때('1호기의 ‘쿨러 복구’를'); await 설비.복구(); await 때('쿨러 성능이 돌아오면'); await 보며(g, 설비.값줄()); await 설비.복구됨(); await 때('‘쿨러 열화 주입’을'); await 설비.고장넣기(); await 때('새 처리 건이 열리면'); await 보며(g, 설비.과정()); await g.쉼(1500); g.강조끄기(); await 설비.건열림(); await 때('‘처리 건에서 보기’를'); await 설비.건보기(); await 건.할일기다림();
  },
  ne0603: async (g, 때) => { const { 건 } = g.포털, 다른 = { css: '#tdMore' }; await 때('팬을 최대로 돌리자고'); await 보며(g, 건.AI판단()); await 때('‘조치 뒤 예측'); await 보며(g, 건.값칸(유온칸)); await 때('팬 속도를 거기까지'); g.강조끄기(); await 때('승인 단추 오른쪽에'); await 보며(g, 다른); await 때('누르세요'); await g.포털.누르기(다른); await g.포털.기다림({ css: '#todoPanel summary', 글: '조치 값 조정' }, 5); },
  ne0604: async (g, 때) => { const 막대 = { css: '#tdFan' }, 접기 = { css: '#todoPanel summary', 글: '조치 값 조정' }; await 때('아래로 쭉'); await 보며(g, 접기); await 때('그걸 펼쳐'); await g.포털.누르기(접기); await 때('막대가 나옵니다'); await 보며(g, 막대); await 때('추천받은 값은'); await 보며(g, { css: '#tdFan + output' }); await 때('막대를 옮겨서'); await g.포털.막대(막대, 70); await 보며(g, { css: '#tdFan + output' }); },
  ne0605: async (g, 때) => { const { 건 } = g.포털, 다시 = { css: '#tdPreview' }; await 때('승인 단추를 누를 수'); await 보며(g, 건.승인단추()); await 때('‘예측 다시 보기’를'); await 보며(g, 다시); await 때('누르세요'); await g.포털.누르기(다시); await g.포털.될때까지(() => !!document.querySelector('#tdReviewed b') && !!document.querySelector('#tdGo') && !document.querySelector('#tdGo').disabled, null, 60, '바꾼 값의 예측이 나오기'); await 보며(g, { css: '#tdReviewed b', 꼭: '다시 본 예측', 좌우: 1 }); },
  ne0606: async (g, 때) => {
    const { 건 } = g.포털; await 때('위로 올라가서'); await g.포털.맨위로(); await 때('아까 본 칸을'); await 보며(g, 건.값칸(유온칸)); await 때('위에는 이대로'); await 보며(g, { css: '#todoPanel .turn-notice[data-tone="warn"]', 구절: '승인하면 「미달」로 끝날 수 있습니다.' }); await 때('지금은 가상 설비에서'); g.강조끄기(); await 때('다시 아래로 내려가서'); await 보며(g, 건.승인단추()); await 때('70퍼센트로 승인을'); await 건.빨리읽기(); await 건.승인(); await 건.단계끝남('냉각 명령');
  },
  ne0607: async (g, 때) => { const { 건, 그림 } = g.포털; await 때('진행 상황에서 흐름'); await 건.진행으로(); await 건.보기('흐름 그림'); await 때('효과 확인까지 왔네요'); await 그림.상태기다림('효과 확인', ['지금'], 30); await 보며(g, await 그림.지금표('효과 확인')); await 때('지금은 팬을 돌린'); await 보며(g, await 그림.기호('효과 확인')); await 때('잠깐 기다려'); g.강조끄기(); await 건.끝나기(240); },      // 끝나면 결과 카드가 끼어들며 그림이 밀린다 — 네모를 걷고 기다린다
  ne0608: async (g, 때) => {
    const { 건, 그림 } = g.포털; await 그림.상태기다림('회복 안 됨', ['끝남'], 20); await 건.진행으로(); await 때('마름모에서 아래로'); await 보며(g, await 그림.화살표('식었나?', '미달 보고'), 'band'); await 때('미달 보고를 거쳐서'); await 보며(g, await 그림.기호('미달 보고')); await 때('‘회복 안 됨’으로'); await 보며(g, await 그림.기호('회복 안 됨', { 밑이름: true })); await 때('위에 있는 정비 요청'); await 그림.둘레('정비 요청 등록', '결과 보고'); await 보며(g, { 줄들: [await 그림.기호('정비 요청 등록'), await 그림.기호('결과 보고')] });
    await 때('바꿔 보시면'); await 건.보기('목록'); await 보며(g, 건.줄('미달 보고')); await 때('설비보전팀장에게 알렸다는'); await 보며(g, 건.줄글('미달 보고', '담당자(설비보전팀장)에게도 알렸습니다'));
  },
  ne0609: async (g, 때) => { const { 건 } = g.포털; await 때('맨 위에 있는'); await g.포털.맨위로(); await 보며(g, 건.결과표()); await 때('처음 그린 그림으로'); g.강조끄기(); await 때('회복했다는 답이'); await 보며(g, 건.결과글('효과 확인에서 값이 기준 안으로 돌아오지 않았습니다')); await 때('판본 2에서 ‘정상’'); await 보며(g, 건.목록표(이름, 1)); },

  // ── 7. 세 건을 나란히 보고, 원래대로 돌려놓는다
  ne0701: async (g, 때) => {
    const { 건 } = g.포털; await 때('처리한 세 건을'); await 보며(g, { 줄들: [0, 1, 2].map(k => 건.목록줄(이름, k)) }, 'box', { 둘레: 2 }); await 때('처음 건은 정상'); await 보며(g, 건.목록표(이름, 2)); await 때('두 번째 건도'); await 보며(g, 건.목록표(이름, 1)); await 때('마지막 건은'); await 보며(g, 건.목록표(이름, 0));
    await 때('처음 건을 열어'); await 건.고르기(이름, 2); await 건.진행으로(); await 때('효과 확인이라는 줄이'); await 보며(g, { 묶음: [건.줄('냉각 명령'), 건.줄('결과 보고')] }); await 때('두 번째 건에는'); await g.포털.맨위로(); await 건.고르기(이름, 1); await 건.진행으로(); await 보며(g, 건.줄('효과 확인')); await 때('먼저 처리한 건에는'); g.강조끄기();
  },
  ne0702: async (g, 때) => {
    const { 흐름, 그림 } = g.포털; await 때('왼쪽에서 ‘흐름’을'); await g.포털.메뉴(null, 'flows'); await 때('‘냉각 긴급 대응’을'); await 흐름.열기('냉각 긴급 대응'); await 때('그림 위에 있는'); await 보며(g, 흐름.단추('전체흐름')); await 때('눌러서 크게'); await 그림.전체(); await 때('냉각 명령 다음을'); await 보며(g, await 그림.기호('냉각 명령')); await 때('여기도 효과 확인이'); await 보며(g, await 그림.기호('효과 확인', { 곁: '냉각 명령' }));
    await 때('정비 요청 등록도'); await 보며(g, await 그림.기호('정비 요청 등록', { 곁: '처리 완료' })); await 때('처음 보는 마름모도'); await 보며(g, await 그림.기호('조치 종류?', { 밑이름: true }));      // 이 그림에는 효과 확인 · 정비 요청 등록이 둘씩 있다(정비 요청만 있는 안이 가는 아랫길)
  },
  ne0703: async (g, 때) => { const { 그림 } = g.포털; g.강조끄기(); await 때('시스템이 어떻게'); await 보며(g, await 그림.기호('효과 확인', { 곁: '냉각 명령' })); await 때('누가 미리 여기'); await 보며(g, await 그림.화살표('냉각 명령', '효과 확인'), 'band'); await 때('이렇게 그려 둔'); g.강조끄기(); await 때('다 보셨으면'); await 보며(g, { css: 'dialog.flow-dialog [data-fd-close]' }); await 때('누르세요'); await 그림.전체닫기(); },
  ne0704: async (g, 때) => { const { 설비 } = g.포털; await 때('‘결함 시뮬레이션’으로'); await g.포털.메뉴('유압 설비', 'scenario'); await g.포털.기다림(설비.단추('복구'), 15); await 때('1호기의'); await 보며(g, 설비.단추('복구')); await 때('눌러 주세요'); await 설비.복구(); await 보며(g, 설비.값줄()); },
  ne0705: async (g, 때) => {
    const { 흐름 } = g.포털, 줄 = 흐름.메뉴줄('점셋', '경보에서 내리기'); await 때('그다음에 ‘흐름’에서'); await g.포털.메뉴(null, 'flows'); await 때('를 여세요'); await 흐름.열기(이름); await 때('오른쪽 끝에 있는'); await 흐름.메뉴열기('점셋', '경보에서 내리기'); await 보며(g, 줄); await 때('‘경보에서 내리기’를'); await 흐름.메뉴고르기('점셋', '경보에서 내리기'); await 흐름.창기다림(); await 때('사유에는'); await 보며(g, 흐름.사유칸()); await 때('‘실습을 마쳐서’라고'); await g.포털.쓰기(흐름.사유칸(), '실습을 마쳐서'); await 때('경보에서 내려 주세요'); await 보며(g, 흐름.배포단추()); await g.쉼(700); await 흐름.배포('내렸습니다');
  },
  ne0706: async (g, 때) => { const { 흐름 } = g.포털; await 때('위에 뜬 안내를'); await 보며(g, 흐름.알림('「내 쿨러 경보」를 경보에서 내렸습니다.')); await 때('이제 쿨러 성능'); await 보며(g, 흐름.알림('쿨러 성능 저하 경보는 이제 「냉각 긴급 대응」이 받습니다.')); await 때('우리가 그린 그림은'); await 보며(g, 흐름.줄(이름)); await 때('이 그림으로 처리했던'); await 보며(g, g.포털.메뉴줄('instances')); },

  // ── 8. 9회차를 마치며
  ne0801: async (g, 때) => {
    const { 그림 } = g.포털; g.강조끄기(); await 때('새벽 2시에 나온'); await g.층.글상자('9회차를 시작할 때', ['새벽 2시  AI가 추천안을 냈다', '아침 6시  담당자가 그제야 읽었다'], { x: 980, y: 700 }); await 때('추천이 나오면 누구한테'); await g.층.글상자끄기(); await 그림.전체(); await 보며(g, await 그림.기호('운전원 승인')); await 때('답이 늦으면 어떻게'); await 보며(g, await 그림.기호('생산관리자에게 알림'));
    await 때('정말 운전원에게'); await 보며(g, await 그림.기호('운전원 승인')); await 때('답이 늦으니까'); await 보며(g, await 그림.기호('생산관리자에게 알림')); await 때('기름이 식었는지까지'); await 보며(g, await 그림.둘레('효과 확인', '식었나?')); await 때('이렇게 일하는 순서를'); g.강조끄기();
  },
  ne0802: async (g, 때) => { await 때('10회차에서는'); await g.층.글상자('다음 시간 · 10회차', ['해 본 적 없는 일을 맡아서,', '그 일을 하는 사람에게 물어 가며 그리기'], { x: 640, y: 830 }); },
  ne0803: null,
};
