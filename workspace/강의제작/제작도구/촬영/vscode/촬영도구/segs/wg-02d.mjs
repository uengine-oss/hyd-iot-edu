// 07편 구간 02d(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 모델 파일과 빈 랩 DB의 막대.
// 시작: 둘째 페이지에 02b의 결과 화면(원자료와 모델), output/result.html = db. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-02d', page: 1, kind: 'result', next: 'wg-03a: 기대 답 질문 셋',
 cues: [
  {id: 'wg0256', at: '막대가 두 줄씩', before: f5(TITLE.db), steps: [[null, R(F.wg0206.top, 'underline')], ['한 줄은 모델 파일에', R(F.wg0206.model, 'box')], ['다른 한 줄은 랩 DB에', R(F.wg0206.lab, 'box')]]},
 ]});
