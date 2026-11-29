// 06-2 구간 09d(첫 페이지): expected.csv 질문 4 줄(물을_값 「설비.installed 가장 이른」 · 기대 답 HYD-07) → 설비 대장 2~6행(설치일 · HYD-07의 상태) → python run.py query(스키마를 고치기 전). Codex 부탁 없음.
// 시작: wo-09c 끝(R18 답이 선 화면 — 묻지 않았으면 wo-09b 끝, 앞 take를 준다). 끝: 터미널에 query 결과 — 다음은 wo-09e(PAGE=1). 녹화 뒤 사본 SEG=09d. 큐 wo0981은 대본 wo0914를 나눈 앞쪽(판정 문서 「막힌 곳 ①」).
// 녹화 답 wo09c-r1에 맞춘 구간(대본 wo0913 — R16 후보 ① 「설치일이 가장 이른 설비」, 답은 예비 설비 HYD-07).
import {atPhrase} from './lab-common.mjs';
import {ui, QE, PICK, LAB, guideIn, seamOut, keepEnd, open, mark, markAll, lineOf, command} from './wo-common.mjs';

const F = 'app/features/expected.csv', E = 'data/equipment.csv';
export default async ctx => {
 const c = await ui(ctx, 0);
 // 말하기 전에 질문 4 줄과 설비 대장이 대본의 말과 같은지 본다
 const q4 = await lineOf(ctx, F, PICK.q4);
 const row = (await ctx.fs.readFile(LAB + '/' + F, 'utf8')).replace(/\r/g, '').split('\n').find(x => x.startsWith(PICK.q4)) ?? '';
 if (!row.startsWith(PICK.q4 + '설비.' + PICK.installed + ' 가장 이른,') || row.split(',')[3] !== 'HYD-07') throw Error('wo0913: 질문 4 줄이 「설비.' + PICK.installed + ' 가장 이른 … HYD-07」이 아님: ' + row + ' (segs/wo-09d.mjs)');
 const eq = await lineOf(ctx, E, 'HYD-07,');
 if (eq !== 6) throw Error('wo0913: equipment.csv의 HYD-07이 6행이 아님 (segs/wo-09d.mjs)');
 const G = await guideIn(c, ctx, 'vs', {items: QE, ring: 'm5'});
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 await ctx.say('wo0913', async () => {
  await open(c, ctx, F); await mark(c, ctx, q4);
  // 같은 줄의 칸이라 띠를 남긴 채 긋는다 — 파일을 여는 사이 말이 「물을 값에는」까지 가서 띠가 0.4초만 보였다(wo09d-r1)
  await atPhrase(ctx, '물을 값에는'); await mark(c, ctx, q4, {cell: 1, shape: 'underline', keep: true});
  await atPhrase(ctx, '기대 답은 HYD-07'); await mark(c, ctx, q4, {cell: 3, shape: 'underline', keep: true});
  await atPhrase(ctx, '설비 대장을 열어 보면'); await open(c, ctx, E);
  await atPhrase(ctx, '다른 네 대는'); await markAll(c, ctx, [2, 3, 4, 5], {cell: 7, shape: 'underline'});
  await atPhrase(ctx, 'HYD-07만 2017년'); await mark(c, ctx, 6, {cell: 7, shape: 'underline'});
  await atPhrase(ctx, '상태는 가동이 아니라'); await mark(c, ctx, 6, {cell: 8, shape: 'box'});
 }, {at: '질문 4로 한 줄이'});
 await ctx.say('wo0981', async () => { await command(c, ctx, 'python run.py query', 'query를 돌려'); }, {at: '이 상태로'});
 const cut = await seamOut(c, ctx, G);
 await keepEnd(c, ctx, '09d');
 return {segment: 'wo-09d', page: 0, cut, aiRequests: 0, next: 'wo-09e: 결과 화면(PAGE=1) F5 — 질문 4 다름'};
};
