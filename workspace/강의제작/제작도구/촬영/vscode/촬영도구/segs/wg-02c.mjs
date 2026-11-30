// 07편 구간 02c(첫 페이지): 랩 DB 띄우기 — python run.py db. 끝날 때까지 터미널이 조용하다(그동안 wg0254를 말한다 — 자르지 않는다).
// 시작: wg-02a 끝(터미널에 첫 실행 출력). 끝: 터미널에 db 출력과 빈 프롬프트. 랩 DB: 없음 → 띄움(빈 DB). Docker Desktop이 떠 있어야 한다.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-02c', page: 0, kind: 'run', guide: null, next: 'wg-02d: 결과 화면 F5',
 cues: [
  {id: 'wg0253', at: '터미널에 python run.py db라고', steps: [[null, cmd('python run.py db')], ['칩니다', enter]]},
  {id: 'wg0254'},
  {hold: {term: '랩 DB 준비 완료', lines: [], timeout: 180000}},
  {id: 'wg0255', at: '랩 DB 준비 완료라고', steps: [[null, T('랩 DB 준비 완료', 'underline')], [null, ran()]]},
 ]});
