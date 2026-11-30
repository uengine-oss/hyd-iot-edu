// 06-2 구간 06c(첫 페이지): ⑩이 적은 것 — decisions 5행 · expected의 2번 줄 묶음 · 탱크 유온의 HYD-07 줄 → Codex 입력칸. Codex 부탁 없음(다음 06d가 ⑪을 보낸다).
// 시작: 06b 끝(⑩ 답이 선 화면). 끝: 입력 초점 Codex.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const E = 'app/features/expected.csv';
export default W.seg('06c', {ring: 'm3'}, async (c, ctx) => {
 // 말이 12초인데 파일 둘을 열어 세 곳을 짚는다 — 말에 맞춰 열면 결정 표 띠가 0.0초, 2번 줄 묶음 띠가 0.4초만 떴다(r1130-wo06c). 결정 표는 말보다 먼저 열어 짚어 두고, 탱크 유온 줄 밑줄은 묶음 띠를 둔 채 긋는다
 await W.open(c, ctx, 'app/features/decisions.csv'); await W.mark(c, ctx, 5);
 await ctx.say('wo0657', async () => {
  await atPhrase(ctx, '기대 답에는 두 번째 질문 줄들이'); await W.open(c, ctx, E); const ns = await W.linesHas(ctx, E, x => x.startsWith(W.PICK.exp2));
  if (!ns.length) throw Error('wo0657: expected.csv에 2번 질문 줄이 없음 — ⑩ 답을 본다');
  await W.reveal(c, ctx, ns[0], Math.min(ns.at(-1), ns[0] + 20)); const [, last] = await W.visibleLines(c, ctx); await c.emph(await W.ln(c, ctx, ns[0], {to: Math.min(ns.at(-1), last)}), {shape: 'band'});
  await atPhrase(ctx, '탱크 유온 묶음에 이동식'); await W.mark(c, ctx, await W.lineHas(ctx, E, W.PICK.exp2 + '탱크 유온,,', 'HYD-07'), {shape: 'underline', keep: true});
  await atPhrase(ctx, '이제 규칙을 넣어 달라고'); await W.click(c, ctx);
 }, {at: '결정 표에 둘째 줄이'});
});
