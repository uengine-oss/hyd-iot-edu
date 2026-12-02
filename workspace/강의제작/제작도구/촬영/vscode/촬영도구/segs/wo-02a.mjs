// 06-2 구간 02a(첫 페이지): 현장 메모의 물음 세 줄 → 역량 질문 글상자(이 장 끝까지) → Codex 입력칸 → 갖춘 부탁을 쓰겠다는 말. Codex 부탁 없음(다음 02b가 ①을 보낸다).
// 시작: 01 끝. 끝: field_notes.md가 열리고 글상자가 뜬 화면, 입력 초점은 Codex 입력칸.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('02a', {}, async (c, ctx, G) => {
 await ctx.say('wo0251', async () => {
  await W.guideRing(G, 'm1');
  await atPhrase(ctx, '현장 메모 맨 아래에'); await W.open(c, ctx, 'data/field_notes.md'); await W.reveal(c, ctx, 23, 35);   // 23행(일련번호 줄)까지 한 화면에 — 31행부터 들이면 23행이 위로 밀려 「일련번호로 어느 것인지도」에서 짚을 줄이 없었다(리허설 rh30-wo02a)
  await atPhrase(ctx, '첫 줄은 어느 설비의'); await W.mark(c, ctx, 33);
  await atPhrase(ctx, '둘째 줄은 온도면 온도'); await W.mark(c, ctx, 34);
  await atPhrase(ctx, '셋째 줄은 어느 부품을'); await W.mark(c, ctx, 35, {sub: '어느 부품을 어느 설비가 함께 쓰는가', shape: 'underline'});
  await atPhrase(ctx, '예전 품번이나 다른 표기로'); await W.mark(c, ctx, 35, {sub: '예전 품번이나 다른 표기로 물어도 찾을 수 있는가', shape: 'underline'});
  await atPhrase(ctx, '일련번호로 어느 펌프인지도'); await W.mark(c, ctx, 23);
  await atPhrase(ctx, 'HYD-01 한 대로'); await W.noteUp(c, 'cq', 1);
  await atPhrase(ctx, '부품은 펌프 축 씰 키트로'); await W.noteUp(c, 'cq', 3);
  await atPhrase(ctx, '어떤 답이 나와야'); await W.guideRing(G, 'm2');   // 기대 답을 찾으러 가는 차례 — 2장은 ② 칸(디테일 그림 판정 06-2 1번)
  await atPhrase(ctx, '원자료에서 찾아 달라고'); await W.click(c, ctx);
 }, {at: '첫 칸, 역량 질문은'});
 await W.say(ctx, 'wo0265');
});
