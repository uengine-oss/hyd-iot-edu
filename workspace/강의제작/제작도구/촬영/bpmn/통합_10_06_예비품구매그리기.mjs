// 10회차 실습 3 「bpmn.io에서 앞부분을 가져와 예비품 구매 그리기」의 조작. 쓰는 법은 촬영도구/구간.mjs 머리말, 큐 파일은 `node 촬영도구/큐만들기.mjs 통합_10_06_예비품구매그리기`로 만든다.
// 시작하는 파일 정기정비.bpmn은 앞 편(10_04)이 받은파일/에 받은 것이다(기호는 이름으로 찾는다). 그린 파일은 2절에서 「예비품구매 앞부분.bpmn」, 7절에서 「예비품구매.bpmn」으로 받고, 뒤 편(10_07 · 10_08)과 포털에 넣어 돌리는 그림이 이 파일을 쓴다.
// 사진은 사진_10_06.py가 찍는다(위아래로 놓은 bpmn.io 창 두 개 · 메모장 · 다운로드 폴더 · ChatGPT 창과 나란히 · 토큰 페이지와 나란히). 5 · 6절의 오른쪽 반은 챗찍기.mjs가 찍은 진짜 ChatGPT(사진 폴더의 1_)다 — 답을 다시 받으면 아래 답 줄과 대본을 함께 맞춘다.
import fs from 'node:fs'; import { 선길 } from './촬영도구/선길.mjs'; import { 창얹기, 창걷기 } from './촬영도구/창얹기.mjs';
export const 대본 = '10회차/대본/06_실습_예비품구매그리기.md', 사진 = '통합_10_06';
export const 쉼 = { tc0202: '결과 뒤', tc0203: '결과 뒤', tc0204: '결과 뒤', tc0206: '결과 뒤', tc0211: '결과 뒤', tc0402: '결과 뒤', tc0403: '결과 뒤', tc0406: '결과 뒤', tc0407: '결과 뒤', tc0408: '결과 뒤', tc0412: '결과 뒤', tc0703: '결과 뒤', tc0704: '결과 뒤', tc0705: '결과 뒤', tc0706: '결과 뒤', tc0707: '결과 뒤' };
const 처음파일 = '정기정비.bpmn', 앞파일 = '예비품구매 앞부분.bpmn', 파일 = '예비품구매.bpmn', 중 = r => ({ x: r.x + r.w / 2, y: r.y + r.h / 2 });
const 프 = (x, y, w, h) => ({ 프레임: { x, y, w, h } });
const 아이콘 = 이름 => ({ css: `.djs-palette .entry[data-action="${이름}"]` }), 옆 = 이름 => ({ css: `.djs-context-pad .entry[data-action="${이름}"]` });
const 토큰단추 = (id, 제목) => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-context-pad[title="${제목}"]` }), 끝표시 = id => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-element-notification` }), 토큰수 = id => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-token-count` });
// 사진마다 잰 자리(프레임 px) — 사진_10_06.py가 사진 옆 자리.json에 적어 둔다. 두 창 사진은 { 앞 | 밑: { 위 | 아래: { 기호 이름: [x, y, w, h] } } }
const 자리표 = g => JSON.parse(fs.readFileSync(g.파일('../사진/' + 사진 + '/자리.json'), 'utf8')), 자리 = (g, 이름) => { const r = 자리표(g)[이름]; if (!r) throw Error('자리표에 없다 ' + 이름); return 프(...r); };
const 두창 = (g, 보기) => { const T = 자리표(g)[보기], 붙임 = t => t.replace(/\s/g, ''), 한 = (창, L) => ({ 묶음: L.map(n => { const r = T[창][Object.keys(T[창]).find(k => 붙임(k) === 붙임(n))]; if (!r) throw Error(`${보기} ${창}: 「${n}」이 없다`); return 프(...r); }) }); return { 위: (...L) => 한('위', L), 아래: (...L) => 한('아래', L) }; };
const 메모자리 = { x: 1080, y: 130 }, 메모칸 = (g, 이름) => { const [x, y, w, h] = 자리표(g).메모[이름]; return 프(메모자리.x + x, 메모자리.y + y, w, h); };
const 줄띠 = r => ({ x: r.x, y: r.y, w: 24, h: r.h });
// 목록에서 그 줄을 두른 뒤 고른다
const 골라 = async (g, 글) => { const b = await (await g.판.목록줄(글)).boundingBox(); await g.강조({ x: b.x, y: b.y, w: b.width, h: b.height }, 'box', { 둘레: 2 }); await g.쉼(500); await g.판.고르기(글); };
// 골라진 기호를 옆의 휴지통으로 지우고, 정말 없어졌는지 본다
const 지워 = async (g, id, 뜸 = 500) => { await g.강조(옆('delete')); await g.쉼(뜸); await g.판.옆누르기('지우기'); if ((await g.판.도형들()).includes(id)) throw Error('휴지통을 눌렀는데 기호가 남아 있다 ' + id); };
const 선두번 = async (g, id, 몫) => { const m = await g.판.선가운데(id, 몫); await g.손.p.mouse.dblclick(m.x, m.y); await g.판.이름칸(); };
// 있던 이름을 바꾸려고 두 번 누르고 글자를 모두 고른다
const 이름열기 = async (g, id) => { await g.판.두번(id); await g.판.이름칸(); await g.손.p.keyboard.press('Control+a'); };
// 화살표가 지나는 길을 따라 칠한다
const 길칠 = async (g, id, 옵) => g.강조({ 줄들: await 선길(g, id) }, 'band', 옵), 토큰길칠 = async (g, a, c, 옵) => 길칠(g, (await g.토큰.선(a, c)).id, 옵);
const 화면폭 = g => g.손.진짜.evaluate(() => innerWidth);
const 크기 = async (g, 둠) => (await g.판.자리(둠.j)).w / 100;      // 지금 화면의 배율(네모의 폭은 100이다)
const 빗금칸 = async (g, id) => { const r = await g.판.자리(id), B = r.w / 50; return { x: 중(r).x - 40 * B, y: r.y + r.h - 18 * B, w: 80 * B, h: 50 * B }; };
// 시계 하나를 크게 — 견주어 보이려고 늘 같은 자리(맨 윗줄 오른쪽 빈 데)에 띄운다
const 시계크게 = async (g, id) => { const r = await g.판.자리(id), B = r.w / 36; await g.층.확대({ x: r.x - 7 * B, y: r.y - 7 * B, w: 50 * B, h: 50 * B }, { 배: 176 / (50 * B), x: 1130, y: 100 }); };
// ── 오른쪽 반의 ChatGPT ──
// 받은 답 다섯 줄(찍은 글 그대로)
const 답 = { 반려: '구매 담당이 발주안을 반려한 경우.', 하루뒤: '구매 담당이 하루가 지난 후 승인 또는 반려 의사를 전달한 경우.', 거절: '공급업체가 주문을 거절한 경우.', 덜옴: '일부만 입고되고 나머지는 입고되지 않은 경우.', 불합격: '입고된 물건의 수량은 주문량과 같지만 검사에서 불합격한 물건이 발생한 경우.' };
// 큰 상자의 왼쪽 위가 (x, y)에 오게 종이를 옮긴다 — 몰래는 사진이 화면을 덮고 있을 때, 끌어는 빈 데를 잡고 끄는 것이 보이게
const 상자를 = { 몰래: (g, 둠, x, y) => g.몰래(async p => { for (let k = 0; k < 6; k++) { const r = await g.판.자리(둠.P), dx = x - r.x, dy = y - r.y; if (Math.hypot(dx, dy) < 2) break; await p.mouse.move(300, 400); await p.mouse.wheel(-dx, -dy); await p.waitForTimeout(150); } }), 끌어: async (g, 둠, x, y) => { const r = await g.판.자리(둠.P); await g.판.종이옮기기(x - r.x, y - r.y, { x: x > r.x ? 90 : 690, y: 760 }); } };
// 왼쪽 반에 다 들어오지 않아 둘로 나눠 본다: 앞 = 알림부터 반려 종결까지, 뒤 = 발주 넣기부터 끝 이벤트들까지
const 앞뒤 = async (g, 둠, 무엇) => { const P = await g.판.자리(둠.P), p = await g.판.자리(둠.p); return 무엇 === '앞' ? [36, 100] : [92 - (p.x - P.x), 100]; };
const 훑기 = async (g, 처음, 끝, ms) => { const b = g.층.배, a = (await g.층.오른쪽줄(처음))[0], z = (await g.층.오른쪽줄(끝)).at(-1); await g.손.가기((a.x + 300) / b, (a.y + a.h) / b); await g.손.가기((z.x + 420) / b, (z.y + z.h) / b, { ms }); };
const 세물음 = ['① 입고 확인은 어느 줄에 놓을까?', '② 물건이 온 뒤 갈리는 길, 빗금은 어느 쪽에?', '③ 물건이 늦을 때는 어디에 어떤 시계를? (점선 · 실선)'];

// Finished 표시는 몇 초 뒤 사라진다 — 뜨자마자 그 자리를 재고 화면을 붙들어, 말이 늦게 와도 두를 수 있게 한다
const 끝본 = async (g, id) => { await g.토큰.끝남(id); const r = await g.상자(끝표시(id)); await g.멈춘화면(); return r; };

// 페이지를 바꾸는 구간은 녹화 밖에서 열고, 앞 구간의 끝 화면을 사진으로 덮어 이어 보이게 한다
export const 준비 = {
  // 1절은 창 두 개를 찍은 사진 위에서 가고, 그 밑에는 2절에서 이어 그릴 정기정비 그림을 열어 둔다(파일을 막 열었을 때처럼 왼쪽 끝이 도구 줄 밑에 있다. 오른쪽으로 끌어 낸 뒤에도 맨 오른쪽 끝 이벤트와 그 옆 그림이 화면에 들어와야 하고, 안 들어오면 한 번 줄인다)
  1: async g => {
    await g.판.처음열기(); await g.판.쿠키거절(); await g.판.새그림(); await g.판.파일열기(g.파일(처음파일)); const P = await g.판.상자(), 끝까지 = async () => { const e = await g.판.자리(await g.판.찾기('정비팀에 넘김')), r = await g.판.자리(P); return e.x + e.w - r.x + 74; }; if (await 끝까지() > await 화면폭(g) - 20) await g.판.크기단추('줄임');
    const r = await g.판.자리(P); await g.판.종이옮기기(4 - r.x, 0); await g.층.사진('두창_첫화면');
  },
  // 다 그린 그림을 받아 둔다(5절의 나란히 사진이 쓴다 — 대본에서 받는 자리는 7절이고 그때 다시 받는다)
  5: async g => { await g.판.내려받기(g.파일(파일)); },
  // 5절은 오른쪽 반에 ChatGPT를 두고 간다. 6절 앞 세 큐는 다시 그림만 넓게 보고, tc0604에서 답을 다시 옆에 둔다
  6: async (g, 둠) => { await g.층.끝화면(5); await g.층.오른쪽끄기(); await 상자를.몰래(g, 둠, 170, 110); },
  // 7절의 첫 큐는 bpmn.io에서 파일을 받고, 다음 큐에서 토큰 페이지로 건너간다. 받는 일과 페이지 열기는 여기서 하고, 화면은 6절 끝 그림 위에서 이어 간다(7절만 다시 돌릴 때는 이미 받은 파일을 쓴다)
  7: async g => { if (/demo\.bpmn\.io/.test(await g.손.진짜.url())) await g.판.내려받기(g.파일(파일)); await g.토큰.열기(); await g.층.끝화면(6); },
};

export const 큐 = {
  // ── 1. 그림 두 장에서 똑같은 데를 찾는다(창 두 개 사진 위에서)
  tc0101: async (g, 때) => {
    const 상 = ['1. 그려 둔 그림 두 장에서 똑같은 데 찾기', '2. 똑같은 데는 가져다 쓰고, 나머지만 새로 그리기'], 자 = { x: 560, y: 470 };
    await 때('그려 둔 그림 두 장을'); await g.층.글상자('이번 시간에 할 일 — 예비품 구매', 상.slice(0, 1), 자); await 때('어디까지 가져다'); await g.층.글상자('이번 시간에 할 일 — 예비품 구매', 상, { ...자, 새줄: 1 });
  },
  tc0102: async (g, 때) => {
    await g.층.글상자끄기(); await 때('demo.bpmn.io로'); await g.강조({ 줄들: [자리(g, '주소위'), 자리(g, '주소아래')] }, 'box', { 짚지않음: true }); await 때('폴더 모양을 눌러서'); await g.강조(자리(g, '폴더위')); await 때('‘쿨러경보 2’ 파일을'); await g.층.사진('두창_위만', { 녹임: 160 }); await 때('다른 쪽에는'); await g.강조(자리(g, '폴더아래')); await 때('‘정기정비’ 파일을'); await g.층.사진('두창_전체', { 녹임: 160 });
    await 때('오른쪽으로 조금'); await g.층.사진('두창_앞', { 녹임: 260 });      // 가려진 봉투 자리는 두르지 않는다 — 도구 단추를 누르라는 뜻으로 보인다
  },
  tc0103: async (g, 때) => { const T = 두창(g, '앞'); await 때('왼쪽에 있는 봉투부터'); await g.강조(T.위('쿨러 성능 저하 경보', '쿨러 성능 저하 경보(글)')); await 때('에이전트가 원인을'); await g.강조(T.위('진단 · 조치 제안')); await 때('운전원이 그 제안을'); await g.강조(T.위('운전원 승인')); await 때('그다음에 마름모에서'); await g.강조(T.위('승인?', '승인?(글)')); },
  tc0104: async (g, 때) => { const T = 두창(g, '앞'); await 때('알림이 오면'); await g.강조(T.아래('정비할 때가 됐다는 알림', '정비할 때가 됐다는 알림(글)')); await 때('에이전트가 정비 계획을'); await g.강조(T.아래('정비 계획 제안')); await 때('설비보전팀장이 승인할지'); await g.강조(T.아래('설비보전팀장 승인')); await 때('마름모가 하나'); await g.강조(T.아래('승인?', '승인?(글)')); },
  tc0105: async (g, 때) => {
    const T = 두창(g, '앞'), D = 두창(g, '밑'); await 때('위아래로 한번'); await g.강조({ 줄들: [T.위('쿨러 성능 저하 경보(글)', '진단 · 조치 제안', '운전원 승인', '승인?', '승인?(글)', '10분'), T.아래('정비할 때가 됐다는 알림(글)', '정비 계획 제안', '설비보전팀장 승인', '승인?', '승인?(글)', '반나절')] }, 'box', { 짚지않음: true });
    await 때('점선 시계가'); await g.강조({ 줄들: [T.위('10분', '10분(글)'), T.아래('반나절', '반나절(글)')] }); await 때('마름모에서 아래로'); await g.층.사진('두창_밑', { 녹임: 260 }); await g.강조({ 줄들: [D.위('반려 보고', '반려 종결', '반려 종결(글)'), D.아래('반려 보고', '반려 종결', '반려 종결(글)')] }, 'box', { 짚지않음: true }); await 때('그 앞에 생산관리자에게'); await g.강조(D.아래('생산관리자에게 알림'));
  },
  tc0106: async (g, 때) => {
    const T = 두창(g, '앞'), D = 두창(g, '밑'); await 때('어떻게 이렇게'); await g.층.사진('두창_앞', { 녹임: 260 }); await 때('에이전트가 먼저'); await g.강조({ 줄들: [T.위('진단 · 조치 제안'), T.아래('정비 계획 제안')] }, 'box', { 짚지않음: true }); await 때('사람이 그걸 읽고'); await g.강조({ 줄들: [T.위('운전원 승인'), T.아래('설비보전팀장 승인')] }, 'box', { 짚지않음: true });
    await 때('그럼 승인한 다음은요'); await g.층.사진('두창_밑', { 녹임: 260 }); await 때('설비에 냉각 명령을'); await g.강조(D.위('냉각 명령')); await 때('정비 요청을 등록하러'); await g.강조(D.아래('정비 요청 등록 · 생산팀 알림'), 'box', { 함께: true });
  },
  tc0107: async (g, 때) => {
    const T = 두창(g, '앞'), 상 = ['발주안 제안 → 구매 담당 승인 → 늦으면 구매팀장에게 알림', '새로 그릴 데: 승인하면 발주를 넣는 데부터'], 자 = { x: 560, y: 470 }; await 때('예비품 구매는 어디까지'); await g.층.사진('두창_앞', { 녹임: 260 }); await 때('발주안을 내고'); await g.강조(T.아래('정비 계획 제안')); await 때('구매 담당이 그걸'); await g.강조(T.아래('설비보전팀장 승인')); await 때('답이 늦으면'); await g.강조(T.아래('반나절', '반나절(글)'));
    await 때('가져다 쓸 수'); await g.층.글상자('가져다 쓸 데', 상.slice(0, 1), 자); await 때('승인하면 발주를'); await g.층.글상자('가져다 쓸 데', 상, { ...자, 새줄: 1 });
  },

  // ── 2. 정기 정비 그림에서 앞부분만 남긴다
  tc0201: async (g, 때, 둠) => {
    await g.층.글상자끄기(); await 때('남은 창은 다시'); await g.층.사진끄기(); for (const [k, 글] of [['s', '정비할 때가 됐다는 알림'], ['t', '정비 계획 제안'], ['u', '설비보전팀장 승인'], ['g', '승인?'], ['w', '정비 요청 등록 · 생산팀 알림'], ['e1', '정비팀에 넘김'], ['v', '생산관리자에게 알림'], ['j', '반려 보고'], ['e2', '반려 종결'], ['b0', '반나절'], ['n', '생산관리자에게 지연 알림'], ['n2', '알림 보냄']]) 둠[k] = await g.판.찾기(글); 둠.P = await g.판.상자();
    await 때('그림 왼쪽 끝이'); const v = await g.상자({ css: '.djs-palette' }); await g.강조({ x: v.x, y: v.y, w: v.w, h: v.h }, 'box', { 짚지않음: true }); await 때('종이의 빈 데를'); await g.판.종이옮기기(70, 60);
  },
  tc0202: async (g, 때, 둠) => { await 때('시스템 줄에 있는'); await g.강조(둠.w); await 때('한 번 누르고'); await g.판.누르고(둠.w); await 때('옆에 나온 휴지통을'); await 지워(g, 둠.w, 700); await 때('끝 이벤트까지 화살표가'); await 길칠(g, await g.판.선찾기(둠.g, 둠.e1)); },
  tc0203: async (g, 때, 둠) => {
    await 때('‘정비팀에 넘김’ 동그라미도'); await g.강조({ 이름까지: 둠.e1 });
    await 때('종이의 빈 데를'); g.강조끄기(); { const e = await g.판.자리(둠.e1), 넘침 = e.x + e.w + 88 - await 화면폭(g); if (넘침 > 0) await g.판.종이옮기기(-넘침, 0); }      // 오른쪽 끝 기호의 옆 그림이 화면에 다 들어오게 종이를 당긴다(tc0206에서 되돌린다)
    await 때('동그라미를 누르고'); await g.판.누르고(둠.e1); await 때('휴지통을 누릅니다'); await 지워(g, 둠.e1); await 때('마름모에서 오른쪽으로'); const r = await g.판.자리(둠.g); await g.강조({ x: r.x + r.w + 6, y: r.y - 4, w: 220, h: r.h + 8 }, 'box', { 둘레: 0 });
  },
  tc0204: async (g, 때, 둠) => { await 때('마름모에서 아래로'); await 길칠(g, await g.판.선찾기(둠.g, 둠.v)); await 때('‘생산관리자에게 알림’이'); await g.강조(둠.v); await 때('이 네모도 지울게요'); await g.판.누르고(둠.v); await 지워(g, 둠.v); await 때('왼쪽에 시계 밑에'); await g.강조(둠.n); },
  tc0205: async (g, 때, 둠) => { await g.판.빈곳(); 둠.gj = await g.판.선찾기(둠.g, 둠.j); await 때('마름모에서 반려 보고까지'); await 길칠(g, 둠.gj); await 때('짧은 빗금도'); await g.층.확대(await 빗금칸(g, 둠.g), { 배: 3.6, x: 1180, y: 110 }); await 때('반려했을 때 갈 길은'); await 길칠(g, 둠.gj); },
  tc0206: async (g, 때, 둠) => {
    await g.층.확대끄기(); await 때('종이를 다시 오른쪽으로'); { const a = await g.판.자리(둠.P); if (a.x < 72) await g.판.종이옮기기(74 - a.x, 0); } const r = await g.판.자리(둠.P); await 때('큰 상자 왼쪽 끝이'); await g.강조(줄띠(r), 'box', { 둘레: -2 }); await 때('두 번 누르세요'); await g.손.p.mouse.dblclick(r.x + 12, r.y + r.h / 2); await g.판.이름칸(); await 때('이름을 적는 칸에'); await g.강조({ css: '.djs-direct-editing-parent' }, 'box', { 짚지않음: true });
    await 때('컨트롤을 누른 채로'); await g.층.글상자(null, ['Ctrl + A'], { x: 700, y: 900, 크기: 34 }); await g.손.p.keyboard.press('Control+a'); await 때('맥을 쓰시면'); await g.층.글상자(null, ['Ctrl + A    (맥은 command + A)'], { x: 700, y: 900, 크기: 34 }); await 때('‘내 예비품 구매’라고'); await g.판.쓰기('내 예비품 구매'); await 때('엔터를 칩니다'); await g.판.엔터(); await g.층.글상자끄기();
  },
  tc0207: async (g, 때, 둠) => { await 때('시작 이벤트를 두 번'); await 이름열기(g, 둠.s); await 때('‘재고가 부족하다는 알림’으로'); await g.판.쓰기('재고가 부족하다는 알림'); await g.판.엔터(); },
  tc0208: async (g, 때, 둠) => { await 때('그 옆에 에이전트가'); await 이름열기(g, 둠.t); await 때('‘발주안 제안’으로'); await g.판.쓰기('발주안 제안'); await g.판.엔터(); await 때('어느 공급사에서'); await g.강조(둠.t); },
  tc0209: async (g, 때, 둠) => { await 때('‘설비보전팀장 승인’을 두 번'); await 이름열기(g, 둠.u); await 때('‘구매 담당 승인’으로'); await g.판.쓰기('구매 담당 승인'); await g.판.엔터(); },
  tc0210: async (g, 때, 둠) => { await g.판.빈곳(); const r = await g.판.자리(둠.u); await 때('사람 모양은 그대로'); await g.강조({ x: r.x + 1, y: r.y + 1, w: r.w * .27, h: r.h * .33 }, 'box', { 둘레: 3 }); await 때('지금 적어 둔 이름을'); await g.강조(둠.u); },
  tc0211: async (g, 때, 둠) => {
    await 때('언제, 누가'); await g.강조({ 묶음: [둠.b0, await g.판.글자('반나절')] }); await 때('‘반나절’을 두 번'); const c = 중(await g.판.글자('반나절')); await g.손.p.mouse.dblclick(c.x, c.y); await g.판.이름칸(); await g.손.p.keyboard.press('Control+a'); await 때('‘하루’로 바꿉니다'); await g.판.쓰기('하루'); await g.판.엔터();
    await 때('그 밑에 있는 네모는'); await 이름열기(g, 둠.n); await 때('‘구매팀장에게 알림’으로'); await g.판.쓰기('구매팀장에게 알림'); await g.판.엔터(); await 때('시계는 점선 그대로'); await g.판.빈곳(); await g.강조({ 묶음: [둠.b0, await g.판.글자('하루')] });
  },
  tc0212: async (g, 때, 둠) => {
    await 때('재고가 부족하다는'); await g.강조({ 이름까지: 둠.s }); await 때('발주안을 제안하고'); await g.강조(둠.t); await 때('구매 담당이 승인할지'); await g.강조(둠.u); await 때('마름모에서 아래로'); await 길칠(g, 둠.gj); await 때('반려 보고를 하고'); await g.강조(둠.j); await 때('반려 종결로 끝나요'); await g.강조({ 이름까지: 둠.e2 });
    await 때('하루가 지나면'); await g.강조({ 묶음: [둠.b0, await g.판.글자('하루')] }); await 때('구매팀장에게 알리고'); await g.강조(둠.n); await 때('알림 보냄에서'); await g.강조({ 이름까지: 둠.n2 });
  },
  tc0213: async (g, 때) => {
    await 때('내려받기 화살표를'); await g.강조({ css: '[title="Download as BPMN 2.0 file"]' }, 'box', { 둘레: 7 }); await g.쉼(300); await g.판.내려받기(g.파일(앞파일)); await 때('정기정비라는 이름으로'); await g.층.사진('폴더_받음1', { 녹임: 200 }); await 때('이름 뒤에 숫자가'); await g.강조(자리(g, '받음1 정기정비 (1)')); await 때('‘예비품구매 앞부분’으로'); await g.층.사진('폴더_앞부분'); await g.강조(자리(g, '앞부분 예비품구매 앞부분'));
    await 때('처음에 열었던'); await g.강조(자리(g, '앞부분 정기정비'));
  },

  // ── 3. 뒷부분을 혼자 그린다
  tc0301: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('승인했을 때 갈'); await g.강조({ 이름까지: 둠.g }); await 때('제가 메모장에'); await 창얹기(g, 사진 + '/메모.png', 메모자리); },
  tc0302: async (g, 때) => { await 때('구매 담당이 승인하면'); await g.강조(메모칸(g, '승인하면')); await 때('첫 번째, 시킨'); await g.강조(메모칸(g, '모두 합격')); await 때('두 번째, 합격한'); await g.강조(메모칸(g, '모자람')); await 때('세 번째, 약속한'); await g.강조(메모칸(g, '늦음')); },
  tc0303: async (g, 때) => { const 자 = { x: 250, y: 852 }; g.강조끄기(); await 때('물건은 공급사가'); await g.층.글상자('그리다가 세 군데에서 멈춰 생각하기', 세물음.slice(0, 1), 자); await 때('두 번째, 물건이'); await g.층.글상자('그리다가 세 군데에서 멈춰 생각하기', 세물음.slice(0, 2), { ...자, 새줄: 1 }); await 때('세 번째, 물건이'); await g.층.글상자('그리다가 세 군데에서 멈춰 생각하기', 세물음, { ...자, 새줄: 2 }); },
  tc0304: async (g, 때, 둠) => {
    let B = await 크기(g, 둠), gr = await g.판.자리(둠.g), 가 = 중(await g.판.자리(둠.j)).y; await g.층.글상자끄기(); await 창걷기(g); await 때('반려 보고 네모를'); await g.판.옮겨놓기(둠.j, gr.x + 210 * B, 가); await 때('반려 종결 동그라미도'); await g.판.옮겨놓기(둠.e2, gr.x + 330 * B, 가);
    await 때('오른쪽 아래에 있는 빼기를'); await g.판.크기단추('줄임'); B = await 크기(g, 둠); await 때('띠를 한 번 누르고'); await g.판.누르고(둠.P); await 때('나온 파란 점을'); await g.강조({ css: '.djs-resizer-se .djs-resizer-visual' }, 'box', { 둘레: 7 }); await 때('오른쪽으로는 화면 끝'); const pr = await g.판.자리(둠.P); await g.판.점('se', Math.min(330 * B, await 화면폭(g) - 44 - pr.x - pr.w), 140 * B);
    await 때('동그라미 세 개를'); { const q = await g.판.자리(둠.P), y = 중(await g.판.자리(둠.n)).y; await g.강조({ x: q.x + q.w - 100 * B, y: y - 40 * B, w: 80 * B, h: q.y + q.h - y + 22 * B }, 'box', { 둘레: 0 }); } await 때('여기서 잠깐 멈추고'); await 창얹기(g, 사진 + '/메모.png', 메모자리); await g.층.글상자('그리다가 세 군데에서 멈춰 생각하기', 세물음, { x: 250, y: 852 }); await 때('세 군데를 같이'); await g.쉼(10500);      // 말이 끝난 뒤 10초쯤 말없이 둔다 — 학생이 영상을 멈추고 그려 보는 자리
  },

  // ── 4. 같이 그리며 세 군데를 확인한다
  tc0401: async (g, 때, 둠) => {
    await g.층.글상자끄기(); await 창걷기(g); await g.판.빈곳(); const B = await 크기(g, 둠), pr = await g.판.자리(둠.P), 위 = 중(await g.판.자리(둠.n)).y, x = pr.x + pr.w - 60 * B; Object.assign(둠, { 위, 끝: x, 밑: 위 + 290 * B });
    await 때('굵은 동그라미를'); await g.강조(아이콘('create.end-event')); await g.판.도구('끝'); await 때('시스템 줄 오른쪽 끝에'); 둠.a1 = await g.판.놓기('끝', x, 위, true); await 때('‘입고 완료’라고'); await g.판.쓰기('입고 완료'); await g.판.엔터(); await 때('그 아래에 하나'); 둠.a2 = await g.판.놓기('끝', x, 위 + 110 * B); await 때('‘부족 종결’,'); await g.판.쓰기('부족 종결'); await g.판.엔터(); await 때('맨 아래에 하나'); 둠.a3 = await g.판.놓기('끝', x, 둠.밑); await 때('‘지연 종결’이라고'); await g.판.쓰기('지연 종결'); await g.판.엔터();
  },
  tc0402: async (g, 때, 둠) => {
    const B = await 크기(g, 둠), gr = await g.판.자리(둠.g); await 때('마름모를 누르고'); await g.판.누르고(둠.g); await 때('옆에 나온 네모를'); 둠.p = await g.판.붙여(둠.g, '작업'); await 때('‘발주 넣기’라고'); await g.판.쓰기('발주 넣기'); await 때('엔터를 칩니다'); await g.판.엔터(); await 때('시스템 줄로 내려서'); await g.판.옮겨놓기(둠.p, gr.x + 210 * B, 둠.위);
    둠.gp = await g.판.선찾기(둠.g, 둠.p); const r = await g.판.자리(둠.p); await 때('왼쪽에 있는 가로선을'); await g.판.선누르기점(r.x - 24 * B, 중(r).y); if (!await g.판.떠있나(둠.gp)) throw Error('가로선을 눌렀는데 마름모에서 발주 넣기로 가는 화살표가 안 골라졌다'); await 때('겹친 세로선을'); const x = 중(gr).x, y = (gr.y + gr.h + 중(r).y) / 2; await g.판.잡아끌기({ x, y }, 중(r).x - x, 0);
    await 때('오른쪽으로 나가는'); await 선두번(g, 둠.gp, .3); await 때('‘승인’이라고'); await g.판.쓰기('승인'); await g.판.엔터();
  },
  tc0403: async (g, 때, 둠) => {
    await 때('발주 넣기를 누르고'); await g.판.누르고(둠.p); await 때('네모를 하나 더'); 둠.i = await g.판.붙여(둠.p, '작업'); await 때('‘입고 확인’이라고'); await g.판.쓰기('입고 확인'); await g.판.엔터(); await 때('하나씩 눌러서'); await g.판.누르고(둠.p); await g.판.스패너열기(둠.p); await 때('Service task를'); await 골라(g, 'Service task'); await 때('골라 주세요'); await g.판.누르고(둠.i); await g.판.스패너열기(둠.i); await g.판.고르기('Service task');
    await 때('톱니바퀴가 붙었죠'); await g.강조({ 줄들: [둠.p, 둠.i] });
  },
  tc0404: async (g, 때, 둠) => {
    const L = await g.판.줄들(), 상 = ['입고 부서가 검사하고 창고에 넣는다', '→ 기록을 남긴다', '→ 시스템이 그 기록을 읽는다'], 자 = { x: 300, y: 900 }; await 때('이 입고 확인입니다'); await g.강조(둠.i); await 때('공급사 줄을'); g.강조끄기(); await 때('입고 부서에서 검사하고'); await g.층.글상자(null, [상[0]], 자); await 때('기록을 남겨 주잖아요'); await g.층.글상자(null, [상.slice(0, 2).join('  ')], { ...자, 새줄: 9 }); await 때('시스템이 그 기록을'); await g.층.글상자(null, [상.join('  ')], { ...자, 새줄: 9 });
    await 때('시스템 줄에 입고'); await g.강조(줄띠(L[2]), 'box', { 둘레: -2 }); await g.강조(둠.i, 'box', { 함께: true });
  },
  tc0405: async (g, 때, 둠) => { await g.층.글상자끄기(); await 때('마름모를 하나 붙이세요'); 둠.k = await g.판.붙여(둠.i, '마름모'); await 때('두 번 눌러서'); await g.판.두번(둠.k); await g.판.이름칸(); await 때('‘모두 합격’이라고'); await g.판.쓰기('모두 합격'); await 때('물음표를'); await g.판.쓰기('?'); await g.판.엔터(); },
  tc0406: async (g, 때, 둠) => {
    await 때('네모를 하나 붙이고'); 둠.r = await g.판.붙여(둠.k, '작업'); await 때('‘완료 보고’라고'); await g.판.쓰기('완료 보고'); await g.판.엔터(); await 때('스패너에서'); await g.판.스패너열기(둠.r); await 골라(g, 'Service task'); await 때('화살표를 두 번'); 둠.kr = await g.판.선찾기(둠.k, 둠.r); await 선두번(g, 둠.kr, .5); await 때('‘모두 합격’이라고'); await g.판.쓰기('모두 합격'); await g.판.엔터();
    await 때('완료 보고를 누르고'); await g.판.누르고(둠.r); await 때('비스듬한 화살표를'); await g.강조(옆('connect')); await g.판.옆누르기('잇기'); await 때('입고 완료 동그라미까지'); await g.판.이을곳(둠.a1);
  },
  tc0407: async (g, 때, 둠) => {
    await 때('마름모를 다시 누르고'); await g.판.누르고(둠.k); await 때('네모를 하나 더'); 둠.x = await g.판.붙여(둠.k, '작업'); await 때('아래쪽에 네모가'); await g.강조(둠.x, 'box', { 짚지않음: true }); await 때('‘부족 보고’라고'); await g.판.쓰기('부족 보고'); await 때('엔터를 칩니다'); await g.판.엔터(); await 때('Service task로'); await g.판.스패너열기(둠.x); await g.판.고르기('Service task'); await 때('부족 종결까지'); await g.판.옆(둠.x, '잇기'); await g.판.이을곳(둠.a2);
  },
  tc0408: async (g, 때, 둠) => {
    둠.kx = await g.판.선찾기(둠.k, 둠.x); await g.판.빈곳(); await 때('화살표 두 개예요'); await g.강조({ 줄들: [...await 선길(g, 둠.kr), ...await 선길(g, 둠.kx)] }, 'band', { 짚지않음: true }); await 때('그때 다 들어왔다고'); await g.강조(둠.r); await 때('다 합격했다는 게'); await 길칠(g, 둠.kr); await 때('내려가는 화살표를 누르고'); await g.판.선누르고(둠.kx, .6); await 때('스패너에서'); await g.강조(옆('replace')); await g.판.스패너열기(둠.kx); await 때('Default flow를'); await 골라(g, 'Default flow');
    await 때('마름모 바로 밑에'); await g.판.빈곳(); await g.층.확대(await 빗금칸(g, 둠.k), { 배: 4.4, x: 1190, y: 74 });
  },
  tc0409: async (g, 때, 둠) => {
    const r = await g.판.자리(둠.i); await g.층.확대끄기(); await 때('입고 확인이에요'); await g.강조(둠.i); await 때('테두리가 두 줄인'); await g.강조(아이콘('create.intermediate-event')); await g.판.도구('두줄동그라미'); await 때('아래쪽 테두리에'); 둠.b = await g.판.놓기('두줄동그라미', r.x + r.w * .72, r.y + r.h, true); await 때('‘약속한 날’이라고'); await g.판.쓰기('약속한 날'); await g.판.엔터();
  },
  tc0410: async (g, 때, 둠) => {
    await 때('스패너를 누르고'); await g.강조(옆('replace')); await g.판.스패너열기(둠.b); await 때('timer라고'); await g.판.찾기칸('timer'); await 때('이번에는 위쪽에'); const b = await (await g.판.목록줄('Timer boundary event')).boundingBox(); await g.강조({ x: b.x, y: b.y, w: b.width, h: b.height }, 'box', { 둘레: 2 }); await 때('고릅니다'); await g.판.고르기('Timer boundary event'); await 때('시계 둘레를'); await 시계크게(g, 둠.b);
  },
  tc0411: async (g, 때, 둠) => { const 상 = ['점선 — 알린 뒤에도 답을 계속 기다린다', '실선 — 기다리기를 그만두고 다음 일로 넘어간다'], 자 = { x: 560, y: 920 }; await 때('구매 담당 승인에 붙은'); await g.판.빈곳(); await 시계크게(g, 둠.b0); await g.강조({ 묶음: [둠.b0, await g.판.글자('하루')] }); await 때('그래서 그쪽은'); await g.층.글상자(null, 상.slice(0, 1), 자); await 때('그런데 물건이 늦으면'); await 시계크게(g, 둠.b); await g.강조({ 묶음: [둠.b, await g.판.글자('약속한 날')] }); await 때('입고 기록을 그만'); await g.층.글상자(null, 상, { ...자, 새줄: 1 }); },
  tc0412: async (g, 때, 둠) => {
    const B = await 크기(g, 둠); await g.층.확대끄기(); await g.층.글상자끄기(); await 때('오른쪽으로 조금 옮겨'); await g.판.글자옮기기('약속한 날', 44 * B, -10 * B); await 때('시계를 한 번'); await g.판.누르고(둠.b); await 때('옆에 나온 네모를'); 둠.l = await g.판.붙여(둠.b, '작업'); await 때('‘구매 담당에게 알림’이라고'); await g.판.쓰기('구매 담당에게 알림'); await g.판.엔터(); await 때('맨 아래쪽으로'); await g.판.옮겨놓기(둠.l, 중(await g.판.자리(둠.k)).x, 둠.밑);
    await 때('스패너에서'); await g.판.스패너열기(둠.l); await 골라(g, 'Service task'); await 때('지연 종결까지'); await g.판.옆(둠.l, '잇기'); await g.판.이을곳(둠.a3);
  },
  tc0413: async (g, 때, 둠) => { await g.판.쉼(400); await g.판.빈곳(); await 때('입고 확인은 시스템'); await g.강조(둠.i); await 때('빗금이 그어진 길을'); await 길칠(g, 둠.kx); await 때('부족 보고가 나오나요'); await g.강조(둠.x, 'box', { 함께: true }); await 때('밑에 붙은 시계는'); await g.강조({ 묶음: [둠.b, await g.판.글자('약속한 날')] }); await 때('이 세 군데는'); g.강조끄기(); },

  // ── 5. ChatGPT에게 빠뜨린 경우를 묻는다
  tc0501: async (g, 때, 둠) => {
    await 때('그림을 왼쪽에'); await g.층.사진('챗나란히_주소', { 녹임: 200 }); await 때('chatgpt.com으로'); await g.강조(프(1112, 60, 330, 40)); await 때('그림이 다 안 보이면'); await g.층.사진('챗나란히_챗'); await g.층.오른쪽('빈화면'); await 상자를.몰래(g, 둠, -187, 100); await g.층.사진끄기();
    await 때('오른쪽 아래에 있는 빼기를'); await g.강조({ css: '[title*="oom out" i]' }); await 때('줄여 놓으시고요'); await g.판.크기단추('줄임', 2); await 때('처음부터 순서대로'); await g.손.가기(1190 / g.층.배, 600 / g.층.배);
  },
  tc0502: async (g, 때, 둠) => {
    await 때('제가 적는 대로'); await g.손.p.mouse.click(1190 / g.층.배, 535 / g.층.배); await 때('먼저 부품을'); await g.챗.쓰기(1, '있는지 봐 줘.');
    await 때('왼쪽 그림을 읽으면서'); await g.층.글상자(null, ['글자가 작으면 + 로 키우고, 종이를 끌어 가며 봅니다'], { x: 170, y: 880 }); await g.강조({ css: '[title*="oom in" i]' }); await g.판.크기단추('키움', 2); g.강조끄기(); await 상자를.끌어(g, 둠, 36, 100);
    await 때('재고가 부족하다는'); await g.층.글상자끄기(); let 쓰는 = g.챗.쓰기(1, '승인하거나 반려해.'); await g.강조({ 이름까지: 둠.s }); await 때('에이전트가 발주안을'); await g.강조(둠.t); await 때('구매 담당이 그걸'); await g.강조(둠.u); await 쓰는;
    await 때('하루가 지나도'); 쓰는 = g.챗.쓰기(1, '구매팀장에게 알려.'); await g.강조({ 묶음: [둠.b0, await g.판.글자('하루')] }); await 때('구매팀장에게 알린다고'); await g.강조(둠.n); await 쓰는;
  },
  tc0503: async (g, 때, 둠) => {
    await 상자를.끌어(g, 둠, ...await 앞뒤(g, 둠, '뒤')); await 때('발주를 넣고 물건이'); let 쓰는 = g.챗.쓰기(1, '들어오기를 기다려.'); await g.강조({ 줄들: [둠.p, 둠.i] }); await 쓰는; await 때('약속한 날까지 물건이'); 쓰는 = g.챗.쓰기(1, '이 건을 끝내.'); await g.강조({ 묶음: [둠.b, await g.판.글자('약속한 날')] }); await 때('구매 담당에게 알리고'); await g.강조({ 줄들: [둠.l, { 이름까지: 둠.a3 }] }); await 쓰는;
    await 때('물건이 오면 시킨'); 쓰는 = g.챗.쓰기(1, '부족 보고를 해.'); await g.강조({ 이름까지: 둠.k }); await 때('완료 보고를 하고'); await g.강조(둠.r); await 때('모자라면 부족'); await g.강조(둠.x); await 쓰는; await 때('여기까지가 우리'); g.강조끄기(); await 때('이 순서에서'); await g.챗.쓰기(1, '다섯 가지만 찾아 줘.');
  },
  tc0504: async (g, 때, 둠) => { await 때('그럴 때 어떻게'); await g.챗.쓰기(1); await 때('가령 물건이 안'); await g.강조({ 묶음: [둠.b, await g.판.글자('약속한 날')] }); await 때('무엇을 더 물어보면'); g.강조끄기(); await 때('보내겠습니다'); await g.챗.보내기(1); },
  tc0505: async (g, 때, 둠) => { await g.챗.다온(1); await 때('여러분이 받으신'); await 훑기(g, 답.반려, 답.불합격, 3800); await 때('내 그림에서 토큰이'); await 상자를.끌어(g, 둠, ...await 앞뒤(g, 둠, '앞')); },
  tc0506: async (g, 때, 둠) => {
    await 때('구매 담당이 발주안을'); await g.오른쪽강조(답.반려); await 때('왼쪽 그림에는 있나요'); g.강조끄기(); await 때('구매 담당 승인 다음에'); await g.강조({ 이름까지: 둠.g }); await 때('마름모에서 아래로'); await 길칠(g, 둠.gj); await 때('반려 보고를 하고'); await g.강조(둠.j); await 때('반려 종결로 끝납니다'); await g.강조({ 이름까지: 둠.e2 });
    await 때('재고가 부족하다는'); await g.강조({ 이름까지: 둠.s }); await 때('이쪽은 그려 둔'); await 길칠(g, 둠.gj); await g.강조({ 줄들: [둠.j, { 이름까지: 둠.e2 }] }, 'box', { 함께: true });
  },
  tc0507: async (g, 때, 둠) => {
    const 시계 = { 묶음: [둠.b0, await g.판.글자('하루')] }; await 때('구매 담당이 하루가'); await g.오른쪽강조(답.하루뒤); await 때('밑에 붙인 시계를'); await g.강조(시계); await 때('점선이죠'); const r = await g.판.자리(둠.b0), B = r.w / 36; await g.층.확대({ x: r.x - 7 * B, y: r.y - 7 * B, w: 50 * B, h: 50 * B }, { 배: 176 / (50 * B), x: 660, y: 100 }); await 때('구매팀장에게 알림은'); await g.층.확대끄기(); await g.강조(둠.n); await 때('구매 담당 승인에는 토큰이'); await g.강조(둠.u);
    await 때('거기서부터 이어서'); await g.강조({ 이름까지: 둠.g }, 'box', { 함께: true });
  },
  tc0508: async (g, 때, 둠) => {
    await 상자를.끌어(g, 둠, ...await 앞뒤(g, 둠, '뒤')); await 때('일곱 개를 시켰는데'); await g.오른쪽강조(답.덜옴); await 때('일곱 개가 다'); await g.오른쪽강조(답.불합격); await 때('두 가지 경우에'); g.강조끄기(); await 때('둘 다 여섯 개예요'); await g.층.글상자(null, ['창고에 넣을 수 있는 것: 둘 다 여섯 개'], { x: 220, y: 880 }); await 때('마름모에서 어느 쪽으로'); await g.강조({ 이름까지: 둠.k });
    await 때('시킨 일곱 개를'); await 길칠(g, 둠.kx); await 때('둘 다 부족 보고로'); await g.강조(둠.x, 'box', { 함께: true });
  },
  tc0509: async (g, 때, 둠) => {
    await g.층.글상자끄기(); await 때('공급사에서 이번에는'); await g.오른쪽강조(답.거절); await 때('토큰은 입고 확인에'); await g.강조(둠.i); await 때('약속한 날이 지나서야'); await g.강조({ 묶음: [둠.b, await g.판.글자('약속한 날')] }); await 때('구매 담당에게 알리고'); await g.강조({ 줄들: [둠.l, { 이름까지: 둠.a3 }] });
  },
  tc0510: async (g, 때, 둠) => { await 때('벌써 못 보내겠다고'); await g.오른쪽강조(답.거절); await 때('그날까지 기다렸다가'); await g.강조({ 묶음: [둠.i, 둠.b, await g.판.글자('약속한 날')] }); await 때('구매 담당에게 그림을'); g.강조끄기(); },

  // ── 6. 구매 담당에게 그림을 보여 준다
  tc0601: async (g, 때, 둠) => { await 때('구매 담당에게 그림을'); await g.층.사진끄기(); await 때('발주를 넣고 나면'); await g.강조(둠.p); await 때('여기서 물건이'); await g.강조(둠.i); },
  tc0602: async (g, 때, 둠) => { await 때('약속한 날까지 기다리고'); await g.강조({ 묶음: [둠.i, 둠.b, await g.판.글자('약속한 날')] }); },
  tc0603: async (g, 때, 둠) => { g.강조끄기(); await 때('이 건은 약속한 날까지'); await g.강조({ 묶음: [둠.b, await g.판.글자('약속한 날')] }); await 때('지연 종결로 끝나겠죠'); await g.강조({ 이름까지: 둠.a3 }); await 때('물건이 늦는다는 알림이'); await g.강조(둠.l); },
  tc0604: async (g, 때, 둠) => {
    const 표 = L => g.층.글상자(null, L, { x: 1796, y: 519, 크기: 21, 새줄: 9 });      // 답 다섯 줄과 줄 높이를 맞춘 표(줄마다 옆에 붙는다)
    await g.멈춘화면(); await g.층.오른쪽('1_온'); await 상자를.몰래(g, 둠, ...await 앞뒤(g, 둠, '뒤')); await 때('이렇게 다섯 가지를'); await g.층.사진끄기(); await 훑기(g, 답.반려, 답.불합격, 2600); await 때('이미 갈 길이'); await 표(['있음', '있음', '\u3000', '있음', '있음']); await 때('마지막 한 가지는'); await g.오른쪽강조(답.거절); await 때('구매 담당에게 물어보고'); await 표(['있음', '있음', '물어봄', '있음', '있음']);
  },
  tc0605: async (g, 때, 둠) => { g.강조끄기(); await g.층.글상자끄기(); const 상 = ['내 그림에서 토큰이 어디로 가는지 따라가 본다', '거기까지 가면 누가 그 일을 알고 챙기나?', '모르겠으면 → 일하는 사람에게 물어본다'], 자 = { x: 200, y: 850 }; await 때('토큰이 어디로 가는지'); await g.층.글상자(null, 상.slice(0, 1), 자); await 때('누가 그 일을'); await g.층.글상자(null, 상.slice(0, 2), { ...자, 새줄: 1 }); await 때('잘 모르겠으면'); await g.층.글상자(null, 상, { ...자, 새줄: 2 }); await 때('물어볼 거리예요'); await g.쉼(1700); await g.층.글상자끄기(); 둠.받기단추 = await g.상자({ css: '[title="Download as BPMN 2.0 file"]' }); },      // 받기 단추의 자리는 7절이 이 화면의 그림 위에서 짚는다

  // ── 7. 네 군데 끝까지 움직여 보고 저장한다
  tc0701: async (g, 때, 둠) => {
    await g.층.글상자끄기(); await 때('내려받기 화살표를'); await g.강조(둠.받기단추, 'box', { 둘레: 7 }); await 때('이름 뒤에 숫자가'); await g.층.사진('폴더_받음2', { 녹임: 200 }); await g.강조(자리(g, '받음2 정기정비 (1)')); await 때('‘예비품구매’로 바꿔'); await g.층.사진('폴더_예비품구매'); await g.강조(자리(g, '다받음 예비품구매')); await 때('예비품하고 구매는'); await g.강조(자리(g, '예비품구매 이름')); await 때('아까 받아 둔'); await g.강조(자리(g, '다받음 예비품구매 앞부분'));
  },
  tc0702: async (g, 때, 둠) => {
    await 때('토큰을 움직이는 페이지를'); await g.층.사진('나란히_앞', { 녹임: 200 }); await 때('예비품구매 파일을'); { const r = 자리표(g).나란히줄, b = g.층.배; await g.손.가기((r[0] + 90) / b, (r[1] + 20) / b); await g.쉼(250); await g.손.가기(480 / b, 760 / b, { ms: 1000 }); } await g.토큰.놓기(g.파일(파일)); await g.층.사진('나란히_뒤'); await 때('종이의 빈 데를'); await g.층.사진끄기(); await g.토큰.내리기(110, 520, 735, -32);      // 왼쪽으로 조금 함께 민다 — 오른쪽 끝 이벤트에 뜨는 Finished가 화면 밖으로 잘리지 않게
   
    await 때('Token Simulation을 켭니다'); await g.토큰.켜고끄기(); for (const [k, 글] of [['s', '재고가 부족하다는 알림'], ['t', '발주안 제안'], ['u', '구매 담당 승인'], ['g', '승인?'], ['p', '발주 넣기'], ['i', '입고 확인'], ['k', '모두 합격?'], ['r', '완료 보고'], ['x', '부족 보고'], ['l', '구매 담당에게 알림'], ['j', '반려 보고'], ['n', '구매팀장에게 알림'], ['a1', '입고 완료'], ['a2', '부족 종결'], ['a3', '지연 종결'], ['e2', '반려 종결']]) 둠[k] = await g.토큰.찾기(글); 둠.b = await g.토큰.시계('입고 확인');
    await 때('첫 번째는 구매 담당'); await g.토큰.단추(둠.u, 'Add pause point'); await g.강조(둠.u, 'box', { 짚지않음: true }); await 때('두 번째는 입고 확인'); await g.토큰.단추(둠.i, 'Add pause point'); await g.강조(둠.i, 'box', { 짚지않음: true });
  },
  tc0703: async (g, 때, 둠) => {
    await 때('첫 번째 마름모에서는'); await g.강조(토큰단추(둠.g, 'Set Sequence Flow')); await 때('‘승인’이라고 적힌'); await g.토큰.길(둠.g, 둠.p); await 토큰길칠(g, 둠.g, 둠.p); await 때('두 번째 마름모에서는'); await g.강조(토큰단추(둠.k, 'Set Sequence Flow')); await 때('‘모두 합격’이라고'); await g.토큰.길(둠.k, 둠.r); await 토큰길칠(g, 둠.k, 둠.r);
    await 때('시작 이벤트에서 재생을'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('거기서도 재생을'); await g.토큰.단추(둠.u, 'Trigger Event'); await g.토큰.멈춤(둠.i); await 때('입고 확인에 와서'); await g.강조(둠.i); await 때('이제 물건이 와서'); await g.강조(토큰단추(둠.i, 'Trigger Event')); await 때('입고 확인에서 재생을'); await g.토큰.단추(둠.i, 'Trigger Event'); g.강조끄기(); const 끝 = await 끝본(g, 둠.a1); await 때('Finished가 떴습니다'); await g.강조(끝);
  },
  tc0704: async (g, 때, 둠) => {
    await g.층.사진끄기(); await 때('두 번째 마름모의 단추만'); await g.강조(토큰단추(둠.k, 'Set Sequence Flow')); await g.토큰.길(둠.k, 둠.x); await 때('아래쪽 길이'); await 토큰길칠(g, 둠.k, 둠.x); await 때('다시 출발해서'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('구매 담당 승인에서 재생을'); await g.토큰.단추(둠.u, 'Trigger Event'); await g.토큰.멈춤(둠.i); await 때('입고 확인에서도'); await g.토큰.단추(둠.i, 'Trigger Event');
    const 끝 = await 끝본(g, 둠.a2); await 때('‘부족 종결’에서 끝났네요'); await g.강조(끝);
  },
  tc0705: async (g, 때, 둠) => {
    await g.층.사진끄기(); await 때('시작 이벤트에서 다시'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('재생을 누르세요'); await g.토큰.단추(둠.u, 'Trigger Event'); await g.토큰.멈춤(둠.i); await 때('입고 확인까지 왔으면'); await g.강조(둠.i); await 때('입고 확인에 있는 토큰을'); await g.강조(토큰수(둠.i), 'box', { 둘레: 7 }); await 때('시계 바로 왼쪽'); await g.강조(토큰단추(둠.b, 'Trigger Event')); await 때('재생 단추를 누릅니다'); await g.토큰.단추(둠.b, 'Trigger Event', { 올림: false });
    await 때('네모에 있던 토큰이'); await g.강조(둠.i); await 때('아래쪽으로 내려가죠'); await g.강조(둠.l); 둠.끝자리 = await 끝본(g, 둠.a3);      // 다음 큐가 이 화면 위에서 이어진다
  },
  tc0706: async (g, 때, 둠) => { await 때('‘지연 종결’에 Finished가'); await g.강조(둠.끝자리); await 때('입고 확인에는 기다리는'); await g.강조(둠.i); await 때('정기 정비에서 점선'); g.강조끄기(); await 때('여기서는 실선 시계를'); await g.강조(둠.b, 'box', { 둘레: 7 }); await 때('입고를 기다리던 일도'); await g.강조(둠.i, 'box', { 함께: true }); },
  tc0707: async (g, 때, 둠) => {
    await g.층.사진끄기(); await 때('첫 번째 마름모에서 빗금이'); await g.강조(토큰단추(둠.g, 'Set Sequence Flow')); await g.토큰.길(둠.g, 둠.j); await 토큰길칠(g, 둠.g, 둠.j); await 때('시작 이벤트에서 출발하고'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('재생을 누릅니다'); await g.토큰.단추(둠.u, 'Trigger Event'); const 끝 = await 끝본(g, 둠.e2); await 때('‘반려 종결’에 닿았죠'); await g.강조(끝);
    await 때('끝나는 자리 네 군데에'); await g.강조({ 줄들: [둠.a1, 둠.a2, 둠.a3, 둠.e2].map(이름까지 => ({ 이름까지 })) }, 'box', { 짚지않음: true });
  },

  // ── 8. 그려 둔 그림이 재료가 된다
  tc0801: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('발주를 넣고 물건이'); await g.강조({ 줄들: [{ 묶음: [둠.p, 둠.i, 둠.k, 둠.r, { 이름까지: 둠.a1 }] }, { 묶음: [둠.x, { 이름까지: 둠.a2 }] }, { 묶음: [둠.l, { 이름까지: 둠.a3 }] }] }, 'box', { 짚지않음: true }); await 때('그 앞에 에이전트가'); await g.강조({ 줄들: [{ 묶음: [{ 이름까지: 둠.s }, 둠.t, 둠.u, 둠.g, 둠.n] }, { 묶음: [둠.j, { 이름까지: 둠.e2 }] }] }, 'box', { 짚지않음: true }); await 때('다음에 새로운 일을'); g.강조끄기(); },
  tc0802: async (g, 때) => { await 때('방금 받아 둔'); await g.층.사진('폴더_예비품구매', { 녹임: 200 }); await g.강조(자리(g, '다받음 예비품구매')); await 때('물건이 제때'); g.강조끄기(); },
};
