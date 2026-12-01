// 06-2 구간 08f(첫 페이지): ⑱이 더한 줄 — PS-4510 줄 · 없는 품번 줄(「없음」) → 터미널에 python run.py query. Codex 부탁 없음.
// 시작: 08e 끝(⑱ 답이 선 화면). 끝: 터미널에 query 결과 — 다음은 08g(PAGE=1). 줄을 고르는 글은 PICK(expAlias · expNone). (옛 08d — HYD-04 줄은 08d로 나뉨)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const E = 'app/features/expected.csv';
export default W.seg('08f', {ring: 'm5'}, async (c, ctx) => {
 // 말 첫 문장(4초)에 두 곳을 짚는다 — 파일은 말보다 먼저 열어 그 줄들을 들여 두고, 띠는 앞 것을 둔 채 더한다(r1130-wo08d)
 await W.open(c, ctx, E);
 const alias = await W.lineOf(ctx, E, W.PICK.expAlias), none = await W.lineOf(ctx, E, W.PICK.expNone);
 await W.reveal(c, ctx, Math.min(alias, none), Math.max(alias, none));
 await ctx.say('wo0856', async () => {
  await W.mark(c, ctx, alias);
  await atPhrase(ctx, '없는 품번 줄도'); await W.mark(c, ctx, none, {keep: true});
  await atPhrase(ctx, '없는 품번 줄의 답은 없음으로'); await W.mark(c, ctx, none, {sub: '없음', shape: 'underline', keep: true, point: false});
  await W.py(c, ctx, 'query', 'python run.py query로');
 }, {at: 'PS-4510 줄과'});
});
