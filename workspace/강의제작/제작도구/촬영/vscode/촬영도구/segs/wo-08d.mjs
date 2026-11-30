// 06-2 구간 08d(첫 페이지): ⑫가 더한 줄 — HYD-04 줄들 · PS-4510 줄 · 없는 품번 줄(「없음」) → 터미널에 python run.py query. Codex 부탁 없음.
// 시작: 08c 끝(⑫ 답이 선 화면). 끝: 터미널에 query 결과 — 다음은 08e(PAGE=1). 줄을 고르는 글은 PICK(exp04 · expAlias · expNone).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const E = 'app/features/expected.csv';
export default W.seg('08d', {ring: 'm5'}, async (c, ctx) => {
 await ctx.say('wo0856', async () => {
  await W.open(c, ctx, E); const ns = await W.linesHas(ctx, E, x => x.startsWith(W.PICK.exp04));
  if (!ns.length) throw Error('wo0856: expected.csv에 HYD-04로 묻는 줄이 없음 — ⑫ 답을 본다');
  await W.reveal(c, ctx, ns[0], ns.at(-1)); await c.emph(await W.ln(c, ctx, ns[0], {to: ns.at(-1)}), {shape: 'band'});
  await atPhrase(ctx, 'PS-4510 줄,'); await W.mark(c, ctx, await W.lineOf(ctx, E, W.PICK.expAlias));
  await atPhrase(ctx, '없는 품번 줄이'); const n = await W.lineOf(ctx, E, W.PICK.expNone); await W.mark(c, ctx, n); await W.mark(c, ctx, n, {sub: '없음', shape: 'underline', keep: true, point: false});
  await W.py(c, ctx, 'query', 'python run.py query로');
 }, {at: 'HYD-04 줄들과'});
});
