// 06-2 구간 06h(첫 페이지): 결과 화면에서 돌아와 부품 쪽을 미리 봄(교체부품 칸 · PS-4510 · 품번 표 · 모터 다섯 줄 · 메모 22 · 21행) → (답이 늦으면 wo0595) → ⑯(06f가 보낸 부탁)의 답이 설 때까지. 이 구간은 부탁을 보내지 않는다.
// 시작: 06f 끝 화면 — 앞 take는 06f를 준다(결과 화면 take 06g를 주면 안 된다). 끝: ⑯ 답이 다 선 화면. (옛 06f)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
let since = null;
const C = 'data/components.csv';
export default W.seg('06h', {ring: 'm3', check: async (c, ctx) => { since = await W.sentAt(ctx, 'wo0659'); }}, async (c, ctx) => {
 const r = await W.waitFor(c, ctx, since, [['wo0756', async () => {
  await W.open(c, ctx, C); await W.mark(c, ctx, 1, {cell: 3, shape: 'box'});
  await atPhrase(ctx, 'HYD-03의 PS-4510처럼'); await W.mark(c, ctx, 23, {cell: 3, shape: 'underline'});
  await atPhrase(ctx, '품번 표에 다 나와 있어서'); await W.open(c, ctx, 'data/part_aliases.csv'); const d = await W.dataRows('data/part_aliases.csv'), [, last] = await W.visibleLines(c, ctx); await c.emph(await W.ln(c, ctx, d.first, {to: Math.min(d.last, last)}), {shape: 'band'});
  await atPhrase(ctx, '교체부품 칸이 빈 다섯 줄을'); await W.open(c, ctx, C); const empty = (await W.linesHas(ctx, C, x => x.split(',')[3] === '')).filter(n => n > 1);
  if (empty.length !== 5) throw Error('wo0756: components.csv에서 교체부품 칸이 빈 줄이 ' + empty.length + '개 — 대본은 다섯 줄');
  for (const n of empty) { await W.mark(c, ctx, n, {point: n === empty[0]}); await ctx.sleep(ctx.rehearsal ? 0 : 350); }   // 다섯 줄은 한 화면에 들지 않아 한 줄씩 차례로 짚는다
  await atPhrase(ctx, '메모 22행에'); await W.open(c, ctx, 'data/field_notes.md'); await W.mark(c, ctx, 22);
  await atPhrase(ctx, '기종이 다른 HYD-07의'); await W.mark(c, ctx, 21, {sub: 'HPP-22M', shape: 'underline'});
 }, '교체부품 칸에는 사내 품번도']], ['wo0595']);
 return {...r, since: null, waitedFor: 'wo0659'};
});
