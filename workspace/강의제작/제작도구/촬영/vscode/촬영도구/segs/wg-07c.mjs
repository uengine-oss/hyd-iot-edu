import * as W from './wg-common.mjs';
const {seg, ask, send, ASK} = W;
// 07편 구간 07c(첫 페이지 — Codex 요청, 리허설은 WG_NOSEND=1): 관계 쿼리 두 개의 양 끝을 MERGE 대신 MATCH로 찾게 고치라는 짧은 부탁(R9 — 녹화 답 R8). 승인 창이 뜨면 load.cypher일 때만 말 없이 Allow once.
// 시작: wg-07b 끝. 끝: 답이 다 선 화면.
export default seg({name: 'wg-07c', page: 0, kind: 'ask', next: 'wg-07d: 고친 관계 쿼리 읽기 · python run.py load',
 cues: [
  {id: 'wg0782', at: '부탁은 짧습니다', steps: [[null, ask(ASK.wg0782)], ['다른 파일은 건드리지 말라고 붙이죠', send]]},
  {hold: {lines: [], allow: ['load.cypher']}},
 ]});
