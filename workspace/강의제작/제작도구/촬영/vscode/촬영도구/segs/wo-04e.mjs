// 06-2 구간 04e(둘째 페이지 — PAGE=1): Codex가 일하는 동안. F5(말 앞) → 「모두 맞습니다」 → 필수 표시 · 원자료 칸 → 「자세히 보기」의 한계 빈 행 30 → 접음. Codex 부탁 없음.
// 시작: 둘째 페이지에 클래스와 식별자 화면(03f 끝). 끝: 속성과 자료형 화면 — 다음은 04f(첫 페이지). 속성 이름은 Codex가 지은 이름이라 PICK(tag · unit · limitRow)을 properties.csv에 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('04e', {ring: 'm3', items: ['todo'], from: 'classes', f5: 'properties'}, async (c, ctx) => {
 const li = name => W.card(c, ctx, '센서', {li: name, name: true}), P = W.PICK;
 await W.always(c, ctx, 'wo0462', async () => {
  await W.verdictIs(c, ctx, 'v-ok'); await W.top(c);
  await atPhrase(ctx, '속성마다 필수인지 아닌지가'); await W.pageTo(c, ctx, () => li(P.tag + ' (필수)'));
  await c.emph({box: (await li(P.tag + ' (필수)')).box}, {shape: 'underline'}); await c.emph({box: (await li(P.unit + ' (필수)')).box}, {shape: 'underline', keep: true, point: false});
  await atPhrase(ctx, '바로 옆에는 원자료의'); await c.emph({box: (await W.card(c, ctx, '센서', {li: P.tag + ' (필수)', chip: '태그 칸'})).box}, {shape: 'underline'});
  await atPhrase(ctx, '맨 아래 자세히 보기를'); await W.pageTo(c, ctx, () => c.serial(() => ctx.p.evaluate(() => { const b = document.querySelector('details.more > summary').getBoundingClientRect(); return {x: b.x + 40, y: b.y + b.height / 2}; })), 130, 700);
  await c.clickSel('details.more > summary');
  const cell = () => W.foldCell(c, ctx, '속성마다 원자료에 채워진 행', ['센서', P.limitRow], 7);
  await c.emph({box: (await W.pageTo(c, ctx, cell)).box}, {shape: 'underline'});
  await atPhrase(ctx, '이제 관계 표만'); await c.clickSel('details.more > summary');
 }, '걸린 줄 없이 모두 맞다고');
});
