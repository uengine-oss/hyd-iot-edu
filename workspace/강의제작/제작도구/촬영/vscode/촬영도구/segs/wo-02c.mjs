// 06-2 구간 02c(첫 페이지 — Codex 요청 ②, 리허설은 WO_NOSEND=1): ① 답 보기(1번 표 · 근거 칸 · 펌프 일련번호) → Codex 입력칸 → 부탁 ②(3번 정답)를 쓰면서 말하고 보냄 → 기다리는 동안 왜 답이 먼저인가(늘, 길잡이 둘째 칸) → 답이 설 때까지.
// 시작: 02b 끝(① 답이 선 화면). 끝: ② 답이 다 선 화면. 답을 짚는 글은 wo-common.mjs FIND(a1*) — 녹화한 ① 답에 맞춘다.
// 답 보기와 다음 부탁을 한 구간에 둔다 — 답 보기가 Codex 칸 안에서만 끝나 파일을 열지 않는다(고침 목록 5절).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('02c', {ring: 'm1', note: 'cq', check: (c, ctx) => W.RESUME == null ? W.cx(c, ctx, 'a1T') : null}, async (c, ctx, G) => {
 let since = W.RESUME;
 if (since == null) {
  await ctx.say('wo0254', async () => {
   await W.cxMark(c, ctx, 'a1T', 'box', {frac: 0.15});
   await atPhrase(ctx, '줄 끝마다 파일 이름과'); await W.cxRight(c, ctx, 'a1Ev', 'a1T'); await W.cxMark(c, ctx, 'a1Ev', 'underline', {scroll: false, keep: true});   // 표 테두리를 둔 채 — 두 구절이 1초 남짓 사이라 테두리만 따로 두면 곧 지워진다(11-30 녹화 「되풀이된 꼴」)
   await atPhrase(ctx, '펌프는 적힌 번호만'); await W.cxLeft(c, ctx, 'a1T'); await W.cxMark(c, ctx, 'a1Pump', 'underline');   // 옆으로 굴린 표는 다음 대상 앞에 왼쪽 끝으로(구간 끝은 늘 옆 굴림 0)
   await atPhrase(ctx, '이어서 세 번째 질문을'); await W.click(c, ctx);
  }, {at: '구성 요소마다 한 줄씩이고'});
  since = await W.along(c, ctx, 'wo0266');
 }
 return W.waitFor(c, ctx, since, [
  ['wo0252', async () => { await W.guideRing(G, 'm2'); await W.speechEnd(ctx); await W.guideRing(G, 'm1'); }, '미리 적어 둔 답을 기대 답이라고'],
 ]);
});
