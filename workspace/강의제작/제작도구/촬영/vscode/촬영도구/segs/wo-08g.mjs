// 06-2 구간 08g(둘째 페이지 — PAGE=1): F5 → 「기대 답과 같음 N/N」 · 「모든 줄이 …」 → HYD-04 줄들 · 수냉 열교환기 줄 「같음」 → 펌프 실물 줄 · RF-10 줄 · 없는 품번 줄. Codex 부탁 없음.
// 시작: 둘째 페이지에 다름 1줄 화면(wo-08d 끝) — 앞 take wo-08f를 준다. 끝: 질문별 대조 화면. 대본 wo0887 · wo0815(wo0811이 약속한 「아직 안 물어본 HYD-04」를 결과에서 닫는다).
import {atPhrase} from './lab-common.mjs';
import {ui, PICK, guideIn, seamOut, resultStart, f5Before, verdict, verdictSub, cmpCell, cmpPrefixRows, pageTo, TITLE} from './wo-common.mjs';

export default async ctx => {
 const c = await ui(ctx, 1);
 await resultStart(c, ctx, TITLE.query);
 const G = await guideIn(c, ctx, 'res', {ring: 'm5'});
 await c.installPointer(ctx.prev ? null : {x: 1400, y: 500});
 await ctx.begin();
 await f5Before(c, ctx, 'query', G);   // 새 결과가 선 뒤에 말한다(06-2 화면 대조 r1 — 말의 첫 구절에 F5를 걸어 옛 결과 위에서 새 결과를 말했다)
 await ctx.say('wo0887', async () => {
  const st = await c.serial(() => ctx.p.evaluate(() => document.querySelector('.verdict')?.className ?? ''));
  if (!st.includes('v-ok')) throw Error('wo0887: 질문별 대조가 모두 같음이 아님(' + st + ') — R15c 뒤 다시 돌린 query를 본다 (segs/wo-08g.mjs)');
  await c.emph(verdict(), {shape: 'underline'});
  await atPhrase(ctx, '원자료에서 찾아 적어 둔 답과'); await c.emph(verdictSub(), {shape: 'underline'});
 }, {at: '이번에는 모든 줄이'});
 await ctx.say('wo0815', async () => {
  await atPhrase(ctx, '새로 넣은 HYD-04에서는');
  await pageTo(c, ctx, () => cmpPrefixRows(c, ctx, ['1', 'HYD-04'], true), 130, 450); const h = await cmpPrefixRows(c, ctx, ['1', 'HYD-04']);   // 아홉 줄이 화면 아래에 있으면 먼저 굴려 들인다(wo08g-dry1). 첫 줄을 450 위로 — 700까지 두면 끝 두 줄이 화면 밖이라 띠가 일곱 줄에만 그려졌다(wo08g-r1)
  if (h.rects.length !== 9) throw Error('wo0815: HYD-04 대조 줄이 화면에 ' + h.rects.length + '줄만 보임 — 아홉 줄 (segs/wo-08g.mjs)');
  for (const [i, b] of h.rects.entries()) await c.emph({box: b}, {shape: 'band', keep: i > 0, point: i === 0});
  await atPhrase(ctx, '수냉 열교환기 자리도'); await c.emph({box: (await cmpCell(c, ctx, ['1', 'HYD-04', '수냉 열교환기'], 0)).box}, {shape: 'underline'});   // 두 답은 칩 차례가 달라 보여 값이 아니라 「같음」 칸에 긋는다
  await atPhrase(ctx, 'HYD-02의 펌프 줄에는'); const p = await pageTo(c, ctx, () => cmpCell(c, ctx, ['1', 'HYD-02', PICK.pumpItem], 3), 130, 900); await c.emph({box: p.box}, {shape: 'band'});
  await atPhrase(ctx, '줄여 쓴 품번으로'); const r = await pageTo(c, ctx, () => cmpCell(c, ctx, ['3', 'RF-10', 'P-RTN-FLT'], 3), 130, 900); await c.emph({box: r.box}, {shape: 'band'});
  await atPhrase(ctx, '없는 품번은'); const x = await pageTo(c, ctx, () => cmpCell(c, ctx, ['3', 'P-PMP-SEAL-X'], 3), 130, 900); await c.emph({box: x.box}, {shape: 'band'});
 }, {at: '몇 줄만 짚어 보죠'});
 const cut = await seamOut(c, ctx, G);
 return {segment: 'wo-08g', page: 1, cut, aiRequests: 0, next: 'wo-09a: 새 질문 후보 · R16'};
};
