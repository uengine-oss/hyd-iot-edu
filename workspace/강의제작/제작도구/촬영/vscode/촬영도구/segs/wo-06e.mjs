// 06-2 구간 06e(첫 페이지): ⑮가 더한 expected.csv의 2번 줄 묶음 → 묶음마다 센서 목록 줄 → 탱크 유온의 HYD-07 값 줄 → Codex 입력칸. Codex 부탁 없음(다음 06f가 ⑯을 보낸다).
// 시작: 06d 끝(⑮ 답이 선 화면). 끝: 입력 초점 Codex. 줄은 PICK(exp2 · tankH07)로 고른다 — Codex가 적은 파일에 맞춘다. (옛 06c — 결정 표는 06c로 나뉨)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const E = 'app/features/expected.csv';
export default W.seg('06e', {ring: 'm3'}, async (c, ctx) => {
 // 말이 16초에 짚을 곳이 셋이라 파일을 말보다 먼저 열어 2번 줄들을 들인다(11-30 「되풀이된 꼴」)
 await W.open(c, ctx, E); const ns = await W.linesHas(ctx, E, x => x.startsWith(W.PICK.exp2));
 if (!ns.length) throw Error('wo0657: expected.csv에 2번 질문 줄이 없음 — ⑮ 답을 본다 (segs/wo-06e.mjs)');
 const lists = await W.linesHas(ctx, E, x => x.startsWith(W.PICK.exp2) && x.split(',')[2] === '');   // 항목이 빈 줄 = 묶음마다 센서 목록 줄(expected.csv 1행 설명)
 await W.reveal(c, ctx, ns[0], Math.min(ns.at(-1), ns[0] + 20));
 await ctx.say('wo0657', async () => {
  const [, last] = await W.visibleLines(c, ctx); await c.emph(await W.ln(c, ctx, ns[0], {to: Math.min(ns.at(-1), last)}), {shape: 'band'});
  await atPhrase(ctx, '센서 목록 줄이'); await W.markAll(c, ctx, lists, {shape: 'underline', keep: true});
  await atPhrase(ctx, '탱크 유온 묶음에는 이동식'); await W.mark(c, ctx, await W.lineOf(ctx, E, W.PICK.tankH07), {shape: 'underline', keep: true});
  await atPhrase(ctx, '이제 규칙을 코드에 넣어 달라고'); await W.click(c, ctx);
 }, {at: '기대 답에 두 번째 질문 줄들이'});
});
