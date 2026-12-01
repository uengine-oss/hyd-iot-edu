// 06-2 구간 02f(첫 페이지): expected.csv에 들어간 줄 → 터미널에 python run.py expected. Codex 부탁 없음.
// 시작: 02e 끝(③ 답이 선 화면). 끝: 터미널에 expected 결과 — 다음은 02g(PAGE=1, F5). (옛 02e)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const F = 'app/features/expected.csv';
export default W.seg('02f', {ring: 'm1', note: 'cq', check: async () => { const d = await W.dataRows(F); if (d.last < d.first) throw Error('expected.csv에 데이터 줄이 없음 — ③ 답(Codex가 적었는지 · 되물었는지)을 본다'); }}, async (c, ctx) => {
 await ctx.say('wo0259', async () => {
  await W.open(c, ctx, F); const d = await W.dataRows(F), [, last] = await W.visibleLines(c, ctx);
  await c.emph(await W.ln(c, ctx, d.first, {to: Math.min(d.last, last)}), {shape: 'band'});
  await atPhrase(ctx, '명령으로 한꺼번에'); await c.note(null);   // 역량 질문 글상자가 터미널 위에 떠 있어 치는 명령이 글상자 뒤에 가렸다(r1130-wo02eb) — 터미널로 가기 전에 걷는다(3장 첫머리에서 걷던 것을 여기로 당김)
  await W.py(c, ctx, 'expected', '터미널에 python run.py expected', '뒤에 붙인 expected가');
 }, {at: 'expected에 첫 번째와'});
});
