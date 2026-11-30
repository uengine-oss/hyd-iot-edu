// 07편 구간 10d(첫 페이지): ⑪ 답의 견줌 표(HYD-07 줄 · 센서 줄 · 상태 속성 · 추천) → 수정본의 「변경: 수정」을 글상자로 → Codex 입력칸. 찾는 글은 FIND.wg1106(녹화한 답의 견줌 · 추천에 맞춘다).
// 시작: wg-10c 끝(⑪ 답이 선 화면). 끝: 입력 초점 Codex.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const m = F.wg1106;
export default seg({name: 'wg-10d', page: 0, kind: 'view', guide: 'g3', next: 'wg-10e: 결정 적기 부탁',
 cues: [
  {id: 'wg1055', at: '답을 보면, 남길 경우', steps: [[null, X(m.row7, 'band', {clipOk: true})], ['센서는 남기면', X(m.rowS, 'band', {clipOk: true})], ['센서를 상태로 남기려면', X(m.schema, 'underline')], ['Codex의 추천은 설비와 센서를', X(m.pick, 'underline')]]},
  {id: 'wg1056', at: '수정본의 변경 칸이 삭제가 아니라', steps: [[null, note(F.wg1056.note, {at: W.QN_AT})], ['팬 진동 센서는', noteOff], [END, inp]]},
 ]});
