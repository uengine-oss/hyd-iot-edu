// 06-2 구간 06i(첫 페이지): ⑯ 답이 짚은 코드 줄 셋을 quantity_rules.py에서 봄 → 터미널에 python run.py quantities. Codex 부탁 없음.
// 시작: 06h 끝(⑯ 답이 선 화면). (옛 06g) 짚는 줄은 PICK.codeMarks — 녹화한 답이 짚은 줄(구간으로 짚었으면 그 구간에서 읽히는 주석 줄)에 맞춘다. Codex가 애매한 센서를 물어 왔으면 대본 「Codex 답에 맞출 큐」대로 그 장면을 먼저 정한다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('06i', {ring: 'm3', check: (c, ctx) => W.cx(c, ctx, 'a16Lines')}, async (c, ctx) => {
 const R = 'app/features/quantity_rules.py', [a, b, d] = W.PICK.codeMarks;
 // 말 24초에 파일을 열고 세 줄을 짚는다 — 「줄뿐입니다」 뒤에 열면 여는 데 6초가 걸려 앞 두 줄의 띠가 0.4초씩만 떴다(r1130-wo06g). 말 첫머리에 파일을 열어 세 줄을 들여 두고, 줄 띠는 앞 것을 둔 채 더한다
 await ctx.say('wo0660', async () => {
  await W.open(c, ctx, R); if (Math.max(a, b, d) - Math.min(a, b, d) <= 24) await W.reveal(c, ctx, Math.min(a, b, d), Math.max(a, b, d));
  await atPhrase(ctx, 'Codex가 짚어 준 줄뿐입니다'); await W.cxMark(c, ctx, 'a16Lines', 'box');
  await atPhrase(ctx, '태그가 같으면 같이 묶는다는 규칙이'); await W.mark(c, ctx, a);
  await atPhrase(ctx, '냉각수를 따로 두는 줄'); await W.mark(c, ctx, b, {keep: true});
  await atPhrase(ctx, '지시계가 달린 장치를 따르는'); await W.mark(c, ctx, d, {keep: true});
  await W.py(c, ctx, 'quantities', 'python run.py quantities로');
 }, {at: '코드가 채워졌네요'});
});
