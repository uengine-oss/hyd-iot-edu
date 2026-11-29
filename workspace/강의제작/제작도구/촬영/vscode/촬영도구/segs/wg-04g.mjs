import * as W from './wg-common.mjs';
const {seg, ask, send, ASK} = W;
// 07편 구간 04g(첫 페이지 — Codex 요청, 리허설은 WG_NOSEND=1): 근거 칸의 줄 번호를 원자료와 맞춰 고치라는 짧은 부탁(R5 — 녹화 답 wg04e-r1의 HYD-04 줄 번호 틀림). 답이 늦으면 기다림 말 wg0495. 승인 창이 뜨면 expected.csv일 때만 말 없이 Allow once.
// 시작: wg-04f 끝. 끝: 답이 다 선 화면.
export default seg({name: 'wg-04g', page: 0, kind: 'ask', next: 'wg-04h: 고친 근거 확인 · python run.py expected',
 cues: [
  {id: 'wg0488', at: '근거 칸만 고치는', steps: [[null, ask(ASK.wg0488)], ['그대로 두라고 붙이고요', send]]},
  {hold: {lines: ['wg0495'], allow: ['expected.csv']}},
 ]});
