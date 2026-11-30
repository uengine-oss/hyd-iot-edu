// 06-2 구간 06g(첫 페이지): ⑪ 답이 짚은 코드 줄 셋을 quantity_rules.py에서 봄 → 터미널에 python run.py quantities. Codex 부탁 없음.
// 시작: 06f 끝(⑪ 답이 선 화면). 짚는 줄은 PICK.codeMarks — 녹화한 답이 짚은 줄(구간으로 짚었으면 그 구간에서 읽히는 주석 줄)에 맞춘다. Codex가 애매한 센서를 물어 왔으면 대본 「Codex 답에 맞출 큐」대로 그 장면을 먼저 정한다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('06g', {ring: 'm3', check: (c, ctx) => W.cx(c, ctx, 'a11Lines')}, async (c, ctx) => {
 const R = 'app/features/quantity_rules.py', [a, b, d] = W.PICK.codeMarks;
 await ctx.say('wo0660', async () => {
  await W.cxMark(c, ctx, 'a11Lines', 'box');
  await atPhrase(ctx, '태그가 같으면 같이 묶는다는 규칙이'); await W.open(c, ctx, R); if (Math.max(a, b, d) - Math.min(a, b, d) <= 24) await W.reveal(c, ctx, Math.min(a, b, d), Math.max(a, b, d)); await W.mark(c, ctx, a);   // 세 줄이 한 화면에 들면 먼저 함께 들인다(줄마다 굴리면 앞 강조가 지워지고 화면이 세 번 튄다)
  await atPhrase(ctx, '냉각수를 따로 두는 줄'); await W.mark(c, ctx, b);
  await atPhrase(ctx, '지시계가 달린 장치를 따르는'); await W.mark(c, ctx, d);
  await W.py(c, ctx, 'quantities', 'python run.py quantities로');
 }, {at: 'Codex가 짚어 준 줄뿐입니다'});
});
