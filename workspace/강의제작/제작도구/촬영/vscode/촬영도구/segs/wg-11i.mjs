// 07편 구간 11i(첫 페이지): 터미널에 python run.py sensors(고친 뒤) — wg1163의 끝 문장을 화면이 바뀌는 자리에서 나눈 큐.
// 시작: wg-11g 끝 화면. 끝: 터미널에 sensors 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-11i', page: 0, kind: 'run', guide: 'g3', next: 'wg-11j: 결과 화면 F5',
 cues: [
  {id: 'wg1181', at: 'sensors부터 돌립니다', steps: [[null, cmd('python run.py sensors')], [END, enter], [null, ran()]]},
 ]});
