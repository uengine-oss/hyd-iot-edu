// 06-2 구간 02d(첫 페이지): ② 답 보기 — 3번 표(설비마다 한 줄) → HYD-03 줄 → components.csv 23행(교체부품 PS-4510) → part_aliases.csv 2행. Codex 부탁 없음(다음 02e가 ③을 보낸다).
// 시작: 02c 끝(② 답이 선 화면). 끝: part_aliases.csv가 앞에 있는 화면. 답을 짚는 글은 FIND(a2*) — 녹화한 ② 답에 맞춘다(설비가 셋인지 · HYD-03 근거가 23행인지는 「녹화 중 볼 것」 1).
// 대본 조작 칸의 「씰 키트 줄 띠」는 옛 ①(질문마다 표 — 줄이 부품)의 꼴이다. ② 답은 설비마다 한 줄이라, 말 「쓰는 설비 세 대 가운데 HYD-03은」에 맞춰 HYD-03 줄을 짚는다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('02d', {ring: 'm1', note: 'cq', check: (c, ctx) => W.cx(c, ctx, 'a2T')}, async (c, ctx) => {
 await ctx.say('wo0267', async () => {
  await W.cxMark(c, ctx, 'a2T', 'box', {frac: 0.2});
  await atPhrase(ctx, '세 대 가운데'); await W.cxRight(c, ctx, 'a2Row03', 'a2Row03'); await W.cxMark(c, ctx, 'a2Row03', 'band', {scroll: false});   // 표가 답 칸보다 넓으면 옆으로 굴려 그 줄을 보인다(넓지 않으면 굴리지 않는다)
  await atPhrase(ctx, '교체부품 칸에'); await W.open(c, ctx, 'data/components.csv'); await W.mark(c, ctx, 23);   // 그 줄을 말하는 동안은 답에 두고, 칸을 말할 때 표를 연다(11-30 wo02c — 「근거가 구성 요소 표 23행」에서 열면 답의 줄 띠가 뜨자마자 지워졌다)
  await W.mark(c, ctx, 23, {cell: 3, shape: 'underline', keep: true});   // 표가 열리고 23행을 들이는 데 3초쯤 걸려 말이 이미 PS-4510에 와 있다 — 띠와 밑줄을 함께 둔다
  await atPhrase(ctx, '품번 표예요'); await W.open(c, ctx, 'data/part_aliases.csv');
  await atPhrase(ctx, '2행을 보니'); await W.mark(c, ctx, 2);
  await atPhrase(ctx, '번호가 달라도 같은 부품으로'); await W.cxLeft(c, ctx, 'a2Row03');   // 옆으로 굴린 표는 구간 안에서 왼쪽 끝으로(구간 끝 화면은 늘 옆 굴림 0 — 굴리지 않았으면 아무것도 하지 않아 2행 띠가 말 끝까지 남는다)
 }, {at: '세 번째 질문 답도 왔네요'});
});
