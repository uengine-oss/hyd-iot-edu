// 통합 2회차 06-1편 구간 04b(둘째 페이지 — PAGE=1, 앞 구간 wv-04a를 준다): 저절로 열린 결과 화면 — 맨 위 결론 줄 · 설비 대장 상자의 5행 · 상자 다섯 · 아래 「출발 그림」 → 맨 위로 → 닫지 말고 F5(말만).
// 시작: wv-04a 끝(output/result.html = 원자료 화면) — 녹화 전에 resultView로 연다. 끝: 결과 화면 맨 위.
import {labUi, atPhrase, resultView} from './lab-common.mjs';
import {LAB, RESULT_TITLE, boxOf, freeAt, faint, speechEnd} from './wv-common.mjs';
const S1 = 'main > section:nth-of-type(1)', S2 = 'main > section:nth-of-type(2)';   // 「원자료 표가 이어지는 칸」 · 「출발 그림 …」
const node = (sec, id, part = 'rect.p') => sec + ' svg.g g.n[data-id="' + id + '"] ' + part;   // rect.p = 상자, text.t = 이름, text.s = 행 수

export default async ctx => {
 const c = await labUi(ctx);
 const view = await resultView(c, ctx, LAB, RESULT_TITLE);
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 const margin = await c.serial(() => ctx.p.evaluate(() => { const m = document.querySelector('main').getBoundingClientRect(); return {x: Math.max(30, m.x / 2), y: innerHeight * 0.55}; }));
 const scroll = async (dy, done) => {
  await c.move(margin.x, margin.y); await c.gate();
  for (let k = 0; k < 12 && !(await done()); k++) { await c.serial(() => ctx.p.mouse.wheel(0, dy)); await ctx.sleep(450); }
  if (!(await done())) throw Error(ctx.cueId + ': 결과 화면을 굴려도 원하는 자리에 오지 않음 (segs/wv-04b.mjs)');
 };
 const nodeAt = async (sec, id) => freeAt(c, ctx, (await boxOf(c, ctx, node(sec, id))).box);
 await ctx.begin();
 await ctx.say('wv0452', async () => {
  const v = await boxOf(c, ctx, '.verdict strong'); await c.emph({sel: '.verdict strong'}, {shape: 'underline', at: {x: v.box[0] - 26, y: v.box[1] + v.box[3] / 2 - 6}});
  await atPhrase(ctx, '설비 대장이 5행이네요'); await c.emph(await boxOf(c, ctx, node(S1, 'equipment.csv', 'text.s')), {shape: 'underline', at: await nodeAt(S1, 'equipment.csv')}); await c.emph(await boxOf(c, ctx, node(S1, 'equipment.csv', 'text.t')), {shape: 'underline', keep: true, point: false});
  await atPhrase(ctx, '상자도 다섯 개니까');
  for (const [i, f] of ['equipment.csv', 'components.csv', 'sensors.csv', 'spare_parts.csv', 'part_aliases.csv'].entries()) await faint(c, ctx, await boxOf(c, ctx, node(S1, f)), {shape: 'box', keep: i > 0, point: false});
  await atPhrase(ctx, '아래쪽 그림은 data 폴더에서'); await scroll(240, () => c.serial(() => ctx.p.evaluate(s => { const b = document.querySelector(s).getBoundingClientRect(); return b.bottom <= innerHeight - 12 || innerHeight + scrollY >= document.documentElement.scrollHeight - 2; }, S2)));
  { const h = await boxOf(c, ctx, S2 + ' h3'); await faint(c, ctx, {sel: S2 + ' h3'}, {shape: 'band', at: {x: h.box[0] - 26, y: h.box[1] + h.box[3] / 2 - 6}}); }
  await speechEnd(ctx); await scroll(-480, () => c.serial(() => ctx.p.evaluate(() => scrollY <= 0)));   // 맨 위로 되돌린다(말하지 않는다)
 }, {at: '맨 위에 원자료 표 다섯 개를'});
 await ctx.say('wv0405');   // 「이 결과 화면은 닫지 말고 …」 — 결과 화면 위에서 말만 한다(조작 없음)
 return {segment: 'wv-04b', view, next: 'wv-05(찍은 것 wv05-r1): 바이브 코딩과 Codex', aiRequests: 0};
};
