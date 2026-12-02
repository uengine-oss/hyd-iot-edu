// 통합 2회차 06-2편 「온톨로지 설계」(2026-12-01 부탁 나눔 판 — 큐 wo0151~wo1004 101개, 51구간, 부탁 ① ~ ⑱)의 구간들(wo-*.mjs)이 함께 쓰는 것: 구간 차례(SEGS) · 구간 틀(seg) · 부탁 글(대본에서 읽음 askNo) · 쓰면서 말하기의 짝(ALONG) · 펜 그림 · 글상자 글 · 찾는 글 표(FIND · PICK) · 짚기 도구 · 녹화 밖 되돌리기 도구.
// 조작 층은 lab-common.mjs의 labUi(ctx). 쓰는 법은 작업 폴더 판정/도구기능_1130.md와 촬영준비 길 9.
// 한 구간은 한 페이지에서 돈다 — 웹 VS Code는 첫 페이지(PAGE 없음), 결과 화면(output/result.html)은 둘째 페이지(PAGE=1). 대상이 없거나 여럿이면 큐 id를 대며 멈춘다(건너뛰지 않는다).
// 녹화 답에 따라 달라지는 글(Codex 답의 낱말 · 고친 파일의 줄 · 줄 번호)은 맨 아래 FIND · PICK 표(와 답을 옮겨 띄우는 글상자 NOTE의 prop · rel) 한 곳에만 둔다. 지금 값은 녹화 밖 시험(t1201-wo-a17)과 11-30 녹화로 맞춘 것이고, 녹화한 답 · 파일을 보고 그 표만 고친다.
// 환경변수(모두 리허설 run.sh dry 전용 — 녹화에 주면 멈춘다): WO_NOSEND=1 = 부탁 글을 넣기까지 해 보고 보내지 않는다(입력칸을 비움, 한도를 쓰지 않음 — 답 안을 짚는 걸음은 기록만 남긴다, noAnswer) · WO_NOCMD=1 = 터미널 명령을 치지 않고 그 자리만 센다(터미널 글은 되돌리기가 되살리지 못한다 — wo-reset.mjs) · WO_TEST_LAB=<폴더> = 결과 화면 구간을 그 폴더의 결과 화면으로 시험.
// 녹화 전용: WO_SINCE=last(또는 보낸 시각 ms) = 요청을 보낸 뒤 멈춘 take를 잇는다 — 보내는 큐까지 건너뛰고(다시 보내지 않는다) 그 부탁의 답을 기다리는 데서부터 다시 찍는다. last는 마지막으로 보낸 take의 기록(<work>/_wo/since.json)에서 시각을 받는다.
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import {labUi, atPhrase, em, LABS, PAUSE, codexEl, codexBoxes, codexView, codexScrollInto, codexFocus, codexSubmit, codexWait, codexDone, noteSent, lastSent, zoneInPage, edScrollX, codexScrollX, codexTop, cueKey, askAlong, cutPairs, asksIn} from './lab-common.mjs';

export const TEST = process.env.WO_TEST_LAB ?? null;
export const LAB = (TEST ?? LABS.wo.dir).replace(/\\/g, '/');
export const SNAP = LABS.wo.dir.slice(0, LABS.wo.dir.lastIndexOf('/'));   // 사본 자리 = 촬영 폴더 옆 D:/HYD-Practice/wvp-<해시>/_wo-<구간>/
export const NOSEND = process.env.WO_NOSEND === '1';
export const NOCMD = process.env.WO_NOCMD === '1';
export let RESUME = process.env.WO_SINCE && process.env.WO_SINCE !== 'last' ? Number(process.env.WO_SINCE) : null;   // WO_SINCE=last면 ui()가 앞 take의 기록(<work>/_wo/since.json)에서 받아 채운다
export const PROMPT = 'ontology-lab>';
export const RESULT = () => 'file:///' + LAB + '/output/result.html';
const who = ctx => ctx.cueId ?? '(큐 밖)';
const stop = (ctx, why) => { throw Error(who(ctx) + ': ' + why + ' (segs/wo-common.mjs)'); };
const rep = (ctx, o) => ctx.report?.push({cue: ctx.cueId, fail: false, ...o});

// ── 구간 차례: 이름 · 페이지(0 = 웹 VS Code, 1 = 결과 화면 PAGE=1) · 그 구간이 보내는 Codex 부탁(대본 「부탁 글」의 번호). 되돌리기(wo-reset.mjs)가 앞 구간 · 사본을 이 표로 찾는다 ──
// 큐 파일(통합_02_06-2_온톨로지설계_큐.json)의 구간과 같아야 한다 — ../구간검사.mjs가 견준다.
// 04d · 06f는 부탁을 보낸 뒤 답을 기다리지 않고 끝난다(기다리는 동안 명령 → 결과 화면 04e · 06g → 돌아온 04f · 06h가 sentAt으로 그 답을 이어 기다린다).
// 02b(①) ~ 08e(⑱)는 새 대화 하나로 찍는다(2026-12-01 부탁 나눔). 합성에는 02a만 11-30 take(r1130-wo02a)를 그대로 쓰고, 01(새 대화 단추 짚기를 더함)과 02b ~ 10(09 · 10은 8장 끝의 새 상태로)은 12-01 take(r1201d-wo…)를 쓴다.
export const SEGS = [
 ['01', 0], ['02a', 0], ['02b', 0, '①'], ['02c', 0, '②'], ['02d', 0], ['02e', 0, '③'], ['02f', 0], ['02g', 1],
 ['03a', 0], ['03b', 0, '④'], ['03c', 0], ['03d', 0, '⑤'], ['03e', 0], ['03f', 1],
 ['04a', 0, '⑥'], ['04b', 0, '⑦'], ['04c', 0, '⑧'], ['04d', 0, '⑨'], ['04e', 1], ['04f', 0], ['04g', 1],
 ['05a', 0], ['05b', 0, '⑩'], ['05c', 0], ['05d', 0, '⑪'], ['05e', 0], ['05f', 0, '⑫'], ['05g', 0], ['05h', 0, '⑬'], ['05i', 0],
 ['06a', 0], ['06b', 0, '⑭'], ['06c', 0], ['06d', 0, '⑮'], ['06e', 0], ['06f', 0, '⑯'], ['06g', 1], ['06h', 0], ['06i', 0], ['06j', 1],
 ['07a', 0], ['07b', 1],
 ['08a', 0], ['08b', 1], ['08c', 0, '⑰'], ['08d', 0], ['08e', 0, '⑱'], ['08f', 0], ['08g', 1],
 ['09', 0], ['10', 0],
].map(([name, page, ask]) => ({name, page, ask: ask ?? null}));

// ── 결과 화면 제목(명령 → 화면 제목 앞머리, app/utils/actions.py COMMANDS) ──
export const TITLE = {sources: '원자료', expected: '기대 답', classes: '클래스와 식별자', properties: '속성과 자료형', relations: '관계와 카디널리티', names: '구성 요소 이름과 실물', quantities: '물리량과 센서', parts: '부품과 모델', query: '질문별 대조', check: '넣기 전 검증'};

// ── 부탁 글: 정본 대본 「제작 확인용 — 부탁 글」의 번호 줄(① …)을 그대로 읽는다(대본이 한 곳의 주인 — 모듈에 사본을 두지 않고, 대본을 고치면 여기는 저절로 따라간다) ──
export const SCRIPT = 'D:/work/study/hyd-iot-edu-system/workspace/강의제작/산출물/통합반/실습/02회차/대본/06_2_실습_온톨로지설계.md';
const ASKS = asksIn(SCRIPT);
export function askNo(no) { if (!ASKS[no]) throw Error('부탁 ' + no + ': 정본 대본 「부탁 글」에 이 번호 줄이 없음 (segs/wo-common.mjs askNo)'); return ASKS[no]; }
// 쓰면서 말하기의 짝(영상 V-13 「부탁 글을 말없이 써 넣지 않는다」): 큐 → [부탁 번호, [[말 속 구절, 그 조각의 끝 글], …, [마지막 구절]]] — lab-common cutPairs가 부탁 글을 끝 글에서 잘라 조각을 만든다.
// 구절은 그 조각의 뜻을 말하기 시작하는 자리다(글이 말보다 앞서지 않는다). 말이나 부탁 글을 고치면 ../구간검사.mjs가 구절 · 끝 글 · 글이 말 안에 드는지를 다시 본다.
// 짝은 작업 폴더 판정/고침_부탁나눔_06-2_1201.md 11 · 12절의 제안을 따랐고, 13절(녹화 전 훑기 — ⑧ · ⑪ · ⑭ · ⑯에 구절을 더함)에 맞춰 넷을 고쳤다. ⑨ wo0463에는 「반대로 부품 쪽에서 보면」 조각(N:M 문장)을 더했다 — 11-30 녹화 뒤 부탁 글에 든 문장이라, 옛 짝으로는 그 글이 적어도 하나를 말할 때에야 써졌다.
export const ALONG = {
 wo0261: ['①', [['받을 답을 어디에 쓸지부터', '쓸 거야.'], ['질문 셋은 한 부탁에', '찾아 줘.'], ['첫 번째 질문은 HYD-01의', '붙었는지야.'], ['답은 구성 요소마다 한 줄인', '보여 주고,'], ['줄마다 어느 파일 몇째 줄인지도', '붙여 줘.'], ['거기 달린 펌프의 일련번호도', '보여 줘.'], ['끝으로 파일은 고치지']]],
 wo0266: ['②', [['세 번째 질문은 펌프 축', '쓰는지야.'], ['이번에도 원자료에서', '붙여 줘.'], ['줄 번호는 짐작하지 말고', '세어서 붙여 줘.'], ['그리고 예전 번호나', '세어 줘.'], ['파일은 고치지 말라고']]],
 wo0255: ['③', [['이 답을 정답으로 받겠다는', '받을게.'], ['펌프 일련번호 줄은', '적어 줘.'], ['첫 번째 질문은 구성 요소마다', '적고,'], ['센서가 없는 구성 요소는', '적어 줘.'], ['세 번째 질문은 사내 품번으로', '적어 줘.'], ['한 줄만 넣는 건', '더할 거야.'], ['다른 파일은 건드리지']]],
 wo0363: ['④', [['파일은 고치지 말라고 먼저', '보여 줘.'], ['낱말마다 원자료', '붙여 주고,'], ['이렇게 갈리는 낱말은', '적어 줘.'], ['펌프 자리와 실물은 뒤에서']]],
 wo0357: ['⑤', [['이대로 클래스 표에', '짓는 거야.'], ['설비와 구성 요소, 센서, 부품을', '`classes.csv`에 적어 줘.'], ['식별자 칸은 파일이', '써 줘.'], ['클래스마다 무엇을 하나로', '내 이유를 적어 줘.'], ['실물은 아직 안 골랐으니']]],
 wo0467: ['⑥', [['파일은 고치지 말라고 하고', '보여 줘.'], ['세 질문에 필요한 속성마다', '적고,'], ['줄마다 추천과 이유도', '붙여 줘.'], ['실물은 아직 안 골랐으니']]],
 wo0469: ['⑦', [['이번엔 관계 표라고', '관계 표야.'], ['첫째인 화살표는', '그을 거야.'], ['그다음 파일은 고치지', '보여 줘.'], ['화살표를 읽는 말도', '읽는 말,'], ['개수는 지금과', '있는지,'], ['적어도 하나로 두면', '붙여 줘.'], ['읽는 말은 모양을', '써 줘.'], ['실물은 빼 달라고']]],
 wo0468: ['⑧', [['정한 대로 적어 달라고', '다 넣고,'], ['구성 요소에는 다른 이름도', '다른 이름도 담고,'], ['같은 까닭으로 부품에는', '다른 번호도 담고,'], ['다른 이름이나 다른 번호가', '비워도 되게.'], ['단위는 센서의 속성으로', '필수로 두고,'], ['한계는 아까 정한 대로', '비워도 되게.'], ['물리량은 유온 같은 묶음', '비워도 되게.'], ['정상값과 한계는 설비끼리', '담을게.'], ['속성 이름은 영어로', '적어 줘.'], ['실물은 아직 안 골랐으니']]],
 wo0463: ['⑨', [['화살표 방향과 읽는 말은', '걸로 할게.'], ['펌프 하나가 씰 키트와', '있잖아.'], ['반대로 부품 쪽에서 보면', 'N:M으로 해 줘.'], ['적어도 하나는 없으면', '걸게.'], ['설비 없는 구성 요소와', '적어 줘.'], ['실물을 잇는 줄은']]],
 wo0552: ['⑩', [['먼저 파일은 고치지 말고', '견줘 줘.'], ['길은 셋을', '길이야.'], ['길마다 첫 번째 질문의', '붙여 줘.'], ['맨 아래에는 추천도']]],
 wo0563: ['⑪', [['실물을 따로 둔다는 선택과', '거라서야.'], ['이걸 결정 표 첫째 줄', '적어 줘.'], ['다른 파일은 아직']]],
 wo0566: ['⑫', [['이 결정대로 클래스와', '더해 줘.'], ['식별자는 다른 클래스처럼', '로 하고,'], ['속성은 일련번호 하나를', '가려내니까.'], ['관계는 구성 요소에서 실물로', '이고,'], ['펌프 자리 하나를 실물', '해 줘.'], ['row_rules에는 13행을', '적어 주고,'], ['quantity_rules라는 파일은']]],
 wo0564: ['⑬', [['빼 뒀던 기대 답 줄을', '넣자.'], ['첫 번째 질문에 HYD-01의', '더해 줘.'], ['일련번호 바로 뒤에는', '붙여 적고,'], ['HYD-02는 두 펌프를']]],
 wo0655: ['⑭', [['재는 지점마다 나눈다는', '해서야.'], ['이동식 설비의 유온계도', '넣을게.'], ['그리고 이 선택을 결정 표 둘째 줄', '적어 줘.'], ['다른 파일은 아직']]],
 wo0667: ['⑮', [['두 번째 질문의 기대 답을 더해', '더해 줘.'], ['다만 온도 묶음 셋', '적을 거야.'], ['줄 모양도 정해 줘요', '하나씩이고,'], ['묶음 이름은 이 이름']]],
 wo0659: ['⑯', [['태그가 같으면 같이 묶고', '묶어 줘.'], ['냉각수 유량을 재는 FS2는', '따로 두고,'], ['현장 지시계는 달린 장치와', '규칙을 넣어 줘.'], ['센서를 하나씩 적지 말고', '가르게 해 줘.'], ['묶음 이름은 그 묶음에서', '하니까.'], ['다 쓰면 제가 정한']]],
 wo0854: ['⑰', [['먼저 첫 번째 질문을 HYD-04로도', '물을 거야.'], ['정답은 원자료에서 찾아', '더해 줘.'], ['줄 모양은 HYD-01']]],
 wo0859: ['⑱', [['세 번째 질문은 번호 둘로', '물을 거야.'], ['PS-4510으로 물어서', 'P-PMP-SEAL-X야.'], ['정답은 원자료에서 찾아', '더하고,'], ['없는 품번은 없음으로']]],
};
// 쓰면서 말하는 큐 하나: 구절마다 한 조각씩 써 넣고 말 끝에서 보낸다. 돌려주는 값 = 보낸 시각(WO_NOSEND 리허설은 null).
export async function along(c, ctx, id) {
 const spec = ALONG[id]; if (!spec) throw Error(id + ': ALONG 표에 없는 큐 (segs/wo-common.mjs along)');
 const text = askNo(spec[0]), pairs = cutPairs(id, text, spec[1]); let since = null;
 await ctx.say(id, async () => { since = await askAlong(c, ctx, text, pairs, () => send(c, ctx)); }, {at: pairs[0][0]});
 return since;
}

// ── 조작 층 받기: 리허설 전용 환경변수가 녹화에 섞이면 멈춘다. 페이지가 그 구간의 페이지인지 본다 ──
export async function ui(ctx, page) {
 if (!ctx.rehearsal && (TEST || NOSEND || NOCMD)) throw Error('WO_TEST_LAB · WO_NOSEND · WO_NOCMD는 리허설(run.sh dry)에서만 준다 — 녹화하지 않고 멈춤 (segs/wo-common.mjs)');
 if (process.env.WO_SINCE === 'last') {   // 보낸 부탁은 되돌릴 수 없다 — 보낸 뒤에 멈춘 take는 다시 보내지 않고, 마지막으로 보낸 시각을 기록에서 받아 보낸 뒤만 다시 찍는다
  const s = await fsp.readFile(woDir(ctx) + '/since.json', 'utf8').then(JSON.parse, () => null);
  if (!Number.isFinite(s?.since)) throw Error('WO_SINCE=last인데 보낸 기록(' + woDir(ctx) + '/since.json)이 없음 — 보낸 take가 없다 (segs/wo-common.mjs)');
  RESUME = s.since; if (s.head) noteSent(s.since, s.head); console.log('WO_SINCE=last → ' + s.cue + '이 보낸 시각 ' + s.since + '(' + new Date(s.since).toLocaleTimeString() + ')부터 잇는다');   // head = 보낸 부탁 글의 머리 — lab-common codexDone이 그 글이 든 대화 기록만 읽게(같은 계정의 다른 대화 끝남을 우리 답으로 읽지 않게, 07 r1201f-wg07a)
 }
 if (RESUME != null && !Number.isFinite(RESUME)) throw Error('WO_SINCE는 보낸 시각(ms 숫자)이나 last — 멈춘 take 폴더의 since.json 값 (segs/wo-common.mjs)');
 const web = ctx.p.url().startsWith('http');
 if (!TEST && page === 0 && web) { const f = await ctx.p.evaluate(() => { const e = document.querySelector('.part.auxiliarybar .composite-bar .action-item.checked'); return e ? (e.querySelector('.action-label')?.getAttribute('aria-label') || e.textContent || '').trim() : null; }); if (!String(f).startsWith('Codex')) throw Error('오른쪽 칸 앞 탭이 Codex가 아니라 「' + f + '」 — 되돌리기(SEG=<구간> ./run.sh reset wo-reset.mjs)를 다시 부른다. Chat 탭이 저절로 앞에 나온 적이 있다(2026-11-29 wo03f-r1) (segs/wo-common.mjs ui)'); }
 if (!TEST && (page === 1 ? web : !web)) throw Error((page === 1 ? '둘째 페이지(결과 화면) 구간 — PAGE=1 ./run.sh …로 돌린다' : '첫 페이지(웹 VS Code) 구간 — PAGE 없이 돌린다') + ' (segs/wo-common.mjs ui)');
 return labUi(ctx);
}
export const speechEnd = async ctx => { const q = ctx.__cue; if (!ctx.rehearsal && q?.t0 != null) { const w = q.t0 + q.dur - Date.now(); if (w > 0) await ctx.sleep(w); } };
// 리허설만: 지금 화면을 <리허설 폴더>/<이름>.jpg로 남긴다(강조가 대상에 그려졌는지 눈으로 본다). 녹화 때는 아무것도 하지 않는다.
export const shot = async (ctx, name) => { if (!ctx.rehearsal) return; await ctx.sleep(300); await ctx.serial(() => ctx.p.screenshot({path: ctx.out + '/' + name + '.jpg', type: 'jpeg', quality: 60})); };
const sayOnly = async (ctx, id) => { ctx.__cue = {id, text: '', from: 0, t0: Date.now(), dur: ctx.rehearsal ? 0 : JSON.parse(await fsp.readFile(ctx.audio + '/' + id + '.json', 'utf8')).duration_ms}; };
// 말만 하는 큐(조작 없음) — 다음 기다림 말이 이 말의 끝을 알 수 있게 「지금 큐」를 적어 둔다
export async function say(ctx, id) { await ctx.say(id); await sayOnly(ctx, id); }

// ── 탐색기 · 편집기 ──
const expanded = (c, ctx, name, level) => c.serial(() => ctx.p.evaluate(({name, level}) => [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].find(e => e.getAttribute('aria-level') === String(level) && e.querySelector('.label-name')?.textContent.trim() === name)?.getAttribute('aria-expanded') ?? null, {name, level}));
// 폴더가 접혀 있으면 눌러 편다(펴져 있으면 그대로 둔다 — 앞 구간 끝 상태가 무엇이든 같은 결과)
export async function unfold(c, ctx, name, level) {
 const now = await expanded(c, ctx, name, level);
 if (now === null) stop(ctx, '탐색기에 폴더 ' + name + '(깊이 ' + level + ')가 없음');
 if (now === 'true') return;
 const q = await c.explorerRow(name, level); await c.clickAt(q.x - 34, q.y);
 await ctx.waitFor('[...document.querySelectorAll(".explorer-folders-view .monaco-list-row")].find(e => e.getAttribute("aria-level") === "' + level + '" && e.querySelector(".label-name")?.textContent.trim() === ' + JSON.stringify(name) + ')?.getAttribute("aria-expanded") === "true"', 8000);
}
// 랩 폴더 기준 경로(data/sensors.csv · app/features/expected.csv · output/schema.json)의 파일을 탐색기에서 연다(행을 누른 뒤 Enter — 촬영준비 길 4)
export async function open(c, ctx, rel) {
 const parts = rel.split('/');
 for (let i = 0; i < parts.length - 1; i++) await unfold(c, ctx, parts[i], i + 1);
 const name = parts.at(-1), level = parts.length;
 await ctx.waitFor('[...document.querySelectorAll(".explorer-folders-view .monaco-list-row")].some(e => e.getAttribute("aria-level") === "' + level + '" && e.innerText.trim() === ' + JSON.stringify(name) + ')', 8000);
 const q = await c.explorerRow(name, level); await c.clickAt(q.x - 34, q.y); await c.key('Enter');
 await ctx.waitFor('document.querySelector(".tabs-container .tab.active .label-name")?.textContent === ' + JSON.stringify(name), 8000);
 await ctx.sleep(400);
 if (await c.serial(() => ctx.p.evaluate(edScrollX)) > 0.5) stop(ctx, rel + '이 옆으로 굴린 채 열림 — 리허설이 굴려 둔 자리를 VS Code가 기억한 것이다. 그 파일을 열어 Home으로 왼쪽 끝에 두고 닫은 뒤 되돌리기를 다시 부른다');
}
// 열려 있는 탭을 앞에 둔다(탭을 누른다)
export async function tab(c, ctx, name) {
 await c.tab(name);
 await ctx.waitFor('document.querySelector(".tabs-container .tab.active .label-name")?.textContent === ' + JSON.stringify(name), 8000);
 await ctx.sleep(300);
}
// 앞에 있는 탭을 닫는다(탭의 닫기 단추)
export async function closeTab(c, ctx, name) {
 const on = await c.serial(() => ctx.p.evaluate(() => document.querySelector('.tabs-container .tab.active .label-name')?.textContent ?? null));
 if (on !== name) stop(ctx, '앞에 있는 탭이 ' + name + '이 아니라 ' + on);
 await c.clickSel('.tabs-container .tab.active .tab-actions .action-label');
 await ctx.waitFor('![...document.querySelectorAll(".tabs-container .tab .label-name")].some(e => e.textContent === ' + JSON.stringify(name) + ')', 8000);
}
export const label = name => ({sel: '.explorer-folders-view .monaco-list-row .label-name', text: name});   // 탐색기 행의 이름 글자
// 페이지 안에서 돈다: 앞에 보이는 편집기에서 편집기 줄 번호 n(~to)의 글자 자리. cell = CSV 칸 번호(0부터 — 따옴표 안의 쉼표는 칸을 나누지 않는다, 빈 칸이면 그 칸을 감싼 쉼표 둘),
// sub = 줄 안의 글 조각(pick = 몇 번째, 0부터), 둘 다 없으면 줄 전체. 꺾여 이어진 화면 줄(md)까지 한 줄로 본다. 편집기 오른쪽 밖으로 나간 글자는 보이는 데까지만.
function edLines({n, to, cell, sub, pick}) {
 const norm = s => s.replace(/\u00a0/g, ' ');
 const eds = [...document.querySelectorAll('.part.editor .editor-instance')].filter(e => e.getBoundingClientRect().width > 0);
 if (eds.length !== 1) throw Error('보이는 편집기가 ' + eds.length + '개');
 const ed = eds[0], A = ed.querySelector('.editor-scrollable').getBoundingClientRect();
 const nums = [...ed.querySelectorAll('.margin-view-overlays .line-numbers')].map(e => ({k: Number(e.textContent.trim()), t: e.getBoundingClientRect().top})).filter(x => x.k).sort((a, b) => a.t - b.t);
 const views = [...ed.querySelectorAll('.view-lines .view-line')].map(e => ({e, t: e.getBoundingClientRect().top})).sort((a, b) => a.t - b.t);
 const csv = t => { const out = []; let s = 0, q = false; for (let i = 0; i <= t.length; i++) { const ch = t[i]; if (ch === '"') q = !q; else if (i === t.length || (ch === ',' && !q)) { out.push([s, i]); s = i + 1; } } return out; };
 const rects = [];
 for (let k = n; k <= (to ?? n); k++) {
  const at = nums.findIndex(x => x.k === k);
  if (at < 0) throw Error('편집기에 ' + k + '행이 보이지 않음 — 먼저 그 행을 화면 안으로 들인다');
  const top = nums[at].t, next = nums[at + 1]?.t ?? Infinity;
  const els = views.filter(v => v.t >= top - 2 && v.t < next - 2).map(v => v.e);
  if (!els.length) throw Error(k + '행의 글 줄을 찾지 못함');
  const nodes = []; let all = '';
  for (const el of els) { const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); for (let x; (x = w.nextNode());) { nodes.push([x, all.length]); all += norm(x.data); } }
  let s = 0, e = all.length;
  if (cell != null) { const cs = csv(all); if (cell >= cs.length) throw Error(k + '행에 ' + cell + '번째 칸이 없음(칸 ' + cs.length + '개)'); [s, e] = cs[cell]; if (s === e) { s = Math.max(0, s - 1); e = Math.min(all.length, e + 1); } }
  else if (sub != null) { const hits = []; for (let i = all.indexOf(sub); i >= 0; i = all.indexOf(sub, i + 1)) hits.push(i); if (hits[pick ?? 0] == null) throw Error(k + '행에 「' + sub + '」이 ' + hits.length + '번 — ' + (pick ?? 0) + '번째가 없음'); s = hits[pick ?? 0]; e = s + sub.length; }
  if (e <= s) continue;
  // 글 조각마다 따로 잰다 — 꺾인 줄의 화면 줄은 DOM 차례가 화면 차례와 다를 수 있어, 첫 글자부터 끝 글자까지 범위 하나로 재면 범위가 뒤집혀 폭 0이 됐다(field_notes.md 23행, 리허설 rh30-wo02a)
  const ls = [], qs = [];
  for (const [x, o] of nodes) { const a = Math.max(s, o), b = Math.min(e, o + x.data.length); if (b <= a) continue; const g = document.createRange(); g.setStart(x, a - o); g.setEnd(x, b - o); qs.push(...g.getClientRects()); }
  for (const q of qs) { if (q.width <= 0 || q.height <= 0) continue; const m = q.top + q.height / 2, l = ls.find(l => m > l[1] && m < l[3]); if (l) { l[0] = Math.min(l[0], q.left); l[1] = Math.min(l[1], q.top); l[2] = Math.max(l[2], q.right); l[3] = Math.max(l[3], q.bottom); } else ls.push([q.left, q.top, q.right, q.bottom]); }
  for (const l of ls) { if (l[1] < A.top - 1 || l[3] > A.bottom + 1) throw Error(k + '행이 편집기 칸 밖으로 굴러가 있음'); const r = Math.min(l[2], A.right - 24); if (r > l[0]) rects.push([l[0], l[1], r - l[0], l[3] - l[1]]); }
 }
 if (!rects.length) throw Error(n + '행 — 편집기 안에 보이는 글자가 없음(오른쪽 밖이면 그 칸을 짚을 수 없다)');
 return {rects};
}
// 강조 대상: 편집기 줄 번호 n의 줄 · 칸 · 조각 → {rects}(띠는 줄마다, 테두리는 모두를 두르는 상자 하나)
export const ln = (c, ctx, n, o = {}) => c.serial(() => ctx.p.evaluate(edLines, {n, to: o.to ?? null, cell: o.cell ?? null, sub: o.sub ?? null, pick: o.pick ?? 0})).catch(e => stop(ctx, String(e?.message ?? e).replace(/^page\.evaluate: (Error: )?/, '').split('\n')[0]));
// 편집기에서 n~m행이 보이는 칸 안(n이 위에서 셋째 줄쯤)에 오게 굴린다. 이미 온전히 보이면 굴리지 않는다. 화살표를 편집기 빈 곳으로 먼저 옮긴다(휠은 화살표 아래 칸을 굴린다).
export async function reveal(c, ctx, n, m = n) {
 const look = () => c.serial(() => ctx.p.evaluate(() => {
  const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(e => e.getBoundingClientRect().width > 0);
  const A = ed.querySelector('.editor-scrollable').getBoundingClientRect();
  const nums = [...ed.querySelectorAll('.margin-view-overlays .line-numbers')].map(e => ({k: Number(e.textContent.trim()), b: e.getBoundingClientRect()})).filter(x => x.k && x.b.top >= A.top - 1 && x.b.bottom <= A.bottom + 1).sort((a, b) => a.k - b.k);
  return {first: nums[0]?.k ?? 1, last: nums.at(-1)?.k ?? 1, lh: nums.length > 1 ? (nums.at(-1).b.top - nums[0].b.top) / (nums.at(-1).k - nums[0].k) : 19, x: A.left + A.width * 0.62, y: A.top + A.height * 0.55};
 }));
 let v = await look(), moved = false;
 for (let k = 0; k < 14; k++) {
  if (n >= v.first && m <= v.last && (n > v.first || v.first === 1)) return;
  if (!moved) { await c.move(v.x, v.y); await c.gate(); await ctx.draw.end('굴리기'); moved = true; }   // 굴리면 그려 둔 강조가 글과 어긋나므로 먼저 지운다
  // 편집기는 휠 값의 크기와 상관없이 휠 한 번에 50px씩 구른다 — 휠 하나 보내고 0.45초씩 쉬니 27줄을 내려가는 데 5초 넘게 걸려 말보다 늦었다(wo08b-r1). 거리만큼 휠을 잇달아 보낸다
  const dy = (Math.max(1, n - 2) - v.first) * v.lh, steps = Math.max(1, Math.min(40, Math.round(Math.abs(dy) / 50)));
  for (let s = 0; s < steps; s++) { await c.serial(() => ctx.p.mouse.wheel(0, Math.sign(dy) * 50)); await ctx.sleep(35); }
  await ctx.sleep(300);
  const w = await look(); if (w.first === v.first && w.last === v.last) break; v = w;
 }
 if (!(n >= v.first && m <= v.last)) stop(ctx, '편집기를 굴려도 ' + n + '~' + m + '행이 보이는 칸에 오지 않음');
}
// 편집기 줄을 짚는 한 걸음: 그 줄을 보이는 칸에 들이고 강조한다
export async function mark(c, ctx, n, o = {}) { await reveal(c, ctx, n, o.to ?? n); await c.emph(await ln(c, ctx, n, o), {shape: o.shape ?? 'band', keep: o.keep, point: o.point}); }
// 페이지 안: 편집기 n행의 글 조각 sub가 놓인 가로 자리(편집기 밖이어도 잘리지 않은 값)와 보이는 칸의 좌우 · 세로 가운데
function edSubX({n, sub}) {
 const norm = s => s.replace(/ /g, ' ');
 const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(e => e.getBoundingClientRect().width > 0);
 if (!ed) throw Error('보이는 편집기가 없음');
 const A = ed.querySelector('.editor-scrollable').getBoundingClientRect();
 const nums = [...ed.querySelectorAll('.margin-view-overlays .line-numbers')].map(e => ({k: Number(e.textContent.trim()), t: e.getBoundingClientRect().top})).filter(x => x.k).sort((a, b) => a.t - b.t);
 const at = nums.findIndex(x => x.k === n); if (at < 0) throw Error('편집기에 ' + n + '행이 보이지 않음');
 const top = nums[at].t, next = nums[at + 1]?.t ?? Infinity;
 const els = [...ed.querySelectorAll('.view-lines .view-line')].filter(e => { const t = e.getBoundingClientRect().top; return t >= top - 2 && t < next - 2; });
 const nodes = []; let all = '';
 for (const el of els) { const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); for (let x; (x = w.nextNode());) { nodes.push([x, all.length]); all += norm(x.data); } }
 const s = all.indexOf(sub); if (s < 0) throw Error(n + '행에 「' + sub + '」이 없음');
 const pos = i => { const [x, o] = nodes.findLast(v => v[1] <= i); return [x, i - o]; };
 const g = document.createRange(), a = pos(s), b = pos(s + sub.length - 1); g.setStart(a[0], a[1]); g.setEnd(b[0], b[1] + 1);
 const r = g.getBoundingClientRect();
 return {l: r.left, r: r.right, a: A.left, b: A.right, y: A.top + A.height * 0.55};
}
// 화살표 아래 편집기를 옆으로 dx px만큼 굴린다. 편집기는 휠 값의 크기와 상관없이 휠 한 번에 50px씩 굴러서(2026-11-29 실측 — 세로도 같다) 그만큼 휠을 잇달아 보낸다.
async function wheelX(c, ctx, dx) {
 const n = Math.ceil(Math.abs(dx) / 50), d = Math.sign(dx) * 100;
 for (let i = 0; i < n; i++) await c.serial(() => ctx.p.mouse.wheel(d, 0));   // 쉬지 않고 잇달아 — 20ms씩 쉬면 1,500px에 3초가 걸려 말보다 늦었다(wo03c-r2)
 await ctx.sleep(300);
}
// 편집기 오른쪽 밖에 있는 줄 안 조각을 짚는다: n행을 보이는 칸에 들이고, 조각이 칸 안에 들 때까지 편집기를 옆으로 굴린 뒤 강조한다.
// 굴린 편집기는 그 구간 안에서 homeX로 왼쪽 끝에 돌려놓는다(keepEnd가 구간 끝의 옆 굴림을 잡는다).
export async function markX(c, ctx, n, sub, o = {}) {
 await reveal(c, ctx, n);
 const look = () => c.serial(() => ctx.p.evaluate(edSubX, {n, sub})).catch(e => stop(ctx, String(e?.message ?? e).replace(/^page\.evaluate: (Error: )?/, '').split('\n')[0]));
 let v = await look(), moved = false;
 for (let k = 0; k < 4 && (v.r > v.b - 40 || v.l < v.a + 8); k++) {
  if (!moved) { await c.move(v.a + (v.b - v.a) * 0.5, v.y); await c.gate(); await ctx.draw.end('굴리기'); moved = true; }
  await wheelX(c, ctx, (v.l + v.r) / 2 - (v.a + (v.b - v.a) * 0.45));   // 조각을 칸 가운데쯤으로(오른쪽 끝에 붙이면 미니맵 옆이라 잘 안 보인다)
  const w = await look(); if (Math.abs(w.l - v.l) < 0.5) break; v = w;
 }
 if (v.r > v.b - 24 || v.l < v.a) stop(ctx, '편집기를 옆으로 굴려도 ' + n + '행의 「' + sub + '」이 보이는 칸에 들지 않음');
 await c.emph(await ln(c, ctx, n, {sub}), {shape: o.shape ?? 'underline', keep: o.keep, point: o.point});
}
// 옆으로 굴린 편집기를 왼쪽 끝(굴린 값 0)으로 돌려놓는다. 이미 0이면 아무것도 하지 않는다.
export async function homeX(c, ctx) {
 let sx = await c.serial(() => ctx.p.evaluate(edScrollX));
 if (sx <= 0.5) return;
 const y = await c.serial(() => ctx.p.evaluate(() => { const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(e => e.getBoundingClientRect().width > 0); const A = ed.querySelector('.editor-scrollable').getBoundingClientRect(); return [A.left + A.width * 0.5, A.top + A.height * 0.55]; }));
 await c.move(y[0], y[1]); await c.gate(); await ctx.draw.end('굴리기');
 for (let k = 0; k < 4 && sx > 0.5; k++) { await wheelX(c, ctx, -sx); sx = await c.serial(() => ctx.p.evaluate(edScrollX)); }
 if (sx > 0.5) stop(ctx, '편집기를 왼쪽 끝으로 되돌리지 못함(옆 굴림 ' + sx + 'px)');
}
// 앞에 보이는 편집기의 데이터 줄(# 줄 · 칸 이름 줄 다음부터 끝까지) 번호 — Codex가 적은 줄을 셀 때
export const dataRows = async (rel) => { const t = (await fsp.readFile(LAB + '/' + rel, 'utf8')).replace(/\r/g, '').split('\n'); const head = t.findIndex(x => x.trim() && !x.startsWith('#')); return {head: head + 1, first: head + 2, last: t.length - (t.at(-1) === '' ? 1 : 0), lines: t}; };
// 파일에서 글이 starts로 시작하는 줄의 번호(편집기 줄 번호) — 하나가 아니면 멈춘다
export async function lineOf(ctx, rel, starts) {
 const t = (await fsp.readFile(LAB + '/' + rel, 'utf8')).replace(/\r/g, '').split('\n');
 const hit = t.map((x, i) => [x, i + 1]).filter(([x]) => x.startsWith(starts));
 if (hit.length !== 1) stop(ctx, rel + '에서 「' + starts + '」로 시작하는 줄이 ' + hit.length + '개 — FIND 표를 그 파일에 맞춘다');
 return hit[0][1];
}

// ── 터미널 ──
// 터미널 입력 줄에 초점을 준다(마지막 프롬프트 줄을 누른다). 터미널이 없으면 멈춘다.
export async function termFocus(c, ctx) {
 const z = () => c.serial(() => ctx.p.evaluate(() => { const a = document.activeElement; return !!a?.closest('.terminal-wrapper') && a.classList.contains('xterm-helper-textarea'); }));
 if (await z()) return;
 const q = await c.serial(() => ctx.p.evaluate(p => {
  const rows = document.querySelector('.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *)'); if (!rows || !rows.checkVisibility()) return null;
  const l = [...rows.children].filter(d => d.textContent.includes(p)).pop() ?? [...rows.children].filter(d => d.textContent.trim()).pop();
  const b = (l ?? rows).getBoundingClientRect(); return {x: Math.min(b.x + 520, b.right - 40), y: b.y + b.height / 2};
 }, PROMPT));
 if (!q) stop(ctx, '터미널이 열려 있지 않음 — 앞 구간 끝 상태를 본다');
 await c.clickAt(q.x, q.y);
 if (!(await z())) stop(ctx, '터미널을 눌러도 입력 초점이 오지 않음');
}
// 명령을 친다(typeKeys — 학생과 같은 글자, --no-open 없이). 친 뒤 Enter는 부르는 쪽이 atPhrase로 시점을 정해 c.key('Enter')로 한다.
export async function typeCmd(c, ctx, cmd) { await termFocus(c, ctx); if (NOCMD) { rep(ctx, {op: 'type', target: '터미널(WO_NOCMD — 치지 않음)', text: cmd}); return; } await c.typeKeys(cmd); }
// 터미널의 보이는 줄(빈 줄은 뺀다)
const termText = ctx => ctx.serial(() => ctx.p.evaluate(() => [...document.querySelectorAll('.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *) > div')].map(d => d.textContent.replace(/\u00a0/g, ' ').trimEnd()).filter(Boolean)));
// 결과 화면 파일의 제목(<title>) — 파일이 없거나 쓰는 중이라 끝(</html>)이 없으면 null
const pageTitle = html => html?.trimEnd().endsWith('</html>') ? /<title>([^<]*)<\/title>/.exec(html)?.[1] ?? null : null;
const resultHtml = () => fsp.readFile(LAB + '/output/result.html', 'utf8').catch(() => null);
const woDir = ctx => ctx.out.replace(/\\/g, '/').replace(/\/[^/]+$/, '') + '/_wo';   // 구간을 넘어 쓰는 기록: <구간>.end.json(keepEnd) · ran.html · ran.json(cmdDone) · since.json(send)
// Enter 뒤 그 명령이 끝나기를 기다린다: 결과 화면 파일이 그 명령의 제목으로 새로 써지고, 터미널 마지막 줄이 다시 프롬프트다(옛 출력의 「결과:」 줄에 속지 않는다).
// Codex가 일하는 동안 치는 명령이면 Codex도 제 명령을 돌려 같은 결과 파일을 덮어쓸 수 있다(06-2 ⑪ — AGENTS.md가 판단 함수를 쓰면 돌려 보이게 한다). 그래서 이 명령이 쓴 결과 화면을 _wo/ran.html에 남기고, f5가 새로 고치기 전에 파일이 그것과 다르면 되돌려 놓는다.
export async function cmdDone(ctx, since, cmd, timeout = 30000) {
 const key = cmd.replace(/^python run\.py\s*/, '') || 'sources', want = TITLE[key]; if (!want) stop(ctx, 'TITLE 표에 없는 명령: ' + cmd);
 const t0 = Date.now(); let mine = null, seen = null;
 for (;;) {
  if (await fsp.stat(LAB + '/output/result.html').then(s => s.mtimeMs, () => 0) >= since - 50) { const h = await resultHtml(), t = pageTitle(h); if (t?.startsWith(want)) mine = h; else seen = t ?? seen; }
  const ready = (await termText(ctx)).at(-1)?.endsWith(PROMPT);
  if (mine && ready) break;
  if (Date.now() - t0 > timeout) stop(ctx, '명령 「' + cmd + '」이 ' + Math.round(timeout / 1000) + '초 안에 끝나지 않음(결과 화면: ' + (mine ? '새로 씀' : seen ? '다른 명령의 「' + seen + '」' : '그대로') + ', 터미널: ' + (ready ? '프롬프트' : '도는 중') + ')');
  await ctx.sleep(100);
 }
 await fsp.mkdir(woDir(ctx), {recursive: true});
 await fsp.writeFile(woDir(ctx) + '/ran.html', mine); await fsp.writeFile(woDir(ctx) + '/ran.json', JSON.stringify({cmd: key, lab: LAB, at: since, cue: ctx.cueId}));
}
// 명령 하나를 큐 안에서: phrase를 말할 때 치고, enter를 말할 때(없으면 바로) Enter, 끝나기를 기다린다. 돌려주는 값 = Enter 시각.
// 친 글이 터미널에 그대로 있는지 본 뒤 Enter를 누른다 — Codex가 일하는 동안 웹뷰가 초점을 가져가면 글자가 빠진 명령이 돈다(글자마다의 초점 검사는 c.typeKeys).
export async function command(c, ctx, cmd, phrase = null, enter = null) {
 if (phrase) await atPhrase(ctx, phrase);
 await typeCmd(c, ctx, cmd);
 if (enter) await atPhrase(ctx, enter);
 if (NOCMD) { rep(ctx, {op: 'key', target: 'Enter(WO_NOCMD — 누르지 않음)'}); ctx.__cmdSkipped = true; return Date.now(); }
 const bare = s => s.replace(/\s/g, '');
 for (let k = 0; ; k++) {   // 긴 줄은 화면에서 꺾이므로 끝 세 줄을 빈칸 없이 이어 본다
  const tail = bare((await termText(ctx)).slice(-3).join(''));
  if (tail.endsWith(bare(PROMPT + cmd))) break;
  if (k >= 10) stop(ctx, '터미널에 친 글이 「' + cmd + '」과 다름 — Enter를 누르지 않고 멈춤(보이는 끝: ' + tail.slice(-60) + ')');
  await ctx.sleep(100);
 }
 const t = Date.now(); await c.key('Enter'); await cmdDone(ctx, t, cmd);
 return t;
}
// 터미널에서 text가 든 마지막 줄(강조 대상 — 그 줄 글자만큼)
export const termRow = text => ({sel: '.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *) > div', has: text, pick: 'last', tight: true});
// 터미널 줄 강조 — WO_NOCMD 리허설에서 앞 명령을 치지 않았으면 그 출력이 없으므로 찾지 않고 기록만 남긴다(녹화에서는 늘 찾는다)
export async function termMark(c, ctx, text, o = {}) { if (NOCMD && ctx.__cmdSkipped) { rep(ctx, {op: 'emph', target: '터미널 「' + text + '」(WO_NOCMD — 명령을 치지 않아 확인하지 않음)'}); return; } await c.emph(termRow(text), {shape: o.shape ?? 'underline', ...(o.phrase ? {phrase: o.phrase} : {}), keep: o.keep, point: o.point}); }

// ── 결과 화면(둘째 페이지) ──
// 구간 시작(녹화 전): 둘째 페이지에 이 랩의 결과 화면이 열려 있는지 보고 맨 위로 올린다. 학생 화면처럼 F5 앞의 옛 화면이다(새로 고침은 구간 안의 f5).
export async function resultStart(c, ctx, title) {
 const u = decodeURI(await c.serial(() => ctx.p.url()));   // 페이지 주소는 한글 등을 %로 바꿔 돌려준다
 if (u !== RESULT()) throw Error('둘째 페이지에 이 랩의 결과 화면(' + RESULT() + ')이 열려 있지 않음: ' + u.slice(0, 120) + ' — SEG=<구간> ./run.sh reset wo-reset.mjs (segs/wo-common.mjs)');
 if (title) { const t = await c.serial(() => ctx.p.title()); if (!t.startsWith(title)) throw Error('F5 앞의 결과 화면이 「' + title + '」가 아니라 「' + t + '」 — 앞 결과 화면 구간 끝 상태가 아님(SEG=<구간> ./run.sh reset wo-reset.mjs) (segs/wo-common.mjs)'); }
 await c.serial(() => ctx.p.evaluate(() => scrollTo(0, 0)));
}
// 학생의 F5: 둘째 페이지를 새로 읽는다(CDP로 보낸 F5 키는 file:// 문서를 다시 읽지 않았다 — 촬영준비 길 6). 새 문서에는 화살표 · 그림 층이 없으므로 같은 자리에 화살표를 다시 놓고 길잡이 그림을 다시 띄운다.
// 앞 구간에서 이 명령을 돌린 뒤 Codex가 제 명령으로 결과 파일을 덮어썼으면, 이 명령이 쓴 결과 화면(_wo/ran.html)을 되돌려 놓고 새로 읽는다 — 되돌렸다고 로그와 take 폴더(결과화면_되돌림.json)에 남긴다.
export async function f5(c, ctx, cmd, G = null) {
 const file = pageTitle(await resultHtml()), ran = await fsp.readFile(woDir(ctx) + '/ran.json', 'utf8').then(JSON.parse, () => null);
 if (!file?.startsWith(TITLE[cmd]) && ran?.cmd === cmd && ran.lab === LAB) {
  await fsp.writeFile(LAB + '/output/result.html', await fsp.readFile(woDir(ctx) + '/ran.html'));
  await fsp.writeFile(ctx.out + '/결과화면_되돌림.json', JSON.stringify({cue: ctx.cueId, cmd, overwritten: file, ran}));
  console.log('결과 화면 되돌림: 파일이 「' + file + '」로 덮여 있어 ' + ran.cue + '의 python run.py ' + cmd + ' 결과로 되돌림');
 }
 const at = await c.serial(() => ctx.p.evaluate(() => { const r = document.getElementById('recording-pointer')?.getBoundingClientRect(); return r ? {x: r.x, y: r.y} : null; }));
 await c.gate(); await ctx.draw.end('F5');
 await c.serial(() => ctx.p.reload()); await ctx.sleep(500);
 await c.installPointer(at);
 rep(ctx, {op: 'key', target: 'F5(결과 화면 새로 고침)'});
 const t = await c.serial(() => ctx.p.title());
 if (!t.startsWith(TITLE[cmd])) stop(ctx, 'F5 뒤 결과 화면 제목이 「' + TITLE[cmd] + '」로 시작하지 않음: ' + t + ' — 앞 구간에서 python run.py ' + cmd + '이 돌았는지 본다');
 if (G) { G.shown = false; await guideShow(G); }   // 「지금 여기」 동그라미도 다시 친다 — 치지 않으면 F5 앞까지 보이던 동그라미가 새로 고친 뒤 사라졌다(리허설 rh30-wo02f)
}
// 결과 화면 구간의 첫 걸음: 말을 시작하기 전에 F5로 새 결과를 띄우고, 새 결과가 선 뒤에 말한다(학생도 F5를 누르고 새 결과를 본 뒤에 읽는다).
// 말의 첫 구절에 F5를 걸었더니 새로 읽기에 1~2초가 걸려, 그동안 옛 결과가 보이는 채로 새 결과를 말했다(06-2 화면 대조 r1 — wo0327 · wo0914 등 8곳).
export async function f5Before(c, ctx, cmd, G = null) {
 if (!ctx.rehearsal) await ctx.sleep(300);   // 화면이 결과 화면으로 넘어온 뒤 한 박자 — 이음새 바로 다음 프레임에 새로 읽기가 시작되지 않게
 await f5(c, ctx, cmd, G);
 if (!ctx.rehearsal) await ctx.sleep(600);   // f5가 새 화면을 띄우고 0.5초 쉰 뒤 돌아오므로, 새 결과가 보인 뒤 약 1.1초에 말이 시작된다
}
// 결과 화면에서 get()의 대상이 화면 안(위 margin ~ 아래 margin)에 오게 휠로 굴린다(아래 · 위 모두). 화살표는 옮기지 않는다(굴리는 것은 말하지 않는다).
export async function pageTo(c, ctx, get, top = 130, bottom = 900) {
 await c.gate();
 let last = null;
 for (let n = 0; n < 40; n++) {
  const q = await get(); const y = q.y ?? q.box?.[1] ?? q.rects?.[0]?.[1];
  if (y > top && y < bottom) return q;
  if (last !== null && Math.abs(y - last) < 1) { if (y > 60 && y < 1037 - 60) return q; break; }   // 문서 끝 · 맨 위라 더 굴러가지 않으면 화면 안에 있는 것으로 됐다
  if (last === null) await ctx.draw.end('굴리기');   // 굴리면 그려 둔 강조가 글과 어긋나므로 먼저 지운다(편집기 reveal과 같다 — wo03d-r1에서 앞 밑줄이 제자리에 남은 채 내용만 올라갔다)
  last = y;
  // 남은 거리만큼(240~900px) 한 번에 굴린다 — 240px씩 0.4초 쉬며 굴리니 긴 대조 표 끝까지 5초가 걸려 대상 강조가 말보다 늦었다(wo09e-r1)
  const want = y - (top + bottom) / 2, d = Math.sign(want) * Math.min(Math.max(Math.abs(want), 240), 900);
  await c.serial(() => ctx.p.mouse.wheel(0, d)); await ctx.sleep(250);
 }
 stop(ctx, '결과 화면에서 대상이 화면 안에 오지 않음');
}
// 결과 화면 대상 재기(페이지 안 CSS px). 강조 대상 {box} · {rects}를 돌려준다.
const pageBox = (c, ctx, fn, arg, what) => c.serial(() => ctx.p.evaluate(fn, arg)).then(r => { if (r?.error) stop(ctx, what + ' — ' + r.error); return r; });
// 카드: 머리 글(b)이 title인 카드 하나의 요소들. part = 'head'(머리 글) | 'badge' | 'card'(카드 전체) | {li: '줄 이름 앞머리', chip: '조각 글'(없으면 그 줄 전체)}
export const card = (c, ctx, title, part = 'card', within = null) => pageBox(c, ctx, ({title, part, within}) => {
 const scope = within ? [...document.querySelectorAll('section')].filter(s => s.querySelector('h3')?.textContent.startsWith(within)) : [document];
 const cards = scope.flatMap(s => [...s.querySelectorAll('.card')]).filter(k => { const t = k.querySelector('.ch b')?.textContent.trim() ?? ''; return typeof title === 'string' ? t === title : t.startsWith(title.from + ' → ') && t.endsWith(' → ' + title.to); });   // title이 {from, to}면 「시작 → 읽는 말 → 종료」 머리를 시작 · 종료 클래스로 찾는다(읽는 말은 Codex가 적은 대로라 take마다 다르다)
 if (cards.length !== 1) return {error: '머리 글이 「' + (typeof title === 'string' ? title : title.from + ' → … → ' + title.to) + '」인 카드가 ' + cards.length + '개' + (within ? '(「' + within + '」 칸 안)' : '')};
 const k = cards[0]; let el = k;
 if (part === 'head') el = k.querySelector('.ch b');
 else if (part === 'ch') el = k.querySelector('.ch');   // 카드 머리 줄(제목과 줄 수 딱지) — 카드가 화면보다 길 때 카드 대신 짚는다
 else if (part === 'badge') el = k.querySelector('.ch .badge');
 else if (part?.li != null) {
  const name = l => (l.querySelector('span')?.textContent ?? l.textContent).trim(), all = [...k.querySelectorAll('li')];
  const same = all.filter(l => name(l) === part.li), li = same.length ? same : all.filter(l => name(l).startsWith(part.li));   // 같은 이름이 먼저(limit · limit_direction)
  if (li.length !== 1) return {error: '카드 「' + title + '」에서 「' + part.li + '」 줄이 ' + li.length + '개'};
  el = li[0];
  if (part.chip != null) { const ch = [...li[0].querySelectorAll('.chip')].filter(x => x.textContent.trim() === part.chip || x.textContent.includes(part.chip)); if (ch.length !== 1) return {error: '그 줄에 「' + part.chip + '」 조각이 ' + ch.length + '개'}; el = ch[0]; }
  else if (part.name) el = li[0].querySelector('span');
 }
 if (!el) return {error: '카드 「' + title + '」에 ' + JSON.stringify(part) + '이 없음'};
 const b = el.getBoundingClientRect(); return {box: [b.x, b.y, b.width, b.height], x: b.x + 20, y: b.y + b.height / 2};
}, {title, part, within}, '카드');
// 모으는 그림(gather)에서 가운데 칩 글이 mid로 시작하는 한 줄의 칸들(왼쪽 · 가운데 · 오른쪽) — 테두리 하나로 두른다. part = 'row' | 'left' | 'mid' | 'right' | {chip: '그 줄 왼쪽 · 오른쪽의 칩 글'}
export const gatherRow = (c, ctx, mid, part = 'row', within = null) => pageBox(c, ctx, ({mid, part, within}) => {
 const g = [...document.querySelectorAll('section')].filter(s => !within || s.querySelector('h3')?.textContent.startsWith(within)).flatMap(s => [...s.querySelectorAll('.gather')]);
 const own = m => [...(m.querySelector('.chip')?.childNodes ?? [])].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();   // 칩의 제 글(앞의 색 점 · 뒤의 작은 글은 뺀다)
 const mids = g.flatMap(x => [...x.querySelectorAll(':scope > .gm')]).filter(m => own(m).startsWith(mid));
 const exact = mids.filter(m => own(m) === mid);
 const pick = exact.length === 1 ? exact : mids;
 if (pick.length !== 1) return {error: '가운데가 「' + mid + '」인 줄이 ' + pick.length + '개'};
 const m = pick[0], kids = [...m.parentElement.children], i = kids.indexOf(m);
 const left = kids[i - 2], right = kids[i + 2]?.classList.contains('gr') ? kids[i + 2] : null;
 const pickEl = part === 'left' ? [left] : part === 'mid' ? [m] : part === 'right' ? [right] : part?.chip ? [...[left, right].filter(Boolean).flatMap(x => [...x.querySelectorAll('.chip')]).filter(x => x.textContent.trim() === part.chip)] : [left, m, right].filter(Boolean);
 if (!pickEl.length || pickEl.some(x => !x)) return {error: '「' + mid + '」 줄에 ' + JSON.stringify(part) + '이 없음'};
 const rs = pickEl.map(x => { const b = x.getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; });
 return {rects: rs, x: rs[0][0] + 20, y: rs[0][1] + rs[0][3] / 2};
}, {mid, part, within}, '모으는 그림');
// 대조 표(compare)에서 짝 칸(질문 · 물을 값 · 항목)이 keys인 줄의 칸. col = 0 견줌 · 1 짝 · 2 기대 · 3 실제. first = 첫째 대조 표만(질문 2 센서 값 표와 칸 머리가 같다)
export const cmpCell = (c, ctx, keys, col) => pageBox(c, ctx, ({keys, col}) => {
 const trs = [...document.querySelectorAll('.tbl.cmp tbody tr')].filter(r => { const ks = [...r.querySelectorAll('td.key span')].map(s => s.textContent.trim()); return ks.length === keys.length && keys.every((k, i) => ks[i] === k); });
 if (trs.length !== 1) return {error: '짝이 「' + keys.join(' | ') + '」인 대조 줄이 ' + trs.length + '개'};
 const b = trs[0].cells[col].getBoundingClientRect(); return {box: [b.x, b.y, b.width, b.height], x: b.x + 20, y: b.y + b.height / 2};
}, {keys, col}, '대조 표');
// 대조 표에서 짝 칸이 keys로 시작하는 보이는 줄들(질문 1 · HYD-04처럼 한 설비의 줄을 함께 짚을 때) — 화면에 하나도 없으면 멈춘다.
// all = true면 화면 밖 줄도 돌려준다(pageTo로 굴려 들일 자리를 잴 때 — cmpRows와 같다). 강조에는 보이는 줄만 쓴다
export const cmpPrefixRows = (c, ctx, keys, all = false) => pageBox(c, ctx, ({keys, all}) => {
 const out = [...document.querySelectorAll('.tbl.cmp')][0].querySelectorAll('tbody tr');
 const rs = [...out].filter(r => { const ks = [...r.querySelectorAll('td.key span')].map(s => s.textContent.trim()); return keys.every((k, i) => ks[i] === k); }).map(r => r.getBoundingClientRect()).filter(b => all || (b.top > 0 && b.bottom < innerHeight - 4)).map(b => [b.x, b.y, b.width, b.height]);
 if (!rs.length) return {error: '짝이 「' + keys.join(' | ') + '」로 시작하는 대조 줄이 ' + (all ? '없음' : '화면에 없음')};
 return {rects: rs, x: rs[0][0] + 20, y: rs[0][1] + rs[0][3] / 2};
}, {keys, all}, '대조 표');
export const cmpHead = (c, ctx, name) => pageBox(c, ctx, name => {
 const th = [...document.querySelectorAll('.tbl.cmp')][0]?.querySelectorAll('th'); const h = th && [...th].filter(e => e.textContent.trim() === name);
 if (!h || h.length !== 1) return {error: '첫째 대조 표의 칸 머리 「' + name + '」이 ' + (h?.length ?? 0) + '개'};
 const b = h[0].getBoundingClientRect(); return {box: [b.x, b.y, b.width, b.height], x: b.x + 20, y: b.y + b.height / 2};
}, name, '대조 표 칸 머리');
// 접힌 표(자세히 보기) 안에서 칸들의 글이 cells인 줄의 n번째 칸
export const foldCell = (c, ctx, h3, cells, n) => pageBox(c, ctx, ({h3, cells, n}) => {
 const box = [...document.querySelectorAll('details.more .in')].find(x => x.querySelector('h3')?.textContent.startsWith(h3));
 if (!box) return {error: '자세히 보기 안에 「' + h3 + '」 표가 없음'};
 const trs = [...box.querySelectorAll('tbody tr')].filter(r => cells.every((t, i) => t == null || r.cells[i]?.textContent.trim() === t));
 if (trs.length !== 1) return {error: '「' + h3 + '」 표에서 ' + JSON.stringify(cells) + ' 줄이 ' + trs.length + '개'};
 const b = trs[0].cells[n].getBoundingClientRect(); if (!b.width) return {error: '그 칸이 접혀 있어 보이지 않음 — 자세히 보기를 먼저 편다'};
 return {box: [b.x, b.y, b.width, b.height], x: b.x + 20, y: b.y + b.height / 2};
}, {h3, cells, n}, '접힌 표');
// 결과 화면의 노드 그림: data-id가 id인 노드 · 화살표 글(시작 → 끝)
export const node = id => ({sel: 'g.n[data-id="' + id.replace(/"/g, '\\"') + '"]'});
export const edgeText = (a, b) => ({sel: 'g.ll[data-a="' + a + '"][data-b="' + b + '"] text'});
export const verdict = () => ({sel: '.verdict strong'});
export const verdictSub = () => ({sel: '.verdict span'});
export const h3 = text => ({sel: 'h3', starts: text});

// ── Codex 패널 ──
// 새 대화를 연다(오른쪽 위 New chat 단추) — 빈 새 대화가 뜰 때까지 기다린다
export async function newChat(c, ctx) {
 const b = await codexEl(c, ctx, {label: 'New chat'});
 if (NOSEND) { await c.move(b.x, b.y); rep(ctx, {op: 'click', target: 'New chat(WO_NOSEND — 누르지 않음: 앞 대화를 그대로 두어 녹화 첫 화면이 바뀌지 않게)'}); return; }
 await c.clickAt(b.x, b.y);
 const blank = t => t.includes('Ask Codex anything') && !t.includes('Worked for');
 for (let k = 0; !blank(await c.serial(() => ctx.p.text())); k++) { if (k >= 20) stop(ctx, '새 대화를 눌러도 빈 대화가 뜨지 않음'); await ctx.sleep(500); }
}
// 부탁 글을 입력칸에 한 번에 붙여 넣는다(영상 V-14 「긴 명령은 붙여넣는다」). 초점이 Codex에 없으면 넣지 않고 멈추고, 넣은 글이 입력칸에 보이는지 본다.
export async function paste(c, ctx, text) {
 await codexFocus(c, ctx);
 await c.gate(); await ctx.draw?.end('붙여넣기');
 await c.serial(() => ctx.p.keyboard.insertText(text));
 await ctx.sleep(300);
 const seen = await codexBoxes(c, ctx, '[contenteditable=true]', text.trim().slice(0, 12));
 if (seen.length !== 1) stop(ctx, '붙여 넣은 부탁 글이 입력칸에 보이지 않음');
 rep(ctx, {op: 'type', target: 'Codex 입력칸(붙여넣기)', text});
}
// 보낸다(phrase를 말할 때). 리허설에 WO_NOSEND=1을 주면 보내지 않고 입력칸을 비운다(한도를 쓰지 않는다). 보낸 시각을 take 폴더의 since.json에 적는다(멈췄을 때 WO_SINCE로 잇는다).
// 보낸 뒤에는 답 칸을 끝까지 굴린다 — 앞 답을 짚느라 위로 굴려 둔 채 보내면 패널이 새 부탁 · 진행 표시 · 답을 따라 내려가지 않아, 기다리는 동안 진행 표시가 화면에 없었다(wo02b-r1, 영상 V-13 「전송 → 정상 진행 신호 → 결과」).
export async function send(c, ctx, phrase = null) {
 if (phrase) await atPhrase(ctx, phrase);
 if (NOSEND) {
  await c.gate();
  await c.serial(async () => { await ctx.p.keyboard.press('Control+a'); await ctx.p.keyboard.press('Backspace'); });
  rep(ctx, {op: 'key', target: '보내지 않음(WO_NOSEND) — 입력칸을 비움'});
  await toBottom(c, ctx);
  return null;
 }
 const since = await codexSubmit(c, ctx);
 await fsp.mkdir(woDir(ctx), {recursive: true});
 const head = lastSent()?.since === since ? lastSent().head : null;   // 보낸 부탁 글의 머리(lab-common codexSubmit이 남김) — 이어 찍는 take가 noteSent로 되살린다
 for (const f of [ctx.out, woDir(ctx)]) await fsp.writeFile(f + '/since.json', JSON.stringify({since, cue: ctx.cueId, head}));
 await toBottom(c, ctx);
 return since;
}
// 앞 구간에서 큐 cue가 보낸 부탁의 보낸 시각 — 기다리는 동안 명령 · 결과 화면을 다녀온 구간이 그 부탁의 답을 이어 기다릴 때 쓴다. 보내지 않은 리허설은 null, 다른 부탁이 마지막이면 멈춘다(나중에 그 구간만 다시 찍을 때는 WO_SINCE를 준다).
export async function sentAt(ctx, cue) {
 if (RESUME != null) return RESUME;
 if (ctx.rehearsal && NOSEND) return null;
 const s = await fsp.readFile(woDir(ctx) + '/since.json', 'utf8').then(JSON.parse, () => null);
 if (s?.cue !== cue) throw Error(cue + ': 마지막으로 보낸 부탁이 이 큐가 아니라 ' + (s?.cue ?? '없음') + ' — 앞 구간을 먼저 찍거나, 그 take의 since.json 값을 WO_SINCE로 준다 (segs/wo-common.mjs sentAt)');
 if (s.head) noteSent(s.since, s.head);   // 다른 take(다른 프로세스)가 보낸 부탁 — 그 글이 든 대화 기록만 읽게 되살린다
 return s.since;
}
// 답 칸을 맨 아래까지 굴린다(화살표를 답 칸 가운데로 옮긴 뒤 휠 — 굴리는 것은 말하지 않는다). 더 굴러가지 않으면 끝이다.
export async function toBottom(c, ctx) {
 const v = await codexView(c, ctx); await c.move(v.x, (v.top + v.bottom) / 2);
 for (let k = 0; k < 6; k++) { await c.serial(() => ctx.p.mouse.wheel(0, 3000)); await ctx.sleep(150); }
 await ctx.sleep(300);
}
// 답이 끝나기를 기다린다(rollout 기록의 task_complete — 촬영준비 길 9). 보내지 않은 리허설이면 기다리지 않는다. 리허설은 답을 take 폴더의 답.md로 남긴다.
export async function answer(c, ctx, since, timeout = 480000) {
 if (since == null) return {message: null, nosend: true};
 const r = await codexWait(ctx, since, timeout);
 if (ctx.rehearsal) { await c.serial(() => ctx.p.screenshot({path: ctx.out + '/답.png'})); await fsp.writeFile(ctx.out + '/답.md', r.message ?? ''); }
 return r;
}
// 기다림 말(영상 V-14) 하나: 앞 말이 끝나면 남은 강조를 걷고 큐 사이 쉼(구간의 첫 말이면 구간 쉼)까지 기다린 뒤, 답이 아직이면 말한다(fn = 그 말에 붙은 조작, 없으면 말만). 말했으면 true.
// 대본의 「기다리는 동안(`waitLines`)」은 waitSay, 「기다리는 동안(늘)」은 always(답이 먼저 와도 끝까지 한다)로 한다. 기다리는 동안 명령을 치고 결과 화면을 보고 돌아오는 차례는 촬영준비 길 9.
// 리허설은 말 길이가 0이라 늘 말하는 것으로 센다(조작 검사). lab-common의 waitLines는 조작을 받지 않아 여기 둔다.
export const always = (c, ctx, id, fn = null, at = null) => waitSay(c, ctx, null, id, fn, at);
export async function waitSay(c, ctx, since, id, fn = null, at = null) {
 await speechEnd(ctx); await ctx.draw.end('다음 기다림 말');
 if (!ctx.rehearsal) {
  const q = ctx.__cue; if (q) { const w = q.t0 + q.dur + PAUSE.cue - Date.now(); if (w > 0) await ctx.sleep(w); }
  else if (!ctx.__said && cueKey(id).seg !== '01') { ctx.__said = true; await ctx.sleep(PAUSE.segment - PAUSE.tail); }   // 구간 쉼을 먼저 쉰 뒤 답이 왔는지 본다(labUi의 ctx.say가 쉬면 그 사이 온 답을 모른다)
 }
 if (!ctx.rehearsal && since != null && (await codexDone(since)).done) return false;
 if (fn) { await ctx.say(id, fn, {gap: 0, at}); await speechEnd(ctx); await c.clearEmph(); }   // 조작이 붙은 기다림 말은 말이 끝나면 그 강조를 걷는다 — 답이 다 설 때까지 띠가 남았다가 이음새에서 사라졌다(2026-11-29 wo02a-r5 → wo02b-r2)
 else { await ctx.say(id, null, {gap: 0}); await sayOnly(ctx, id); }
 return true;
}
// Codex 답 안의 요소(FIND 표의 [CSS, 든 글, 'last' | 번호?]) — 정확히 하나여야 한다(last면 아래쪽 마지막 것, 번호면 위에서 그 번째 것 — 0부터). 상자 {x, y, w, h}(바깥 문서 CSS px).
// WO_NOSEND 리허설에서는 부탁을 보내지 않아 Codex 답이 화면에 없으므로, 답 안을 짚는 걸음은 짚지 않고 기록만 남긴다(07 wg-common의 noAnswer와 같은 길). 답을 짚는 걸음은 늘 다음 부탁을 보내기 전이라, 녹화에서 처음 짚다 못 찾고 멈춰도 보낸 부탁이 헛되지 않는다.
const noAnswer = (ctx, key) => { if (!NOSEND) return false; rep(ctx, {op: 'emph', target: 'Codex 답 FIND.' + key + '(WO_NOSEND — 보내지 않아 답이 없음, 짚지 않음)'}); return true; };
const NOBOX = {x: 0, y: 0, w: 0, h: 0, text: ''};
export async function cx(c, ctx, key) {
 if (noAnswer(ctx, key)) return NOBOX;
 const spec = FIND[key]; if (!spec) stop(ctx, 'FIND 표에 「' + key + '」이 없음');
 const [css, has, last] = spec, l = await codexBoxes(c, ctx, css, has);
 if (Number.isInteger(last)) { if (!l[last]) stop(ctx, 'Codex 답에서 「' + has + '」이 든 ' + css + '이 ' + l.length + '개 — ' + last + '번째가 없음(FIND.' + key + ')'); return l[last]; }
 if (!l.length || (l.length > 1 && last !== 'last')) stop(ctx, 'Codex 답에서 「' + has + '」이 든 ' + css + '이 ' + l.length + '개 — 녹화한 답을 보고 FIND.' + key + '를 고친다');
 return last === 'last' ? l.at(-1) : l[0];
}
export async function cxAll(c, ctx, key) {
 const [css, has, , re] = FIND[key] ?? stop(ctx, 'FIND 표에 「' + key + '」이 없음'), l = (await codexBoxes(c, ctx, css, has)).filter(b => !re || re.test(b.text));   // 넷째 칸 = 요소 글 전체에 맞출 정규식(표의 줄을 첫 칸 · 분류로 고를 때)
 if (!l.length) stop(ctx, 'Codex 답에서 「' + has + '」이 든 ' + css + '이 없음 — 녹화한 답을 보고 FIND.' + key + '를 고친다');
 return l;
}
// 그 요소가 답의 보이는 칸 안(위에서 frac 높이쯤)에 오게 굴리고 상자를 돌려준다
export const cxIn = (c, ctx, key, frac = 0.3) => codexScrollInto(c, ctx, () => cx(c, ctx, key), frac);
// 답 안 요소 강조 한 걸음
export async function cxMark(c, ctx, key, shape = 'band', o = {}) { if (noAnswer(ctx, key)) return NOBOX; const b = o.scroll === false ? await cx(c, ctx, key) : await cxIn(c, ctx, key, o.frac ?? 0.3); await c.emph(em.box(b), {shape, keep: o.keep, point: o.point}); await shot(ctx, ctx.cueId + '-' + key); return b; }   // 리허설은 짚은 화면을 그림으로 남긴다(답 안 강조가 제자리에 그려졌는지 녹화 전에 본다)
// key의 요소가 여럿인 덩어리(답 표의 줄들): 첫 것을 보이는 칸에 들인 뒤, 보이는 것을 모두 함께 짚는다
export async function cxRows(c, ctx, key, shape = 'band', o = {}) {
 if (noAnswer(ctx, key)) return;   // o.scroll === false: 이미 들여 둔 표의 줄 — 다시 들이지 않는다(들일 때마다 화살표가 답 칸 가운데를 다녀와 1.5초가 든다)
 if (o.scroll !== false) await codexScrollInto(c, ctx, async () => (await cxAll(c, ctx, key))[0], 0.2);
 const v = await codexView(c, ctx), l = (await cxAll(c, ctx, key)).filter(b => b.y >= v.top && b.y + b.h <= v.bottom);
 if (!l.length) stop(ctx, 'Codex 답에서 FIND.' + key + '의 요소가 보이는 칸에 없음');
 for (const [i, b] of l.entries()) await c.emph(em.box(b), {shape, keep: i > 0 || !!o.keep, point: i === 0});   // o.keep: 앞에 둔 강조(표 테두리 등)를 지우지 않고 줄을 더한다
 await shot(ctx, ctx.cueId + '-' + key);
}
// Codex 답의 넓은 표(답 칸보다 넓어 오른쪽 칸이 잘린 표)를 옆으로 굴려 key의 칸이 보이는 폭 안에 오게 한다. 굴리는 것은 말하지 않는다(영상 V-14).
// 표는 옆으로 굴러가는 칸(overflow-x) 안에 있어, 화살표를 over의 요소(그 표의 줄) 위에 두고 옆 휠을 보낸다(2026-11-29 wo02a-r5 질문 3 표 — 852px 표가 518px 칸에 들어 근거 칸이 잘렸다).
export async function cxRight(c, ctx, key, over) {
 if (noAnswer(ctx, key)) return;
 const a = await c.codexArea(), right = a.x + a.w - 10, o = await cx(c, ctx, over);
 const seen = async () => { const b = await cx(c, ctx, key); return b.x >= a.x && b.w >= Math.min(160, b.text.length * 6) && (!b.cut || b.w >= a.w * 0.8) ? b : null; };   // 오른쪽이 잘린 칸은 다 보일 때까지 더 굴린다(칸이 답 칸보다 넓으면 폭의 8할이 보이면 된다) — 「4, 13–14, 2」에서 멈춰 23행이 안 보였다(리허설 rh30-wo02cc)
 if (await seen()) return;
 await c.move(Math.max(a.x + 20, Math.min(right - 20, o.x + Math.min(o.w, right - o.x) / 2)), o.y + o.h / 2); await c.gate(); await ctx.draw.end('굴리기');   // 굴리면 그려 둔 강조가 글과 어긋나므로 먼저 지운다(reveal과 같다). 휠 자리는 Codex 칸 안으로 묶는다
 for (let k = 0; k < 8; k++) { await c.serial(() => ctx.p.mouse.wheel(160, 0)); await ctx.sleep(250); if (await seen()) { await ctx.sleep(300); return; } }
 stop(ctx, 'Codex 답의 표를 옆으로 굴려도 FIND.' + key + '의 칸이 보이는 폭에 오지 않음');
}
// Codex 답 안에서 옆으로 굴려 둔 칸(넓은 표)의 굴린 값들 — 되돌리기 · 구간 끝 확인용(웹뷰 프레임 안의 overflow-x 칸)
// cxRight로 옆으로 굴린 표를 왼쪽 끝으로 돌려놓는다(구간 끝 화면이 앞뒤 구간과 같은 자리 — 되돌리기는 옆 굴림을 늘 0으로 둔다, wo-reset.mjs).
export async function cxLeft(c, ctx, over) {
 if (NOSEND) return;   // 리허설에서 답을 짚지 않았으니 굴린 표도 없다
 if (!(await c.serial(() => codexScrollX(ctx.p))).length) return;   // 옆으로 굴린 표가 없으면(표가 답 칸에 다 들어 cxRight가 굴리지 않았으면) 화살표를 옮기지 않는다 — 옮기면 그려 둔 강조가 까닭 없이 지워진다
 const a = await c.codexArea(), right = a.x + a.w - 10, o = await cx(c, ctx, over);
 await c.move(Math.max(a.x + 20, Math.min(right - 20, o.x + Math.min(o.w, right - o.x) / 2)), o.y + o.h / 2); await c.gate(); await ctx.draw.end('굴리기');   // 옆으로 굴린 표에서는 줄의 왼쪽 끝이 칸 밖이라 휠 자리를 칸 안으로 묶는다(wo06d-dry2)
 for (let k = 0; k < 8; k++) { await c.serial(() => ctx.p.mouse.wheel(-160, 0)); await ctx.sleep(250); if (!(await c.serial(() => codexScrollX(ctx.p))).length) return; }
 stop(ctx, 'Codex 답의 표를 왼쪽 끝으로 돌려놓지 못함');
}
// 「답으로 돌아온다」: Codex 답 칸의 빈 곳으로 화살표를 옮긴다
export async function toAnswer(c, ctx) { const v = await codexView(c, ctx); await c.move(v.x + 120, v.top + (v.bottom - v.top) * 0.5); }

// ── 화면 위 그림: 길잡이(작은 다섯 칸 그림 + 세 역량 질문 + 남은 일) · 큰 그림들 · 글상자 ──
// 펜 그림은 한 번에 하나, 글상자도 하나다(draw.mjs). 길잡이는 펜 그림이라, 큰 그림을 그리는 큐에서는 길잡이를 걷고 그 큰 그림이 끝나면 다시 띄운다.
// 구간이 끝날 때 펜 그림 · 글상자가 떠 있으면 녹화가 멈추므로(ctrl.mjs) 구간 끝에서 걷고, 그 걷는 모습은 합성 때 잘라 낸다(seamOut이 돌려주는 cut = 걷기 직전 시각 → encode.py <take>:<cut>). 다음 구간은 녹화 전에 같은 그림을 다시 띄운다(seamIn).
const MINI = ['①\n질문', '②\n기대 답', '③\n스키마', '④\n검증', '⑤\n확인'];   // 대본 wo0152의 다섯 칸: 역량 질문 → 기대 답 → 스키마 표 → 넣기 전 검증 → 물어서 확인(③ · ⑤는 말 「셋째 칸, 스키마」 · 「물어서 확인하는 칸」과 같은 이름)
// GUIDE_VS = 웹 VS Code(탐색기 아래 빈 곳), GUIDE_RES = 결과 화면(오른쪽 위 머리 옆). 좌표는 프레임 px(1920×1080). guideDef(where)는 둘 가운데 하나를 돌려준다(덧그림.json은 wo-common.mjs#GUIDE_VS로 부른다).
// GUIDE_VS는 06-1 MINI · 07 GUIDE와 같은 꼴이다(판 위 끝 700 · 폭 366, 칸 높이 50 · 글 size 0.42 두 줄). 칸이 다섯이라 칸 폭은 64(안 폭 40 — 「기대 답」이 한 줄), 칸 사이 8이고,
// 고리는 칸에서 4만 띄운다(ringPad — 기본 12면 옆 칸 테두리를 가로지른다). 판이 06-1 · 07(높이 110)보다 높은 까닭은 칸 아래로 도는 「막히면 고친다」 화살표와 남은 일 줄(todo) 때문이다.
// 화살표 drop 26 = 머리(16)가 꺾는 깊이 안에 들고 세로 획이 거꾸로 돌지 않는 깊이(칸에서 띄움 8 + 모서리 18).
export const GUIDE_VS = {id: '길잡이', board: [56, 700, 366, 165], ringPad: 4, items: [
 ...MINI.map((t, i) => ({id: 'm' + (i + 1), kind: 'box', at: [63 + i * 72, 730, 64, 50], text: t, size: 0.42})),
 {id: 'mb', kind: 'arrow', from: 'm5', to: 'm3', route: 'under', drop: 26},
 {id: 'mbT', kind: 'text', at: [272, 812], text: '막히면 고친다', size: 0.42},
 {id: 'todo', kind: 'text', at: [68, 836], text: 'HYD-02 펌프 13 · 14행 — 뒤에서', size: 0.5, color: 'red'},
]};
export const GUIDE_RES = {id: '길잡이', board: [1080, 14, 660, 120], items: [
 ...MINI.map((t, i) => ({id: 'm' + (i + 1), kind: 'box', at: [1096 + i * 128, 30, 108, 40], text: t.replace('\n', ' '), size: 0.45})),
 {id: 'mb', kind: 'arrow', from: 'm5', to: 'm3', route: 'under', drop: 10},
 {id: 'mbT', kind: 'text', at: [1420, 88], text: '막히면 고친다', size: 0.42},
 {id: 'todo', kind: 'text', at: [1096, 108], text: 'HYD-02 펌프 13 · 14행 — 뒤에서', size: 0.5, color: 'red'},
]};
export function guideDef(where) {
 if (where === 'vs') return GUIDE_VS;
 if (where === 'res') return GUIDE_RES;
 throw Error('길잡이 자리는 vs | res — ' + where);
}
const GUIDE_BASE = ['m1', 'm2', 'm3', 'm4', 'm5', 'mb', 'mbT'];
// 녹화 전(ctx.begin 앞): 앞 구간 끝과 같은 길잡이를 띄운다(긋는 움직임 없이). items = 더 띄울 칸(todo), ring = 「지금 여기」 동그라미 칸. 조작 기록에는 남기지 않는다(큐 밖).
// 돌려주는 G = {where, items, ring, g(큐 안 조작용 — 조작 기록에 남는다), shown}.
// trace = 녹화 전부터 빨갛게 덧그어 둘 획(굽은 화살표 mb — 앞 장 넘김 그림이 「막히면 고친다」를 짚고 들어오는 구간). 덧긋기는 고리를 지운다(draw.mjs pen-mark).
export async function guideIn(c, ctx, where, {items = [], ring = null, trace = null} = {}) {
 const def = guideDef(where), base = ctx.draw.pen(def, (x, y) => c.move(x, y));
 const keep = items.filter(i => def.items.some(d => d.id === i));
 await base.show(...GUIDE_BASE, ...keep); if (ring) await base.ring(ring); if (trace) await base.trace(trace);
 return {where, items: keep, ring, def, g: c.pen(def), shown: true, ctx};
}
// 큐 안: 길잡이를 걷고(큰 그림 앞) · 다시 띄우고(같은 칸 · 같은 동그라미) · 칸을 더하고 · 지운다
export async function guideHide(G) { if (G.shown) { await G.g.hide(); G.shown = false; } }
export async function guideShow(G, ring = true) { if (G.shown) return; await G.g.show(...GUIDE_BASE, ...G.items); G.shown = true; if (ring && G.ring) await G.g.ring(G.ring); }
export async function guideRing(G, id) { G.ring = id; await G.g.ring(id); }
export async function guideAdd(G, ...ids) { const ok = ids.filter(i => G.def.items.some(d => d.id === i)); await G.g.draw(...ok); G.items.push(...ok.filter(i => !G.items.includes(i))); }
export async function guideErase(G, ...ids) { await G.g.erase(...ids); G.items = G.items.filter(i => !ids.includes(i)); }
// 구간 끝: 마지막 말이 끝나고 꼬리(400ms)를 둔 뒤 남은 강조 · 길잡이 · 다른 펜 그림 · 글상자를 걷는다. 돌려주는 값 = 합성 때 이 take를 자를 ms(걷기 직전 — encode.py <take>:<cut>).
// 다음 구간이 녹화 전에 같은 그림을 다시 띄우므로, 잘라 낸 합본에서는 그림이 이음새를 넘어 그대로 떠 있다.
export async function seamOut(c, ctx, G = null, {note = false, figs = []} = {}) {
 await speechEnd(ctx); if (!ctx.rehearsal) await ctx.sleep(PAUSE.tail);
 const marks = ctx.draw.marks.filter(h => h.end == null), n0 = ctx.draw.log.length;
 await c.clearEmph();
 for (const f of figs) await f.hide();
 if (G?.shown) await guideHide(G);
 if (note && ctx.draw.left().includes('글상자')) await c.note(null);   // 글상자를 띄우지 않은 구간(01)은 걷을 것이 없다 — 없는데 걷으면 그림 층이 멈춘다(리허설 rh30-wo01)
 const times = [...marks.map(h => h.end), ...ctx.draw.log.slice(n0).map(l => l.time)].filter(t => t != null);
 return times.length ? Math.max(0, Math.round(Math.min(...times) - 40)) : null;
}
// 첫 페이지 구간의 끝 화면(탭 · 앞 탭 · 편집기 첫 줄과 굴린 px · 탐색기에서 고른 행 · 펼친 폴더 · 터미널과 보이는 줄 · 마지막 명령)을 <work>/_wo/<구간>.end.json에 적는다 — 다음 구간을 다시 찍을 때 wo-reset.mjs가 이 화면으로 되돌린다.
// 모듈이 끝까지 돈 take만 적는다(멈춘 take는 적지 않는다). 리허설 · 녹화 모두 적고, 나중에 적은 것이 이긴다.
export async function keepEnd(c, ctx, seg) {
 if ((await c.serial(() => codexScrollX(ctx.p))).length) stop(ctx, '구간 끝에 Codex 답의 표가 옆으로 굴려진 채 남음 — 그 구간 안에서 cxLeft로 돌려놓는다(되돌리기는 옆 굴림을 0으로 둔다)');
 if (await c.serial(() => ctx.p.evaluate(edScrollX)) > 0.5) stop(ctx, '구간 끝에 편집기가 옆으로 굴려진 채 남음 — 그 구간 안에서 homeX로 돌려놓는다');
 const s = await c.serial(() => ctx.p.evaluate(p => {
  const tabs = [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent);
  const active = document.querySelector('.tabs-container .tab.active .label-name')?.textContent ?? null;
  const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(e => e.getBoundingClientRect().width > 0);
  let top = null, scroll = null;
  if (ed) { const A = ed.querySelector('.editor-scrollable').getBoundingClientRect(); top = [...ed.querySelectorAll('.margin-view-overlays .line-numbers')].map(e => ({k: Number(e.textContent.trim()), t: e.getBoundingClientRect().top})).filter(x => x.k && x.t >= A.top - 1).sort((a, b) => a.t - b.t)[0]?.k ?? null; scroll = -parseFloat(ed.querySelector('.lines-content')?.style.top ?? 'NaN'); }
  const path = [], open = []; let selected = null;
  for (const e of document.querySelectorAll('.explorer-folders-view .monaco-list-row')) { const l = Number(e.getAttribute('aria-level')); path.length = l - 1; path[l - 1] = e.querySelector('.label-name')?.textContent.trim(); if (e.getAttribute('aria-expanded') === 'true') open.push(path.slice(0, l).join('/')); if (e.classList.contains('selected')) selected = path.slice(0, l).join('/'); }
  const term = !!document.querySelector('.terminal-wrapper')?.checkVisibility();
  const termRows = [...document.querySelectorAll('.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *) > div')].map(d => d.textContent.replace(/\u00a0/g, ' ').trimEnd());   // 보이는 터미널 줄(되돌리기가 같은지 견준다)
  const cmd = termRows.map(l => { const i = l.indexOf(p); return i >= 0 ? l.slice(i + p.length).trim() : ''; }).filter(Boolean).pop() ?? null;
  const tabsX = document.querySelector('.part.editor .tabs-container')?.scrollLeft ?? null;   // 탭 줄을 옆으로 굴린 값 — 되돌리기가 탭을 닫고 다시 열면 이 값이 달라져 이음새에서 탭 줄이 튀었다(wo03e-r1 → wo03f-r2)
  return {tabs, active, top, scroll, selected, open, term, cmd, termRows, tabsX};
 }, PROMPT));
 const tops = await c.serial(() => codexTop(ctx.p));
 if (tops.length > 1) stop(ctx, '구간 끝에 Codex 대화 칸(column-reverse)이 ' + tops.length + '개 — 끝 기록에 굴린 값을 남기지 못함');
 s.cxTop = tops[0] ?? null;   // 폴더를 닫았다 다시 연 창은 Codex 칸이 대화가 아니라 작업 목록이라 대화 칸이 없다(wo10a-r1) — null로 남기고 되돌리기는 대화 칸이 없는지만 본다
 s.focus = await c.serial(() => ctx.p.evaluate(zoneInPage));   // 입력 초점 자리(codex · editor · terminal …) — 되돌리기가 되살린다. 편집기에 초점이 있으면 커서가 놓인 낱말에 회색 상자가 떠 이음새에서 튀었다(2026-11-29 02b → 02c)
 const dir = woDir(ctx);
 await fsp.mkdir(dir, {recursive: true});
 await fsp.writeFile(dir + '/' + seg + '.end.json', JSON.stringify({...s, take: ctx.out.replace(/\\/g, '/').split('/').pop(), rehearsal: !!ctx.rehearsal, at: new Date().toISOString()}, null, 1));
}
// 파일에서 parts가 모두 든 줄의 번호(편집기 줄 번호) — 하나가 아니면 멈춘다(Codex가 적은 줄을 찾을 때)
export async function lineHas(ctx, rel, ...parts) {
 const t = (await fsp.readFile(LAB + '/' + rel, 'utf8')).replace(/\r/g, '').split('\n');
 const hit = t.map((x, i) => [x, i + 1]).filter(([x]) => !x.startsWith('#') && parts.every(p => x.includes(p)));
 if (hit.length !== 1) stop(ctx, rel + '에서 「' + parts.join('」 · 「') + '」이 든 줄이 ' + hit.length + '개 — PICK 표를 Codex가 적은 파일에 맞춘다');
 return hit[0][1];
}
export async function linesHas(ctx, rel, pred) { const t = (await fsp.readFile(LAB + '/' + rel, 'utf8')).replace(/\r/g, '').split('\n'); return t.map((x, i) => [x, i + 1]).filter(([x]) => !x.startsWith('#') && pred(x)).map(([, n]) => n); }
// 줄 번호 목록을 차례로 짚는다(첫 줄만 화살표를 옮기고 나머지는 함께 둔다). 보이는 칸을 넘는 목록이면 굴리는 순간 앞 강조가 지워진다.
export async function markAll(c, ctx, ns, o = {}) { for (const [i, n] of ns.entries()) await mark(c, ctx, n, {...o, keep: i > 0 || o.keep, point: i === 0 && o.point !== false}); }
// 앞에 보이는 편집기에서 보이는 줄 전체(흐린 띠 자리 — 그림 층에는 띠가 하나뿐이다)
export async function visibleLines(c, ctx) {
 const r = await c.serial(() => ctx.p.evaluate(() => { const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(e => e.getBoundingClientRect().width > 0); const A = ed.querySelector('.editor-scrollable').getBoundingClientRect(); const ns = [...ed.querySelectorAll('.margin-view-overlays .line-numbers')].map(e => ({k: Number(e.textContent.trim()), t: e.getBoundingClientRect().top, b: e.getBoundingClientRect().bottom})).filter(x => x.k && x.t >= A.top - 1 && x.b <= A.bottom + 1).sort((a, b) => a.k - b.k); return [ns[0]?.k, ns.at(-1)?.k]; }));
 return r;
}
// 대조 표에서 견줌이 state(다름 · 같음)인 줄 — 하나가 아니면 멈춘다. col = 칸 번호
export const cmpState = (c, ctx, state, col) => pageBox(c, ctx, ({state, col}) => {
 const trs = [...document.querySelectorAll('.tbl.cmp tbody tr')].filter(r => r.dataset.st === state);
 if (trs.length !== 1) return {error: '견줌이 「' + state + '」인 대조 줄이 ' + trs.length + '개'};
 const b = trs[0].cells[col].getBoundingClientRect(); return {box: [b.x, b.y, b.width, b.height], x: b.x + 20, y: b.y + b.height / 2};
}, {state, col}, '대조 표');
// 대조 표에서 짝의 첫 조각(질문 번호)이 qs에 드는 보이는 줄들(흐린 띠 자리)
// all = true면 화면 밖 줄도 돌려준다(굴려 들일 자리를 잴 때) — 강조에는 보이는 줄만 쓴다
export const cmpRows = (c, ctx, qs, all = false) => pageBox(c, ctx, ({qs, all}) => {
 const rs = [...document.querySelectorAll('.tbl.cmp')][0].querySelectorAll('tbody tr');
 const out = [...rs].filter(r => qs.includes(r.querySelector('td.key span')?.textContent.trim())).map(r => r.getBoundingClientRect()).filter(b => all || (b.top > 0 && b.bottom < innerHeight - 4)).map(b => [b.x, b.y, b.width, b.height]);
 if (!out.length) return {error: '질문 ' + qs.join(' · ') + '의 대조 줄이 ' + (all ? '없음' : '화면에 없음')};
 return {rects: out, x: out[0][0] + 20, y: out[0][1] + out[0][3] / 2};
}, {qs, all}, '대조 표');
// 결과 화면 h3 제목이 text로 시작하는 칸의 표(tbody)에서 보이는 줄들 · n번째 칸들
export const tableRows = (c, ctx, text, n = null) => pageBox(c, ctx, ({text, n}) => {
 const s = [...document.querySelectorAll('section')].find(x => x.querySelector('h3')?.textContent.startsWith(text));
 if (!s) return {error: '「' + text + '」 칸이 없음'};
 const out = [...s.querySelectorAll('tbody tr')].map(r => (n == null ? r : r.cells[n]).getBoundingClientRect()).map(b => [b.x, b.y, b.width, b.height]);
 if (!out.length) return {error: '「' + text + '」 표에 줄이 없음'};
 return {rects: out, x: out[0][0] + 20, y: out[0][1] + out[0][3] / 2};
}, {text, n}, '결과 화면 표');
// 녹화 전: 앞 구간 끝에 떠 있던 글상자를 다시 띄운다(큐 밖)
export async function noteIn(ctx, key) { await ctx.draw.note(NOTE[key].lines, {title: NOTE[key].title, at: NOTE[key].at}); }
export const note = (c, key, lines = null) => c.note(lines ?? NOTE[key].lines, {title: NOTE[key].title, at: NOTE[key].at});

// ── 구간 틀: 구간 모듈은 `export default seg('<구간>', {…}, async (c, ctx, G) => { 큐들 })` 한 묶음이다 ──
// 틀이 하는 일: 페이지 확인(ui) → 결과 화면 구간이면 앞 결과 화면 제목 확인(from) → 길잡이(ring · items)와 글상자(note)를 앞 구간 끝과 같게 다시 띄움 → 시작 상태 확인(check) → 화살표 · 녹화 시작 →
// 결과 화면 구간이면 F5를 첫 말 앞에(f5) → 큐들 → 구간 끝(seamOut — 강조 · 길잡이 · 글상자를 걷고 자를 시각 cut을 돌려준다) → 첫 페이지 구간이면 끝 화면 기록(keepEnd).
// o = {ring: 길잡이 동그라미 칸(m1~m5), trace: 녹화 전부터 덧그어 둘 획(mb — ring 대신), items: 길잡이에 더 띄울 것(['todo']), note: 앞 구간부터 떠 있는 글상자(NOTE의 키), from: 앞 결과 화면(TITLE의 키 — null이면 안 봄), f5: 이 구간이 새로 읽는 결과 화면(TITLE의 키), guide: false면 길잡이 없이 시작, check: (c, ctx) => 시작 상태 확인}
// 큐들이 돌려준 값(답 · 걸린 시간 등)은 take 결과에 그대로 실린다.
export const seg = (name, o, body) => async ctx => {
 const S = SEGS.find(x => x.name === name); if (!S) throw Error('SEGS 표에 없는 구간: ' + name + ' (segs/wo-common.mjs seg)');
 const c = await ui(ctx, S.page);
 if (S.page === 1) await resultStart(c, ctx, o.from ? TITLE[o.from] : null);
 const G = o.guide === false ? {where: 'vs', items: [], ring: null, def: guideDef('vs'), g: c.pen(guideDef('vs')), shown: false, ctx} : await guideIn(c, ctx, S.page ? 'res' : 'vs', {items: o.items ?? [], ring: o.ring ?? null, trace: o.trace ?? null});
 if (o.note) await noteIn(ctx, o.note);
 if (o.check) await o.check(c, ctx);
 await c.installPointer(ctx.prev ? null : (S.page ? {x: 1400, y: 500} : {x: 1500, y: 600}));
 await ctx.begin();
 if (o.f5) await f5Before(c, ctx, o.f5, G);
 const r = (await body(c, ctx, G)) ?? {};
 const cut = await seamOut(c, ctx, G, {note: true});
 if (S.page === 0) await keepEnd(c, ctx, name);
 return {segment: 'wo-' + name, page: S.page, cut, ask: S.ask, aiRequests: S.ask && r.since != null ? 1 : 0, ...r};
};
// 부탁을 보내고 답까지 기다리는 구간의 뒤쪽: 「늘」 큐들 → (답이 아직일 때만) waitLines 큐들 → 답. 돌려주는 값은 take 결과에 싣는다.
// waits = [[큐 id, 조작?, at?], …](기다리는 동안(늘)), lines = [큐 id, …](기다리는 동안(`waitLines`))
export async function waitFor(c, ctx, since, waits = [], lines = []) {
 for (const [id, fn, at] of waits) await always(c, ctx, id, fn ?? null, at ?? null);
 const said = []; for (const id of lines) if (await waitSay(c, ctx, since, id)) said.push(id);
 const r = await answer(c, ctx, since);
 return {since, answer: r.message, codexMs: r.ms, used: r.used, waitLines: said};
}
export const click = (c, ctx) => codexFocus(c, ctx);                                        // Codex 입력칸을 누른다
export const py = (c, ctx, name, phrase = null, enter = null) => command(c, ctx, 'python run.py ' + name, phrase, enter);   // 터미널에 python run.py <할 일> → Enter → 끝날 때까지
export const xmark = (c, name, shape = 'band', o = {}) => c.emph(label(name), {shape, ...o});   // 탐색기 행의 이름
// 탐색기 폴더 행에 테두리 — 화살표는 그 행의 접기 화살표 자리에 둔다. 테두리의 기본 화살표 자리(오른쪽 아래 바깥)는 아래 파일 행 위라, 거기 오래 머물면 그 파일의 전체 경로 툴팁이 떠 아래 행을 가렸다(r1130-wo01: 말 끝까지 30초)
export async function xfolder(c, name, level) { const q = await c.explorerRow(name, level); await c.emph(label(name), {shape: 'box', at: {x: q.x - 34, y: q.y}}); }
export const top = (c, shape = 'underline') => c.emph(verdict(), {shape});                     // 결과 화면 맨 위 결과 줄
// 결과 화면 맨 위 결과 줄이 대본대로인지(ok = 'v-ok' | 'v-info' …) — 아니면 말하지 않고 멈춘다(대본 「Codex 답에 맞출 큐」대로 그 장면을 정한다)
export async function verdictIs(c, ctx, cls) { const st = await c.serial(() => ctx.p.evaluate(() => document.querySelector('.verdict')?.className ?? '')); if (!st.includes(cls)) stop(ctx, '결과 화면 맨 위 결과가 ' + cls + '가 아니라 「' + st + '」 — 대본의 말과 다른 결과다'); }
// 글상자를 줄 수를 늘려 가며 켠다: noteUp(c, 'cq', 2) = 앞 두 줄
export const noteUp = (c, key, n) => note(c, key, NOTE[key].lines.slice(0, n));

// 펜 그림 정의(프레임 px)
const FX = [160, 492, 824, 1156, 1488];
// 설계 흐름 다섯 칸(wo0152) — 판은 화면 가운데. 역량 질문 → 기대 답 → 스키마 표 → 넣기 전 검증 → 물어서 확인, 끝 칸에서 셋째 칸으로 돌아가는 굽은 화살표
export const FLOW = {id: '설계 흐름', board: [120, 186, 1680, 480], items: [
 {id: 'f1', kind: 'box', at: [FX[0], 330, 280, 110], text: '① 역량 질문'},
 {id: 'f2', kind: 'box', at: [FX[1], 330, 280, 110], text: '② 기대 답'},
 {id: 'f3', kind: 'box', at: [FX[2], 330, 280, 110], text: '③ 스키마 표'},
 {id: 'f4', kind: 'box', at: [FX[3], 330, 280, 110], text: '④ 넣기 전 검증'},
 {id: 'f5', kind: 'box', at: [FX[4], 330, 280, 110], text: '⑤ 물어서 확인'},
 {id: 'a12', kind: 'arrow', from: 'f1', to: 'f2'}, {id: 'a23', kind: 'arrow', from: 'f2', to: 'f3'}, {id: 'a34', kind: 'arrow', from: 'f3', to: 'f4'}, {id: 'a45', kind: 'arrow', from: 'f4', to: 'f5'},
 {id: 'back', kind: 'arrow', from: 'f5', to: 'f3', route: 'over', drop: 70},
 {id: 'backT', kind: 'text', at: [1040, 204], text: '막히면 고친다', color: 'red'},
]};
// 글상자(대본 조작 칸의 글 그대로 — 한 줄이 넓으면 둘로 나눴다). at = 왼쪽 위 프레임 px — 기본 자리(오른쪽 위)는 Codex 답 칸을 가린다.
// 편집기 줄을 짚는 동안 띄우는 글상자는 터미널 칸(y 830~)에 둔다(편집기 줄을 가리지 않게 — 그 큐에서 터미널은 짚지 않는다). 결과 화면 글상자는 짚는 결론 줄을 가리지 않는 자리.
export const NOTE = {
 cq: {title: '역량 질문', lines: ['1. HYD-01의 구성 요소마다 붙은 센서와 거기 달린 펌프(일련번호)', '2. 같은 것을 재는 센서끼리 단위 · 정상값 · 한계', '3. 펌프 축 씰 키트를 함께 쓰는 설비 — 다른 번호로 물어도'], at: [450, 700]},   // wo0251 ~ 2장 끝. 편집기 아래쪽(짚는 줄은 위쪽으로 들인다) — 리허설 프레임으로 자리를 맞춘다
 idn: {title: '식별자', lines: ['센서 = 설비 코드 + 태그', '구성 요소 = 설비 코드 + 이름', '부품 = 사내 품번'], at: [450, 470]},   // wo0356 — sensors.csv 2 · 12행 강조를 걷은 뒤 편집기 위(Codex 답 칸을 가리지 않는다)
 seat: {lines: ['자리 = 301호', '실물 = 사는 사람', '센서 = 초인종'], at: [700, 700]},   // wo0403
 prop: {title: '속성 — 받은 답', lines: ['단위 — 원자료 단위 칸 빈 줄 0', '센서 한계(limit) — 필수로 두면 걸리는 줄 30', '자료형 수 — 정상값 · 한계', '자료형 글자 — 코드 · 이름 · 태그 · 품번 · 단위'], at: [450, 470]},   // wo0456 · wo0457 — Codex 칸은 ⑦을 쓰는 중이라 ⑥ 답을 편집기 위 글상자로 보인다. 녹화 r1201d-wo04a의 ⑥ 답(단위는 「물리량 · base_unit」 줄의 「원자료 단위 빈칸 0줄」, 센서 limit 30줄)에 맞춤
 rel: {title: '관계', lines: ['설비 → 구성 요소 — 설비가 구성 요소를 가진다', '구성 요소 → 센서 — 구성 요소가 센서를 달고 있다', '센서 → 물리량 — 센서가 물리량을 잰다', '구성 요소 → 부품 — 구성 요소가 교체부품을 쓴다'], at: [450, 240]},   // wo0458 ~ wo0460 — Codex 칸은 ⑧을 쓰는 중이라 ⑦ 답을 글상자로 보인다. 녹화 r1201d-wo04b의 ⑦ 답 읽는 말(가진다 · 달고 있다 · 잰다 · 교체부품을 쓴다)에 맞춤
 self: {title: '스스로 해 보기 — 설치일이 가장 이른 설비', lines: ['속성 이름 정하기', '기대 답(네 번째 질문)', 'query로 막힘 보기', '속성 한 줄 · properties', 'parts · check · query'], at: [450, 700]},   // wo0957 · wo0958 — 말의 차례(이름 정하기 → 기대 답 → query로 막힘 → 속성 한 줄 · properties → parts · check · query) 그대로(디테일 그림 판정 06-2 25번)
};

// ── 찾는 글 표: 녹화 답 · Codex가 고친 파일에 따라 달라지는 글 — 녹화한 답을 보고 이 두 표만 고친다 ──
// FIND = Codex 답 안 요소 [웹뷰 안 CSS, 든 글, 'last'(여럿이면 아래쪽 것) | 번호(위에서 그 번째, 0부터), 줄 글 전체에 맞출 정규식(cxRows · cxAll만)]. 제목 h2 · h3, 굵은 글 strong, 목록 ul · li, 표 table · tr · th · td, 문단 p, 줄 링크 span.break-words(촬영준비 길 6).
// 지금 값은 녹화 밖 시험에서 끝까지 된 대화 t1201-wo-a17(작업 폴더 판정/시험_부탁_06-2_1201.md)의 답 꼴로 맞췄다. 02b부터 새 대화라 「대화에서 첫 것(0)」은 이 편 앞쪽 답의 것이다.
export const FIND = {
 a1T: ['table', '오일 쿨러', 0], a1Ev: ['span.break-words', 'sensors.csv 2, 3, 10행', 0], a1Pump: ['strong, td', 'KP-1904-221', 0],   // wo0254 — ① 답: 1번 표(구성 요소마다 한 줄) · 첫 줄 끝의 근거 링크(r1201d-wo02b 답은 근거 칸이 따로 없이 센서 칸 끝에 「sensors.csv 2, 3, 10행」 링크 — 표가 답 칸보다 넓어 옆으로 굴려 보인다) · 펌프 일련번호(표 아래 문단의 굵은 글)
 a2T: ['table', 'HYD-03', 0], a2Row03: ['tr', 'HYD-03', 0],   // wo0267 — ② 답: 설비마다 한 줄인 3번 표 · 그 표의 HYD-03 줄(① 표는 HYD-01만이라 HYD-03이 든 첫 표 · 첫 줄이 ② 것)
 a4Table: ['table', '정할 것', 0], a4Ev: ['th', '원자료', 0],   // wo0354 — ④ 답의 낱말 표(「정할 것」이 든 첫 표) · 원자료 칸 머리
 a4Class: ['tr', '클래스', null, /클래스[a-z]/], a4Prop: ['tr', '속성', null, /속성[a-z]/], a4Rel: ['tr', '관계', null, /관계[a-z]/], a4Todo: ['tr', '정할 것', null, /정할 것[a-z]/], a4Qty: ['tr', '같은 것을 잰다', 0],   // a17 줄 글 = 낱말 + 구분 + 파일 이름(equipment.csv …)이 이어진 글 — 「구분 바로 뒤에 파일 이름」으로 고른다. a4Todo = 「정할 것」 줄들, a4Qty = 물리량 쪽 「정할 것」 줄(녹화 r1201d-wo03b 답: 「같은 것을 잰다」)
 a6Props: ['table', '자료형', 0],   // wo0452 — ⑥ 답의 속성 표(자료형 칸이 든 첫 표)
 a10Table: ['table', '실물', 'last'], a10Count: ['strong', '35', 'last'], a10Attr: ['tr', '속성으로', 'last'], a10Unit: ['tr', '별도 클래스', 'last'], a10Rec: ['p', '추천', 'last'],   // wo0553 · wo0554 — ⑩ 답: 세 길 표(r1201d-wo05b 답은 줄바꿈 없는 2,100px 표 — 「35」가 오른쪽 밖이라 옆으로 굴려 보인다) · 빈 일련번호 35줄(표 칸 안의 굵은 글) · 속성으로 두는 길 줄 · 「실물을 별도 클래스로 둠」 줄 · 추천 문단
 a16Lines: ['ul', '현장 지시계', 'last'],   // wo0660 — ⑯ 답이 짚은 코드 줄 목록(a17: 9–10 · 12–17 · 22–40 · 45–46행)
};
// PICK = 고친 파일 · 결과 화면에서 고르는 값(편집기 줄의 앞머리 · 줄 번호 · 속성 이름). 11-30 녹화와 녹화 밖 시험 a17의 파일로 맞췄다 — 녹화한 파일을 보고 고친다.
export const PICK = {
 limitRow: 'limit',     // properties 결과 화면 「자세히 보기」의 한계 줄 이름(wo0462 — 녹화 r1201d-wo04c의 ⑧이 properties.csv에 limit으로 적음. 11-30 녹화 · 시험 a17은 limit_value)
 codeMarks: [8, 11, 18],     // wo0660: quantity_rules.py에서 Codex가 짚은 자리 셋(같이 묶기 · 냉각수는 따로 · 지시계는 붙은 곳을 따름) — 녹화 r1201d-wo06h의 ⑯ 답은 8 · 9 · 14 · 18 · 25 · 34행을 짚었다: 8행 같은 태그, 11행 냉각수 유량(9행 FS2 갈래 안), 18행 붙은 곳 묶기(place_group)
 exp2: '2,', exp04: '1,HYD-04,', expAlias: '3,PS-4510,', expNone: '3,P-PMP-SEAL-X,',   // wo0657 · wo0858 · wo0856: expected.csv에 ⑮ · ⑰ · ⑱이 더한 줄의 앞머리
 tankH07: '2,탱크 유온,HYD-07',   // wo0657: 탱크 유온 묶음의 HYD-07 값 줄(a17 30행)
 relCards: [{from: '설비', to: '구성 요소'}, {from: '구성 요소', to: '센서'}],   // wo0465: relations 결과 화면 카드(머리 = 시작 → 읽는 말 → 종료)를 시작 · 종료 클래스로 찾는다 — 읽는 말은 Codex가 relations.csv에 적은 대로라 글로 찾으면 take마다 고쳐야 했다(리허설 rh30-wo04g)
 pump01: 'KP-1904-221', pump02now: 'KP-2603-114',           // wo0559: expected.csv의 HYD-01 · HYD-02 펌프 줄에 든 일련번호
 clash: 'HYD-02:유압 펌프',  // classes 화면 「식별자가 겹친 곳」 카드의 머리(wo0359)
 seat02: 'HYD-02:주 펌프 (A)', // names 화면 그림의 HYD-02 펌프 자리 노드 id(같은 모델끼리 맞춘 이름 — wo0560)
 pumpItem: '주 펌프 (A) 실물', // query 화면 대조 표의 펌프 실물 줄의 항목(wo0857) — 기대 답에는 원자료 이름 「유압 펌프 실물」로 적혀도 대조 표의 짝 칸은 맞춘 이 이름으로 보인다(a17 result.json도 같음)
};
