// 9회차 실습 1 「bpmn.io에서 휴학 신청을 그리고 움직여 보기」의 조작. 쓰는 법은 촬영도구/구간.mjs 머리말, 큐 파일은 `node 촬영도구/큐만들기.mjs 통합_09_04_휴학신청그리기`로 만든다.
// 사진은 사진_09_04.py가 찍는다(크롬 창 · 다운로드 폴더). 그린 파일 휴학신청.bpmn은 4절에서 받은파일/에 받고, 뒤 편(09_05)과 학생에게 줄 완성본이 이 파일을 쓴다.
export const 대본 = '09회차/대본/04_실습_휴학신청그리기.md', 사진 = '통합_09_04', 화면 = '크게';
export const 쉼 = { na0109: '결과 뒤', na0113: '결과 뒤', na0201: '결과 뒤', na0304: '결과 뒤', na0315: '결과 뒤', na0402: '결과 뒤', na0505: '결과 뒤', na0510: '잇기', na0604: '결과 뒤' };
const 주소칸 = { x: 700, y: 79 }, 파일 = '휴학신청.bpmn';      // 크롬 창 사진의 주소창(프레임 px)
const 프 = (x, y, w, h) => ({ 프레임: { x, y, w, h } });
const 아이콘 = 이름 => ({ css: `.djs-palette .entry[data-action="${이름}"]` }), 옆 = 이름 => ({ css: `.djs-context-pad .entry[data-action="${이름}"]` });
const 아래 = { 폴더: '[title="open BPMN diagram from local file system"]', 새로: '[title="create new BPMN diagram"]', 받기: '[title="Download as BPMN 2.0 file"]', 이미지: '[title="Download as SVG image"]' };
const 토큰단추 = (id, 제목) => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-context-pad[title="${제목}"]` }), 토큰수 = id => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-token-count` });

// 페이지를 바꾸는 구간은 녹화 밖에서 열고, 앞 구간의 끝 화면을 사진으로 덮어 이어 보이게 한다
export const 준비 = {
  1: async g => { await g.판.처음열기(); await g.층.사진('크롬_새탭'); },
  5: async g => { await g.토큰.열기(); await g.층.끝화면(4); },
  7: async g => { await g.판.열기(); await g.판.쿠키걷기(); await g.판.새그림(); await g.판.파일열기(g.파일(파일)); await g.판.종이옮기기(60, 40); await g.층.끝화면(6); },
};

export const 큐 = {
  // ── 1. bpmn.io를 열고 가장 짧은 그림을 그린다
  na0101: async (g, 때) => {
    await 때('학과에서 승인해 줬을 때만'); await g.층.글상자('이번 시간에 할 일', ['1. 승인했을 때만 먼저 그리기'], { x: 640, y: 520 });
    await 때('학과에서 반려하면'); await g.층.글상자('이번 시간에 할 일', ['1. 승인했을 때만 먼저 그리기', '2. 반려했을 때 갈 길 더하기'], { x: 640, y: 520, 새줄: 1 });
    await 때('그 위에서 토큰을'); await g.층.글상자('이번 시간에 할 일', ['1. 승인했을 때만 먼저 그리기', '2. 반려했을 때 갈 길 더하기', '3. 그림 위에서 토큰 움직여 보기'], { x: 640, y: 520, 새줄: 2 });
  },
  na0102: async (g, 때) => {
    await g.층.글상자끄기(); await 때('주소창에'); await g.손.가기(주소칸.x / g.층.배, 주소칸.y / g.층.배); await 때('demo.bpmn.io라고'); await g.층.사진('크롬_주소'); await g.강조(프(192, 64, 128, 32), 'box', { 짚지않음: true });
    await 때('엔터를 치면'); await g.층.사진('크롬_첫화면'); await 때('무료고'); await g.강조끄기(); await g.쉼(900); await g.층.사진끄기();
  },
  na0103: async (g, 때) => { await 때('쿠키를 써도'); await g.손.가기(200, 560); await 때('검은색 단추 세 개'); await g.강조({ css: 'button:has-text("Reject Non-Essential")' }); await 때('눌러 주세요'); await g.판.쿠키거절(); },
  na0104: async (g, 때) => { const 글 = 이름 => ({ css: `text="${이름}"` }); await 때('초록색으로 Open'); await g.강조(글('Open'), 'box'); await 때('create가 보이시죠'); await g.강조(글('create'), 'box', { 함께: true }); await 때('그려 둔 파일을'); await g.강조(글('Open'), 'box'); await 때('새로 그릴 때는'); await g.강조(글('create'), 'box'); await 때('우리는 create를'); await g.판.새그림(); },
  na0105: async (g, 때, 둠) => { 둠.s = (await g.판.도형들())[0]; await 때('왼쪽 위에 벌써'); await g.강조({ 이름까지: 둠.s }); },
  na0106: async (g, 때) => { const 줄 = { css: '.djs-palette' }; await 때('작은 그림들이'); await g.강조(줄, 'box', { 짚지않음: true }); const b = await g.상자(줄); await g.손.가기(b.x + b.w + 14, b.y + 40, { 강조: true }); await g.손.가기(b.x + b.w + 14, b.y + b.h - 20, { 강조: true, ms: 1500 }); await 때('동그라미도 있고'); await g.강조(아이콘('create.start-event')); await 때('마름모도 있고'); await g.강조(아이콘('create.exclusive-gateway')); await 때('모서리가 둥근 네모도'); await g.강조(아이콘('create.task')); await 때('나머지는 뭔지'); g.강조끄기(); },
  na0107: async (g, 때, 둠) => { await 때('종이 위에 있는'); await g.짚기(둠.s); await 때('두 번 눌러 보세요'); await g.판.두번(둠.s); await g.판.이름칸(); await 때('‘휴학 신청서 들어옴’이라고'); await g.판.쓰기('휴학 신청서 들어옴'); await 때('엔터를 쳐 주세요'); await g.판.엔터(); await 때('위쪽에 띠가'); await g.강조({ x: 474, y: 10, w: 330, h: 42 }, 'box', { 둘레: 0 }); await 때('그냥 두시면'); g.강조끄기(); },
  na0108: async (g, 때, 둠) => { await 때('한 번만 눌러'); await g.판.누르고(둠.s); await 때('작은 그림들이 몇 개'); await g.강조({ 모두: '.djs-context-pad .entry' }, 'box', { 둘레: 7 }); },
  na0109: async (g, 때, 둠) => { await 때('둥근 네모를'); await g.강조(옆('append.append-task')); await 때('눌러 보세요'); 둠.a = await g.판.붙여(둠.s, '작업'); await 때('바로 ‘학과 승인’이라고'); await g.판.쓰기('학과 승인'); await 때('엔터를 치세요'); await g.판.엔터(); },
  na0110: async (g, 때, 둠) => { await 때('‘휴학 신청서 들어옴’은'); await g.강조({ 이름까지: 둠.s }); await 때('왜 네모로 그렸을까요'); await g.강조(둠.a); await 때('그래서 네모로'); g.강조끄기(); },
  na0111: async (g, 때, 둠) => { await 때('따로 안 눌러도'); await g.강조({ 모두: '.djs-context-pad .entry' }, 'box', { 둘레: 7 }); await 때('네모를 누르세요'); 둠.h = await g.판.붙여(둠.a, '작업'); await 때('‘휴학 처리’라고'); await g.판.쓰기('휴학 처리'); await 때('엔터를 칠게요'); await g.판.엔터(); },
  na0112: async (g, 때, 둠) => { await 때('이번에는 끝 이벤트를'); await g.강조(옆('append.end-event')); await 때('굵은 동그라미를 누릅니다'); 둠.e = await g.판.붙여(둠.h, '끝'); },
  na0113: async (g, 때) => { await 때('‘휴학 완료’라고'); await g.판.쓰기('휴학 완료'); await 때('엔터를 쳐 주세요'); await g.판.엔터(); },
  na0114: async (g, 때, 둠) => {
    await 때('빈 데를 한 번'); await g.판.빈곳(); await 때('휴학 신청서가 들어오면'); await g.강조({ 이름까지: 둠.s }); await 때('학과에서 승인하고'); await g.강조(둠.a); await 때('휴학 처리를 하면'); await g.강조(둠.h); await 때('휴학이 완료됩니다'); await g.강조({ 이름까지: 둠.e });
    await 때('시작 이벤트 하나에'); await g.강조({ 이름까지: 둠.s }); await 때('작업 두 개'); await g.강조({ 묶음: [둠.a, 둠.h] }, 'box', { 함께: true }); await 때('끝 이벤트 하나를'); await g.강조({ 이름까지: 둠.e }, 'box', { 함께: true });
  },

  // ── 2. 옮기고, 지우고, 되돌린다
  na0201: async (g, 때, 둠) => { await 때('‘휴학 처리’ 네모를'); await g.짚기(둠.h); await 때('아래로 쭉 끌어'); await g.판.끌기(둠.h, 0, 150); },
  na0202: async (g, 때, 둠) => { const 앞 = await g.판.선찾기(둠.a, 둠.h), 뒤 = await g.판.선찾기(둠.h, 둠.e); await g.판.빈곳(); await 때('화살표가 같이'); await g.강조({ 줄들: [await g.판.선상자(앞), await g.판.선상자(뒤)] }); },
  na0203: async (g, 때, 둠) => { await 때('‘휴학 완료’ 동그라미를'); await g.판.누르고(둠.e); await 때('휴지통이 보이시죠'); await g.강조(옆('delete')); await 때('눌러 보시면'); await g.판.옆누르기('지우기'); },
  na0204: async (g, 때, 둠) => {
    await 때('먼저 종이의 빈 데를'); await g.판.빈곳(900, 600); await 때('제트를 눌러 보세요'); await g.층.글상자(null, ['Ctrl + Z'], { x: 860, y: 900, 크기: 34 }); await g.판.되돌리기();
    await 때('맥을 쓰시면'); await g.층.글상자(null, ['Ctrl + Z    (맥은 command + Z)'], { x: 700, y: 900, 크기: 34 }); await 때('동그라미하고 화살표가'); await g.강조({ 이름까지: 둠.e }); await 때('한 번 더 누르면'); await g.판.되돌리기(); await 때('제자리로 돌아갑니다'); await g.층.글상자끄기(); await g.강조(둠.h);
  },
  na0205: async (g, 때) => {
    await 때('빈 데를 잡고'); await g.판.종이옮기기(120, 60, { x: 900, y: 600 }); await 때('마우스 휠을'); await g.손.가기(820, 420); await g.손.p.keyboard.down('Control'); await g.손.p.mouse.wheel(0, -240); await g.쉼(500); await g.손.p.mouse.wheel(0, 420); await g.손.p.keyboard.up('Control');
    await 때('더하기하고 빼기를'); await g.강조({ 줄들: [{ css: '[title*="oom in" i]' }, { css: '[title*="oom out" i]' }] }); await g.판.크기단추('키움'); await g.쉼(300); await g.판.크기단추('줄임'); await 때('과녁 모양을'); await g.강조({ css: '[title*="reset zoom" i]' }); await g.판.크기단추('과녁');
  },

  // ── 3. 반려되면 가는 길을 낸다
  na0301: async (g, 때, 둠) => { await 때('토큰이 지금 학과 승인에'); await g.강조(둠.a); await 때('휴학 처리를 하게 되네요'); await g.강조(둠.h); },
  na0302: async (g, 때, 둠) => { await 때('길이 둘로 갈라져야겠죠'); await g.강조(await g.판.선상자(await g.판.선찾기(둠.a, 둠.h)), 'box', { 둘레: 12 }); await 때('이렇게 두 길 가운데'); await g.강조(아이콘('create.exclusive-gateway')); },
  na0303: async (g, 때, 둠) => { await 때('자리가 좀 좁네요'); await g.강조(await g.판.선상자(await g.판.선찾기(둠.a, 둠.h)), 'box', { 둘레: 12 }); await 때('한꺼번에 오른쪽으로'); await g.강조({ 묶음: [둠.h, 둠.e] }); await 때('화살표 두 개가 양쪽으로'); await g.강조(아이콘('space-tool')); await 때('찾아서 누르세요'); await g.판.도구('벌리기'); },
  na0304: async (g, 때, 둠) => { const r = await g.판.자리(둠.h), x = r.x - 20, y = r.y + 160; await 때('사이로 가져가 보세요'); await g.손.가기(x, y); await 때('오른쪽으로 쭉 끌어'); await g.판.잡아끌기({ x, y }, 110, 0); await 때('가운데 자리가'); await g.강조(await g.판.선상자(await g.판.선찾기(둠.a, 둠.h)), 'box', { 둘레: 12 }); },
  na0305: async (g, 때) => { await 때('이 단추를 쓸 거예요'); await g.강조(아이콘('space-tool')); await 때('점선이 아직'); await g.손.가기(560, 330, { ms: 900 }); await g.손.가기(400, 260, { ms: 700 }); },
  na0306: async (g, 때, 둠) => { await 때('마름모를 누르세요'); await g.판.도구('마름모'); const c = await g.판.선가운데(await g.판.선찾기(둠.a, 둠.h)); await 때('마우스를 움직이면'); await g.손.가기(c.x, c.y); await 때('한 번 더 누릅니다'); 둠.g = await g.판.놓기('마름모', c.x, c.y, true); },
  na0307: async (g, 때, 둠) => { await 때('한 번 누르고'); await g.판.빈곳(); await 때('앞에도 화살표가'); await g.강조(await g.판.선상자(await g.판.선찾기(둠.a, 둠.g)), 'box', { 둘레: 12 }); await 때('뒤에도 화살표가'); await g.강조(await g.판.선상자(await g.판.선찾기(둠.g, 둠.h)), 'box', { 함께: true, 둘레: 12 }); },
  na0308: async (g, 때, 둠) => { await 때('마름모를 두 번 누르고'); await g.판.두번(둠.g); await g.판.이름칸(); await 때('‘승인’이라고 적은'); await g.판.쓰기('승인'); await 때('물음표를'); await g.판.쓰기('?'); await g.쉼(400); await g.판.엔터(); },
  na0309: async (g, 때, 둠) => { await 때('‘학과에서 승인했나요'); await g.강조({ 이름까지: 둠.g }, 'box', { 둘레: 7 }); await 때('앞에 있는 학과 승인에서'); await g.강조(둠.a); await 때('마름모에 와서는'); await g.강조({ 이름까지: 둠.g }, 'box', { 둘레: 7 }); },
  na0310: async (g, 때, 둠) => { await 때('마름모 옆에 나온'); if (!await g.판.떠있나(둠.g)) await g.판.누르고(둠.g); await g.강조(옆('append.append-task')); await 때('네모를 누르세요'); 둠.j = await g.판.붙여(둠.g, '작업'); },
  na0311: async (g, 때, 둠) => { await 때('‘반려 안내’라고'); await g.판.쓰기('반려 안내'); await 때('엔터를 칠게요'); await g.판.엔터(); await 때('학생에게 왜'); await g.강조(둠.j); },
  na0312: async (g, 때, 둠) => { await 때('굵은 동그라미를 누르고'); 둠.x = await g.판.붙여(둠.j, '끝'); await 때('‘반려 종결’이라고'); await g.판.쓰기('반려 종결'); await g.판.엔터(); },
  na0313: async (g, 때, 둠) => {
    const 위 = await g.판.선찾기(둠.g, 둠.h), 밑 = await g.판.선찾기(둠.g, 둠.j); await 때('화살표가 두 개'); await g.강조({ 줄들: [await g.판.선상자(위), await g.판.선상자(밑)] }, 'box', { 둘레: 12 });
    await 때('위쪽 화살표를 두 번'); const r = await g.판.선가운데(위, .5); await g.손.p.mouse.dblclick(r.x, r.y); await g.판.이름칸(); await 때('‘승인’이라고 적고'); await g.판.쓰기('승인'); await 때('엔터를 칩니다'); await g.판.엔터();
  },
  na0314: async (g, 때, 둠) => { 둠.gj = await g.판.선찾기(둠.g, 둠.j); await 때('아래로 내려가는 선을'); await g.판.선누르고(둠.gj, .6); await 때('스패너 모양이 나오죠'); await g.강조(옆('replace')); },
  na0315: async (g, 때, 둠) => {
    await 때('스패너를 누르면'); await g.판.스패너열기(둠.gj); await 때('이론에서 배운 기본'); const e = await g.판.목록줄('Default flow'), b = await e.boundingBox(); await g.강조({ x: b.x, y: b.y, w: b.width, h: b.height }); await 때('이걸 고르고'); await g.판.고르기('Default flow');
    await 때('화살표가 시작되는 자리에'); const r = await g.판.자리(둠.g); await g.층.확대({ x: r.x - 26, y: r.y + r.h - 14, w: 104, h: 62 }, { 배: 4, x: 1180, y: 560 });
  },
  na0316: async (g, 때, 둠) => { await g.층.확대끄기(); await g.판.빈곳(); await 때('위쪽 길로 가고'); await g.강조({ 묶음: [둠.h, 둠.e] }); await 때('빗금이 있는 아래쪽'); await g.강조(await g.판.선상자(둠.gj), 'box', { 둘레: 12 }); await 때('바로 학생에게'); await g.강조(둠.j); },
  na0317: async (g, 때, 둠) => { await 때('동그라미 두 개를'); await g.강조({ 줄들: [{ 이름까지: 둠.e }, { 이름까지: 둠.x }] }); await 때('위에는 휴학 완료'); await g.강조({ 이름까지: 둠.e }); await 때('아래에는 반려 종결'); await g.강조({ 이름까지: 둠.x }, 'box', { 함께: true }); },

  // ── 4. 파일로 저장하고 다시 연다
  na0401: null,
  na0402: async (g, 때) => { await 때('작은 그림이 네 개'); await g.강조({ 묶음: Object.values(아래).map(css => ({ css })) }, 'box', { 둘레: 8 }); await 때('왼쪽부터 폴더는'); await g.강조({ css: 아래.폴더 }, 'box', { 둘레: 7 }); await 때('더하기는 새로'); await g.강조({ css: 아래.새로 }, 'box', { 둘레: 7 }); await 때('화살표가 아래를'); await g.강조({ css: 아래.받기 }, 'box', { 둘레: 7 }); await 때('눌러 주세요'); await g.판.내려받기(g.파일(파일)); },
  na0403: async (g, 때) => { await 때('사진 모양도 하나'); await g.강조({ css: 아래.이미지 }, 'box', { 둘레: 7 }); await 때('방금 누른 내려받기'); await g.강조({ css: 아래.받기 }, 'box', { 둘레: 7 }); },
  na0404: async (g, 때) => { await 때('다운로드 폴더를'); await g.층.사진('폴더_diagram', { 녹임: 200 }); await 때('diagram.bpmn이라는 파일이'); await g.강조(프(...폴더줄), 'box'); },
  na0405: async (g, 때) => { await 때('마우스 오른쪽 단추로'); await g.강조(프(...폴더줄), 'box'); await g.층.글상자(null, ['파일을 마우스 오른쪽 단추로 누르기 → 이름 바꾸기'], { x: 620, y: 560 }); await 때('앞에 있는 diagram만'); await g.층.글상자끄기(); await g.강조(프(...폴더앞이름), 'underline', { 둘레: 0 }); await 때('뒤에 붙은 점하고'); await g.강조(프(...폴더끝), 'underline', { 둘레: 0 }); await 때('‘휴학신청’이라고'); await g.층.사진('폴더_휴학신청'); await g.강조(프(...폴더줄), 'box'); },
  na0406: async (g, 때) => { await g.층.사진('폴더_휴학신청'); await 때('bpmn.io로 돌아가서'); await g.층.사진끄기(); await 때('폴더 모양을 누르세요'); await g.강조({ css: 아래.폴더 }, 'box', { 둘레: 7 }); await 때('방금 이름을 바꾼'); await g.층.사진('열기'); await g.강조({ 프레임: { x: 611, y: 405, w: 128, h: 28 } }); await 때('골라서 엽니다'); await g.쉼(700); await g.판.파일열기(g.파일(파일)); await g.층.사진끄기(); },      // 학생에게 뜨는 파일 열기 창은 사진으로 보인다(<py> 사진_09_04.py 열기)
  na0407: async (g, 때, 둠) => { await 때('어떤 작업이 있고'); await g.강조({ 줄들: [둠.a, 둠.h, 둠.j] }); await 때('어디로 화살표가'); await g.강조({ 줄들: [await g.판.선상자(await g.판.선찾기(둠.a, 둠.g)), { 묶음: [await g.판.선상자(await g.판.선찾기(둠.g, 둠.h)), await g.판.글자('승인')] }] }, 'box', { 둘레: 9 }); await 때('bpmn.io가 그걸'); g.강조끄기(); },

  // ── 5. 그림 위에서 토큰을 움직여 본다
  na0501: null,
  na0502: async (g, 때) => { await 때('새 탭을 하나'); await g.층.사진('크롬_새탭'); await g.손.가기(주소칸.x / g.층.배, 주소칸.y / g.층.배); await 때('주소가 조금 기니까'); await g.층.사진('크롬_토큰주소'); await g.층.글상자('주소', ['bpmn-io.github.io/bpmn-js-token-simulation/modeler.html'], { x: 420, y: 420, 크기: 36 }); await 때('엔터를 쳐 주세요'); await g.쉼(900); await g.층.글상자끄기(); await g.층.사진('크롬_토큰화면'); },
  na0503: async (g, 때) => { await 때('주소창 옆에 있는 별을'); await g.강조(프(...별), 'box', { 둘레: 4 }); },
  na0504: async (g, 때) => {
    await 때('은행 현금 인출기에서'); await g.층.사진끄기(); await 때('브라우저 창을 조금'); await g.층.사진('나란히_앞', { 녹임: 200 }); await 때('휴학신청 파일을'); await g.강조(프(...나란히줄), 'box'); await 때('지금 그림이 있는 데로');
    await g.손.가기((나란히줄[0] + 90) / g.층.배, (나란히줄[1] + 20) / g.층.배); await g.손.가기(480 / g.층.배, 560 / g.층.배, { ms: 1100 }); await g.토큰.놓기(g.파일(파일)); await g.층.사진('나란히_뒤');
  },
  na0505: async (g, 때, 둠) => { await g.층.사진끄기(); for (const [k, 글] of [['s', '휴학 신청서 들어옴'], ['a', '학과 승인'], ['h', '휴학 처리'], ['e', '휴학 완료'], ['g', '승인?'], ['j', '반려 안내'], ['x', '반려 종결']]) 둠[k] = await g.토큰.찾기(글); await 때('Token Simulation이라고'); await g.강조({ css: '.bts-toggle-mode' }); await 때('눌러 보세요'); await g.토큰.켜고끄기(); },
  na0506: async (g, 때, 둠) => { await 때('옆으로 누운 세모'); await g.강조(토큰단추(둠.s, 'Trigger Event')); await 때('토큰이 학과 승인을'); await g.강조(둠.a); },
  na0507: async (g, 때, 둠) => { await 때('마우스를 올려 보세요'); await g.토큰.올리기(둠.a); await 때('일시정지 단추가'); await g.강조(토큰단추(둠.a, 'Add pause point'), 'box', { 짚지않음: true }); await 때('한 번 눌러 두면'); await g.토큰.단추(둠.a, 'Add pause point', { 올림: false }); g.강조끄기(); await 때('단추에 빗금이'); await g.강조(토큰단추(둠.a, 'Remove pause point'), 'box', { 짚지않음: true }); },
  na0508: async (g, 때, 둠) => { await 때('단추가 하나 붙어'); await g.강조(토큰단추(둠.g, 'Set Sequence Flow')); await 때('한 번씩 눌러 보시면'); await g.토큰.단추(둠.g, 'Set Sequence Flow'); await g.쉼(900); await g.토큰.단추(둠.g, 'Set Sequence Flow'); await 때('위쪽 화살표가 진해지게'); await g.토큰.길(둠.g, 둠.h); await g.강조({ 묶음: [await g.판.선상자((await g.토큰.선(둠.g, 둠.h)).id), await g.판.글자('승인')] }, 'box', { 둘레: 9 }); },
  na0509: async (g, 때, 둠) => { await 때('재생 단추를 누를게요'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.a); await 때('학과 승인에서 멈췄죠'); await g.강조(토큰수(둠.a), 'circle', { 둘레: 6 }); await 때('왼쪽 아래에 잠깐'); g.강조끄기(); await g.손.가기(330, 610); await 때('그림 위에 있는 토큰만'); await g.강조(토큰수(둠.a), 'circle', { 둘레: 6 }); },
  na0510: async (g, 때, 둠) => { await 때('재생 단추를 누르세요'); await g.토큰.단추(둠.a, 'Trigger Event'); },
  na0511: async (g, 때, 둠) => { const 끝 = await g.끝본(둠.e); await 때('Finished라고 떴고'); await g.강조(끝); await 때('토큰은 사라졌습니다'); await g.층.사진끄기(); },
  na0512: async (g, 때, 둠) => { await 때('단추를 한 번 눌러서'); await g.토큰.길(둠.g, 둠.j); await 때('재생 단추를 다시'); await g.토큰.단추(둠.s, 'Trigger Event'); },
  na0513: async (g, 때, 둠) => { await g.토큰.멈춤(둠.a); await 때('여기서 재생을 눌러'); await g.토큰.단추(둠.a, 'Trigger Event'); const 끝 = await g.끝본(둠.x); await 때('반려 종결에 Finished가'); await g.강조(끝); },
  na0514: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('첫 번째 신청서는'); await g.강조({ 묶음: [둠.h, 둠.e] }); await 때('두 번째 신청서는'); await g.강조({ 묶음: [둠.j, 둠.x] }); await 때('그림 한 장에'); g.강조끄기(); },

  // ── 6. 일부러 화살표를 하나 빼 본다
  na0601: null,
  na0602: async (g, 때, 둠) => { await 때('한 번 더 눌러 주세요'); await g.토큰.켜고끄기(); const 선 = await g.토큰.선(둠.h, 둠.e); await 때('휴학 처리에서 휴학 완료로 가는'); await g.손.p.mouse.click(선.가운데.x, 선.가운데.y); await 때('휴지통을 누릅니다'); await g.판.옆누르기('지우기'); },
  na0603: async (g, 때, 둠) => { await 때('Token Simulation을 다시'); await g.토큰.켜고끄기(); await 때('승인한 길이 진하게'); await g.토큰.길(둠.g, 둠.h); await 때('재생을 누르고'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.a); await 때('거기서도 재생을'); await g.토큰.단추(둠.a, 'Trigger Event'); 둠.끝자리 = await g.끝본(둠.h); },
  na0604: async (g, 때, 둠) => { await 때('Finished라고 떴네요'); await g.강조(둠.끝자리); await 때('휴학 완료까지 못 가고'); await g.강조({ 이름까지: 둠.e }); await 때('휴학 처리에서 끝났어요'); await g.강조({ 묶음: [둠.h, 둠.끝자리] }); },
  na0605: async (g, 때, 둠) => { await 때('동그라미가 혼자'); await g.강조({ 이름까지: 둠.e }); },
  na0606: async (g, 때) => { await 때('다운로드 폴더에 받아 둔'); await g.층.사진('폴더_휴학신청', { 녹임: 200 }); await g.강조(프(...폴더줄), 'box'); },

  // ── 7. 안 그린 일은 토큰도 모른다
  na0701: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('승인했을 때와 반려했을 때를'); await g.강조({ 줄들: [{ 묶음: [둠.h, 둠.e] }, { 묶음: [둠.j, 둠.x] }] }); await 때('두 길로 토큰도'); g.강조끄기(); },
  na0702: async (g, 때, 둠) => { await 때('그 앞뒤를 화살표로'); await g.강조(await g.판.선상자(await g.판.선찾기(둠.h, 둠.e)), 'box', { 둘레: 12 }); await 때('토큰은 끝 이벤트까지'); await g.강조({ 이름까지: 둠.e }); await 때('처음부터 그려 넣지 않은'); g.강조끄기(); },
  na0703: null,
};
// 사진 속 자리(프레임 px) — 사진_09_04.py가 놓은 자리다
const 폴더줄 = [452, 408, 752, 36], 폴더앞이름 = [482, 412, 54, 28], 폴더끝 = [540, 412, 41, 28], 별 = [1694, 62, 36, 34], 나란히줄 = [1108, 408, 750, 36];
