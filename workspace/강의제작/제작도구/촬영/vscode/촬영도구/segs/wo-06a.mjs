// 06-2 구간 06a(첫 페이지): decisions 5행 → sensors.csv의 온도 센서 열세 줄 · TS1 네 줄(정상값 46) → 재는 곳마다 나누기로 → Codex 입력칸. Codex 부탁 없음(다음 06b가 ⑭를 보낸다).
// 시작: 05i 끝. 끝: 입력 초점 Codex.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const S = 'data/sensors.csv';
export default W.seg('06a', {ring: 'm3'}, async (c, ctx) => {
 await ctx.say('wo0651', async () => { await W.open(c, ctx, 'app/features/decisions.csv'); await W.mark(c, ctx, 5); }, {at: '아까 미리 봐 둔 온도를'});
 await ctx.say('wo0653', async () => {
  await W.open(c, ctx, S); const ts = await W.linesHas(ctx, S, x => x.split(',')[5] === '℃');
  if (ts.length !== 13) throw Error('wo0653: sensors.csv의 온도 센서(단위 ℃)가 ' + ts.length + '줄 — 대본은 열세 개');
  for (const n of ts) { await W.mark(c, ctx, n, {point: n === ts[0]}); await ctx.sleep(ctx.rehearsal ? 0 : 280); }   // 열세 줄은 한 화면에 들지 않아 한 줄씩 차례로 짚는다
  await atPhrase(ctx, '네 대의 TS1을 나란히'); await W.reveal(c, ctx, 2, 22); await W.markAll(c, ctx, [2, 12, 22]);   // 2~32행(31줄)은 편집기(30줄)에 한 번에 안 든다 — 48도 세 줄을 먼저 짚고 HYD-04를 말할 때 한 번 굴려 12 · 22 · 32행을 함께 보인다(리허설 rh30-wo04a와 같은 까닭)
  await atPhrase(ctx, 'HYD-04만 46도예요'); await W.reveal(c, ctx, 12, 32); await W.markAll(c, ctx, [12, 22, 32]); await W.mark(c, ctx, 32, {cell: 6, shape: 'underline', keep: true});
 }, {at: '온도를 재는 센서는'});
 await ctx.say('wo0654', async () => {
  await c.clearEmph();
  await atPhrase(ctx, '탱크 유온에 넣겠습니다'); await W.click(c, ctx);
 }, {at: '그래서 재는 지점마다 나누겠습니다'});
});
