// 06-2 구간 09(첫 페이지): 새 질문은 학생이 — 길잡이의 굽은 화살표 → equipment.csv 설치일 칸 → 「스스로 해 보기」 글상자를 한 줄씩. Codex 부탁 없음(㉮ ㉯는 보내지 않는다).
// 시작: 08d 끝 화면(08e는 둘째 페이지). 끝: 글상자를 걷은 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('09', {ring: 'm5'}, async (c, ctx, G) => {
 await ctx.say('wo0957', async () => {
  await G.g.trace('mb');
  await atPhrase(ctx, '설비 대장에 설치일 칸은'); await W.open(c, ctx, 'data/equipment.csv'); await W.mark(c, ctx, 1, {cell: 7, shape: 'box'});
  await atPhrase(ctx, '먼저 설치일을 담을 속성 이름을'); await W.noteUp(c, 'self', 1);
  await atPhrase(ctx, 'query를 돌려서 정말 막히는지'); await W.noteUp(c, 'self', 2);
  await atPhrase(ctx, '속성 표에 설치일 한 줄을'); await W.noteUp(c, 'self', 3);
  await atPhrase(ctx, 'parts로 다시 만들고'); await W.noteUp(c, 'self', 4);
 }, {at: '스키마는 한 번 정하면'});
 await ctx.say('wo0958', async () => { await W.speechEnd(ctx); await c.note(null); }, {at: '새 질문이 먼저 오고'});
});
