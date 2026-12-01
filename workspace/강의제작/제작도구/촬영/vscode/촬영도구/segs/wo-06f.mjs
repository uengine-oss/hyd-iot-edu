// 06-2 구간 06f(첫 페이지 — Codex 요청 ⑯, 리허설은 WO_NOSEND=1): 부탁 ⑯(규칙 코드)을 쓰면서 말하고 보냄 → Codex가 코드를 쓰는 동안 FS2 네 줄 확인 · 터미널에 python run.py names. 답을 기다리지 않고 끝난다.
// 시작: 06e 끝(입력 초점 Codex). 끝: 터미널에 names 결과, Codex는 일하는 중 — 다음은 06g(PAGE=1, F5), 그다음 06h가 이 부탁의 답을 이어 기다린다(sentAt). (옛 06d)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('06f', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0659');
 await W.always(c, ctx, 'wo0664', async () => {
  await W.open(c, ctx, 'data/sensors.csv'); await W.reveal(c, ctx, 10, 30); await W.markAll(c, ctx, [10, 20, 30]);   // 10~40행(31줄)은 편집기(30줄)에 한 번에 안 든다 — 40행을 말할 때 한 번 굴려 30 · 40행을 함께 보인다
  await atPhrase(ctx, '40행 HYD-04의 FS2만'); await W.reveal(c, ctx, 20, 40); await W.markAll(c, ctx, [30, 40]); await W.mark(c, ctx, 40, {cell: 4, shape: 'underline', keep: true, point: false});
 }, 'HYD-01부터 03까지의 FS2는');
 await W.always(c, ctx, 'wo0665', () => W.py(c, ctx, 'names'), 'python run.py names입니다');
 return {since, waiting: 'wo-06h가 이 부탁(wo0659)의 답을 기다린다'};
});
