// 07편 구간 11j(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — VS1 줄 · 「떼어 냄」 · 「기대 답과 같음」. 찾는 글은 FIND.wg1226.
// 시작: 둘째 페이지에 11h의 결과 화면(같은 적재 다시 실행), output/result.html = sensors. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const p = F.wg1226;
export default seg({name: 'wg-11j', page: 1, kind: 'result', next: 'wg-11k: python run.py usage',
 cues: [
  {id: 'wg1164', at: '떼어 낸 팬 진동 센서가', before: f5(TITLE.sensors), steps: [[null, R({cmp: p.pair[0], td: 3, css: '.chip', has: p.pair[1]}, 'box')], ['옆에 떼어 냄이라는 상태가', R({cmp: p.ts[0], td: 3, css: '.chip', has: p.ts[1]}, 'box')], ['줄마다 기대 답과도 같고요', R(TOP, 'underline')]]},
 ]});
