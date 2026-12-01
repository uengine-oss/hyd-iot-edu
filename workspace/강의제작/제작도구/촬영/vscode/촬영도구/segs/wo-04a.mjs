// 06-2 구간 04a(첫 페이지 — Codex 요청 ⑥, 리허설은 WO_NOSEND=1): Codex 입력칸 → 부탁 ⑥(속성 표에서 정할 것)을 쓰면서 말하고 보냄 → 기다리는 동안(늘) 겹친 13 · 14행(일련번호 · 비고) · 자리와 실물(301호 글상자) · 「뒤에서」 표시 · PS1의 단위(bar · MPa) → 답이 설 때까지.
// 시작: 03e 끝 화면(03f는 둘째 페이지). 끝: ⑥ 답이 다 선 화면, 길잡이 옆에 「HYD-02 펌프 13 · 14행 — 뒤에서」. (2026-12-01: wo0395를 빼고 wo0452는 04b 첫 큐로 옮김)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('04a', {ring: 'm3'}, async (c, ctx, G) => {
 let since = W.RESUME;
 if (since == null) {
  await ctx.say('wo0451', () => W.click(c, ctx), {at: '먼저 받아 보겠습니다'});
  since = await W.along(c, ctx, 'wo0467');
 }
 return W.waitFor(c, ctx, since, [
  ['wo0362', async () => {
   await W.open(c, ctx, 'data/components.csv'); await W.markAll(c, ctx, [13, 14]);
   await atPhrase(ctx, '뒤쪽의 일련번호를 보세요'); await W.markAll(c, ctx, [13, 14], {cell: 4, shape: 'underline'});
   await atPhrase(ctx, '13행은 3월 11일에'); await W.mark(c, ctx, 13, {cell: 6, shape: 'underline'});
   await atPhrase(ctx, '14행은 그날 교체해서'); await W.mark(c, ctx, 14, {cell: 6, shape: 'underline'});
  }, '구성 요소 표 13행과 14행입니다'],
  ['wo0403', async () => {
   await W.noteUp(c, 'seat', 1);
   await atPhrase(ctx, '거기 사는 사람입니다'); await W.noteUp(c, 'seat', 2);
   await atPhrase(ctx, '센서가 바로 그 초인종이에요'); await W.noteUp(c, 'seat', 3);
   await atPhrase(ctx, 'decisions 첫째 줄에'); await c.note(null); await W.open(c, ctx, 'app/features/decisions.csv'); await W.mark(c, ctx, 4);
  }, '아파트로 치면 301호와'],
  ['wo0361', () => W.guideAdd(G, 'todo'), '잊지 않게 여기 표시해'],
  ['wo0453', async () => {
   await W.open(c, ctx, 'data/sensors.csv'); await W.reveal(c, ctx, 5, 25); await W.mark(c, ctx, 5);   // 5~35행(31줄)은 터미널이 열린 편집기(30줄)에 한 번에 안 든다 — 5 · 15행을 먼저 짚고 190을 말할 때 한 번 굴려 15 · 35행, 이어서 25행을 짚는다(리허설 rh30-wo04a)
   await atPhrase(ctx, '세 대는 단위가 bar이고'); await W.markAll(c, ctx, [5, 15]);
   await atPhrase(ctx, '아니면 190입니다'); await W.reveal(c, ctx, 15, 35); await W.markAll(c, ctx, [15, 35]);
   await atPhrase(ctx, 'HYD-03만 단위가 MPa'); await W.mark(c, ctx, 25); await W.mark(c, ctx, 25, {cell: 5, shape: 'underline', keep: true, point: false}); await W.mark(c, ctx, 25, {cell: 6, shape: 'underline', keep: true, point: false});
   await atPhrase(ctx, '우리 질문은 설비끼리'); await c.clearEmph();
  }, 'PS1을 설비마다 찾아볼게요'],
 ]);
});
