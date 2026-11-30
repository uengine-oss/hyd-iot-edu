// 07편 구간 06d(첫 페이지): 같은 적재를 한 번 더 — 터미널에 python run.py repeat.
// 시작: wg-06b 끝 화면. 끝: 터미널에 repeat 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-06d', page: 0, kind: 'run', guide: 'g1', next: 'wg-06e: 결과 화면 F5',
 cues: [
  {id: 'wg0660', at: 'repeat 명령으로 돌립니다', steps: [[null, cmd('python run.py repeat')], [END, enter], [null, ran()]]},
 ]});
