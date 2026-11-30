// 06-2 구간 08d(첫 페이지): ⑫가 더한 줄 — HYD-04 줄들 · PS-4510 줄 · 없는 품번 줄(「없음」) → 터미널에 python run.py query. Codex 부탁 없음.
// 시작: 08c 끝(⑫ 답이 선 화면). 끝: 터미널에 query 결과 — 다음은 08e(PAGE=1). 줄을 고르는 글은 PICK(exp04 · expAlias · expNone).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const E = 'app/features/expected.csv';
export default W.seg('08d', {ring: 'm5'}, async (c, ctx) => {
 // 말 첫 문장(4초)에 세 곳을 짚는다 — 말에 맞춰 파일을 열면 HYD-04 줄 띠와 PS-4510 줄 띠가 0.4초씩만 떴다(r1130-wo08d). 파일은 말보다 먼저 열어 그 줄들을 들여 두고, 띠는 앞 것을 둔 채 더한다
 await W.open(c, ctx, E); const ns = await W.linesHas(ctx, E, x => x.startsWith(W.PICK.exp04));
 if (!ns.length) throw Error('wo0856: expected.csv에 HYD-04로 묻는 줄이 없음 — ⑫ 답을 본다');
 const alias = await W.lineOf(ctx, E, W.PICK.expAlias), none = await W.lineOf(ctx, E, W.PICK.expNone);
 await W.reveal(c, ctx, Math.min(ns[0], alias, none), Math.max(ns.at(-1), alias, none));
 await ctx.say('wo0856', async () => {
  await c.emph(await W.ln(c, ctx, ns[0], {to: ns.at(-1)}), {shape: 'band'});
  await atPhrase(ctx, 'PS-4510 줄,'); await W.mark(c, ctx, alias, {keep: true});
  await atPhrase(ctx, '없는 품번 줄이'); await W.mark(c, ctx, none, {keep: true}); await W.mark(c, ctx, none, {sub: '없음', shape: 'underline', keep: true, point: false});
  await W.py(c, ctx, 'query', 'python run.py query로');
 }, {at: 'HYD-04 줄들과'});
});
