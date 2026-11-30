// 07편 구간 10c(첫 페이지 — Codex 요청 ⑪, 리허설은 WG_NOSEND=1): Codex 입력칸 → 부탁 ⑪을 쓰면서 말하고 보냄 → 기다리는 동안 지운다는 것이 그래프에서 어떤 일인지 → 답이 설 때까지.
// 시작: wg-10a 끝 화면. 끝: ⑪ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-10c', page: 0, kind: 'ask', guide: 'g3', next: 'wg-10d: 견줌 표 보기',
 cues: [
  {id: 'wg1053', at: '고르는 쪽에 따라 답이', steps: [[null, inp]]},
  {id: 'wg1060', at: '아직은 묻기만 하는 거라', steps: [[null, along('⑪', [['아직은 묻기만 하는 거라', '고치지 말고,'], ['상태로 남길 때와 지울 때', '달라지는지,'], ['그래프를 보는 사람이 무엇을 보고', '견줘 줘.'], ['센서를 남기려면 스키마에']])]]},
  {id: 'wg1054'},
  {hold: {lines: []}},
 ]});
