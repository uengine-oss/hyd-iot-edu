// 통합 2회차 06-1편 구간 01(둘째 페이지 — PAGE=1, 그림 한 장 위에 그린다): 여는 말 — 이론 · 포털에서 맨땅으로 → 층 셋과 회차 → 상황(보전팀의 표 다섯 장과 메모) → 세 걸음 → 그림을 작게 줄여 왼쪽 아래 길잡이로. Codex를 부르지 않는다.
// 시작: 둘째 페이지에 첫 화면 그림(FIRST_FRAME — 빈 VS Code)을 imageView로 띄운다. 끝: 길잡이가 뜬 그림(합성은 result.cut까지 — 걷는 모습은 잘린다).
import {labUi, atPhrase, imageView} from './lab-common.mjs';
import {FIRST_FRAME, INTRO, LAYERS, SITUATION, STEPS, MINI, speechEnd, seam} from './wv-common.mjs';

export default async ctx => {
 const c = await labUi(ctx);
 await imageView(c, ctx, FIRST_FRAME);
 await c.installPointer({x: 1500, y: 880});
 await ctx.begin();
 const intro = c.pen(INTRO), layers = c.pen(LAYERS), sit = c.pen(SITUATION), steps = c.pen(STEPS), mini = c.pen(MINI);
 await ctx.say('wv0151', async () => {
  await intro.draw('past');
  await atPhrase(ctx, '이제 그런 지도를 우리 손으로'); await intro.draw('go', 'make');
 }, {at: '이론에서는 온톨로지 스키마를'});
 await ctx.say('wv0152', async () => {
  await intro.hide();
  await atPhrase(ctx, '맨 아래층은 설비 바탕입니다'); await layers.draw('L1', 'L1t');
  await atPhrase(ctx, '그 위에 작업 절차와 판단 조건이'); await layers.draw('L2');
  await atPhrase(ctx, '맨 위에는 여러 문서에서'); await layers.draw('L3');
  await atPhrase(ctx, '이번 2회차에 맨 아래층을'); await layers.draw('r2'); await layers.ring('L1');
  await atPhrase(ctx, '3회차에 가운데층'); await layers.draw('r3');
  await atPhrase(ctx, '4회차에 맨 위층을'); await layers.draw('r4');
 }, {at: '그런데 이런 지도는'});
 await ctx.say('wv0153', async () => {
  await layers.hide();
  await atPhrase(ctx, '어느 날 설비를 고치고'); await sit.draw('team', 'send', 'me');
  await atPhrase(ctx, '표 다섯 개와 메모 한 장을'); await sit.draw('f1', 'f2', 'f3', 'f4', 'f5', 'memo');
  await atPhrase(ctx, '물으면 바로 답이 나오는'); await sit.draw('know');
 }, {at: '상황은 이렇습니다'});
 await ctx.say('wv0154', async () => {
  await sit.hide();
  await atPhrase(ctx, '먼저 자료를 살피고'); await steps.draw('s1');
  await atPhrase(ctx, '다음으로 스키마를 정해서'); await steps.draw('a12', 's2');
  await atPhrase(ctx, '마지막으로 그렇게 담은 자료를'); await steps.draw('a23', 's3');
  await atPhrase(ctx, '그 첫 걸음, 자료 살피기입니다'); await steps.ring('s1');
  await atPhrase(ctx, '돌아온 답을 믿을 수 있게'); await steps.draw('how');
  await speechEnd(ctx); await steps.hide(); await mini.show('g1', 'g2', 'g3'); await mini.ring('g1');
 }, {at: '할 일은 세 걸음이에요'});
 const cut = await seam(c, ctx, mini);
 return {segment: 'wv-01', cut, next: '2장 작업자 화면 녹화(wv0201~wv0204) → wv-02b', aiRequests: 0};
};
