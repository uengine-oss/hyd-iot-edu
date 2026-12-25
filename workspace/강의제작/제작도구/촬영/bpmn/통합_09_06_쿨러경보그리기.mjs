// 9회차 실습 3 「bpmn.io에서 쿨러 경보 그리기」의 조작. 쓰는 법은 촬영도구/구간.mjs 머리말, 큐 파일은 `node 촬영도구/큐만들기.mjs 통합_09_06_쿨러경보그리기`로 만든다.
// 사진은 사진_09_06.py가 찍는다(메모장 · 교재 33장과 나란히 · 다운로드 폴더 · 토큰 페이지 창). 그린 파일 쿨러경보.bpmn은 8절 준비에서 받은파일/에 받고, 뒤 편(09_07 · 09_08)과 학생에게 줄 완성본, 포털에 넣어 돌리는 그림이 이 파일을 쓴다.
import { 선길 } from './촬영도구/선길.mjs';
export const 대본 = '09회차/대본/06_실습_쿨러경보그리기.md', 사진 = '통합_09_06';
export const 쉼 = { nc0207: '결과 뒤', nc0304: '결과 뒤', nc0502: '잇기', nc0508: '잇기', nc0511: '결과 뒤', nc0601: '결과 뒤', nc0804: '결과 뒤', nc0805: '결과 뒤', nc0806: '잇기' };
const 파일 = '쿨러경보.bpmn', 빈 = [1400, 760];      // 빈 = 큰 상자 아래, 자막 오른쪽의 빈 종이(CSS px)
const 프 = (x, y, w, h) => ({ 프레임: { x, y, w, h } });
const 메 = 이름 => 프(...메모[이름]);      // 메모장 사진 속 그 줄
const 아이콘 = 이름 => ({ css: `.djs-palette .entry[data-action="${이름}"]` }), 옆 = 이름 => ({ css: `.djs-context-pad .entry[data-action="${이름}"]` }), 옆모두 = { 모두: '.djs-context-pad .entry' }, 점 = 쪽 => ({ css: `.djs-resizer-${쪽} .djs-resizer-visual` });
const 토큰단추 = (id, 제목) => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-context-pad[title="${제목}"]` }), 토큰수 = id => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-token-count` });
const 띠 = L => ({ x: L.x + 5, y: L.y + 5, w: 22, h: L.h - 10 }), 줄안 = L => ({ x: L.x + 34, y: L.y + 8, w: L.w - 42, h: L.h - 16 });      // 레인의 이름 칸 · 레인 안쪽
const 크게 = { 배: 4, x: 1060, y: 84 };      // 확대 창을 두는 자리: 맨 윗줄 오른쪽(이 편 내내 비어 있다)
const 빗금 = async (g, id) => { const r = await g.판.자리(id); return { x: r.x - 26, y: r.y + r.h - 12, w: 104, h: 44 }; }, 왼위 = async (g, id) => { const r = await g.판.자리(id); return { x: r.x - 6, y: r.y - 6, w: 77, h: 34 }; };
const 길칠 = async (g, id, 옵) => g.강조({ 줄들: await 선길(g, id) }, 'band', 옵), 토큰길칠 = async (g, a, c, 옵) => 길칠(g, (await g.토큰.선(a, c)).id, 옵);      // 화살표는 지나는 길만 노랗게 칠한다(상자로 두르면 옆 네모까지 감싼다)
const 자막 = (g, 제목, 줄, 새줄 = null) => g.층.글상자(제목, 줄, { x: 560, y: 846, 크기: 25, 새줄 });
const 경우 = ['① 승인하면 → 냉각 명령 → 결과 보고 → 처리 완료', '② 반려하면 → 반려했다고 보고 → 반려 종결', '③ 10분이 지나면 → 생산관리자에게 알림 (승인은 계속 기다린다)', '④ 이미 있는 것끼리 잇기: 앞의 것 → 화살표 그림 → 이을 것', '⑤ 네모를 다른 줄로 옮기기 전에: 이름을 적고 꼭 엔터'];
const 볼것 = ['1. 빠진 작업이 있나?', '2. 길마다 끝 이벤트가 있나?', '3. 승인하지 않았는데 냉각 명령까지 가는 길이 있나?'];

// 페이지를 바꾸는 구간은 녹화 밖에서 열고, 앞 구간의 끝 화면을 사진으로 덮어 이어 보이게 한다
export const 준비 = {
  1: async g => { await g.판.처음열기(); await g.판.쿠키거절(); await g.층.사진('메모_빈'); },
  4: async g => { await g.판.빈곳(...빈); },
  8: async (g, 둠) => { 둠.받기 = await g.상자({ css: '[title="Download as BPMN 2.0 file"]' }); await g.판.내려받기(g.파일(파일)); await g.토큰.열기(); await g.층.끝화면(7); },
};

export const 큐 = {
  // ── 1. 그리기 전에 정해 둔 답을 꺼내 놓는다(메모장 사진 위에서)
  nc0101: async (g, 때) => {
    await 때('BPMN으로 그려 볼게요'); await g.층.글상자('이번 시간에 할 일', ['1. 쿨러 경보를 처리하는 순서 그리기'], { x: 1010, y: 420 });
    await 때('포털에 넣어서'); await g.층.글상자('이번 시간에 할 일', ['1. 쿨러 경보를 처리하는 순서 그리기', '    → 나중에 포털에 넣어 1호기 경보를 처리한다'], { x: 1010, y: 420, 새줄: 1 });
    await 때('파일로 꼭 받아'); await g.층.글상자('이번 시간에 할 일', ['1. 쿨러 경보를 처리하는 순서 그리기', '    → 나중에 포털에 넣어 1호기 경보를 처리한다', '2. 다 그리면 파일로 받아 두기'], { x: 1010, y: 420, 새줄: 2 });
  },
  nc0102: async (g, 때) => { await 때('그 그림은 잠깐'); await g.층.글상자끄기(); await 때('이렇게 메모장에'); await g.층.사진('메모_다섯줄', { 녹임: 200 }); await g.손.가기(1500, 660); },
  nc0103: async (g, 때) => { await 때('첫 번째, 무슨 일이'); await g.강조(메('하나'), 'band'); await 때('두 번째, 그때'); await g.강조(메('둘'), 'band'); },
  nc0104: async (g, 때) => { await 때('세 번째, 누가'); await g.강조(메('셋')); await 때('AI 에이전트가 원인을'); await g.강조(메('에이전트'), 'band'); await 때('운전원이 그걸 보고'); await g.강조(메('운전원'), 'band'); await 때('승인이 나면 시스템이'); await g.강조(메('시스템'), 'band'); await 때('10분이 지나도'); await g.강조(메('늦으면'), 'band'); },
  nc0105: async (g, 때) => { await 때('네 번째, 일을'); await g.강조(메('넷'), 'band'); await 때('입력과 출력은 이렇게'); await g.강조({ 줄들: [메('둘'), 메('넷')] }, 'band'); },
  nc0106: async (g, 때) => { await 때('다섯 번째, 언제'); await g.강조(메('다섯')); await 때('조치까지 했으면'); await g.강조(메('처리완료'), 'band'); await 때('반려했으면'); await g.강조(메('반려종결'), 'band'); await 때('온도를 다시 재는'); g.강조끄기(); },
  nc0107: async (g, 때) => { await 때('세 번째 줄을 보세요'); await g.강조(메('셋')); await 때('에이전트가 제안하면'); await g.강조(메('에이전트'), 'band'); await 때('운전원이 보고'); await g.강조(메('운전원'), 'band', { 함께: true }); await 때('시스템이 할 일이'); await g.강조(메('시스템'), 'band', { 함께: true }); },

  // ── 2. 줄부터 나눈다
  nc0201: async (g, 때, 둠) => { await 때('demo.bpmn.io를'); await g.층.사진끄기(); await 때('더하기를 눌러'); await g.판.아래단추('새로').click(); await g.손.진짜.waitForSelector('.djs-palette'); await 때('시작 이벤트가 하나'); 둠.s = (await g.판.도형들())[0]; await g.강조(둠.s); },
  nc0202: async (g, 때, 둠) => { await 때('가로로 긴 네모가'); await g.강조(아이콘('create.participant-expanded')); await 때('이걸 누르고'); await g.판.도구('상자'); await 때('종이 위로 가져오세요'); await g.손.가기(500, 250); await 때('한 번 누릅니다'); await g.손.p.mouse.click(500, 250); await g.쉼(400); 둠.P = await g.판.상자(); },
  nc0203: async (g, 때) => { await 때('이름을 적는 칸이'); await g.강조({ css: '.djs-direct-editing-parent' }, 'box', { 짚지않음: true }); await 때('‘내 쿨러 경보’라고'); await g.판.쓰기('내 쿨러 경보'); await 때('엔터를 쳐'); await g.판.엔터(); },
  nc0204: async (g, 때) => { await 때('파란 점들이'); await g.강조({ 줄들: ['nw', 'n', 'ne', 'w', 'e', 'sw', 's', 'se'].map(점) }, 'circle', { 둘레: 7 }); },
  nc0205: async (g, 때) => { await 때('오른쪽 아래에 있는 빼기를'); await g.강조({ css: '[title*="oom out" i]' }); await 때('오른쪽 아래 모서리에'); await g.강조(점('se'), 'circle', { 둘레: 7 }); await 때('잡고 끌어 주세요'); await g.판.점('se', 720, 220); },
  nc0206: async (g, 때, 둠) => { await 때('작은 그림들이'); await g.강조(옆모두, 'box', { 둘레: 7 }); await 때('가로로 세 칸이'); await g.강조(옆('lane-divide-three')); await 때('그림을 누르세요'); await g.판.옆(둠.P, '세줄로'); await 때('이 한 줄 한 줄이'); const L = await g.판.줄들(); await g.강조({ 줄들: L.map(줄안) }, 'box', { 둘레: 0 }); },
  nc0207: async (g, 때, 둠) => { await 때('맨 아랫줄은'); await g.강조(줄안((await g.판.줄들())[2]), 'box', { 둘레: 0 }); await 때('한가운데에 있는'); await g.강조(점('s'), 'circle', { 둘레: 7 }); await 때('잡고 아래로'); await g.판.점('s', 0, 130); 둠.L = await g.판.줄들(); await 때('맨 아랫줄만'); await g.강조(줄안(둠.L[2]), 'box', { 둘레: 0 }); },
  nc0208: async (g, 때, 둠) => { await 때('맨 윗줄 왼쪽 끝을'); await 띠누르기(g, 둠.L[0]); await 때('‘AI 에이전트’라고'); await g.판.쓰기('AI 에이전트'); await 때('엔터를 칩니다'); await g.판.엔터(); },
  nc0209: async (g, 때, 둠) => { await 때('가운데 줄 왼쪽 끝에는'); await 띠누르기(g, 둠.L[1]); await 때('‘담당자’'); await g.판.쓰기('담당자'); await g.판.엔터(); await 때('맨 아랫줄 왼쪽 끝에는'); await 띠누르기(g, 둠.L[2]); await 때('‘시스템’이라고'); await g.판.쓰기('시스템'); await g.판.엔터(); },
  nc0210: async (g, 때, 둠) => { await 때('줄 이름은 좀'); await g.강조(띠(둠.L[1])); await 때('사람이 하는 일은 다'); await g.강조(줄안(둠.L[1]), 'box', { 둘레: 0 }); },

  // ── 3. 시작과 끝을 먼저 놓는다
  nc0301: async (g, 때, 둠) => { const y = k => 둠.L[k].y + 둠.L[k].h / 2; await 때('첫 번째 줄'); await 자막(g, null, ['1. 시작 조건: 쿨러 성능 저하 경보가 울리면']); await 때('AI 에이전트예요'); await g.강조(띠(둠.L[0])); await 때('시작 이벤트를 맨 윗줄에'); await g.짚기(둠.s); await 때('오른쪽으로 조금'); await g.판.옮겨놓기(둠.s, 둠.L[0].x + 80, y(0)); },
  nc0302: async (g, 때, 둠) => { await g.층.글상자끄기(); await 때('두 번 누르고'); await g.판.두번(둠.s); await 때('‘쿨러 성능 저하 경보’라고'); await g.판.쓰기('쿨러 성능 저하 경보'); await 때('엔터를 칩니다'); await g.판.엔터(); },
  nc0303: async (g, 때, 둠) => { await 때('옆에서 스패너를'); await g.강조(옆('replace')); await 때('누르세요'); await g.판.스패너열기(둠.s); },
  nc0304: async (g, 때, 둠) => { await 때('Message start event를'); await g.강조(await 목록칸(g, 'Message start event')); await 때('고르세요'); await g.판.고르기('Message start event'); await 때('봉투가 하나'); const r = await g.판.자리(둠.s); await g.층.확대({ x: r.x - 34, y: r.y - 4, w: 104, h: 44 }, 크게); await g.강조({ 이름까지: 둠.s }); },
  nc0305: async (g, 때, 둠) => {
    const L = 둠.L; Object.assign(둠, { 위: L[2].y + 70, 아래: L[2].y + L[2].h - 70, 끝: L[0].x + L[0].w - 70 }); await g.층.확대끄기(); await 때('메모의 맨 마지막'); await 자막(g, null, ['5. 완료 조건: 결과를 보고했을 때', '    (처리 완료 · 반려 종결)']);
    await 때('테두리가 굵은'); await g.강조(아이콘('create.end-event')); await 때('동그라미를 누르세요'); await g.판.도구('끝'); await 때('오른쪽 끝 위쪽에'); 둠.e1 = await g.판.놓기('끝', 둠.끝, 둠.위, true); await 때('‘처리 완료’라고'); await g.판.쓰기('처리 완료'); await g.판.엔터();
  },
  nc0306: async (g, 때, 둠) => { await 때('굵은 동그라미를 한 번'); await g.판.도구('끝'); await 때('바로 아래에'); 둠.e2 = await g.판.놓기('끝', 둠.끝, 둠.아래, true); await 때('‘반려 종결’입니다'); await g.판.쓰기('반려 종결'); await g.판.엔터(); },
  nc0307: async (g, 때, 둠) => { await g.층.글상자끄기(); await 때('끝부터 놓고'); await g.강조({ 줄들: [{ 이름까지: 둠.e1 }, { 이름까지: 둠.e2 }] }); await 때('승인한 길은'); await g.강조({ 이름까지: 둠.e1 }); await 때('반려한 길은'); await g.강조({ 이름까지: 둠.e2 }); await 때('끝 이벤트를 두 개'); await g.강조({ 줄들: [{ 이름까지: 둠.e1 }, { 이름까지: 둠.e2 }] }); },
  nc0308: async (g, 때, 둠) => { await 때('봉투가 든 동그라미를'); await g.판.누르고(둠.s); await 때('네모를 누르세요'); 둠.t = await g.판.붙여(둠.s, '작업'); await 때('‘진단 · 조치 제안’이라고'); await g.판.쓰기('진단 · 조치 제안'); await 때('안 찍으셔도'); await g.판.엔터(); await 때('경보가 울린 원인을'); await g.강조(둠.t); },

  // ── 4. 나머지는 혼자 그려 본다
  nc0401: async (g, 때) => { await 때('세 가지 경우를'); await 자막(g, '운전원이 제안을 받아 보고 나서', []); },
  nc0402: async (g, 때, 둠) => { await 때('운전원이 승인했어요'); await 자막(g, '운전원이 제안을 받아 보고 나서', 경우.slice(0, 1), 0); await 때('‘처리 완료’로'); await g.강조({ 이름까지: 둠.e1 }); },
  nc0403: async (g, 때, 둠) => { await 때('운전원이 반려했어요'); await 자막(g, '운전원이 제안을 받아 보고 나서', 경우.slice(0, 2), 1); await 때('‘반려 종결’로'); await g.강조({ 이름까지: 둠.e2 }); },
  nc0404: async (g, 때) => { await 때('운전원에게 물어봤는데'); g.강조끄기(); await 때('10분이 지나도'); await 자막(g, '운전원이 제안을 받아 보고 나서', 경우.slice(0, 3), 2); },
  nc0405: async (g, 때, 둠) => {
    await 때('화살표가 출발할'); await g.판.누르고(둠.t); await 때('비스듬한 화살표를'); await g.강조(옆('connect')); await g.쉼(500); await g.판.옆누르기('잇기'); await 때('화살표가 닿을'); const 앞 = (await g.판.선들()).length; await g.판.이을곳(둠.e1);
    await 때('종이의 빈 데를'); await g.판.빈곳(...빈); await 때('컨트롤 제트를'); await g.판.되돌리기(); if ((await g.판.선들()).length !== 앞) throw Error('연습 화살표가 안 되돌아갔다'); await 자막(g, null, 경우.slice(0, 4), 3); await 때('네모를 다른 줄로'); await 자막(g, null, 경우, 4);
  },
  nc0406: async (g, 때) => { await 때('잠깐 멈추고'); await g.층.글상자('여기서 잠깐 멈추고 그려 보세요', 경우, { x: 760, y: 130, 크기: 27 }); await 때('같이 채워 보겠습니다'); await g.쉼(12200); },      // 말이 끝나고 10초 — 학생이 영상을 멈추는 자리

  // ── 5. 같이 그리며 맞춰 본다
  nc0501: async (g, 때, 둠) => { await g.층.글상자끄기(); await 때('‘진단 · 조치 제안’을 누르고'); await g.판.누르고(둠.t); await 때('네모를 하나 붙입니다'); 둠.u = await g.판.붙여(둠.t, '작업'); await 때('‘운전원 승인’이라고'); await g.판.쓰기('운전원 승인'); await 때('엔터를 쳐'); await g.판.엔터(); },
  nc0502: async (g, 때, 둠) => { await 때('사람이 하는 일이니까'); await g.강조(띠(둠.L[1])); await 때('이 네모를 잡아서'); await g.판.옮겨놓기(둠.u, (await g.판.자리(둠.t)).x + 190, 둠.L[1].y + 둠.L[1].h / 2); },
  nc0503: async (g, 때, 둠) => { await 때('화살표가 윗줄에서'); await 길칠(g, await g.판.선찾기(둠.t, 둠.u)); },
  nc0504: async (g, 때, 둠) => {
    await 때('마름모를 붙일게요'); 둠.g = await g.판.붙여(둠.u, '마름모'); await 때('마름모를 두 번'); await g.판.두번(둠.g); await 때('‘승인’이라고 쓴'); await g.판.쓰기('승인'); await 때('물음표를'); await g.판.쓰기('?'); await g.판.엔터(); await 때('오른쪽으로 좀 더'); await g.판.끌기(둠.g, 150, 0);
    await 때('알림을 보내는 길을'); const r = await g.판.자리(둠.u); await g.강조({ x: r.x - 6, y: 둠.L[2].y + 14, w: 240, h: 112 }, 'box', { 둘레: 0 });
  },
  nc0505: async (g, 때, 둠) => { await 때('네모를 누르세요'); 둠.j = await g.판.붙여(둠.g, '작업'); await 때('‘반려 보고’라고'); await g.판.쓰기('반려 보고'); await 때('엔터를 칩니다'); await g.판.엔터(); await 때('시스템 줄로 내려서'); await g.판.옮겨놓기(둠.j, (await g.판.자리(둠.g)).x + 210, 둠.아래); },
  nc0506: async (g, 때, 둠) => { await 때('반려할지 정한 건'); await g.강조(둠.u); await 때('반려 보고는 왜'); await g.강조(둠.j); await 때('시스템이 하거든요'); await g.강조(띠(둠.L[2])); await 때('이쪽 네모에는'); await g.강조(둠.j); },
  nc0507: async (g, 때, 둠) => { await 때('비스듬한 화살표를'); await g.판.옆(둠.j, '잇기'); await 때('반려 종결 동그라미를'); const 새 = await g.판.이을곳(둠.e2); await 때('두 기호 사이에'); await 길칠(g, 새); },
  nc0508: async (g, 때, 둠) => { 둠.gj = await g.판.선찾기(둠.g, 둠.j); await 때('반려 보고로 내려가는'); await g.판.선누르고(둠.gj, .6); await 때('스패너를 눌러서'); await g.강조(옆('replace')); await g.판.스패너열기(둠.gj); g.강조끄기(); await 때('Default flow를'); await g.판.고르기('Default flow'); await 때('짧은 빗금이'); await g.층.확대(await 빗금(g, 둠.g), 크게); await g.짚기({ ...await 빗금(g, 둠.g), w: 50 }); },
  nc0509: async (g, 때, 둠) => { const r = await g.판.자리(둠.g); await g.판.빈곳(...빈); await 때('어느 쪽에 그었는지'); await g.강조({ x: r.x + r.w / 2 - 12, y: r.y + r.h, w: 24, h: 18 }); await 때('반려 보고 쪽을'); await g.강조(둠.j); },
  nc0510: async (g, 때, 둠) => { await g.층.확대끄기(); await 때('다시 마름모를'); await g.판.누르고(둠.g); await 때('네모를 하나 더'); 둠.c = await g.판.붙여(둠.g, '작업'); await 때('‘냉각 명령’이라고'); await g.판.쓰기('냉각 명령'); await 때('엔터를 치세요'); await g.판.엔터(); await 때('시스템 줄로 내려서'); await g.판.옮겨놓기(둠.c, (await g.판.자리(둠.g)).x + 210, 둠.위); },
  nc0511: async (g, 때, 둠) => {
    const r = await g.판.자리(둠.g), c = await g.판.자리(둠.c), x = r.x + r.w / 2, 가 = c.y + c.h / 2; 둠.gc = await g.판.선찾기(둠.g, 둠.c); await 때('한 줄로 겹쳤죠'); await g.강조({ x: x - 9, y: r.y + r.h + 4, w: 18, h: 가 - r.y - r.h - 4 });
    await 때('바로 왼쪽에 있는'); await g.강조({ x: x + 6, y: 가 - 8, w: c.x - x - 10, h: 16 }); await 때('한 번 누르세요'); await g.판.선누르기점(c.x - 24, 가); if (!await g.판.떠있나(둠.gc)) throw Error('가로선을 눌렀는데 냉각 명령으로 가는 화살표가 안 골라졌다'); await 때('겹쳐 있는 세로선을'); await g.판.잡아끌기({ x, y: (r.y + r.h + 가) / 2 }, c.x + c.w / 2 - x, 0);
    await 때('한쪽은 오른쪽으로'); await 길칠(g, 둠.gc); await 때('한쪽은 아래로'); await 길칠(g, 둠.gj); await 때('이제 빗금도'); await g.강조({ x: x - 12, y: r.y + r.h, w: 24, h: 18 });
  },
  nc0512: async (g, 때, 둠) => { await 때('화살표를 두 번'); const r = await g.판.선가운데(둠.gc, .3); await g.손.p.mouse.dblclick(r.x, r.y); await 때('‘승인’이라고'); await g.판.쓰기('승인'); await g.판.엔터(); },
  nc0513: async (g, 때, 둠) => { await 때('냉각 명령을 누르고'); await g.판.누르고(둠.c); await 때('네모를 하나 붙여서'); 둠.r = await g.판.붙여(둠.c, '작업'); await 때('‘결과 보고’라고'); await g.판.쓰기('결과 보고'); await g.판.엔터(); await 때('나온 화살표를'); await g.판.옆(둠.r, '잇기'); await 때('처리 완료를 눌러서'); await g.판.이을곳(둠.e1); },
  nc0514: async (g, 때, 둠) => { await 때('테두리가 두 줄인'); await g.강조(아이콘('create.intermediate-event')); await 때('동그라미를 누르세요'); await g.판.도구('두줄동그라미'); await 때('아래쪽 테두리에'); const r = await g.판.자리(둠.u); 둠.b = await g.판.놓기('두줄동그라미', r.x + r.w * .4, r.y + r.h, true); await 때('‘10분’이라고'); await g.판.쓰기('10분'); await g.판.엔터(); },
  nc0515: async (g, 때, 둠) => {
    await 때('스패너를 누르고'); await g.판.스패너열기(둠.b); await 때('timer라고'); await g.판.찾기칸('timer'); await 때('두 가지가 나오죠'); await g.강조({ 줄들: [await 목록칸(g, 'Timer boundary event'), await 목록칸(g, 'Timer boundary event (non-interrupting)')] }, 'box', { 둘레: 0 }); await 때('뒤에 non-interrupting이'); await g.강조(await 목록칸(g, 'Timer boundary event (non-interrupting)'), 'box', { 둘레: 0 }); await 때('점선 시계를 고릅니다'); await g.판.고르기('Timer boundary event (non-interrupting)');
    await 때('‘10분’이라는 글자는'); await g.짚기(await g.판.글자('10분')); await 때('오른쪽으로 조금'); await g.판.글자옮기기('10분', 36, -12);
  },
  nc0516: async (g, 때, 둠) => { await 때('시계를 한 번'); await g.판.누르고(둠.b); await 때('네모를 누릅니다'); 둠.n = await g.판.붙여(둠.b, '작업'); await 때('‘생산관리자에게 알림’이라고'); await g.판.쓰기('생산관리자에게 알림'); await 때('엔터를 쳐'); await g.판.엔터(); await 때('네모를 시스템 줄로'); await g.판.옮겨놓기(둠.n, (await g.판.자리(둠.u)).x + 50, 둠.위); },
  nc0517: async (g, 때, 둠) => { await 때('굵은 동그라미를'); 둠.y = await g.판.붙여(둠.n, '끝'); await 때('‘알림 보냄’이라고'); await g.판.쓰기('알림 보냄'); await g.판.엔터(); await 때('세 가지 경우에'); await g.강조({ 줄들: [둠.e1, 둠.e2, 둠.y].map(i => ({ 이름까지: i })) }); },

  // ── 6. 사람이 하는 일과 시스템이 하는 일을 표시한다
  nc0601: async (g, 때, 둠) => { await 때('운전원 승인을 누르세요'); await g.판.누르고(둠.u); await 때('스패너를 누르고'); await g.판.스패너열기(둠.u); await 때('User task를'); await g.판.고르기('User task'); await 때('왼쪽 위에 사람'); await g.층.확대(await 왼위(g, 둠.u), { ...크게, 배: 5.4 }); await g.강조(둠.u); },
  nc0602: async (g, 때, 둠) => { await g.층.확대끄기(); await 때('냉각 명령을 누르고'); await g.판.누르고(둠.c); await 때('스패너에서'); await g.판.스패너열기(둠.c); await 때('Service task를'); await g.판.고르기('Service task'); await 때('작은 톱니바퀴가'); await g.층.확대(await 왼위(g, 둠.c), { ...크게, 배: 5.4 }); await g.강조(둠.c); },
  nc0603: async (g, 때, 둠) => { await g.층.확대끄기(); const 바꾸기 = async k => { await g.판.누르고(k); await g.판.스패너(k, 'Service task'); }; await 바꾸기(둠.r); await 때('반려 보고'); await 바꾸기(둠.j); await 때('생산관리자에게 알림도'); await 바꾸기(둠.n); await 때('모두 네 개'); await g.강조({ 줄들: [둠.n, 둠.r, 둠.j, 둠.c] }); },
  nc0604: async (g, 때, 둠) => { await g.판.빈곳(...빈); await 때('‘진단 · 조치 제안’은'); await g.강조(둠.t); await 때('왼쪽에 적힌 레인'); await g.강조(띠(둠.L[0])); },

  // ── 7. 이론 그림과 맞춰 본다
  nc0701: async (g, 때) => { await 때('교재 33장에'); await g.층.사진('교재_33장', { 녹임: 200 }); await 때('지금 그리신 그림'); await g.층.사진('나란히_33장', { 녹임: 200 }); },
  nc0702: async (g, 때, 둠) => { await 때('교재에는 반려한 쪽'); await 둘다(g, 둠, ['j']); await 때('세 가지만 같이'); g.강조끄기(); await 볼상자(g, 0, 0); },
  nc0703: async (g, 때, 둠) => { await 때('빠진 작업이'); await 볼상자(g, 1, 0); await 때('진단과 조치를'); await 둘다(g, 둠, ['t']); await 때('운전원 승인 하나가'); await 둘다(g, 둠, ['u']); await 때('냉각 명령, 결과 보고'); await 둘다(g, 둠, ['c', 'r']); await 때('반려 보고, 생산관리자'); await 둘다(g, 둠, ['j', 'n']); await 때('모두 네모 여섯'); await 둘다(g, 둠, ['t', 'u', 'c', 'r', 'j', 'n']); },
  nc0704: async (g, 때, 둠) => { await 볼상자(g, 2, 1); await 때('승인한 길 끝에는'); await 둘다(g, 둠, ['e1']); await 때('반려한 길 끝에는'); await 둘다(g, 둠, ['e2']); await 때('알림 보냄까지'); await 둘다(g, 둠, ['y']); await 때('모두 세 개입니다'); await 둘다(g, 둠, ['e1', 'e2', 'y']); },
  nc0705: async (g, 때, 둠) => {
    g.강조끄기(); await g.층.사진끄기(); await 자막(g, '어디가 같아야 하나', 볼것, 2); await 때('냉각 명령에서 화살표를'); await g.강조(둠.c); await 때('‘승인’이라고 적힌'); await 길칠(g, 둠.gc); await 때('마름모가 나오고'); await g.강조(둠.g); await 때('그 앞에 운전원 승인이'); await g.강조(둠.u);
    await 때('냉각 명령으로 들어오는'); await g.강조(둠.c);
  },
  nc0706: async (g, 때, 둠) => { await g.층.글상자끄기(); await 때('온도를 다시 재는'); await 길칠(g, await g.판.선찾기(둠.c, 둠.r)); await 때('나중에 넣을 거니까'); g.강조끄기(); },
  nc0707: null,

  // ── 8. 세 가지 경우로 움직여 보고 저장한다
  nc0801: async (g, 때, 둠) => { const b = 둠.받기; await 때('내려받기 화살표를'); await g.강조(b, 'box', { 둘레: 7 }); await g.쉼(500); await g.손.p.mouse.click(b.x + b.w / 2, b.y + b.h / 2); await 때('다운로드 폴더에서'); await g.층.사진('폴더_diagram', { 녹임: 200 }); await g.강조(프(...폴더줄)); await 때('‘쿨러경보’로'); await g.층.사진('폴더_쿨러경보'); await g.강조(프(...폴더줄)); },
  nc0802: async (g, 때, 둠) => {
    await g.층.사진('토큰_즐겨찾기'); await g.강조(프(...즐겨찾기)); await 때('즐겨찾기에서 열고'); await g.층.사진('토큰_화면'); await 때('쿨러경보 파일을'); await g.층.사진('나란히_앞', { 녹임: 200 }); await g.손.가기((나란히줄[0] + 90) / g.층.배, (나란히줄[1] + 20) / g.층.배); await g.손.가기(480 / g.층.배, 560 / g.층.배, { ms: 1100 }); await g.토큰.놓기(g.파일(파일)); await g.층.사진('나란히_뒤');
    await 때('그림이 크면'); await g.층.사진끄기(); for (const [k, 글] of Object.entries(이름표)) 둠[k] = await g.토큰.찾기(글); 둠.b = await g.토큰.시계(); await g.강조({ css: '.bts-toggle-mode' }); await 때('종이의 빈 데를'); await g.토큰.내리기(60, 700, 740); await 때('Token Simulation을'); await g.토큰.켜고끄기(); await 때('마우스를 올려서'); await g.토큰.올리기(둠.u); await 때('일시정지 단추를'); await g.토큰.단추(둠.u, 'Add pause point', { 올림: false });
  },
  nc0803: async (g, 때, 둠) => { await 때('‘승인’이라고 적힌'); await g.토큰.길(둠.g, 둠.c); await 토큰길칠(g, 둠.g, 둠.c); await 때('시작 이벤트에 붙은'); await g.강조(토큰단추(둠.s, 'Trigger Event')); await 때('재생을 누릅니다'); await g.토큰.단추(둠.s, 'Trigger Event'); g.강조끄기(); await g.토큰.멈춤(둠.u); await 때('운전원 승인까지 와서'); await g.강조(둠.u); },
  nc0804: async (g, 때, 둠) => { await 때('네모 왼쪽 위에'); await g.강조(토큰단추(둠.u, 'Trigger Event')); await 때('재생 단추를 누르세요'); await g.토큰.단추(둠.u, 'Trigger Event'); g.강조끄기(); const 끝 = await g.끝본(둠.e1); await 때('처리 완료에 Finished가'); await g.강조(끝); },
  nc0805: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('단추를 한 번 눌러서'); await g.토큰.길(둠.g, 둠.j); await 때('시작 이벤트에서 다시'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('재생을 눌러 보세요'); await g.토큰.단추(둠.u, 'Trigger Event'); const 끝 = await g.끝본(둠.e2); await 때('반려 종결까지'); await g.강조(끝); },
  nc0806: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('한 번 더 출발할게요'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('와서 기다리고'); await g.강조(둠.u); await 때('시계 바로 왼쪽 위에'); await g.강조(토큰단추(둠.b, 'Trigger Event')); await 때('단추를 누르세요'); await g.토큰.단추(둠.b, 'Trigger Event', { 올림: false }); await 때('알림 보냄에서'); await g.짚기(둠.y); },
  nc0807: async (g, 때, 둠) => { await 때('하나 그대로 남아'); await g.강조(토큰수(둠.u), 'circle', { 둘레: 6 }); await 때('마름모를 승인한'); await g.토큰.길(둠.g, 둠.c); await 때('운전원 승인에서 재생을'); await g.토큰.단추(둠.u, 'Trigger Event'); const 끝 = await g.끝본(둠.e1); await 때('처리 완료까지'); await g.강조(끝); },

  // ── 9. 포털에 넣을 그림이 준비됐다
  nc0901: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('운전원이 승인하면'); await g.강조({ 묶음: [둠.c, { 이름까지: 둠.e1 }] }); await 때('반려하면 명령이'); await g.강조({ 묶음: [둠.j, { 이름까지: 둠.e2 }] }); await 때('답이 늦어지면'); await g.강조({ 묶음: [둠.n, { 이름까지: 둠.y }] }); await 때('승인을 계속'); await g.강조(둠.u); await 때('처음에 메모장에'); g.강조끄기(); },
  nc0902: async (g, 때) => { await 때('이번에 받아 둔'); await g.층.사진('폴더_쿨러경보', { 녹임: 200 }); await g.강조(프(...폴더줄)); },
};
const 이름표 = { s: '쿨러 성능 저하 경보', t: '진단 · 조치 제안', u: '운전원 승인', g: '승인?', c: '냉각 명령', r: '결과 보고', j: '반려 보고', n: '생산관리자에게 알림', e1: '처리 완료', e2: '반려 종결', y: '알림 보냄' };
const 띠누르기 = async (g, L) => { await g.손.p.mouse.dblclick(L.x + 14, L.y + L.h / 2); await g.쉼(300); await g.판.이름칸(); };
const 목록칸 = async (g, 글) => { const b = await (await g.판.목록줄(글)).boundingBox(); return { x: b.x, y: b.y, w: b.width, h: b.height }; };
const 볼상자 = (g, n, 새줄) => g.층.글상자('어디가 같아야 하나', 볼것.slice(0, n), { x: 1186, y: 220, 크기: 26, 새줄 });
// 나란히_33장 사진 속 자리: 교재는 33장 그림에서 잰 값, 내 그림은 사진 밑에 살아 있는 그림에서 바로 잰다. 오림 · 놓은 자리는 사진_09_06.py와 같은 값이다
const 두그림 = { 교재: [80, 250, 1130 / 1760, 24, 24], 내것: [120, 66, 1130 / 1680, 24, 536] }, 옮김 = ([x0, y0, s, x, y], b) => 프(x + (b[0] - x0) * s, y + (b[1] - y0) * s, b[2] * s, b[3] * s);
const 둘다 = async (g, 둠, L) => { const 줄들 = []; for (const k of L) { const b = await g.상자(k.length > 1 || k === 'y' ? { 이름까지: 둠[k] } : 둠[k]), 배 = g.층.배; 줄들.push(옮김(두그림.교재, 교재[k]), 옮김(두그림.내것, [b.x * 배, b.y * 배, b.w * 배, b.h * 배])); } await g.강조({ 줄들 }, 'box', { 둘레: 3 }); };
// 사진 속 자리(프레임 px) — 사진_09_06.py가 놓은 자리다
const 메모 = { 하나: [911, 103, 705, 48], 둘: [911, 199, 662, 48], 셋: [911, 295, 962, 240], 에이전트: [950, 343, 477, 48], 운전원: [950, 391, 553, 48], 시스템: [950, 439, 853, 48], 늦으면: [950, 487, 923, 48], 넷: [911, 583, 484, 48], 다섯: [911, 679, 535, 96], 처리완료: [960, 727, 160, 48], 반려종결: [1150, 727, 165, 48] };
const 폴더줄 = [452, 408, 752, 36], 나란히줄 = [1108, 408, 750, 36], 즐겨찾기 = [70, 110, 176, 30], 교재 = { t: [529, 285, 303, 114], u: [529, 466, 303, 114], n: [360, 684, 379, 114], c: [1047, 643, 292, 114], r: [1379, 643, 266, 114], j: [1047, 811, 292, 113], e1: [1652, 664, 142, 160], e2: [1652, 832, 142, 152], y: [512, 822, 232, 78] };
