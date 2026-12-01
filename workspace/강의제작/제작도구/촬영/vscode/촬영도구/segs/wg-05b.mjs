// 07편 구간 05b(첫 페이지): 글상자를 걷고 ⑥ 답의 예측을 받음 → 터미널에 python run.py probe. 찾는 글은 FIND.wg0605. 대본 「Codex 답에 맞출 큐」 — wg0552의 말(예측을 한두 마디로)을 녹화한 답에 맞춘다.
// 시작: wg-05a 끝(⑥ 답이 선 화면, 다섯 경우 글상자). 끝: 터미널에 probe 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-05b', page: 0, kind: 'view', guide: 'g1', note: {lines: W.FIVE, at: W.FIVE_AT}, next: 'wg-05c: 결과 화면 F5',
 cues: [
  {id: 'wg0552', at: 'Codex는 첫째와 둘째는', steps: [[null, all(noteOff, X(F.wg0605.list, 'box', {clipOk: true}))], ['python run.py probe입니다', cmd('python run.py probe')], [END, enter], [null, ran()]]},
 ]});
