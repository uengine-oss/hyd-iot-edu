// 07편 구간 08a(첫 페이지 — Codex 요청 ⑨, 리허설은 WG_NOSEND=1): 부탁 ⑨를 쓰면서 말하고 보냄 → 기다리는 동안 답에서 볼 것(MATCH · parts 이름, 늘) → 답이 설 때까지. Codex가 query.cypher에 2번을 더한다.
// 시작: wg-07b 끝 화면. 끝: ⑨ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-08a', page: 0, kind: 'ask', guide: 'g2', next: 'wg-08b: 2번 쿼리 읽기',
 cues: [
  {id: 'wg0851', at: '먼저 1번 쿼리는 그대로 두라고', steps: [[null, along('⑨', [['먼저 1번 쿼리는 그대로 두라고', '더해 줘.'], ['구성 요소마다 부품의 사내 품번과', '돌려주고,'], ['부품이 없는 구성 요소도 빠뜨리지', '「없음」으로.'], ['열 이름도 1번 때처럼']])]]},
  {id: 'wg0854'},
  {hold: {lines: [], allow: ['query.cypher']}},
 ]});
