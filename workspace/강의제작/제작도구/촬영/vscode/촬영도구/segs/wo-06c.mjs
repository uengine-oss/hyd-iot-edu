// 06-2 구간 06c(첫 페이지): ⑭가 적은 decisions.csv 5행 → Codex 입력칸. Codex 부탁 없음(다음 06d가 ⑮를 보낸다).
// 시작: 06b 끝(⑭ 답이 선 화면). 끝: 입력 초점 Codex.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const D = 'app/features/decisions.csv';
export default W.seg('06c', {ring: 'm3', check: async () => { const t = (await W.dataRows(D)).lines[4] ?? ''; if (!/sensors\.csv:\d/.test(t)) throw Error('decisions.csv 5행의 근거 칸에 sensors.csv 줄이 없음 — ⑭ 답(Codex가 적었는지 · 되물었는지)을 본다'); }}, async (c, ctx) => {
 await W.open(c, ctx, D);   // 말이 8초라 파일을 말보다 먼저 연다(r1130-wo06c — 말에 맞춰 열면 띠가 0.0초)
 await ctx.say('wo0666', async () => {
  await W.mark(c, ctx, 5);
  await atPhrase(ctx, '두 번째 질문의 기대 답을'); await c.clearEmph(); await W.click(c, ctx);
 }, {at: '결정 표 둘째 줄에'});
});
