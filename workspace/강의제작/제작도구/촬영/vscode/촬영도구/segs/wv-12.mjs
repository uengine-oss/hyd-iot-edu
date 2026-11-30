// 통합 2회차 06-1편 구간 12(첫 페이지 — 웹 VS Code): 맺음 — 길잡이 ①에 체크 · 글상자 「스키마를 정하며 풀 것」 → 코드는 읽지 않았다 → 글상자를 걷고 길잡이 ② 테두리(다음은 스키마 정하기) → 닫지 말고 그대로.
// 시작: wv-11 끝(앞 탭 AGENTS.md, 갖춘 부탁의 답이 남은 Codex 대화). 끝(06-1 끝 프레임 = 06-2 첫 화면): Codex 답이 남은 VS Code, 글상자 없음(합성은 result.cut까지 — 길잡이를 걷는 모습은 잘린다).
import {labUi, atPhrase} from './lab-common.mjs';
import {MINI, closeTab, note, toAnswer, settle, speechEnd, pre, seam} from './wv-common.mjs';

export default async ctx => {
 const c = await labUi(ctx);
 await pre(ctx, async () => {
  await settle(c, ctx, {active: 'AGENTS.md', top: true, answer: ctx.prev?.answerScroll});
  const on = await c.serial(() => ctx.p.evaluate(() => document.querySelector('.tabs-container .tab.active .label-name')?.textContent));
  if (on !== 'AGENTS.md') throw Error('wv-12 시작 상태가 아님 — 앞 탭이 AGENTS.md가 아니라 ' + on + ' (segs/wv-12.mjs)');
 });
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 const mini = c.pen(MINI);
 await ctx.say('wv1251', async () => {
  await closeTab(c, ctx, 'AGENTS.md'); await toAnswer(c, ctx); await mini.show('g1', 'g2', 'g3'); await mini.draw('ok1');
  await atPhrase(ctx, '스키마를 정하면서 풀어야 할 문제 두 가지'); await note(c, 'todo2', {n: 1});
  await atPhrase(ctx, '다른 하나는 번호가 여럿 붙은 부품'); await note(c, 'todo2', {n: 2});
 }, {at: '이렇게 세 걸음 가운데 첫 걸음'});
 await ctx.say('wv1252');
 await ctx.say('wv1253', async () => {
  await c.note(null); await c.emph({pen: 'g2'}, {shape: 'box'});
 }, {at: '스키마를 정할 때는 Codex에게'});
 await ctx.say('wv1203', async () => { await c.clearEmph(); await toAnswer(c, ctx); }, {at: 'VS Code와 결과 화면은'});
 const cut = await seam(c, ctx, mini);
 return {segment: 'wv-12', cut, next: '06-1 끝 — 06-2(wo-*)가 이 화면에서 잇는다', aiRequests: 0};
};
