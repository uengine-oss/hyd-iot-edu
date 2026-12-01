// 06-2 구간 03c(첫 페이지): ④ 답 보기 — 낱말 표(클래스 · 속성 · 관계 줄 · 원자료 칸 · 「정할 것」 물리량 줄) → sensors.csv 2 · 12행(유온 · 오일 온도)으로 물리량을 클래스로 → 식별자 글상자. Codex 부탁 없음(다음 03d가 ⑤를 보낸다).
// 시작: 03b 끝(④ 답이 선 화면). 끝: sensors.csv가 열린 화면. 답을 짚는 글은 FIND(a4*) — 녹화한 ④ 답에 맞춘다. wo0354의 말과 구절은 녹화 r1201d-wo03b의 ④ 답(클래스 셋 · 속성 둘 · 관계 둘 · 「정할 것」 넷)에 맞췄다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('03c', {ring: 'm3', check: (c, ctx) => W.cx(c, ctx, 'a4Table')}, async (c, ctx) => {
 await ctx.say('wo0354', async () => {
  // 표는 한 번만 들이고 줄은 다시 들이지 않고 짚는다 — 들일 때마다 1.5초가 들어 띠가 0.1 ~ 0.8초만 떴다(r1130-wo03c). 표 테두리는 클래스 줄을 짚는 동안 둔다(keep)
  await W.cxMark(c, ctx, 'a4Table', 'box', {frac: 0.12});
  await atPhrase(ctx, '설비와 센서, 부품은'); await W.cxRows(c, ctx, 'a4Class', 'band', {scroll: false, keep: true});
  await atPhrase(ctx, '정상값과 한계는'); await W.cxRows(c, ctx, 'a4Prop', 'band', {scroll: false});
  await atPhrase(ctx, '붙어 있다와 함께 쓴다 같은'); await W.cxRows(c, ctx, 'a4Rel', 'band', {scroll: false});
  await atPhrase(ctx, '줄마다 원자료의 어느 칸인지도'); await W.cxRight(c, ctx, 'a4Ev', 'a4Table'); await W.cxMark(c, ctx, 'a4Ev', 'underline', {scroll: false}); await ctx.sleep(ctx.rehearsal ? 0 : 1000);   // 원자료 칸이 답 칸 오른쪽 밖이면 옆으로 굴려 보인다(굴리는 데 몇 초 걸리면 말이 이미 다음 구절 — 밑줄을 1초는 보인다)
  await atPhrase(ctx, '정할 것이라고 적힌 줄도'); await W.cxLeft(c, ctx, 'a4Table'); await W.cxRows(c, ctx, 'a4Todo', 'band', {scroll: false});
  await atPhrase(ctx, '같은 것을 잰다는'); await W.cxMark(c, ctx, 'a4Qty', 'underline', {scroll: false});
 }, {at: '낱말 표를 보면'});
 await ctx.say('wo0355', async () => {
  await W.open(c, ctx, 'data/sensors.csv'); await W.mark(c, ctx, 2); await W.mark(c, ctx, 2, {cell: 4, shape: 'underline', keep: true, point: false});   // 재는것 칸(4) 「유온」
  await atPhrase(ctx, '12행 HYD-02의 TS1은'); await W.mark(c, ctx, 12, {keep: true}); await W.mark(c, ctx, 12, {cell: 4, shape: 'underline', keep: true, point: false});   // 두 이름을 견주므로 2행 강조를 둔 채 같은 모양을 더한다(영상 V-11)
  await W.speechEnd(ctx); await c.clearEmph();   // 말 끝에서 걷음(파일은 열어 둔다)
 }, {at: '센서 표를 열어 보면'});
 await ctx.say('wo0356', async () => {
  await W.noteUp(c, 'idn', 1);
  await atPhrase(ctx, '구성 요소도 같은 까닭으로'); await W.noteUp(c, 'idn', 2);
  await atPhrase(ctx, '부품은 사내 품번 하나로'); await W.noteUp(c, 'idn', 3);
  await W.speechEnd(ctx); await c.note(null);   // 말 끝에서 글상자 걷음
 }, {at: '이렇게 정하겠습니다'});
});
