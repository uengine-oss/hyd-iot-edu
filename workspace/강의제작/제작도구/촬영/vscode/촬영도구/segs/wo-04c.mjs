// 06-2 구간 04c(첫 페이지 — Codex 요청 ⑧, 리허설은 WO_NOSEND=1): 부탁 ⑧(속성 표 적기)을 쓰면서 말하고 보냄 → 기다리는 동안(늘) ⑦ 답의 관계를 글상자로 정함(읽는 말 → N:M → 적어도 하나) → 답이 설 때까지. Codex가 properties.csv를 쓴다.
// 시작: 04b 끝(⑦ 답이 선 화면). 끝: ⑧ 답이 다 선 화면. 글상자의 읽는 말(NOTE.rel)과 wo0458의 말 · 구절은 녹화한 ⑦ 답대로 고친다(녹화 밖 시험의 읽는 말: 가진다 · 감시된다 · 잰다 · 사용한다 — wo0458은 녹화 답을 보고 산다).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const R = W.NOTE.rel.lines, NM = '구성 요소 · 부품 사이 — N:M';   // N:M을 넷째 줄 끝에 이으면 글상자가 Codex 칸까지 넓어진다 — 따로 한 줄
// 「적어도 하나」는 줄 끝에 붙이면 「구성 요소가 센서를 적어도 하나 달고 있다」로 말과 반대로 읽혔다 — 따로 한 줄로(말 wo0460의 낱말, 디테일 그림 판정 06-2 11번)
const LEAST = ['적어도 하나 — 상대가 없으면 틀린 기록', '설비 없는 구성 요소 · 붙은 데 없는 센서'];   // 두 줄 — 한 줄로 쓰면 글상자가 Codex 칸까지 넓어진다
export default W.seg('04c', {ring: 'm3', items: ['todo']}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0468');
 return W.waitFor(c, ctx, since, [
  ['wo0458', async () => {
   await W.noteUp(c, 'rel', 1);
   await atPhrase(ctx, '구성 요소가 센서를'); await W.noteUp(c, 'rel', 2);
   await atPhrase(ctx, '센서가 물리량을'); await W.noteUp(c, 'rel', 3);
   await atPhrase(ctx, '구성 요소가 교체부품을'); await W.noteUp(c, 'rel', 4);
  }, '이렇습니다'],
  ['wo0459', async () => {
   await c.emph({note: 4}, {shape: 'underline'});
   await atPhrase(ctx, 'N 대 M으로 하겠습니다'); await W.note(c, 'rel', [...R, NM]);
  }, '구성 요소와 부품 사이입니다'],
  ['wo0460', async () => {
   await W.note(c, 'rel', [...R, NM, ...LEAST]);
   await W.speechEnd(ctx); await c.note(null);
  }, '틀린 기록이니까 적어도 하나를'],
 ]);
});
