// 07편 구간 09a(첫 페이지 — Codex 요청 ⑩, 리허설은 WG_NOSEND=1): 부탁 ⑩을 쓰면서 말하고 보냄 → 답이 설 때까지. Codex가 query.cypher에 3번의 첫 조각을 더한다.
// 시작: wg-08b 끝 화면. 끝: ⑩ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-09a', page: 0, kind: 'ask', guide: 'g2', next: 'wg-09b: 3번 쿼리 읽기',
 cues: [
  {id: 'wg0951', at: '먼저 작게 해 보자고', steps: [[null, along('⑩', [['먼저 작게 해 보자고', '해 보자.'], ['첫 조각으로 사내 품번 하나를', '더해 줘.'], ['열 이름은 이번에도']])]]},
  {hold: {lines: [], allow: ['query.cypher']}},
 ]});
