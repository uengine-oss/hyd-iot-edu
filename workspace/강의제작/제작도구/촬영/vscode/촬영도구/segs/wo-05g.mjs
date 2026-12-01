// 06-2 구간 05g(첫 페이지): ⑫가 고친 표를 열어 본다 — classes 실물 줄 → relations 자리 → 실물 줄(1:N) → row_rules 13행 줄 → Codex 입력칸. Codex 부탁 없음(다음 05h가 ⑬을 보낸다).
// 시작: 05f 끝(⑫ 답이 선 화면). 끝: 입력 초점 Codex. 줄은 Codex가 적은 파일에서 글로 찾는다 — 대본과 다르게 적혔으면(식별자 · 1:N) 대본 「Codex 답에 맞출 큐」대로 말을 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const X = 'app/features/';
export default W.seg('05g', {ring: 'm3'}, async (c, ctx) => {
 await ctx.say('wo0567', async () => {
  await W.open(c, ctx, X + 'classes.csv');
  await atPhrase(ctx, '클래스 표에는 일련번호로'); await W.mark(c, ctx, await W.lineOf(ctx, X + 'classes.csv', '실물,'));
  await atPhrase(ctx, '관계 표에는 펌프 자리에서'); await W.open(c, ctx, X + 'relations.csv'); const r = await W.lineHas(ctx, X + 'relations.csv', '구성 요소', '실물'); await W.mark(c, ctx, r);
  await atPhrase(ctx, '1 대 N으로'); await W.mark(c, ctx, r, {sub: '1:N', shape: 'underline', keep: true});
  await atPhrase(ctx, 'row_rules에는 13행이'); await W.open(c, ctx, X + 'row_rules.csv'); await W.mark(c, ctx, await W.lineHas(ctx, X + 'row_rules.csv', 'components.csv', '13'));
  await atPhrase(ctx, '남은 건'); await c.clearEmph(); await W.click(c, ctx);
 }, {at: '실물이 들어간 표를 열어'});
});
