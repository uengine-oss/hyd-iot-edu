// 07편 구간 09d(첫 페이지 — Codex 요청 ⑪, 리허설은 WG_NOSEND=1): 부탁 ⑪(왜 0줄인지 · RF-10이 든 속성 줄 — 파일은 고치지 않음)을 쓰면서 말하고 보냄 → 답이 설 때까지.
// 시작: wg-09b 끝 화면. 끝: ⑪ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-09d', page: 0, kind: 'ask', guide: 'g2', next: 'wg-09e: 까닭 보고 넓히기',
 cues: [
  {id: 'wg0957', at: '다른 번호로 물은 줄이 왜 0줄인지', steps: [[null, along('⑪', [['다른 번호로 물은 줄이 왜 0줄인지', '설명해 줘.'], ['모델 파일에서 리턴 필터 부품 노드를', '보여 줘.'], ['아직 파일은 고치지 말라고']])]]},
  {hold: {lines: []}},
 ]});
