// 06-2 구간 03g(첫 페이지): 속성 표를 적었다는 R6 답을 받아 python run.py properties → 「확인 필요」(근거 칸 문장 속 쉼표로 칸이 밀림)를 터미널과 표로 읽기 → R6b(오류 글을 붙여 쉼표가 든 값을 큰따옴표로) → 고친 표 보기 → properties 다시.
// 시작: wo-03f 끝(R6 답이 선 화면, 앞 take를 준다). 끝: 터미널에 두 번째 properties 결과 — 다음은 wo-03h(PAGE=1). 녹화 뒤 사본 SEG=03g. 큐 wo0383은 대본 wo0331을 나눈 앞쪽(판정 문서 「막힌 곳 ①」).
// 녹화 답 wo03f-r2에 맞춘 구간(대본 wo0383 · wo0389 · wo0397 · wo0398 · wo0399). 리허설은 WO_NOSEND=1 WO_NOCMD=1(명령 출력을 짚는 자리는 기록만 남는다).
import {atPhrase} from './lab-common.mjs';
import fsp from 'node:fs/promises';
import {ui, RESUME, QE, NOSEND, LAB, SNAP, guideIn, seamOut, keepEnd, dataRows, open, mark, markAll, markX, homeX, command, termMark, paste, send, answer, waitSay, askOf} from './wo-common.mjs';

const F = 'app/features/properties.csv';
const COMMA = [7, 10, 11, 17, 19];   // R6 답(wo03f-r2)에서 근거 칸에 쉼표가 든 줄(4행 말고) — 대본 wo0389 · wo0399
// 따옴표를 따르는 CSV 줄 나누기
const cells = t => { const out = []; let s = '', q = false; for (const ch of t) { if (ch === '"') q = !q; else if (ch === ',' && !q) { out.push(s); s = ''; } else s += ch; } out.push(s); return out; };
export default async ctx => {
 const c = await ui(ctx, 0);
 const d = await dataRows(F);
 if (d.last < d.first) throw Error('properties.csv에 데이터 줄이 없음 — R6 답(Codex가 적었는지 · 되물었는지)을 본다');
 const G = await guideIn(c, ctx, 'vs', {items: [...QE, 'todo'], ring: 'm2'});
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 let since = RESUME;
 if (since == null) {
  await ctx.say('wo0383', async () => { await command(c, ctx, 'python run.py properties', 'python run.py properties로', '확인해 봅니다'); }, {at: '속성 표도 다 적었다니'});
  await ctx.say('wo0389', async () => {
   await termMark(c, ctx, '확인 필요');
   await atPhrase(ctx, '터미널을 보면'); await termMark(c, ctx, 'properties.csv:4', {shape: 'band'});
   await atPhrase(ctx, '표를 열어서'); await open(c, ctx, F); await mark(c, ctx, 4);
   await atPhrase(ctx, '근거 칸에 적은 문장 안에'); await markX(c, ctx, 4, '수로,'); await markX(c, ctx, 4, '있고,', {keep: true, point: false});
   await atPhrase(ctx, '사람 눈에는'); await homeX(c, ctx);
   await atPhrase(ctx, '아래쪽 몇 줄도'); await markAll(c, ctx, COMMA, {shape: 'band'});
  }, {at: '이번에도 확인 필요가'});
  await ctx.say('wo0397', async () => {
   await paste(c, ctx, askOf('wo0397'));
   since = await send(c, ctx, '그대로 두라고 했어요');
  }, {at: '이것도 고칠 방법까지'});
 }
 const waited = [];
 if (await waitSay(c, ctx, since, 'wo0398')) waited.push('wo0398');
 const r = await answer(c, ctx, since);
 if (!NOSEND) {   // 말하기 전에 R6b가 정말 쉼표가 든 값만 감쌌는지 본다(아니면 wo0399의 말이 틀린다 — 말하지 않고 멈춘다)
  const now = (await fsp.readFile(LAB + '/' + F, 'utf8')).replace(/\r/g, '').split('\n'), was = (await fsp.readFile(SNAP + '/_wo-03f/' + F, 'utf8')).replace(/\r/g, '').split('\n');
  const bad = [];
  for (let i = d.first - 1; i < Math.max(now.length, was.length); i++) {
   if (!(now[i] ?? '').trim() && !(was[i] ?? '').trim()) continue;
   const raw = was[i] ?? '', w = raw.includes('"') ? cells(raw) : raw.split(','), a = cells(now[i] ?? ''), want = [...w.slice(0, 6), w.slice(6).join(',')];   // R6 때 이미 따옴표로 감싼 줄(13 · 14행)은 따옴표를 따라 나눈다(wo03g-r1이 이 줄을 「바뀜」으로 잘못 걸어 멈췄다)
   if (a.length !== 7) bad.push((i + 1) + '행 ' + a.length + '칸');
   else if (a.join('\u0001') !== want.join('\u0001')) bad.push((i + 1) + '행 글자가 바뀜');
  }
  if (bad.length) throw Error('wo0399: R6b 뒤 properties.csv가 대본과 다름 — 대본 wo0399를 녹화 답에 맞춘 뒤 WO_SINCE로 잇는다: ' + bad.join(' / '));
 }
 await ctx.say('wo0399', async () => {
  await atPhrase(ctx, '열어 보면'); await open(c, ctx, F); await mark(c, ctx, 4, {cell: 6, shape: 'underline'});
  await atPhrase(ctx, '쉼표가 든 근거 문장들이'); await markAll(c, ctx, COMMA, {cell: 6, shape: 'underline', keep: true, point: false});
  await command(c, ctx, 'python run.py properties', '다시 돌려 보죠');
 }, {at: '고쳤다고 하네요'});
 const cut = await seamOut(c, ctx, G);
 await keepEnd(c, ctx, '03g');
 return {segment: 'wo-03g', page: 0, cut, ask: 'R6b', aiRequests: since == null ? 0 : 1, answer: r.message, codexMs: r.ms, used: r.used, waitLines: waited, next: 'wo-03h: 결과 화면(PAGE=1) F5 — 속성과 자료형'};
};
