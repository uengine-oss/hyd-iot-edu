// 07편 구간 10e(첫 페이지 — Codex 요청 ⑭, 리허설은 WG_NOSEND=1): 부탁 ⑭를 쓰면서 말하고 보냄 → 기다리는 동안 지우는 쪽이 맞을 때 → 답이 설 때까지. Codex가 decisions.csv 두 줄을 쓴다.
// 시작: wg-10d 끝. 끝: ⑭ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-10e', page: 0, kind: 'ask', guide: 'g3', next: 'wg-10f: python run.py changes 다시',
 cues: [
  {id: 'wg1061', at: '둘 다 상태로 남기겠다고', steps: [[null, along('⑭', [['둘 다 상태로 남기겠다고', '남길게.'], ['이 설비가 이 부품을 썼다는 기록', '있어서야.'], ['어느 칸에 무엇을 적을지도', '두 줄에 적어 줘.'], ['이유와 열어 본 줄은 근거 칸에']])]]},
  {id: 'wg1057'},
  {hold: {lines: [], allow: ['decisions.csv']}},
 ]});
