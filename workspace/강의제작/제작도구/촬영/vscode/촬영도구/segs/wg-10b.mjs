// 07편 구간 10b(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 수정본 카드 다섯 장을 말에 맞춰. 찾는 글은 FIND.wg1102.
// 시작: 둘째 페이지에 09g의 결과 화면(부품의 사용 설비), output/result.html = changes. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const h = F.wg1102;
export default seg({name: 'wg-10b', page: 1, kind: 'result', next: 'wg-10c: 남길지 지울지 묻기',
 cues: [
  {id: 'wg1052', at: '수정본은 다섯 줄입니다', before: f5(TITLE.changes), steps: [[null, R(h.top, 'underline')], ['HYD-02는 설비 이름이', R({card: h.name[0], css: 'li', has: h.name[1]}, 'underline')], ['이동식 예비 설비인 HYD-07은', R({card: h.h7[0], css: 'li', has: h.h7[1]}, 'underline')],
   ['팬 베어링에는 새 번호가', R({card: h.fb}, 'box')], ['HYD-01의 팬 진동 센서는', R({card: h.vs1}, 'box')], ['HYD-04의 압력 센서는', R({card: h.ps1[0], css: 'li', has: h.ps1[1]}, 'underline')]]},
 ]});
