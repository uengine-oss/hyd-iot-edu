// 06-2 구간 03c(첫 페이지): Codex가 적은 classes.csv 열어 보기(의미 · 식별자 짓는 법 · 근거) → python run.py classes → 「확인 필요」(ID_만드는_법이 {칸 이름} 꼴이 아님)를 터미널과 표 머리로 읽기 → R4b(오류 글을 붙여 꼴을 고치게) → 고친 표 보기 → python run.py classes 다시.
// 시작: wo-03b 끝(R4 답이 선 화면, 앞 take를 준다). 끝: 터미널에 두 번째 classes 결과 — 다음은 wo-03d(PAGE=1, F5). 녹화 뒤 사본 SEG=03c.
// 녹화 답 wo03b-r1에 맞춘 구간(대본 wo0326 · wo0382 · wo0386 · wo0387 · wo0392 · wo0388). 리허설은 WO_NOSEND=1 WO_NOCMD=1(명령 출력을 짚는 자리는 기록만 남는다).
import {atPhrase} from './lab-common.mjs';
import fsp from 'node:fs/promises';
import {ui, RESUME, QE, PICK, NOSEND, LAB, SNAP, guideIn, seamOut, keepEnd, open, mark, markAll, markX, homeX, lineOf, dataRows, ln, visibleLines, command, termMark, paste, send, answer, waitSay, askOf} from './wo-common.mjs';

const F = 'app/features/classes.csv';
// R4b 뒤 다섯 행의 ID_만드는_법(대본 wo0387 부탁 — 칸 이름을 중괄호로, 칸 둘은 쌍점으로)
const WANT = {'설비': '{설비코드}', '구성 요소': '{설비코드}:{구성요소}', '센서': '{설비코드}:{태그}', '물리량': '{물리량}', '부품': '{품번}'};
const cells = t => { const out = []; let s = '', q = false; for (const ch of t) { if (ch === '"') q = !q; else if (ch === ',' && !q) { out.push(s); s = ''; } else s += ch; } out.push(s); return out; };
const rowsOf = text => Object.fromEntries(text.replace(/\r/g, '').split('\n').filter(x => x.trim() && !x.startsWith('#')).slice(1).map(x => { const c = cells(x); return [c[0], c]; }));

export default async ctx => {
 const c = await ui(ctx, 0);
 const d = await dataRows(F);
 if (d.last < d.first) throw Error('classes.csv에 데이터 줄이 없음 — R4 답(Codex가 적었는지 · 되물었는지)을 본다');
 const G = await guideIn(c, ctx, 'vs', {items: QE, ring: 'm2'});
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 let since = RESUME;
 if (since == null) {
  await ctx.say('wo0326', async () => {
   await open(c, ctx, F); const [, last] = await visibleLines(c, ctx);
   await c.emph(await ln(c, ctx, d.first, {to: Math.min(d.last, last)}), {shape: 'band'});
   await atPhrase(ctx, '의미 한 문장과'); await mark(c, ctx, d.head, {cell: 1, shape: 'underline'});
   await atPhrase(ctx, '센서는 설비 코드 뒤에 태그'); await mark(c, ctx, await lineOf(ctx, F, '센서,'), {sub: PICK.idSensorAsked, shape: 'underline'});
   await atPhrase(ctx, '구성 요소는 설비 코드 뒤에 이름'); await mark(c, ctx, await lineOf(ctx, F, '구성 요소,'), {sub: PICK.idCompAsked, shape: 'underline'});
   await atPhrase(ctx, '부품은 품번 하나로요'); await mark(c, ctx, await lineOf(ctx, F, '부품,'), {cell: 2, shape: 'underline'});
   await atPhrase(ctx, '근거 칸에 이유도'); await mark(c, ctx, d.head, {cell: 3, shape: 'underline'});
  }, {at: '클래스 표가 찼습니다'});
  await ctx.say('wo0382', async () => { await command(c, ctx, 'python run.py classes', 'python run.py classes입니다'); }, {at: '숫자가 맞는지는'});
  await ctx.say('wo0386', async () => {
   await termMark(c, ctx, '확인 필요');
   await atPhrase(ctx, '터미널을 읽어 보면'); await termMark(c, ctx, 'classes.csv:3', {shape: 'band'});
   await atPhrase(ctx, '쓸 수 있는 칸 이름까지'); await termMark(c, ctx, '쓸 수 있는 칸은', {phrase: '쓸 수 있는 칸은'});
   await atPhrase(ctx, '표를 열어 보면'); await open(c, ctx, F);
   await markX(c, ctx, 1, '{칸 이름}과 글자를 이은 꼴');   // 1행 설명 줄의 오른쪽 끝 — 열자마자 옆으로 굴려 「중괄호로 감싼 칸 이름과」 전에 짚는다(wo03c-r2는 구절에 맞춰 굴리기 시작해 밑줄이 3초 늦었다)
   await atPhrase(ctx, '그런데 Codex는'); await homeX(c, ctx);
   await atPhrase(ctx, '설비는 설비코드'); await mark(c, ctx, await lineOf(ctx, F, '설비,'), {cell: 2, shape: 'underline'});
   await atPhrase(ctx, '센서는 설비코드 더하기'); await mark(c, ctx, await lineOf(ctx, F, '센서,'), {sub: PICK.idSensorAsked, shape: 'underline'});
  }, {at: '숫자 대신 확인 필요가'});
  await ctx.say('wo0387', async () => {
   await paste(c, ctx, askOf('wo0387'));
   since = await send(c, ctx, '클래스 표 하나예요');
  }, {at: '원인은 이미 확인했으니'});
 }
 const waited = [];
 if (await waitSay(c, ctx, since, 'wo0392')) waited.push('wo0392');
 const r = await answer(c, ctx, since);
 if (!NOSEND) {   // 말하기 전에 R4b가 정말 그렇게 고쳤는지 본다(아니면 wo0388의 말이 틀린다 — 말하지 않고 멈춘다)
  const now = rowsOf(await fsp.readFile(LAB + '/' + F, 'utf8')), was = rowsOf(await fsp.readFile(SNAP + '/_wo-03b/' + F, 'utf8'));
  const bad = Object.entries(WANT).filter(([k, id]) => now[k]?.[2] !== id).map(([k]) => k + ' 「' + (now[k]?.[2] ?? '줄 없음') + '」')
   .concat(Object.keys(WANT).filter(k => now[k] && was[k] && (now[k][1] !== was[k][1] || now[k][3] !== was[k][3])).map(k => k + '의 의미 · 근거 칸이 바뀜'))
   .concat(Object.keys(now).length !== 5 ? ['줄이 ' + Object.keys(now).length + '개'] : []);
  if (bad.length) throw Error('wo0388: R4b 뒤 classes.csv가 대본과 다름 — 대본 wo0388을 녹화 답에 맞춘 뒤 WO_SINCE로 잇는다: ' + bad.join(' / '));
 }
 await ctx.say('wo0388', async () => {
  await atPhrase(ctx, '열어 보면'); await open(c, ctx, F);
  await atPhrase(ctx, '설비 줄은'); await mark(c, ctx, await lineOf(ctx, F, '설비,'), {cell: 2, shape: 'underline'});
  await atPhrase(ctx, '나머지 줄도'); await markAll(c, ctx, [await lineOf(ctx, F, '구성 요소,'), await lineOf(ctx, F, '센서,'), await lineOf(ctx, F, '물리량,'), await lineOf(ctx, F, '부품,')], {cell: 2, shape: 'underline'});
  await atPhrase(ctx, '의미와 근거 칸은'); await mark(c, ctx, d.head, {cell: 1, shape: 'underline'}); await mark(c, ctx, d.head, {cell: 3, shape: 'underline', keep: true, point: false});
  await command(c, ctx, 'python run.py classes', '같은 명령을 다시');
 }, {at: '고쳤다고 하네요'});
 const cut = await seamOut(c, ctx, G);
 await keepEnd(c, ctx, '03c');
 return {segment: 'wo-03c', page: 0, cut, ask: 'R4b', aiRequests: since == null ? 0 : 1, answer: r.message, codexMs: r.ms, used: r.used, waitLines: waited, next: 'wo-03d: 결과 화면(PAGE=1) F5 — 클래스와 식별자'};
};
