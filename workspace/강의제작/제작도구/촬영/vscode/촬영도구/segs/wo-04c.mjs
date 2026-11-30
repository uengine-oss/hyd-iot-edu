// 06-2 구간 04c(첫 페이지 — Codex 요청 ⑥, 리허설은 WO_NOSEND=1): 부탁 ⑥을 쓰면서 말하고 보냄 → 기다리는 동안 ⑤ 답의 관계 쪽을 글상자로 정함(방향 · 읽는 말 → N:M → 적어도 하나) → 답이 설 때까지. Codex가 properties.csv를 쓴다.
// 시작: 04b 끝. 끝: ⑥ 답이 다 선 화면. 글상자의 읽는 말(NOTE.rel)은 녹화한 ⑤ 답대로 고친다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const R = W.NOTE.rel.lines, more = (...add) => R.map((l, i) => l + (add[i] ?? ''));
export default W.seg('04c', {ring: 'm3', items: ['todo']}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0468');
 return W.waitFor(c, ctx, since, [
  ['wo0458', async () => {
   await W.noteUp(c, 'rel', 1);
   await atPhrase(ctx, '구성 요소에 센서가 붙어 있다'); await W.noteUp(c, 'rel', 2);
   await atPhrase(ctx, '센서가 물리량을 잰다'); await W.noteUp(c, 'rel', 3);
   await atPhrase(ctx, '구성 요소가 부품을 사용한다'); await W.noteUp(c, 'rel', 4);
  }, '설비에 구성 요소가 있다'],
  ['wo0459', async () => {
   await c.emph({note: 4}, {shape: 'underline'});
   await atPhrase(ctx, 'N 대 M으로 하겠습니다'); await W.note(c, 'rel', more('', '', '', '   N:M'));
  }, '구성 요소와 부품 사이입니다'],
  ['wo0460', async () => {
   await W.note(c, 'rel', more('   적어도 하나', '   적어도 하나', '', '   N:M'));
   await W.speechEnd(ctx); await c.note(null);
  }, '틀린 기록이니까 겁니다'],
 ]);
});
