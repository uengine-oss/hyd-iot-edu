// 06-2 구간 05h(첫 페이지 — Codex 요청 ⑬, 리허설은 WO_NOSEND=1): 부탁 ⑬(펌프 기대 답 넣기)을 쓰면서 말하고 보냄 → 답이 설 때까지(기다림 말 없음). Codex가 expected.csv에 펌프 줄 둘을 더한다.
// 시작: 05g 끝(입력 초점 Codex). 끝: ⑬ 답이 다 선 화면. 「녹화 중 볼 것」 4: 답 뒤 expected.csv의 일련번호와 (지금) · (지난)이 띄지 않고 붙었는지.
import * as W from './wo-common.mjs';
export default W.seg('05h', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0564');
 return W.waitFor(c, ctx, since);
});
