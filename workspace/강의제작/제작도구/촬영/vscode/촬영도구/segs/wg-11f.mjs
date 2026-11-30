// 07편 구간 11f(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「바뀐 노드」 카드 묶음 · 압력 센서 카드 145 · 「자세히 보기」의 지금 개수 · 맨 위 「한 번 더 실행해도 더 바뀐 것이 없습니다」. 찾는 글은 FIND.wg1220.
// 시작: 둘째 페이지에 10g의 결과 화면(수정본 살펴보기), output/result.html = update. 끝: 같은 화면, 자세히 보기는 접고 맨 위(대본 「지금 개수(밑줄) → 접음」 — 리허설 rh30-wg11fb).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const r = F.wg1220;
export default seg({name: 'wg-11f', page: 1, kind: 'result', next: 'wg-11g: python run.py repeat',
 cues: [
  {id: 'wg1161', at: '값이 바뀐 노드가 다섯 개고', before: f5(TITLE.update), steps: [[null, R({sec: r.sec, css: '.cards'}, 'box')], ['압력 센서의 한계가 글자가 아닌', R({sec: r.sec, card: r.cards.ps1, css: 'li', has: '145'}, 'underline')], ['맨 아래 자세히 보기를 펼치면', openMore], ['노드 114개에 관계 163개', R(r.count, 'underline')], ['맨 위에는 같은 수정을', all(W.closeMore, R(TOPS(r.again), 'underline'))]]},
 ]});
