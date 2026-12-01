// 06-2 구간 08d(첫 페이지): ⑰이 더한 expected.csv의 HYD-04 줄 묶음 → 펌프 실물 줄 → Codex 입력칸. Codex 부탁 없음(다음 08e가 ⑱을 보낸다).
// 시작: 08c 끝(⑰ 답이 선 화면). 끝: 입력 초점 Codex. 줄을 고르는 글은 PICK.exp04 — 줄 수(시험 9줄 · 11-30 녹화 7줄)는 말하지 않는다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const E = 'app/features/expected.csv';
export default W.seg('08d', {ring: 'm5'}, async (c, ctx) => {
 // 말이 11초라 파일을 말보다 먼저 열어 그 줄들을 들인다(r1130-wo08d — 말에 맞춰 열면 띠가 0.4초)
 await W.open(c, ctx, E); const ns = await W.linesHas(ctx, E, x => x.startsWith(W.PICK.exp04));
 if (!ns.length) throw Error('wo0858: expected.csv에 HYD-04로 묻는 줄이 없음 — ⑰ 답을 본다 (segs/wo-08d.mjs)');
 const unit = await W.lineHas(ctx, E, W.PICK.exp04, '(지금)');   // 펌프 실물 줄
 await W.reveal(c, ctx, ns[0], ns.at(-1));
 await ctx.say('wo0858', async () => {
  await c.emph(await W.ln(c, ctx, ns[0], {to: ns.at(-1)}), {shape: 'band'});
  await atPhrase(ctx, '펌프 자리에 달린 펌프가'); await W.mark(c, ctx, unit, {shape: 'underline', keep: true});
  await atPhrase(ctx, '세 번째 질문 차례'); await c.clearEmph(); await W.click(c, ctx);
 }, {at: 'HYD-04 줄들이 들어왔네요'});
});
