// 10회차 실습 1 「bpmn.io에서 정기 정비를 빈 화면에 그리기」의 조작. 쓰는 법은 촬영도구/구간.mjs 머리말, 큐 파일은 `node 촬영도구/큐만들기.mjs 통합_10_04_정기정비그리기`로 만든다.
// 사진은 사진_10_04.py가 찍는다(메모장이 한 줄씩 채워지는 모습 · 다운로드 폴더 · 토큰 페이지 창). 그린 파일 정기정비.bpmn은 7절 준비에서 받은파일/에 받고, 뒤 편(10_05 · 10_06)과 학생에게 줄 완성본, 포털에 넣어 돌리는 그림이 이 파일을 쓴다.
import { 선길 } from './촬영도구/선길.mjs';
export const 대본 = '10회차/대본/04_실습_정기정비그리기.md', 사진 = '통합_10_04';
export const 쉼 = { ta0205: '결과 뒤', ta0406: '결과 뒤', ta0502: '잇기', ta0606: '결과 뒤', ta0702: '결과 뒤', ta0703: '결과 뒤' };
const 파일 = '정기정비.bpmn', 빈 = [1400, 760];      // 빈 = 큰 상자 아래, 자막 오른쪽의 빈 종이(CSS px)
const 프 = (x, y, w, h) => ({ 프레임: { x, y, w, h } }), 메 = 이름 => 프(...메모[이름]);      // 메 = 메모장 사진 속 그 줄
const 아이콘 = 이름 => ({ css: `.djs-palette .entry[data-action="${이름}"]` }), 옆 = 이름 => ({ css: `.djs-context-pad .entry[data-action="${이름}"]` }), 점 = 쪽 => ({ css: `.djs-resizer-${쪽} .djs-resizer-visual` });
const 토큰단추 = (id, 제목) => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-context-pad[title="${제목}"]` }), 토큰수 = id => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-token-count` });
const 띠 = L => ({ x: L.x + 5, y: L.y + 5, w: 22, h: L.h - 10 }), 줄안 = L => ({ x: L.x + 34, y: L.y + 8, w: L.w - 42, h: L.h - 16 });      // 레인의 이름 칸 · 레인 안쪽
const 크게 = { 배: 4, x: 1060, y: 84 };      // 확대 창을 두는 자리: 맨 윗줄 오른쪽(이 편 내내 비어 있다)
const 빗금 = async (g, id) => { const r = await g.판.자리(id); return { x: r.x - 26, y: r.y + r.h - 12, w: 104, h: 44 }; }, 왼위 = async (g, id) => { const r = await g.판.자리(id); return { x: r.x - 6, y: r.y - 6, w: 77, h: 30 }; };
const 길칠 = async (g, id, 옵) => g.강조({ 줄들: await 선길(g, id) }, 'band', 옵), 토큰길칠 = async (g, a, c, 옵) => 길칠(g, (await g.토큰.선(a, c)).id, 옵);      // 화살표는 지나는 길만 노랗게 칠한다(상자로 두르면 옆 네모까지 감싼다)
const 자막 = (g, 제목, 줄, 새줄 = null) => g.층.글상자(제목, 줄, { x: 560, y: 846, 크기: 25, 새줄 });
const 끝까지 = (k, ...L) => ({ 묶음: [k, ...L.map(i => ({ 이름까지: i }))] });
const 경우 = ['① 팀장이 승인하면 → 어디까지 가나?', '② 이번에는 안 하겠다고 반려하면 → ?', '③ 반나절이 지나도 답이 없으면 → 누구에게 알림이 가나?', '④ 사람 모양 · 톱니바퀴 · 시계도 붙여 보기'];
const 들은것 = ['팀장: 몇 시간 세우는지도 알려 줘야 한다 (이번 정비는 네 시간)', '팀장: 안 세우기로 했을 때도 생산관리자에게 알려 줘야 한다'];

// 페이지를 바꾸는 구간은 녹화 밖에서 열고, 앞 구간의 끝 화면을 사진으로 덮어 이어 보이게 한다
export const 준비 = {
  1: async g => { await g.판.처음열기(); await g.판.쿠키거절(); await g.층.사진('메모_빈'); },
  7: async (g, 둠) => { 둠.받기 = await g.상자({ css: '[title="Download as BPMN 2.0 file"]' }); await g.판.내려받기(g.파일(파일)); await g.토큰.열기(); await g.층.끝화면(6); },
};

export const 큐 = {
  // ── 1. 듣고 정한 것을 다섯 줄로 적는다(메모장 사진 위에서)
  ta0101: async (g, 때) => {
    await 때('BPMN 그림을 그려'); await g.층.글상자('이번 시간에 할 일', ['정기 정비를 그리기 — 아래 두 가지만 가지고'], { x: 1010, y: 420 });
    await 때('우리가 들은 이야기하고'); await g.층.글상자('이번 시간에 할 일', ['정기 정비를 그리기 — 아래 두 가지만 가지고', '  1. 설비보전팀장에게 들은 이야기'], { x: 1010, y: 420, 새줄: 1 });
    await 때('우리가 바꾸기로 한 것만'); await g.층.글상자('이번 시간에 할 일', ['정기 정비를 그리기 — 아래 두 가지만 가지고', '  1. 설비보전팀장에게 들은 이야기', '  2. 그걸 듣고 우리가 바꾸기로 한 것'], { x: 1010, y: 420, 새줄: 2 });
  },
  ta0102: async (g, 때) => {
    await g.층.글상자끄기(); await 때('다섯 가지를 물어봤죠'); await g.층.사진('메모_물음', { 녹임: 200 }); await 때('언제 시작하나'); await g.강조(메('물1'), 'band'); await 때('그때 무엇을 받나'); await g.강조(메('물2'), 'band'); await 때('누가 무엇을 맡나'); await g.강조(메('물3'), 'band'); await 때('일을 하고 나면'); await g.강조(메('물4'), 'band'); await 때('언제 끝났다고 보나'); await g.강조(메('물5'), 'band');
    await 때('여기서 잠깐 멈추고'); g.강조끄기(); await g.층.글상자(null, ['여기서 잠깐 멈추고, 한 줄씩 답을 적어 보세요', '모르겠는 데는 비워 두기'], { x: 1010, y: 640 }); await 때('일단 비워 두세요'); await g.쉼(9600);      // 말이 끝나고 8초 — 학생이 영상을 멈추는 자리
  },
  ta0103: async (g, 때) => { await g.층.글상자끄기(); await 때('첫 번째, 언제'); await g.강조(메('물1'), 'band'); await 때('1,950시간 돌리면'); await g.층.사진('메모_1'); await g.강조(메('답1'), 'band'); },
  ta0104: async (g, 때) => { await 때('두 번째는 입력'); await g.강조(프(910, 241, 337, 46), 'band'); await 때('생산 계획표를 보고'); await g.층.사진('메모_2'); await g.강조(메('답2'), 'band'); },
  ta0105: async (g, 때) => { await 때('세 번째, 누가'); await g.강조(프(910, 379, 337, 46), 'band'); await 때('에이전트가 정비 계획을'); await g.층.사진('메모_3가'); await g.강조(메('에이전트'), 'band'); await 때('설비보전팀장이 보고'); await g.층.사진('메모_3나'); await g.강조(메('팀장'), 'band'); await 때('승인하면 시스템이'); await g.층.사진('메모_3다'); await g.강조(메('시스템'), 'band'); await 때('반나절이 지나도'); await g.층.사진('메모_3라'); await g.강조(메('늦으면'), 'band'); },
  ta0106: async (g, 때) => { await 때('네 번째는 출력'); await g.강조(프(910, 655, 497, 46), 'band'); await 때('등록한 정비 요청하고'); await g.층.사진('메모_4'); await g.강조(메('답4'), 'band'); },
  ta0107: async (g, 때) => { await 때('다섯 번째, 어디까지'); await g.강조(프(910, 793, 371, 46), 'band'); await 때('정비 요청을 등록하고 생산팀에'); await g.층.사진('메모_5'); await g.강조(메('답5'), 'band'); await 때('‘정비팀에 넘김’이라고'); await g.강조(메('넘김'), 'band'); await 때('‘반려 종결’로'); await g.강조(메('반려종결'), 'band'); },
  ta0108: async (g, 때) => { await 때('이제 이 다섯 줄을'); g.강조끄기(); await 때('세 번째 줄을'); await g.강조(메('셋')); await 때('에이전트가 할 일이'); await g.강조(메('에이전트'), 'band'); await 때('팀장이 할 일이'); await g.강조(메('팀장'), 'band', { 함께: true }); await 때('시스템이 할 일이'); await g.강조(메('시스템'), 'band', { 함께: true }); },

  // ── 2. 줄과 시작과 끝을 놓는다
  ta0201: async (g, 때, 둠) => { await 때('demo.bpmn.io를 열어'); await g.층.사진끄기(); await 때('화면 가운데 있는'); await g.강조({ css: 'text="create"' }); await 때('create를 누릅니다'); await g.판.새그림(); 둠.s = (await g.판.도형들())[0]; },
  ta0202: async (g, 때, 둠) => { await 때('가로로 긴 네모가'); await g.강조(아이콘('create.participant-expanded')); await 때('이걸 누르고'); await g.판.도구('상자'); await 때('상자 안에 들어오게'); await g.손.가기(500, 250); await g.쉼(300); await g.손.p.mouse.click(500, 250); await g.쉼(400); 둠.P = await g.판.상자(); await 때('‘내 정기 정비’라고'); await g.판.쓰기('내 정기 정비'); await 때('엔터를 칩니다'); await g.판.엔터(); },
  ta0203: async (g, 때, 둠) => {
    await 때('파란 점들이'); await g.강조({ 줄들: ['nw', 'n', 'ne', 'w', 'e', 'sw', 's', 'se'].map(점) }, 'circle', { 둘레: 7 }); await 때('오른쪽 아래 모서리에'); await g.강조(점('se'), 'circle', { 둘레: 7 }); await 때('오른쪽으로는 화면'); await g.판.점('se', 720, 220); await 때('작은 그림 가운데'); await g.강조(옆('lane-divide-three')); await 때('나 있는 걸 누릅니다'); await g.판.옆(둠.P, '세줄로');
    await 때('맨 아랫줄에는'); await g.강조(줄안((await g.판.줄들())[2]), 'box', { 둘레: 0 }); await 때('한가운데에 있는'); await g.강조(점('s'), 'circle', { 둘레: 7 }); await 때('아래로 좀 더'); await g.판.점('s', 0, 130); const L = 둠.L = await g.판.줄들();
    await 때('줄마다 왼쪽 끝을'); for (const [i, 글] of ['AI 에이전트', '담당자', '시스템'].entries()) { await 띠누르기(g, L[i]); await g.판.쓰기(글); await g.판.엔터(); }
  },
  ta0204: async (g, 때, 둠) => {
    const L = 둠.L; await 때('첫 번째 줄을'); await 자막(g, null, ['1. 언제 시작하나? 정비할 때가 됐다는 알림이 오면']); await 때('에이전트죠'); await g.강조(띠(L[0])); await 때('시작 이벤트를 잡아서'); await g.판.옮겨놓기(둠.s, L[0].x + 80, L[0].y + L[0].h / 2); await 때('동그라미를 두 번'); await g.판.두번(둠.s); await 때('‘정비할 때가 됐다는 알림’이라고'); await g.판.쓰기('정비할 때가 됐다는 알림'); await 때('엔터를 칩니다'); await g.판.엔터();
    await 때('옆에 나온 스패너를'); await g.판.스패너열기(둠.s); await 때('Message start event를'); await g.강조(await 목록칸(g, 'Message start event')); await 때('고르세요'); await g.판.고르기('Message start event'); await 때('봉투가 하나'); const r = await g.판.자리(둠.s); await g.층.확대({ x: r.x - 34, y: r.y - 4, w: 104, h: 44 }, 크게); await g.짚기(둠.s);
  },
  ta0205: async (g, 때, 둠) => {
    const L = 둠.L; Object.assign(둠, { 위: L[2].y + 70, 아래: L[2].y + L[2].h - 70, 끝: L[0].x + L[0].w - 70 }); await g.층.확대끄기(); await 때('맨 마지막 줄을'); await 자막(g, null, ['5. 언제 끝났다고 보나? 정비 요청을 등록하고 생산팀에 알렸을 때', '    (정비팀에 넘김 · 반려 종결)']);
    await 때('테두리가 굵은'); await g.판.도구('끝'); await 때('시스템 줄 오른쪽 끝에'); 둠.e1 = await g.판.놓기('끝', 둠.끝, 둠.위, true); await 때('‘정비팀에 넘김’이에요'); await g.판.쓰기('정비팀에 넘김'); await g.판.엔터(); await 때('굵은 동그라미를 하나 더'); await g.판.도구('끝'); await 때('바로 아래에'); 둠.e2 = await g.판.놓기('끝', 둠.끝, 둠.아래, true); await 때('‘반려 종결’이라고'); await g.판.쓰기('반려 종결'); await g.판.엔터(); await g.쉼(500); await g.층.글상자끄기();
  },

  // ── 3. 그 사이는 혼자 그린다
  ta0301: async (g, 때, 둠) => { await 때('시작하는 자리하고'); await g.강조({ 이름까지: 둠.s }); await 때('끝나는 자리를'); await g.강조({ 줄들: [{ 이름까지: 둠.e1 }, { 이름까지: 둠.e2 }] }); await 때('메모장에 적어 둔'); await g.층.사진('메모_꺼냄', { 녹임: 200 }); await g.강조(메('셋')); },
  ta0302: async (g, 때) => { await g.층.사진끄기(); await 때('첫 번째, 팀장이'); await 자막(g, null, 경우.slice(0, 1), 0); await 때('두 번째, 이번에는'); await 자막(g, null, 경우.slice(0, 2), 1); await 때('세 번째, 반나절이'); await 자막(g, null, 경우.slice(0, 3), 2); await 때('사람 모양하고'); await 자막(g, null, 경우, 3); },
  ta0303: async (g, 때) => { await 때('잠깐 멈추고'); await g.층.글상자('여기서 잠깐 멈추고 그려 보세요', 경우, { x: 760, y: 130, 크기: 27 }); await 때('같이 보겠습니다'); await g.쉼(11600); },      // 말이 끝나고 10초 — 학생이 영상을 멈추는 자리

  // ── 4. 같이 그리며 다른 데를 맞춰 본다
  ta0401: async (g, 때, 둠) => {
    await g.층.글상자끄기(); await 때('봉투가 든 동그라미를'); await g.판.누르고(둠.s); await 때('네모를 누릅니다'); 둠.t = await g.판.붙여(둠.s, '작업'); await 때('‘정비 계획 제안’이라고'); await g.판.쓰기('정비 계획 제안'); await 때('엔터를 칠게요'); await g.판.엔터(); await 때('네모를 하나 더 붙여서'); 둠.u = await g.판.붙여(둠.t, '작업'); await 때('‘설비보전팀장 승인’이라고'); await g.판.쓰기('설비보전팀장 승인'); await 때('꼭 엔터부터'); await g.판.엔터();
    await 때('네모를 잡아서'); await g.판.옮겨놓기(둠.u, (await g.판.자리(둠.t)).x + 190, 둠.L[1].y + 둠.L[1].h / 2); await 때('스패너에서'); await g.판.스패너열기(둠.u); await 때('User task를'); await g.판.고르기('User task'); await 때('사람 모양을'); await g.층.확대(await 왼위(g, 둠.u), { ...크게, 배: 5.4 });
  },
  ta0402: async (g, 때, 둠) => {
    await g.층.확대끄기(); await 때('마름모를 하나'); 둠.g = await g.판.붙여(둠.u, '마름모'); await 때('두 번 눌러서'); await g.판.두번(둠.g); await 때('‘승인’이라고'); await g.판.쓰기('승인'); await 때('물음표를'); await g.판.쓰기('?'); await g.판.엔터(); await 때('마름모를 오른쪽으로'); await g.판.끌기(둠.g, 150, 0);
    await 때('네모를 하나 붙이고'); 둠.j = await g.판.붙여(둠.g, '작업'); await 때('‘반려 보고’라고'); await g.판.쓰기('반려 보고'); await 때('엔터를 치세요'); await g.판.엔터(); await 때('시스템 줄 아래쪽으로'); await g.판.옮겨놓기(둠.j, (await g.판.자리(둠.g)).x + 210, 둠.아래); await 때('비스듬한 화살표를'); await g.판.옆(둠.j, '잇기'); await 때('반려 종결 동그라미를'); await g.판.이을곳(둠.e2);
  },
  ta0403: async (g, 때, 둠) => {
    둠.gj = await g.판.선찾기(둠.g, 둠.j); await 때('화살표가 하나뿐이죠'); await 길칠(g, 둠.gj); await 때('반려 보고로 내려가는'); await g.판.선누르고(둠.gj, .6); await 때('스패너에서'); await g.판.스패너열기(둠.gj); await 때('Default flow를'); await g.판.고르기('Default flow'); await g.층.확대(await 빗금(g, 둠.g), 크게); await g.판.빈곳(...빈);
    await 때('팀장이 승인했다는'); await g.강조({ ...await 빈길(g, 둠) }, 'box', { 둘레: 0 }); await 때('반려 보고 쪽으로'); await 길칠(g, 둠.gj); await 때('빗금이 이쪽으로'); const r = await g.판.자리(둠.g); await g.강조({ x: r.x + r.w / 2 - 12, y: r.y + r.h, w: 24, h: 18 });
  },
  ta0404: async (g, 때, 둠) => {
    await g.층.확대끄기(); await 때('마름모를 누르고'); await g.판.누르고(둠.g); await 때('네모를 하나 더'); 둠.w = await g.판.붙여(둠.g, '작업'); await 때('‘정비 요청 등록’이라고'); await g.판.쓰기('정비 요청 등록'); await 때('가운데 점을'); await g.판.쓰기(' · '); await 때('‘생산팀 알림’까지'); await g.판.쓰기('생산팀 알림'); await 때('엔터를 치고'); await g.판.엔터(); await 때('시스템 줄로 내려서'); await g.판.옮겨놓기(둠.w, (await g.판.자리(둠.g)).x + 210, 둠.위);
    const r = await g.판.자리(둠.g), c = await g.판.자리(둠.w), x = r.x + r.w / 2, 가 = c.y + c.h / 2, gw = await g.판.선찾기(둠.g, 둠.w); await 때('두 개가 겹쳤죠'); await g.강조({ x: x - 9, y: r.y + r.h + 4, w: 18, h: 가 - r.y - r.h - 4 }); await 때('바로 왼쪽에 있는'); await g.강조({ x: x + 6, y: 가 - 8, w: c.x - x - 10, h: 16 }); await 때('한 번 누르세요'); await g.판.선누르기점(c.x - 24, 가); if (!await g.판.떠있나(gw)) throw Error('가로선을 눌렀는데 그 네모로 가는 화살표가 안 골라졌다'); await 때('세로선을 잡고'); await g.판.잡아끌기({ x, y: (r.y + r.h + 가) / 2 }, c.x + c.w / 2 - x, 0);
    await 때('두 길이 따로'); await g.강조({ 줄들: [...await 선길(g, gw), ...await 선길(g, 둠.gj)] }, 'band'); await 때('두 번 눌러서'); const 줄 = await g.판.선가운데(gw, .3); await g.손.p.mouse.dblclick(줄.x, 줄.y); await 때('‘승인’이라고'); await g.판.쓰기('승인'); await g.판.엔터(); await 때('방금 놓은 네모를'); await g.판.누르고(둠.w); await 때('비스듬한 화살표를'); await g.판.옆누르기('잇기'); await 때('정비팀에 넘김까지'); await g.판.이을곳(둠.e1);
  },
  ta0405: async (g, 때, 둠) => {
    await 때('테두리가 두 줄인'); await g.강조(아이콘('create.intermediate-event')); await 때('동그라미를 누르세요'); await g.판.도구('두줄동그라미'); await 때('아래쪽 테두리에'); const r = await g.판.자리(둠.u); 둠.b = await g.판.놓기('두줄동그라미', r.x + r.w * .4, r.y + r.h, true); await 때('‘반나절’이라고 적습니다'); await g.판.쓰기('반나절'); await g.판.엔터(); await 때('나온 스패너를'); await g.판.스패너열기(둠.b); await 때('timer라고'); await g.판.찾기칸('timer');
    await 때('시계 두 개 가운데'); await g.강조({ 줄들: [await 목록칸(g, 'Timer boundary event'), await 목록칸(g, 'Timer boundary event (non-interrupting)')] }, 'box', { 둘레: 0 }); await 때('뒤에 non-interrupting이'); await g.강조(await 목록칸(g, 'Timer boundary event (non-interrupting)'), 'box', { 둘레: 0 }); await 때('점선 시계를 고르세요'); await g.판.고르기('Timer boundary event (non-interrupting)');
    await 때('실선 시계를 붙이신'); const b = await g.판.자리(둠.b); await g.층.확대({ x: b.x - 34, y: b.y - 4, w: 104, h: 44 }, 크게); await 때('‘반나절’이라는 글자는'); await g.짚기(await g.판.글자('반나절')); await 때('오른쪽으로 조금'); await g.판.글자옮기기('반나절', 42, -12);
  },
  ta0406: async (g, 때, 둠) => {
    await g.층.확대끄기(); await 때('시계를 한 번'); await g.판.누르고(둠.b); await 때('나온 네모를 누르세요'); 둠.n = await g.판.붙여(둠.b, '작업'); await 때('‘생산관리자에게 지연 알림’이라고'); await g.판.쓰기('생산관리자에게 지연 알림'); await 때('엔터를 칩니다'); await g.판.엔터(); await 때('네모를 시스템 줄로'); await g.판.옮겨놓기(둠.n, (await g.판.자리(둠.u)).x + 50, 둠.위); await 때('굵은 동그라미를'); 둠.y = await g.판.붙여(둠.n, '끝'); await 때('‘알림 보냄’이라고'); await g.판.쓰기('알림 보냄'); await g.판.엔터();
    await 때('이제 시스템 줄에'); for (const k of [둠.n, 둠.w, 둠.j]) { await g.판.누르고(k); await g.판.스패너(k, 'Service task'); } await 때('맨 위에 있는'); await g.강조(둠.t);
  },
  ta0407: async (g, 때, 둠) => { await g.판.빈곳(...빈); await 때('네모를 어디까지'); await g.강조({ 줄들: [둠.t, 둠.w] }); },
  ta0408: async (g, 때, 둠) => { await 때('먼저 맨 윗줄이에요'); await g.강조(둠.t); await 때('생산 계획표를 보는 일'); await 자막(g, null, 합친.slice(0, 1), 0); await 때('정비할 사람이'); await 자막(g, null, 합친.slice(0, 2), 1); await 때('부품이 있는지'); await 자막(g, null, 합친.slice(0, 3), 2); await 때('한 에이전트가 이어서'); await 자막(g, null, 합친, 3); await 때('네모 하나만 두겠습니다'); await g.강조(둠.t); },
  ta0409: async (g, 때, 둠) => { await 때('승인한 길을'); await 자막(g, null, ['정비 요청 등록하기 + 생산팀에 알리기', '→ 같은 쪽이 이어서 하면 네모 하나로'], 0); await g.강조(둠.w); await 때('‘생산팀 알림’까지'); await g.강조(await 이름줄(g, 둠.w), 'underline'); },
  ta0410: async (g, 때, 둠) => { await 때('메모장의 마지막 줄을'); await 자막(g, null, ['5. 언제 끝났다고 보나? 정비 요청을 등록하고 생산팀에 알렸을 때']); await 때('정비팀에 넘겨준'); await g.강조({ 이름까지: 둠.e1 }); await 때('정비팀이 이어서 챙기니까'); await 자막(g, null, ['5. 언제 끝났다고 보나? 정비 요청을 등록하고 생산팀에 알렸을 때', '→ 넘겨받은 쪽이 끝까지 챙기면, 거기서 끝'], 1); await 때('바로 끝 이벤트로'); await 길칠(g, await g.판.선찾기(둠.w, 둠.e1)); },
  ta0411: async g => { g.강조끄기(); await g.층.글상자끄기(); },

  // ── 5. 말해 준 사람에게 그림을 보여 준다
  ta0501: async (g, 때, 둠) => { await 때('왼쪽부터 같이'); await g.짚기(둠.s); },
  ta0502: async (g, 때, 둠) => { await 때('알림이 오면'); await g.강조({ 이름까지: 둠.s }); await 때('에이전트가 계획을'); await g.강조(둠.t); await 때('제가 승인하면'); await g.강조(둠.u); await 때('정비 요청을 등록하고'); await g.강조(둠.w); await 때('네, 맞아요'); await g.강조({ 이름까지: 둠.e1 }); },
  ta0503: async (g, 때, 둠) => { await 때('생산팀에 알리는 데서'); await g.강조(둠.w); await 때('몇 시간 세우는지도'); await 자막(g, '그림을 보고 새로 들은 것', 들은것.slice(0, 1), 0); },
  ta0504: async (g, 때, 둠) => { await 때('아래쪽 화살표를'); await 길칠(g, 둠.gj); await 때('반려했다고 보고하고'); await g.강조(둠.j); await 때('아무 연락도'); await g.강조({ 줄들: [둠.j, { 이름까지: 둠.e2 }] }); await 때('이번에는 안 세운다고'); await 자막(g, '그림을 보고 새로 들은 것', 들은것, 1); },
  ta0505: async (g, 때, 둠) => { await 때('생산팀에 알리는 네모를'); await g.강조(둠.w); await 때('반려했을 때 갈 길을'); await 길칠(g, 둠.gj); await g.강조(둠.j, 'box', { 함께: true }); },

  // ── 6. 어느 말이 그림을 바꾸는지 가려낸다
  ta0601: async (g, 때, 둠) => { await 때('승인한 길부터'); await 길칠(g, await g.판.선찾기(둠.g, 둠.w)); },
  ta0602: async (g, 때, 둠) => { await 때('생산팀에 알리는 일은'); await g.강조(둠.w); await 때('메모장에 적어 뒀다가'); await g.층.글상자끄기(); await g.층.사진('메모_알림', { 녹임: 200 }); await g.강조(메('알림에적을것'), 'band'); },
  ta0603: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('마름모에서 내려가면'); await 길칠(g, 둠.gj); await 때('반려 보고를 하고'); await g.강조(끝까지(둠.j, 둠.e2)); await 때('왼쪽에 생산관리자에게'); await g.강조(둠.n); await 때('반려했을 때는'); await g.강조(끝까지(둠.j, 둠.e2)); },
  ta0604: async (g, 때, 둠) => { await 때('반려 보고 네모에'); await g.강조(둠.j); await 때('위쪽은 정비 요청을'); await g.강조(둠.w); await 때('반려했다는 보고하고'); await g.강조(둠.j); await 때('반려 보고 앞에'); const r = await g.판.자리(둠.g), j = await g.판.자리(둠.j); await g.강조({ x: r.x + r.w / 2 + 12, y: j.y + 8, w: j.x - r.x - r.w / 2 - 26, h: j.h - 16 }, 'box', { 둘레: 0 }); },
  ta0605: async (g, 때, 둠) => { await 때('그 길을 따라가면'); await 자막(g, '그 길을 따라가면 누구에게 알리는지, 그림만 보고 알 수 있나?', []); await 때('생산팀에 보낼 글에'); await g.강조(둠.w); await 때('적을 내용만 늘었으면'); await 자막(g, 가리기[0], 가리기.slice(1, 2), 0); await 때('안 보이는 사람이'); await 자막(g, 가리기[0], 가리기.slice(1), 1); await 길칠(g, 둠.gj); await g.강조(둠.j, 'box', { 함께: true }); },
  ta0606: async (g, 때, 둠) => { await g.층.글상자끄기(); await 때('사이 벌리기를'); await g.강조(아이콘('space-tool')); await g.쉼(500); await g.판.도구('벌리기'); const j = await g.판.자리(둠.j), 자 = { x: j.x - 20, y: j.y - 25 }; await 때('반려 보고 사이에'); await g.손.가기(자.x, 자.y); await 때('오른쪽으로 끌어'); await g.판.잡아끌기(자, 150, 0); await 때('위에 있는 네모도'); await g.강조({ 줄들: [둠.w, 둠.j] }); await 때('빼기를 눌러서'); await g.판.크기단추('줄임'); },
  ta0607: async (g, 때, 둠) => { await 때('둥근 네모를'); await g.강조(아이콘('create.task')); await g.판.도구('작업'); const j = await g.판.자리(둠.j), B = j.w / 100; await 때('방금 길어진 화살표'); 둠.v = await g.판.놓기('작업', j.x - 100 * B, j.y + j.h / 2, true); await 때('‘생산관리자에게 알림’이라고'); await g.판.쓰기('생산관리자에게 알림'); await 때('엔터를 치세요'); await g.판.엔터(); await 때('스패너에서'); await g.판.스패너열기(둠.v); await 때('Service task를'); await g.판.고르기('Service task'); },
  ta0608: async (g, 때, 둠) => {      // 그림을 줄인 뒤라 네모 속 이름이 작다 — 두 이름을 자막으로 크게 띄운다
    await g.판.빈곳(...빈); await 때('네모가 두 개예요'); await g.강조({ 줄들: [둠.n, 둠.v] }); await 때('시계 밑에 있는 건'); await 자막(g, null, 두알림.slice(0, 1), 0); await g.강조(둠.n); await 때('방금 그린 건'); await 자막(g, null, 두알림, 1); await g.강조(둠.v); await 때('시계 밑에 있는 쪽에는'); await g.강조(둠.n);
  },
  ta0609: async (g, 때, 둠) => { await g.층.글상자끄기(); await 때('마름모 밑에서부터'); const r = await g.판.자리(둠.g), B = r.w / 50; await g.강조({ x: r.x + r.w / 2 - 10, y: r.y + r.h, w: 20, h: 16 * B }); await g.층.확대({ x: r.x + r.w / 2 - 52 * B, y: r.y + r.h - 12 * B, w: 104 * B, h: 44 * B }, { ...크게, 배: 4 / B }); await 때('화살표가 새로'); await g.강조(둠.v); await 때('반려 보고를 거쳐서'); await g.강조(둠.j); await 때('반려 종결까지'); await g.강조({ 이름까지: 둠.e2 }); },
  ta0610: async (g, 때, 둠) => { await g.층.확대끄기(); await 때('위쪽에서는'); await g.강조(둠.w); await 때('이제 이렇게 하면'); g.강조끄기(); },

  // ── 7. 세 번 움직여 보고 저장한다
  ta0701: async (g, 때, 둠) => {
    const b = 둠.받기; await 때('내려받기 화살표를'); await g.강조(b, 'box', { 둘레: 7 }); await g.쉼(400); await g.손.p.mouse.click(b.x + b.w / 2, b.y + b.h / 2); await 때('다운로드 폴더에서'); await g.층.사진('폴더_diagram', { 녹임: 200 }); await g.강조(프(...폴더줄)); await 때('‘정기정비’로'); await g.층.사진('폴더_정기정비'); await g.강조(프(...폴더이름));
    await 때('토큰을 움직이는 페이지를'); await g.층.사진('토큰_즐겨찾기'); await g.강조(프(...즐겨찾기)); await 때('즐겨찾기에서 열고'); await g.층.사진('토큰_화면'); await 때('정기정비 파일을'); await g.층.사진('나란히_앞', { 녹임: 200 }); await g.손.가기((나란히줄[0] + 90) / g.층.배, (나란히줄[1] + 20) / g.층.배); await g.손.가기(480 / g.층.배, 560 / g.층.배, { ms: 1100 }); await g.토큰.놓기(g.파일(파일)); await g.층.사진('나란히_뒤');
    await 때('저처럼 시작 이벤트가'); await g.층.사진끄기(); for (const [k, 글] of Object.entries(이름표)) 둠[k] = await g.토큰.찾기(글); 둠.b = await g.토큰.시계('설비보전팀장 승인'); await g.강조({ 이름까지: 둠.s }); await 때('종이의 빈 데를'); await g.토큰.내리기(110, 700, 730); await 때('Token Simulation을'); await g.토큰.켜고끄기();
  },
  ta0702: async (g, 때, 둠) => { await 때('마우스를 올리고'); await g.토큰.올리기(둠.u); await 때('일시정지 단추를'); await g.토큰.단추(둠.u, 'Add pause point', { 올림: false }); await 때('마름모에 붙은 단추를'); await g.토큰.길(둠.g, 둠.w); await 때('‘승인’이라고 적힌'); await 토큰길칠(g, 둠.g, 둠.w); await 때('재생을 누릅니다'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('팀장 승인에 와서'); await g.강조(둠.u); await 때('재생 단추를 누르세요'); await g.토큰.단추(둠.u, 'Trigger Event'); const 끝 = await g.끝본(둠.e1); await 때('Finished가 떴네요'); await g.강조(끝); },
  ta0703: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('마름모의 단추를'); await g.토큰.길(둠.g, 둠.v); await 때('시작 이벤트에서 다시'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('거기서도 재생을'); await g.토큰.단추(둠.u, 'Trigger Event'); await 때('생산관리자에게 알림을 먼저'); await g.강조(둠.v); const 끝 = await g.끝본(둠.e2); await 때('‘반려 종결’에 닿았습니다'); await g.강조(끝); },
  ta0704: async (g, 때, 둠) => {
    await g.층.사진끄기(); await 때('마름모는 다시'); await g.토큰.길(둠.g, 둠.w); await 때('시작 이벤트에서 출발할게요'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('재생 단추가 두 개'); await g.강조({ 줄들: [토큰단추(둠.u, 'Trigger Event'), 토큰단추(둠.b, 'Trigger Event')] }); await 때('네모 왼쪽 위에'); await g.강조(토큰단추(둠.u, 'Trigger Event')); await 때('시계 바로 왼쪽 위에'); await g.강조(토큰단추(둠.b, 'Trigger Event')); await 때('시계 쪽을 누르세요'); await g.토큰.단추(둠.b, 'Trigger Event', { 올림: false });
    await 때('생산관리자에게 지연 알림을'); await g.강조(둠.n); await 때('아직 하나 그대로'); await g.강조(토큰수(둠.u), 'circle', { 둘레: 6 }); await 때('팀장 승인 네모에서'); await g.토큰.단추(둠.u, 'Trigger Event'); const 끝 = await g.끝본(둠.e1); await 때('정비팀에 넘김까지'); await g.강조(끝);
  },
  ta0705: async (g, 때, 둠) => { await 때('알림을 보내러 간'); await g.강조({ 이름까지: 둠.y }); await 때('팀장의 답을'); await g.강조({ 이름까지: 둠.e1 }); },

  // ── 8. 처음 듣는 일을 그림 한 장으로 옮겼다
  ta0801: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('반려하면 생산관리자에게'); await g.강조(둠.v); await 때('일하는 사람에게'); g.강조끄기(); await 때('길마다 한 번씩'); await g.강조({ 줄들: [둠.e1, 둠.e2, 둠.y].map(i => ({ 이름까지: i })) }); },
  ta0802: async (g, 때) => { await 때('방금 받아 둔'); await g.층.사진('폴더_정기정비', { 녹임: 200 }); await g.강조(프(...폴더줄)); },
};
const 이름표 = { s: '정비할 때가 됐다는 알림', t: '정비 계획 제안', u: '설비보전팀장 승인', g: '승인?', w: '정비 요청 등록 · 생산팀 알림', v: '생산관리자에게 알림', j: '반려 보고', n: '생산관리자에게 지연 알림', e1: '정비팀에 넘김', e2: '반려 종결', y: '알림 보냄' };
const 합친 = ['생산 계획표 보기', '정비할 사람이 있는지 알아보기', '부품이 있는지 알아보기', '→ 같은 쪽이 이어서 하면 네모 하나로'], 가리기 = ['그 길을 따라가면 누구에게 알리는지, 그림만 보고 알 수 있나?', '· 적을 내용만 늘었다 → 그림은 그대로 둔다', '· 안 보이는 사람에게 할 말이 따로 있다 → 네모를 하나 그려 넣는다'];
const 두알림 = ['시계 밑: 생산관리자에게 지연 알림 — 팀장이 아직 답을 안 주셨다', '새로 그린 것: 생산관리자에게 알림 — 이번에는 안 세우기로 하셨다'];
const 띠누르기 = async (g, L) => { await g.손.p.mouse.dblclick(L.x + 14, L.y + L.h / 2); await g.쉼(300); await g.판.이름칸(); };
const 목록칸 = async (g, 글) => { const b = await (await g.판.목록줄(글)).boundingBox(); return { x: b.x, y: b.y, w: b.width, h: b.height }; };
const 빈길 = async (g, 둠) => { const r = await g.판.자리(둠.g); return { x: r.x + r.w + 14, y: r.y - 14, w: 200, h: r.h + 28 }; };      // 마름모 오른쪽, 승인한 길이 들어갈 빈자리
const 이름줄 = async (g, id) => { const r = await g.판.자리(id); return { x: r.x + 20, y: r.y + r.h / 2, w: r.w - 40, h: 16 }; };      // 네모 이름의 둘째 줄
// 사진 속 자리(프레임 px) — 사진_10_04.py가 놓은 자리다
const 메모 = { 물1: [910, 103, 291, 46], 물2: [910, 195, 337, 46], 물3: [910, 287, 337, 46], 물4: [910, 379, 497, 46], 물5: [910, 471, 371, 46], 답1: [946, 149, 844, 46], 답2: [946, 287, 633, 46], 에이전트: [946, 425, 429, 46], 팀장: [946, 471, 624, 46], 시스템: [946, 517, 900, 46], 늦으면: [946, 563, 583, 46], 답4: [946, 701, 592, 46], 답5: [946, 839, 641, 46], 넘김: [956, 885, 216, 46], 반려종결: [1200, 885, 152, 46], 셋: [910, 379, 943, 230], 알림에적을것: [909, 882, 455, 41] };
const 폴더줄 = [452, 408, 752, 36], 폴더이름 = [476, 410, 132, 32], 나란히줄 = [1108, 408, 750, 36], 즐겨찾기 = [70, 110, 176, 30];
