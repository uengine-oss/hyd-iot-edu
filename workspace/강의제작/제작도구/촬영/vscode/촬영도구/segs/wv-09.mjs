// 통합 2회차 06-1편 구간 09(첫 페이지 — 웹 VS Code): 갖춘 부탁의 답을 원자료와 맞춰 본다 — 물은 것 넷 글상자 → 파일 확인 줄 · 행 수 표(결과 화면 그림을 잠깐 나란히) · 설비코드 항목 → 엇갈린 곳 둘(TS1 × 4대 · 번호 여럿) →
// 센서 표 2 · 12 · 22 · 32행 · 메모 17행(빈 줄)과 27행 → 답 끝 문단 · 빈 입력칸. Codex를 다시 부르지 않는다(촬영준비 길 9).
// 시작: 찍어 둔 wv08-b2의 답이 선 화면(그 대화를 Codex 이력에서 다시 연다 — 그 대화는 옛 촬영 폴더 wvp-4f7cf853에 묶여 있다. 판정/도구기능_1130.md 「LABS 표」), 편집기에 field_notes.md · equipment.csv, data가 펴짐.
// 답에 맞춘 표 A는 2026-11-28 본 촬영 답 wv08-b2의 글이다 — 대본 「녹화 답에 맞출 곳」대로 녹화 전에 그 화면과 같은지 본다. 답에 그 요소가 없거나 여럿이면 그 큐 id를 대며 멈춘다.
import {labUi, atPhrase, em} from './lab-common.mjs';
import {NOTE, note, openFile, rows, lineNo, editorShow, dataLines, faint, codexInput, resultInset, cxBox, cxRects, cxScroll, toAnswer, settle, answerScroll, speechEnd, pre, seam} from './wv-common.mjs';
const A = {
 top: ['h2', '파일 확인'],                                   // wv0951 끝난 답의 맨 위 제목
 allThere: ['p', '다섯 파일은 모두'], allPhrase: '다섯 파일은 모두 data/에 있습니다',   // wv0952 파일 확인 줄
 table: 'equipment.csv',                                    // wv0952 행 수 표를 고르는 글
 key: ['li', '설비별 구성 요소와 센서 행을'], keyWord: 'equipment.csv의 설비코드',   // wv0952 「설비코드」 항목
 sameTag: ['li', 'HYD-01부터 HYD-04까지 반복'],              // wv0953 TS1 항목
 aliases: ['p', 'P-PMP-SEAL의 다른 표기는'],                 // wv0953 번호 여럿 문단
 rows: [2, 12, 22, 32], memoSaid: 17, memoReal: [27, '모두 같은 이름을 씁니다'],   // wv0954 답이 적은 센서 표 행 · 근거로 댄 메모 줄 · 그 말이 실제로 있는 줄
 lastP: ['p', '표현이 다른 행을 같은 것으로 묶을지'], lastBand: '표현이 다른 행을 같은 것으로 묶을지, 단위가 다른 측정값을 어떤 기준으로 비교할지는 자료만으로 확정되지 않아 판단이 필요합니다',   // wv0955 답 끝 문단
};

export default async ctx => {
 const c = await labUi(ctx);
 let inset = null;
 await pre(ctx, async () => {
  const S = await dataLines('sensors.csv'), M = await dataLines('field_notes.md'), real = S.map((l, n) => n && l.split(',')[1] === 'TS1' ? n : 0).filter(Boolean);
  if (real.join() !== A.rows.join()) throw Error('wv-09: 답의 TS1 행 ' + A.rows.join(' · ') + '이 실제 ' + real.join(' · ') + '과 다름 — 대본 wv0954를 그 답에 맞춘다 (segs/wv-09.mjs)');
  if (M[A.memoSaid].trim() !== '' || !M[A.memoReal[0]].includes(A.memoReal[1])) throw Error('wv-09: 메모 ' + A.memoSaid + '행이 빈 줄이 아니거나 ' + A.memoReal[0] + '행에 「' + A.memoReal[1] + '」이 없음 — 대본 wv0954와 다름 (segs/wv-09.mjs)');
  await cxBox(c, ctx, A.allThere);   // 시작 화면에 그 답이 있는지 먼저 본다
  await settle(c, ctx, {tabs: ['field_notes.md', 'equipment.csv'], active: 'equipment.csv', answer: 'end'});
  inset = await resultInset(c, ctx);   // 녹화 전: 결과 화면의 그림 칸을 찍어 둔다(임시 페이지 — 화면에 남지 않는다)
 });
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 await ctx.say('wv0951', async () => {
  await cxScroll(c, ctx, A.top, 0.03);   // 끝난 답을 맨 위로
  await atPhrase(ctx, '우리가 물은 네 가지가'); await note(c, 'asked');
 }, {at: '답이 왔습니다'});
 await ctx.say('wv0952', async () => {
  await cxScroll(c, ctx, A.allThere, 0.12); await c.emph(await cxRects(c, ctx, A.allThere, A.allPhrase), {shape: 'underline'});
  await atPhrase(ctx, '행 수도 결과 화면의 숫자와'); const t = await cxScroll(c, ctx, ['table', A.table], 0.2, true); await c.emph(em.box(t), {shape: 'box'}); await inset?.show(t.y - 40);
  await atPhrase(ctx, '표끼리는 설비 코드로'); await inset?.hide(); await cxScroll(c, ctx, A.key, 0.3, true); await c.emph(await cxRects(c, ctx, A.key, A.keyWord), {shape: 'band'});
  await atPhrase(ctx, '이론에서 본 공통 식별자가'); await c.clearEmph();
 }, {at: 'Codex는 파일이 다 있다고'});
 await ctx.say('wv0953', async () => {
  await c.note(null); await cxScroll(c, ctx, A.sameTag, 0.3, true); await c.emph(await cxRects(c, ctx, A.sameTag), {shape: 'band'});
  await atPhrase(ctx, '센서는 넷인데 이름이 하나니까'); await note(c, 'mixed', {n: 1});
  await atPhrase(ctx, '거꾸로 부품은 하나인데'); await cxScroll(c, ctx, A.aliases, 0.55); await c.emph(await cxRects(c, ctx, A.aliases), {shape: 'band'});
  await atPhrase(ctx, '적는 사람마다 다른 번호를'); await note(c, 'mixed', {n: 2});
  await speechEnd(ctx); await c.note(null);
 }, {at: 'TS1이라는 태그가 설비 네 대에'});
 await ctx.say('wv0954', async () => {
  await openFile(c, ctx, 'sensors.csv', 2); await editorShow(c, ctx, 1, A.rows[1]);
  for (const n of A.rows) { await editorShow(c, ctx, n); await c.emph(await rows(c, ctx, n), {shape: 'band'}); await c.emph(await rows(c, ctx, n, n, 'TS1'), {shape: 'underline', keep: true, point: false}); await ctx.sleep(ctx.rehearsal ? 0 : 500); }
  await atPhrase(ctx, '근거로 메모 17행을 댔습니다'); await openFile(c, ctx, 'field_notes.md', 2); await editorShow(c, ctx, A.memoSaid, A.memoReal[0]); await c.emph(lineNo(A.memoSaid), {shape: 'box'});   // 빈 줄이라 줄 번호 칸의 숫자를 두른다
  await atPhrase(ctx, '27행에 있습니다'); await c.emph(await rows(c, ctx, A.memoReal[0]), {shape: 'band'});
  await atPhrase(ctx, 'AI는 대개 이렇게 틀려요'); await c.clearEmph(); await toAnswer(c, ctx);
 }, {at: 'Codex가 적어 준 센서 표의 행들을'});
 await ctx.say('wv0955', async () => {
  await cxScroll(c, ctx, A.lastP, 0.7); await c.emph(await cxRects(c, ctx, A.lastP, A.lastBand), {shape: 'band'});
  await atPhrase(ctx, '지금은 답하지 말고'); await faint(c, ctx, await codexInput(c, ctx), {shape: 'box'});   // 비어 있는 Codex 입력칸(흐린 테두리)
 }, {at: 'Codex는 답 맨 끝에'});
 const cut = await seam(c, ctx);
 return {segment: 'wv-09', cut, next: 'wv-10(찍은 것): 이렇게 말하는 대신 이렇게', aiRequests: 0, answerScroll: await answerScroll(c, ctx)};
};
