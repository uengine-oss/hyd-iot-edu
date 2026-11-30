// 07편 구간 11h(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「다시 넣어도 그대로」.
// 시작: 둘째 페이지에 11f의 결과 화면(수정본 반영), output/result.html = repeat. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-11h', page: 1, kind: 'result', next: 'wg-11i: python run.py sensors',
 cues: [
  {id: 'wg1163', at: '고친 값이 그대로 있습니다', before: f5(TITLE.repeat), steps: [[null, R(TOP, 'underline')]]},
 ]});
