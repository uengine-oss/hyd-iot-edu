// 06-2 구간 05d(첫 페이지 — Codex 요청 ⑨, 리허설은 WO_NOSEND=1): 부탁 ⑨를 쓰면서 말하고 보냄 → 기다리는 동안 한 번에 맡긴 까닭 · row_rules · 온도 센서 세 줄 · 이름만으로 가를 수 없는 두 줄 · 고를 기준 → 답이 설 때까지. Codex가 표 여섯을 고친다.
// 시작: 05c 끝. 끝: ⑨ 답이 다 선 화면. Codex가 쓰는 파일(row_rules.csv)은 열지 않고 탐색기에서 짚기만 한다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('05d', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0563');
 const S = 'data/sensors.csv';
 return W.waitFor(c, ctx, since, [
  ['wo0564'], ['wo0555'],
  ['wo0556', () => W.xmark(c, 'row_rules.csv'), 'row_rules에 13행은'],
  ['wo0557', async () => {
   await W.open(c, ctx, S); await W.markAll(c, ctx, [2, 3, 4]);
   await atPhrase(ctx, '정상값도 제각각입니다'); await W.markAll(c, ctx, [2, 3, 4], {cell: 6, shape: 'underline'});
   await atPhrase(ctx, 'decisions 둘째 줄이에요'); await W.open(c, ctx, 'app/features/decisions.csv'); await W.mark(c, ctx, 5);
  }, '센서 표에서 HYD-01의 위쪽 세 줄'],
  ['wo0558', async () => {
   await W.open(c, ctx, S); await W.mark(c, ctx, 12); await W.mark(c, ctx, 12, {cell: 4, shape: 'underline', keep: true, point: false});
   await atPhrase(ctx, '맨 아래 이동식 예비 설비의'); await W.mark(c, ctx, 41);
   await atPhrase(ctx, '이름은 유온이라고'); await W.mark(c, ctx, 41, {cell: 4, shape: 'underline', keep: true});
   await atPhrase(ctx, '달린 장치는 탱크입니다'); await W.mark(c, ctx, 41, {cell: 3, shape: 'underline', keep: true});
  }, 'HYD-02의 TS1은'],
  ['wo0652'],
 ]);
});
