// 통합 2회차 06-1편 구간 11(첫 페이지 — 웹 VS Code): AGENTS.md를 열어 1행 · 3 · 4행 · 6행 · 7행을 짚는다(늘 지킬 당부는 파일로). Codex를 부르지 않는다.
// 시작: 찍어 둔 wv-10의 끝 화면과 같게(갖춘 부탁의 답이 남은 Codex 대화, AGENTS.md는 닫힘). 끝: 앞 탭 AGENTS.md.
import {labUi, atPhrase} from './lab-common.mjs';
import {twistie, openFile, rows, gutter, answerScroll, pre} from './wv-common.mjs';
const under = async (c, ctx, n, o = {}) => { const t = await rows(c, ctx, n); await c.emph(t, {shape: 'underline', at: await gutter(c, ctx, t), ...o}); };

export default async ctx => {
 const c = await labUi(ctx);
 await pre(ctx, async () => {
  const tabs = await c.serial(() => ctx.p.evaluate(() => [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent)));
  if (tabs.includes('AGENTS.md')) throw Error('wv-11 시작 상태가 아님(AGENTS.md가 이미 열림): ' + tabs.join(' · ') + ' (segs/wv-11.mjs)');
 });
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 await ctx.say('wv1151', async () => {
  { const q = await twistie(c, ctx, 'AGENTS.md', 1); await c.move(q.x, q.y); } await openFile(c, ctx, 'AGENTS.md', 1);
  await atPhrase(ctx, 'AI가 이 폴더에서 일하는 동안'); await under(c, ctx, 1);
  await atPhrase(ctx, '위쪽을 보면 data와 이미'); await under(c, ctx, 3); await under(c, ctx, 4, {keep: true, point: false});
  await atPhrase(ctx, '6행에는 사람이 자료를 물으면'); await c.emph(await rows(c, ctx, 6), {shape: 'band'});
  await atPhrase(ctx, '7행에는 원자료만으로'); await c.emph(await rows(c, ctx, 7), {shape: 'band'});
  await atPhrase(ctx, '행을 예로 들어 달라는 말이 이렇게'); await c.clearEmph();
 }, {at: '아까 이름만 보고 넘어간 AGENTS.md가'});
 return {segment: 'wv-11', next: 'wv-12: 맺음', aiRequests: 0, answerScroll: await answerScroll(c, ctx)};
};
