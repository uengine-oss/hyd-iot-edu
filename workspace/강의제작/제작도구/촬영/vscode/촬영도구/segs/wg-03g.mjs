// 07편 구간 03g(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「기대 답 N줄을 정했습니다」(숫자는 읽지 않는다) · 질문 카드 셋 · 1번 카드의 「구성요소+센서」 줄.
// 시작: 둘째 페이지에 02d의 결과 화면(랩 DB 준비), output/result.html = expected. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const s = F.wg0417;
export default seg({name: 'wg-03g', page: 1, kind: 'result', next: 'wg-04a: 유일 제약 부탁',
 cues: [
  {id: 'wg0358', at: '질문마다 무엇을 물으면', before: f5(TITLE.expected), steps: [[null, R(s.top, 'underline')], ['카드로 정리됐습니다', R({sec: s.sec, css: '.cards'}, 'box')], ['1번 카드의 구성요소 더하기 센서처럼', R(F.wg0358.pair, 'underline')]]},
 ]});
