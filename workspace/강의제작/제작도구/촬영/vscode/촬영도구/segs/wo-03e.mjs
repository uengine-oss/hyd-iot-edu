// 06-2 구간 03e(첫 페이지): classes.csv에 들어간 한 문장 · 식별자 · 근거 칸 → 터미널에 python run.py classes. Codex 부탁 없음.
// 시작: 03d 끝. 끝: 터미널에 classes 결과 — 다음은 03f(PAGE=1, F5).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const F = 'app/features/classes.csv';
export default W.seg('03e', {ring: 'm3', check: async () => { const d = await W.dataRows(F); if (d.last < d.first) throw Error('classes.csv에 데이터 줄이 없음 — ⑤ 답(Codex가 적었는지 · 되물었는지)을 본다'); }}, async (c, ctx) => {
 await ctx.say('wo0358', async () => {
  await W.open(c, ctx, F); const d = await W.dataRows(F);
  await W.mark(c, ctx, d.head, {cell: 1, shape: 'box'});
  await atPhrase(ctx, '식별자 짓는 법,'); await W.mark(c, ctx, d.head, {cell: 2, shape: 'box'});
  await atPhrase(ctx, '근거 칸의 이유까지'); await W.mark(c, ctx, d.head, {cell: 3, shape: 'underline'});
  await W.py(c, ctx, 'classes', 'python run.py classes로');
 }, {at: '클래스마다 무엇을 하나로'});
});
