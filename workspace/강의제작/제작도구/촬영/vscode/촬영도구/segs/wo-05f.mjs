// 06-2 구간 05f(첫 페이지 — Codex 요청 ⑫, 리허설은 WO_NOSEND=1): 부탁 ⑫(실물을 스키마 표에 들이기)를 쓰면서 말하고 보냄 → 기다리는 동안(늘) 온도 미리 보기(센서 표 HYD-01 세 줄 · decisions 5행 · 12행과 맨 아래 HYD-07 줄 · 고를 기준) → 답이 설 때까지. Codex가 클래스 · 속성 · 관계 표와 row_rules.csv를 고친다.
// 시작: 05e 끝(row_rules.csv가 앞에 있는 화면). 끝: ⑫ 답이 다 선 화면. (옛 05d의 기다림 말)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const S = 'data/sensors.csv';
export default W.seg('05f', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0566');
 return W.waitFor(c, ctx, since, [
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
