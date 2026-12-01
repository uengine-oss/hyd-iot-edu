// 06-2 구간 05i(첫 페이지): ⑬이 더한 expected.csv의 HYD-01 · HYD-02 펌프 줄((지금) · (지난)). Codex 부탁 없음.
// 시작: 05h 끝(⑬ 답이 선 화면). 끝: expected.csv가 앞에 있는 화면. 줄을 고르는 글은 PICK(pump01 · pump02now) — Codex가 적은 파일에 맞춘다. (옛 05e의 뒤 절반)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const E = 'app/features/expected.csv';
export default W.seg('05i', {ring: 'm3'}, async (c, ctx) => {
 // 파일을 말보다 먼저 열어 두 줄을 들인다(말이 20초에 짚을 곳이 넷 — 11-30 「되풀이된 꼴」)
 await W.open(c, ctx, E);
 const one = await W.lineHas(ctx, E, '1,HYD-01,', W.PICK.pump01), two = await W.lineHas(ctx, E, '1,HYD-02,', W.PICK.pump02now);
 await W.reveal(c, ctx, Math.min(one, two), Math.max(one, two));
 await ctx.say('wo0559', async () => {
  await W.mark(c, ctx, one);
  await atPhrase(ctx, 'HYD-02의 펌프 줄에는'); await W.mark(c, ctx, two);
  await atPhrase(ctx, '괄호 안에 지금과 지난으로'); await W.mark(c, ctx, two, {sub: '(지금)', shape: 'underline', keep: true}); await W.mark(c, ctx, two, {sub: '(지난)', shape: 'underline', keep: true, point: false});
 }, {at: '기대 답에 빼 뒀던'});
});
