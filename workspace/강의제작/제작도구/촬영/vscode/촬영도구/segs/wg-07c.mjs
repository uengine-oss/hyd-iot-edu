// 07편 구간 07c(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「기대 답과 같음」. 같음이 아니면 대본 「Codex 답에 맞출 큐」대로 그 줄을 짚고 까닭을 묻는 장면으로 정한다.
// 시작: 둘째 페이지에 06e의 결과 화면(같은 적재 다시 실행), output/result.html = sensors. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-07c', page: 1, kind: 'result', next: 'wg-08a: 질문 2 부탁',
 cues: [
  {id: 'wg0754', at: '기대 답과 같다고', before: f5(TITLE.sensors), steps: [[null, R(F.wg0805.top, 'underline')]]},
 ]});
