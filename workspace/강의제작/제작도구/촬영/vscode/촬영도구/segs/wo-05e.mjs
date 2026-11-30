// 06-2 구간 05e(첫 페이지): ⑨가 고친 표들을 열어 본다 — decisions 4행 · row_rules 13행 줄 · expected의 HYD-01 · HYD-02 펌프 줄((지금) · (지난)) · classes 실물 줄 · relations 자리 → 실물 줄(1:N). Codex 부탁 없음.
// 시작: 05d 끝(⑨ 답이 선 화면). 줄을 고르는 글은 PICK(pump01 · pump02now) — Codex가 적은 파일에 맞춘다. 대본과 다르게 적혔으면(괄호 꼴 · 1:N) 대본 「Codex 답에 맞출 큐」대로 말을 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const X = 'app/features/';
export default W.seg('05e', {ring: 'm3'}, async (c, ctx) => {
 await ctx.say('wo0559', async () => {
  await W.open(c, ctx, X + 'decisions.csv'); await W.mark(c, ctx, 4);
  await atPhrase(ctx, 'row_rules에는 13행이'); await W.open(c, ctx, X + 'row_rules.csv'); await W.mark(c, ctx, await W.lineHas(ctx, X + 'row_rules.csv', 'components.csv', '13'));
  await atPhrase(ctx, '기대 답에는 빼 뒀던'); await W.open(c, ctx, X + 'expected.csv'); await W.mark(c, ctx, await W.lineHas(ctx, X + 'expected.csv', '1,HYD-01,', W.PICK.pump01));
  await atPhrase(ctx, 'HYD-02의 펌프 줄에는'); const n = await W.lineHas(ctx, X + 'expected.csv', '1,HYD-02,', W.PICK.pump02now); await W.mark(c, ctx, n);
  await atPhrase(ctx, '괄호 안에 지금과 지난으로'); await W.mark(c, ctx, n, {sub: '(지금)', shape: 'underline', keep: true}); await W.mark(c, ctx, n, {sub: '(지난)', shape: 'underline', keep: true, point: false});
  await atPhrase(ctx, '클래스 표에는 일련번호로'); await W.open(c, ctx, X + 'classes.csv'); await W.mark(c, ctx, await W.lineOf(ctx, X + 'classes.csv', '실물,'));
  await atPhrase(ctx, '관계 표에는 펌프 자리에서'); await W.open(c, ctx, X + 'relations.csv'); const r = await W.lineHas(ctx, X + 'relations.csv', '구성 요소', '실물'); await W.mark(c, ctx, r);
  await atPhrase(ctx, '1 대 N입니다'); await W.mark(c, ctx, r, {sub: '1:N', shape: 'underline', keep: true});
 }, {at: '결정 표 첫째 줄에'});
});
