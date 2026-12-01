// 06-2 구간 01(첫 페이지): 여는 말(「Codex 대화는 새로 하나 열고」에서 새 대화 단추를 테두리로 짚기만 한다 — 첫 화면이 이미 빈 새 대화라 누르지 않는다) → 설계 차례 다섯 칸을 그림으로 → features 폴더 → 그림을 왼쪽 아래 길잡이로. Codex 부탁 없음.
// 시작: 06-1 끝 화면(ontology-lab 폴더가 열린 VS Code · 터미널 · Codex 새 대화). 끝: 길잡이가 뜬 화면.
import {atPhrase, codexEl, em} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('01', {guide: false, check: async (c, ctx) => {
 const v = await c.serial(() => ctx.p.evaluate(() => ({terminal: !!document.querySelector('.terminal-wrapper')?.checkVisibility(), root: document.querySelector('.pane-header[aria-label^="Explorer Section:"]')?.innerText ?? ''})));
 if (!v.terminal || !v.root.toLowerCase().includes('ontology-lab')) throw Error('06-1이 끝난 화면이 아님(터미널 · ontology-lab 폴더) — 06-1 마지막 구간 바로 뒤에 찍거나 되돌리기를 부른다: ' + JSON.stringify(v));
}}, async (c, ctx, G) => {
 await ctx.say('wo0151', async () => {
  const b = await codexEl(c, ctx, {label: 'New chat'});
  await c.emph(em.box({x: b.x - b.w / 2, y: b.y - b.h / 2, w: b.w, h: b.h}), {shape: 'box'});
  await W.speechEnd(ctx); await c.clearEmph();
 }, {at: 'Codex 대화는 새로 하나 열고'});
 const F = c.pen(W.FLOW);
 await ctx.say('wo0152', async () => {
  await F.draw('f1');
  await atPhrase(ctx, '어떤 답이 나와야 하는지'); await F.draw('a12', 'f2');
  await atPhrase(ctx, '클래스와 속성, 관계로 갈라'); await F.draw('a23', 'f3');
  await atPhrase(ctx, '넣기 전에 검증해요'); await F.draw('a34', 'f4');
  await atPhrase(ctx, '실제로 물어보고'); await F.draw('a45', 'f5');
  await atPhrase(ctx, '표로 돌아가 고칩니다'); await F.draw('back', 'backT');
  await atPhrase(ctx, 'features 폴더 안의'); await W.unfold(c, ctx, 'app', 1); await W.unfold(c, ctx, 'features', 2); await W.xfolder(c, 'features', 2);
  await atPhrase(ctx, '왼쪽 아래에 작게'); await F.hide(); await W.guideShow(G, false);
 }, {at: '먼저 보전팀에게 답해 줘야 할'});
});
