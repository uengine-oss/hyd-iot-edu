// 07편 구간 10g(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「내가 정할 것」 두 곳이 「정함」. 찾는 글은 FIND.wg1113.
// 시작: 둘째 페이지에 10b의 결과 화면(수정본 살펴보기), output/result.html = changes(결정 뒤). 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const g = F.wg1113;
export default seg({name: 'wg-10g', page: 1, kind: 'result', next: 'wg-11a: 센서 상태 속성 부탁',
 cues: [
  {id: 'wg1059', at: '우리가 정해 줘야 한다던 두 줄이', before: all(f5(TITLE.changes), see({sec: g.sec, card: g.points[0], css: '.badge'}, {})), steps: [[null, R({sec: g.sec, card: g.points[0], css: '.badge'}, 'underline')], [null, R({sec: g.sec, card: g.points[1], css: '.badge'}, 'underline', {keep: true})]]},
 ]});
