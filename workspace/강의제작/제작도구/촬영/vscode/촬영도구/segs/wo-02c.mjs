// 06-2 구간 02c(첫 페이지): ① 답 보기 — 표 셋 · 2번의 「정할 곳」 · 1번 펌프 줄 · 3번 씰 키트 줄을 원자료(components.csv 23행 · part_aliases.csv 2행)와 맞춰 본다. Codex 부탁 없음.
// 시작: 02b 끝(① 답이 선 화면). 답을 짚는 글은 wo-common.mjs FIND(a1*) — 녹화한 답에 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('02c', {ring: 'm1', note: 'cq', check: (c, ctx) => W.cx(c, ctx, 'a1T1')}, async (c, ctx) => {
 await ctx.say('wo0254', async () => {
  await W.cxMark(c, ctx, 'a1T1', 'band');
  await atPhrase(ctx, '두 번째 질문은'); await W.cxMark(c, ctx, 'a1T2', 'band');
  await atPhrase(ctx, '정할 문제라고'); await W.cxMark(c, ctx, 'a1Q2Note', 'underline');
  await atPhrase(ctx, '펌프는 번호를'); await W.cxMark(c, ctx, 'a1Pump', 'underline');
  await atPhrase(ctx, '세 번째 질문에서는'); await W.cxMark(c, ctx, 'a1T3', 'band');
  await atPhrase(ctx, '세 대 가운데'); await W.cxRight(c, ctx, 'a1SealEv', 'a1Seal'); await W.cxMark(c, ctx, 'a1Seal', 'band', {scroll: false});   // (T3 표를 이미 들였으니 다시 들이지 않는다 — 화살표가 한 번 더 오가는 1.5초 동안 말이 지나가, 씰 키트 줄의 띠가 0.0초만 떴다: r1130-wo02c) 근거 칸이 답 칸 오른쪽 밖이면 옆으로 굴려 보인다 — 표가 답 칸보다 넓어 「HYD-03 · 23행」이 화면에 없었다(리허설 rh30-wo02c)
  await atPhrase(ctx, '교체부품 칸에'); await W.open(c, ctx, 'data/components.csv'); await W.mark(c, ctx, 23);   // 「근거가 구성 요소 표 23행」에서 열면 답의 씰 키트 줄 띠가 뜨자마자 화살표가 떠나 지워졌다 — 그 줄을 말하는 동안은 답에 두고, 칸을 말할 때 표를 연다
  await W.mark(c, ctx, 23, {cell: 3, shape: 'underline', keep: true});   // 표가 열리고 23행을 들이는 데 3초쯤 걸려 말이 이미 PS-4510에 와 있다 — 띠와 밑줄을 함께 둔다(띠만 0.4초 떴다 지워졌다)
  await atPhrase(ctx, '품번 표예요'); await W.open(c, ctx, 'data/part_aliases.csv');
  await atPhrase(ctx, '2행을 보니'); await W.mark(c, ctx, 2);
  await atPhrase(ctx, '여러분이 받은 답은'); await W.cxLeft(c, ctx, 'a1Seal'); await c.clearEmph();
 }, {at: '줄 끝마다 파일 이름과'});
});
