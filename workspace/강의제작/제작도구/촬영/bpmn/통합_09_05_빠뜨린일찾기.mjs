// 9회차 실습 2 「ChatGPT에게 물어 빠뜨린 일 찾기」의 조작. 쓰는 법은 촬영도구/구간.mjs 머리말, 큐 파일은 `node 촬영도구/큐만들기.mjs 통합_09_05_빠뜨린일찾기`로 만든다.
// 화면 왼쪽 반은 살아 있는 bpmn.io, 오른쪽 반은 챗찍기.mjs가 찍은 진짜 ChatGPT(사진 폴더의 1_ · 2_)다. 창 사진은 사진_09_05.py. 휴학신청.bpmn(09_04가 받은 것)을 열어 고치고 휴학신청_고침.bpmn을 받는다.
export const 대본 = '09회차/대본/05_실습_빠뜨린일찾기.md', 사진 = '통합_09_05';
export const 쉼 = { nb0106: '결과 뒤', nb0107: '결과 뒤', nb0212: '결과 뒤', nb0403: '결과 뒤', nb0507: '결과 뒤', nb0604: '결과 뒤' };
const 처음파일 = '휴학신청.bpmn', 고친파일 = '휴학신청_고침.bpmn', 배 = 1.25;
const 프 = (x, y, w, h) => ({ 프레임: { x, y, w, h } }), 빈 = { x: 430, y: 740 };      // 왼쪽 반에서 종이의 빈 데(CSS px)
const 아이콘 = 이름 => ({ css: `.djs-palette .entry[data-action="${이름}"]` }), 옆 = 이름 => ({ css: `.djs-context-pad .entry[data-action="${이름}"]` });
const 아래 = { 폴더: '[title="open BPMN diagram from local file system"]', 받기: '[title="Download as BPMN 2.0 file"]' };
const 토큰단추 = (id, 제목 = 'Trigger Event') => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-context-pad[title="${제목}"]` }), 토큰수 = id => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-token-count` });
// 받은 답의 줄(찍은 글 그대로 — 답을 다시 받으면 여기와 대본을 함께 맞춘다)
const 답 = { 제출: '휴학 신청서를 작성하여 학과 사무실에 제출한다.', 접수: '제출된 휴학 신청서를 접수한다.', 확인: '신청서의 필수 항목, 기재 내용 및 제출 서류를 확인한다.', 판단: '신청 내용에 문제가 있는지 판단한다.', 분기: '(조건 분기: 적합 / 부적합)', 반려: '학생에게 반려 사유를 안내한다.', 수정: '반려 사유를 확인하고 신청서를 수정하거나', 승인: '휴학 신청을 승인한다.', 등록: '승인 결과를 학사행정시스템에 등록한다.', 통보: '학생에게 휴학 승인 결과를 통보한다.', 끝: '승인 또는 반려 결과를 확인하고 절차를 종료한다.' };
const 답2 = { 이레: '신청 접수 후 7일이 지났는지 확인한다.', 알림: '7일 이내에 담당자의 답변이 없으면 학과 담당자에게 알림을 보낸다.', 대기: '학과 담당자가 승인 또는 반려 여부를 결정할 때까지 대기한다.', 결정: '신청 내용을 검토한 후 승인 또는 반려 여부를 결정한다.' };
const 이름들 = [['s', '휴학 신청서 들어옴'], ['a', '학과 승인'], ['h', '휴학 처리'], ['e', '휴학 완료'], ['g', '승인?'], ['j', '반려 안내'], ['x', '반려 종결']];
// 종이를 옮겨 그 기호의 왼쪽 위가 (x, y)에 오게 한다(녹화에 남기지 않는다)
const 놓을자리 = (g, id, x, y, 잡 = { x: 700, y: 640 }) => g.몰래(async p => { const r = await g.판.자리(id); await p.mouse.move(잡.x, 잡.y); await p.mouse.down(); await p.mouse.move(잡.x + (x - r.x) / 2, 잡.y + (y - r.y) / 2); await p.mouse.move(잡.x + x - r.x, 잡.y + y - r.y); await p.mouse.up(); await p.evaluate(() => getSelection().removeAllRanges()); await g.판.쉼(200); });
const 훑기 = async (g, 처음, 끝, ms) => { const a = (await g.층.오른쪽줄(처음))[0], z = (await g.층.오른쪽줄(끝)).at(-1); await g.손.가기((a.x + 380) / 배, (a.y + a.h) / 배); await g.손.가기((z.x + 380) / 배, (z.y + z.h) / 배, { ms }); };
// 답의 여러 줄을 번호까지 한 네모로
const 줄묶음 = async (g, 글들) => { const L = (await Promise.all(글들.map(t => g.층.오른쪽줄(t, { 온줄: true })))).flat(), x = Math.min(...L.map(z => z.x)) - 38, y = Math.min(...L.map(z => z.y)); return 프(x, y, Math.max(...L.map(z => z.x + z.w)) - x + 4, Math.max(...L.map(z => z.y + z.h)) - y); };
// 화살표 한가운데 빈자리
const 빈자리 = async (g, a, c) => { const p = await g.판.선가운데(await g.판.선찾기(a, c)); return { x: p.x - 21, y: p.y - 25, w: 42, h: 50 }; };
const 선 = async (g, a, c) => g.판.선상자(await g.판.선찾기(a, c));

// 꺾어 내려오는 화살표의 세로 부분
const 내려오는길 = async (g, a, c) => { const b = await 선(g, a, c); return { x: b.x - 9, y: b.y + 4, w: 18, h: b.h - 8 }; };

export const 준비 = {
  1: async (g, 둠) => { await g.판.열기(); await g.판.쿠키걷기(); await g.판.새그림(); await g.판.파일열기(g.파일(처음파일)); for (const [k, 글] of 이름들) 둠[k] = await g.판.찾기(글); await 놓을자리(g, 둠.a, 500, 230); },
  // 6절은 토큰 페이지에서 찍는다: 고친 그림을 받고 페이지를 바꾼 뒤, 5절의 끝 화면을 사진으로 덮는다(내려받기 단추의 자리는 바꾸기 전에 잰다)
  6: async (g, 둠) => { 둠.받기 = await g.상자({ css: 아래.받기 }); await g.판.내려받기(g.파일(고친파일)); await g.토큰.열기(); await g.층.끝화면(5); },
  7: async (g, 둠) => { await g.판.열기(); await g.판.쿠키걷기(); await g.판.새그림(); await g.판.파일열기(g.파일(고친파일)); await g.키우기(1.35, 700, 300); await 놓을자리(g, 둠.a, 340, 170, { x: 760, y: 760 }); await g.층.끝화면(6); },
};

export const 큐 = {
  // ── 1. 같은 일을 글로 적어 달라고 한다
  nb0101: async (g, 때, 둠) => {
    await 때('승인했을 때도'); await g.강조({ 묶음: [둠.h, { 이름까지: 둠.e }] }); await 때('반려했을 때도'); await g.강조({ 묶음: [둠.j, { 이름까지: 둠.x }] }); await 때('미처 생각하지'); g.강조끄기();
    await 때('ChatGPT에게도'); await g.층.글상자('이번 시간에 할 일', ['1. ChatGPT에게 같은 일 물어보기'], { x: 690, y: 700 }); await 때('우리 그림에 빠진'); await g.층.글상자('이번 시간에 할 일', ['1. ChatGPT에게 같은 일 물어보기', '2. 우리 그림에 빠진 일 찾기'], { x: 690, y: 700, 새줄: 1 });
  },
  nb0102: async (g, 때, 둠) => {
    await g.층.글상자끄기(); await 때('휴학신청 파일을'); await g.강조({ css: 아래.폴더 }, 'box', { 둘레: 7 }); await 때('이 창은 화면 왼쪽에'); await g.층.사진('나란히_주소', { 녹임: 200 }); await 때('chatgpt.com으로'); await g.강조(프(1112, 60, 330, 40), 'box');
    await 때('ChatGPT는 무료로'); await g.층.사진('나란히_챗'); await 놓을자리(g, 둠.a, 120, 96); await g.층.오른쪽('빈화면'); await 때('그림 앞부분이'); await g.층.사진끄기(); await g.강조({ css: '.djs-palette' });
    await 때('종이의 빈 데를'); await g.판.종이옮기기(116, 90, 빈);
  },
  nb0103: async (g, 때) => { await 때('같이 적어'); await g.손.p.mouse.click(1190 / 배, 535 / 배); await 때('대학교에서 휴학'); await g.챗.쓰기(1, '그려 보려고 해.'); },
  nb0104: async (g, 때, 둠) => { await 때('학생이 신청서를 내면'); await g.챗.쓰기(1, '승인하거나 반려해.'); await 때('우리 그림은 학과에서'); await g.강조(둠.a); },
  nb0105: async (g, 때) => { await 때('누가 무슨 일을'); await g.챗.쓰기(1, '순서대로 적어 줘.'); await 때('한 줄에 하나씩'); await g.챗.쓰기(1, '열 줄 안에 적어 줘.'); },
  nb0106: async (g, 때) => { await 때('그림은 내가 직접'); await g.챗.쓰기(1); await 때('보내겠습니다'); await g.챗.보내기(1); },
  nb0107: async (g, 때) => { await g.챗.다온(1); await 때('여러분이 받은'); await 훑기(g, 답.제출, 답.끝, 5200); },

  // ── 2. 한 줄씩 맞춰 보고, 넣을 것을 가린다
  nb0201: async (g, 때, 둠) => { await 때('학생이 휴학 신청서를'); await g.오른쪽강조(답.제출); await 때('왼쪽 그림을'); await g.강조({ 줄들: [둠.a, 둠.h, 둠.j] }); },
  nb0202: async (g, 때, 둠) => { await 때('우리 그림 맨 왼쪽에'); await g.강조({ 이름까지: 둠.s }); await 때('학생이 쓰고 내는'); await g.오른쪽강조(답.제출); },
  nb0203: async (g, 때, 둠) => { await 때('신청서를 접수한다'); await g.오른쪽강조(답.접수); await 때('내용을 확인한다'); await g.오른쪽강조(답.확인, 'band', { 함께: true }); await 때('문제가 있는지 판단한다'); await g.오른쪽강조(답.판단, 'band', { 함께: true }); await 때('‘학과 승인’이라는'); await g.강조(둠.a); },
  nb0204: async (g, 때, 둠) => { const 세줄 = async () => ({ 줄들: (await Promise.all([답.접수, 답.확인, 답.판단].map(t => g.층.오른쪽줄(t)))).flat().map(z => ({ 프레임: z })) }); await 때('세 개로'); await g.강조(await 세줄(), 'band'); await 때('길은 승인할지'); await g.강조({ 이름까지: 둠.g }); await 때('한 사람이 앉은자리에서'); await g.강조(await 세줄(), 'band'); await 때('학과 승인 하나로'); await g.강조(둠.a); },
  nb0206: async (g, 때, 둠) => { await 때('학생에게 반려된'); await g.오른쪽강조(답.반려); await 때('우리 그림 아래쪽에'); await g.강조(둠.j); },
  nb0205: async (g, 때, 둠) => { await 때('학생이 반려된 이유를'); await g.오른쪽강조(답.수정); await 때('무엇을 고쳐야'); await g.강조(둠.j); await 때('그때 새로 한 건이'); await g.강조({ 이름까지: 둠.s }); },
  nb0207: async (g, 때, 둠) => { await 때('여기에는 승인됐을 때도'); await g.오른쪽강조(답.통보); await 때('학과에서 승인하고'); await g.강조(둠.a); await g.오른쪽강조(답.승인, 'band', { 함께: true, 짚지않음: true }); await 때('학교 시스템에'); await g.강조(둠.h); await g.오른쪽강조(답.등록, 'band', { 함께: true, 짚지않음: true }); await 때('거기서 바로'); await g.강조({ 이름까지: 둠.e }); },
  nb0208: async (g, 때, 둠) => { await 때('반려된 학생한테는'); await g.강조(둠.j); await 때('승인된 학생은'); await g.강조({ 묶음: [둠.h, { 이름까지: 둠.e }] }); await 때('빠진 일을 하나'); await g.강조(await 빈자리(g, 둠.h, 둠.e)); },
  nb0209: async (g, 때) => { await 때('이론에서 휴학 신청을'); await g.층.사진('교재15', { 녹임: 200 }); await 때('마지막 물음이'); await g.강조(프(204, 884, 440, 104), 'box'); await 때('학생이 결과를 받았을'); await g.강조(프(1296, 908, 426, 56), 'band'); },
  nb0210: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('반려 안내를'); await g.강조(둠.j); await 때('승인한 길하고'); await g.강조({ 묶음: [둠.h, { 이름까지: 둠.e }] }); await 때('반려한 길을'); await g.강조({ 묶음: [둠.j, { 이름까지: 둠.x }] }); },
  nb0211: async (g, 때, 둠) => {
    await 때('종이의 빈 데를'); await g.판.종이옮기기(-140, 0, { x: 560, y: 740 }); await 때('이제 도구 줄에서'); await g.강조(아이콘('space-tool')); await 때('누르세요'); await g.판.도구('벌리기');
    const r = await g.판.자리(둠.h), x = r.x + r.w + 14, y = r.y + 180; await 때('마우스를 놓고'); await g.손.가기(x, y); await 때('오른쪽으로 끌어'); await g.판.잡아끌기({ x, y }, 150, 0);
  },
  nb0212: async (g, 때, 둠) => { await 때('둥근 네모를 누르고'); await g.판.도구('작업'); const c = await g.판.선가운데(await g.판.선찾기(둠.h, 둠.e)); await 때('방금 길어진'); await g.손.가기(c.x, c.y); await 때('위에 놓으세요'); 둠.k = await g.판.놓기('작업', c.x, c.y, true); await 때('‘승인 안내’라고'); await g.판.쓰기('승인 안내'); await 때('엔터를 칩니다'); await g.판.엔터(); },
  nb0213: async (g, 때, 둠) => { await g.판.빈곳(빈.x, 빈.y); await 때('승인 안내를 받고'); await g.강조(둠.k); await 때('반려 안내를 받겠죠'); await g.강조(둠.j, 'box', { 함께: true }); },

  // ── 3. 이번에는 답을 우리가 배운 걸로 따져 본다
  nb0301: async (g, 때) => { g.강조끄기(); await 때('첫 번째, 승인할지'); await g.층.글상자('답에서 찾아볼 것', ['1. 승인할지 말지는 누가 정하나?'], { x: 1090, y: 770 }); await 때('두 번째, 그 사람이'); await g.층.글상자('답에서 찾아볼 것', ['1. 승인할지 말지는 누가 정하나?', '2. 그 사람이 답을 안 주면 어떻게 하나?'], { x: 1090, y: 770, 새줄: 1 }); },
  nb0302: async (g, 때) => { await g.층.글상자끄기(); await 때('학과 담당자가 신청 내용에'); await g.오른쪽강조(답.판단); await 때('그 옆에 조건 분기라고'); await g.오른쪽강조(답.분기, 'band', { 함께: true }); await 때('담당자가 정하는 일하고'); await g.오른쪽강조(답.판단, 'box'); await 때('길이 갈리는'); await g.오른쪽강조(답.분기, 'box', { 함께: true }); },
  nb0303: async (g, 때, 둠) => { await 때('마름모 하나만'); await g.오른쪽강조(답.분기, 'box'); await 때('담당자가 정하는 일은'); await g.강조(둠.a); await 때('그 답을 읽는 건'); await g.강조({ 이름까지: 둠.g }, 'box', { 함께: true }); },
  nb0304: async (g, 때, 둠) => { await 때('‘학과 승인’이라는'); await g.강조(둠.a); await 때('그 뒤에 있는'); await g.강조({ 이름까지: 둠.g }); },
  nb0305: async (g, 때) => { await 때('제가 받은 답에는'); g.강조끄기(); await 훑기(g, 답.제출, 답.끝, 3000); },
  nb0306: async (g, 때, 둠) => { await 때('왼쪽 그림에도'); await g.강조({ 묶음: [둠.a, { 이름까지: 둠.g }, 둠.j, 둠.h, { 이름까지: 둠.e }] }); await 때('가령 학과 담당자가'); await g.강조(둠.a); },
  nb0307: null,

  // ── 4. 늦으면 어떻게 할지 정하고, 순서를 고쳐 적어 달라고 한다
  nb0401: async (g, 때, 둠) => {
    const L = ['1. 일주일이 지나면', '2. 학과 담당자에게 알림을 보내고', '3. 승인은 계속 기다린다'], 자 = { x: 330, y: 620 }; await 때('일주일로 해'); await g.강조(둠.a); await 때('일주일이 지나도'); await g.층.글상자('답이 늦으면', L.slice(0, 1), 자);
    await 때('한 번 더 알려'); await g.층.글상자('답이 늦으면', L.slice(0, 2), { ...자, 새줄: 1 }); await 때('계속 기다리고요'); await g.층.글상자('답이 늦으면', L, { ...자, 새줄: 2 });
  },
  nb0402: async (g, 때) => { await 때('아까 답을 받은'); await g.손.p.mouse.click(1190 / 배, 1020 / 배); await 때('학과에서 일주일이'); await g.챗.쓰기(2, '빠졌어.'); },
  nb0403: async (g, 때) => { await 때('학과 담당자에게 알림만'); await g.챗.쓰기(2, '계속 기다릴 거야.'); await 때('순서를 다시 적어'); await g.챗.쓰기(2); await g.챗.보내기(2); },
  nb0404: async (g, 때) => { await g.챗.다온(2); await 때('일주일이 지나도'); await g.오른쪽강조(답2.알림); await 때('그 뒤에도 답을'); await g.오른쪽강조(답2.대기, 'band', { 함께: true }); },
  nb0405: async (g, 때) => {
    await g.층.글상자끄기(); await 때('학과 담당자가 승인할지'); await g.오른쪽강조(답2.결정, 'box'); await 때('일주일을 기다리고'); await g.오른쪽강조(답2.이레); await 때('알림까지 보낸'); await g.오른쪽강조(답2.알림, 'band', { 함께: true }); await 때('학과에서 승인할지'); await g.오른쪽강조(답2.결정, 'box', { 함께: true });
  },
  nb0406: async (g, 때, 둠) => { await 때('학과 담당자가 답을'); await g.강조(둠.a); await 때('한 줄씩 차례대로'); await g.강조(await 줄묶음(g, [답2.이레, 답2.알림, 답2.대기, 답2.결정]), 'box', { 둘레: 2 }); await 때('그림에서는 시계를'); g.강조끄기(); },
  nb0407: async (g, 때, 둠) => { await 때('학과가 답해'); await g.강조(둠.a); },

  // ── 5. 시계를 붙인다
  nb0501: async (g, 때) => { await 때('동그라미가 세 개'); await g.강조({ 모두: '.djs-palette .entry[data-action$="start-event"], .djs-palette .entry[data-action$="intermediate-event"], .djs-palette .entry[data-action$="end-event"]' }); await 때('테두리가 두 줄로'); await g.강조(아이콘('create.intermediate-event')); await 때('누르세요'); await g.판.도구('두줄동그라미'); },
  nb0502: async (g, 때, 둠) => {
    const r = await g.판.자리(둠.a), x = r.x + r.w * .35, y = r.y + r.h; await 때('아래쪽 테두리로'); await g.손.가기(x, y); await 때('걸쳐 놓고'); 둠.t = await g.판.놓기('두줄동그라미', x, y, true);
    await 때('이렇게 붙어'); await g.층.확대({ x: r.x - 12, y: r.y + r.h - 42, w: 124, h: 76 }, { 배: 3.2, x: 380, y: 620 });
  },
  nb0503: async (g, 때) => { await g.층.확대끄기(); await 때('‘일주일’이라고'); await g.판.쓰기('일주일'); await 때('엔터를 칠게요'); await g.판.엔터(); },
  nb0504: async (g, 때, 둠) => { await 때('스패너가 나와'); await g.강조(옆('replace')); await 때('그걸 눌러'); await g.판.스패너열기(둠.t); },
  nb0505: async (g, 때) => { await 때('돋보기가 있는'); await g.강조({ css: '.djs-popup-search' }); await 때('영어로 timer라고'); await g.판.찾기칸('timer'); await 때('시계 두 개만'); await g.강조({ 모두: '.djs-popup .entry' }); },
  nb0506: async (g, 때) => { const 줄 = async 글 => { const b = await (await g.판.목록줄(글)).boundingBox(); return { x: b.x, y: b.y, w: b.width, h: b.height }; }; await 때('위에 있는 Timer'); await g.강조(await 줄('Timer boundary event')); await 때('아래쪽을 보시면'); await g.강조(await 줄('Timer boundary event (non-interrupting)')); },
  nb0507: async (g, 때, 둠) => { await 때('일주일이 지났으면'); await g.강조(둠.a); await 때('아래에 있는 점선'); await g.판.고르기('Timer boundary event (non-interrupting)'); const r = await g.판.자리(둠.a); await g.층.확대({ x: r.x - 12, y: r.y + r.h - 42, w: 124, h: 76 }, { 배: 3.2, x: 380, y: 620 }); },
  nb0508: async (g, 때, 둠) => {
    await g.층.확대끄기(); await 때('글자만 잡아서'); await g.판.글자옮기기('일주일', 40, -8); await 때('시계를 한 번'); await g.판.누르고(둠.t); await g.강조(옆('append.append-task')); await 때('네모를 누릅니다'); 둠.n = await g.판.붙여(둠.t, '작업');
    await 때('‘학과 담당자에게 알림’이라고'); await g.판.쓰기('학과 담당자에게 알림'); await 때('엔터를 쳐'); await g.판.엔터();
  },
  nb0509: async (g, 때, 둠) => { await 때('화살표에 걸쳤네요'); await g.강조(둠.n); await 때('아래로 좀 더'); await g.판.끌기(둠.n, 0, 120); await 때('마름모에서 내려오는'); await g.강조(await 내려오는길(g, 둠.g, 둠.j)); await 때('시계에서 내려오는'); await g.강조(await 내려오는길(g, 둠.t, 둠.n), 'box', { 함께: true }); },
  nb0510: async (g, 때, 둠) => { await 때('굵은 동그라미를'); if (!await g.판.떠있나(둠.n)) await g.판.누르고(둠.n); 둠.y = await g.판.붙여(둠.n, '끝'); await 때('‘알림 보냄’이라고'); await g.판.쓰기('알림 보냄'); await g.판.엔터(); },
  nb0511: async (g, 때, 둠) => {
    await 때('학과 승인 네모를'); await g.판.누르고(둠.a); await 때('스패너를 눌러서'); await g.판.스패너열기(둠.a); await 때('User task를'); { const b = await (await g.판.목록줄('User task')).boundingBox(); await g.강조({ x: b.x, y: b.y, w: b.width, h: b.height }, 'box', { 둘레: 2 }); } await 때('고르세요'); await g.판.고르기('User task'); g.강조끄기(); await 때('작은 사람 모양이'); const r = await g.판.자리(둠.a); await g.층.확대({ x: r.x - 8, y: r.y - 8, w: 116, h: 76 }, { 배: 3.2, x: 380, y: 620 });
  },
  nb0512: async (g, 때, 둠) => { await 때('나중에 처음 보는'); await g.층.확대끄기(); await g.판.빈곳(빈.x, 빈.y); await g.강조({ 묶음: [둠.a, { 이름까지: 둠.t }] }); },

  // ── 6. 늦었을 때를 움직여 본다
  nb0601: async (g, 때, 둠) => {
    await 때('왼쪽 아래에 있는'); await g.강조(둠.받기, 'box', { 둘레: 7 }); await 때('눌러서 파일을'); await g.손.누른척(둠.받기.x + 둠.받기.w / 2, 둠.받기.y + 둠.받기.h / 2); await 때('파일을 열어서 고친'); await g.층.사진('폴더_받은', { 녹임: 200 }); await 때('뒤에 숫자가 붙은'); await g.강조(프(...폴더줄), 'box');
    await 때('‘휴학신청 고침’으로'); await g.층.사진('폴더_고침'); await g.강조(프(...폴더줄), 'box');
  },
  nb0602: async (g, 때, 둠) => {
    await 때('즐겨찾기에서 열고'); await g.층.사진('토큰_앞', { 녹임: 200 }); await 때('휴학신청 고침 파일을'); await g.강조(프(...나란히줄), 'box'); await 때('끌어다 놓으세요'); await g.손.가기((나란히줄[0] + 90) / 배, (나란히줄[1] + 20) / 배); await g.손.가기(480 / 배, 560 / 배, { ms: 1000 }); await g.토큰.놓기(g.파일(고친파일)); await g.층.사진('토큰_뒤'); await g.키우기(1.35);
    for (const [k, 글] of [...이름들, ['k', '승인 안내'], ['n', '학과 담당자에게 알림'], ['y', '알림 보냄']]) 둠[k] = await g.토큰.찾기(글); 둠.w = await g.토큰.시계();
    await 때('시작 이벤트가'); await g.층.사진끄기(); await 때('아래로 조금 끌어'); await g.토큰.내리기(130, 900, 640); await 때('Token Simulation을'); await g.토큰.켜고끄기(); await 때('마우스를 올려서'); await g.토큰.올리기(둠.a); await 때('일시정지 단추도'); await g.토큰.단추(둠.a, 'Add pause point', { 올림: false });
  },
  nb0603: async (g, 때, 둠) => {
    await 때('재생을 누르면'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.a); await 때('재생 단추가 두 개'); await g.강조({ 줄들: [토큰단추(둠.a), 토큰단추(둠.w)] }); await 때('네모 왼쪽 위에'); await g.강조(토큰단추(둠.a)); await 때('시계 바로 왼쪽'); await g.강조(토큰단추(둠.w));
    await 때('시계 쪽을 누르세요'); await g.토큰.단추(둠.w, 'Trigger Event', { 올림: false });
  },
  nb0604: async (g, 때, 둠) => { await 때('‘학과 담당자에게 알림’을'); await g.강조(둠.n); await 때('‘알림 보냄’에'); await g.강조({ 이름까지: 둠.y }); },
  nb0605: async (g, 때, 둠) => { await 때('Finished가 안'); await g.강조({ 이름까지: 둠.y }); await 때('학과 승인 네모를'); await g.강조(둠.a, 'box', { 둘레: 10 }); await 때('처음에 와 있던'); await g.강조(토큰수(둠.a), 'circle', { 둘레: 6 }); },
  nb0606: async (g, 때, 둠) => { await 때('위쪽 승인한'); await g.토큰.길(둠.g, 둠.h); await g.강조({ 묶음: [await g.판.선상자((await g.토큰.선(둠.g, 둠.h)).id), await g.판.글자('승인')] }, 'box', { 둘레: 9 }); await 때('재생 단추를'); await g.토큰.단추(둠.a, 'Trigger Event'); },
  nb0607: async (g, 때, 둠) => { const 끝 = await g.끝본(둠.e); await 때('휴학 처리를 지나고'); await g.강조(둠.h); await 때('승인 안내도'); await g.강조(둠.k); await 때('휴학 완료에 닿으니까'); await g.강조({ 묶음: [{ 이름까지: 둠.e }, 끝] }); await 때('이제 기다리고'); g.강조끄기(); await g.층.사진끄기(); },

  // ── 7. 찾는 건 같이, 정하는 건 내가
  nb0701: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('승인된 학생한테도'); await g.강조(둠.k); await 때('답이 늦어졌을 때'); await g.강조({ 줄들: [{ 이름까지: 둠.t }, { 묶음: [둠.n, { 이름까지: 둠.y }] }] }); await 때('사람이 답해 주기를'); await g.강조(둠.a); await 때('시계를 붙여서'); await g.강조({ 이름까지: 둠.t }); },
  nb0702: async (g, 때, 둠) => { await 때('우리는 승인 안내만'); await g.강조(둠.k); await 때('어디서 시작해서'); await g.강조({ 이름까지: 둠.s }); await 때('어디까지 해야'); await g.강조({ 줄들: [{ 이름까지: 둠.e }, { 이름까지: 둠.x }] }); },
  nb0703: async (g, 때, 둠) => { await 때('길을 하나 더'); await g.강조({ 줄들: [await 내려오는길(g, 둠.g, 둠.j), 둠.j] }); await 때('중간에 작업을'); await g.강조(둠.k); await 때('시계를 붙이는'); await g.강조({ 이름까지: 둠.t }); await 때('다음 시간에는'); g.강조끄기(); },
};
// 사진 속 자리(프레임 px) — 사진_09_05.py가 놓은 자리다
const 폴더줄 = [452, 408, 752, 36], 나란히줄 = [1108, 408, 750, 36];
