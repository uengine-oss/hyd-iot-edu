// 07편 구간 03a(첫 페이지): 기대 답을 먼저 적는 까닭 → 질문 셋 글상자(편집기 위) → 물을 설비(HYD-01 · HYD-02) → 글상자를 구석으로 → Codex 입력칸. Codex 부탁 없음(다음 03b가 ①을 보낸다).
// 시작: wg-02c 끝 화면. 끝: 구석에 질문 글상자, 입력 초점 Codex.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-03a', page: 0, kind: 'say', guide: null, next: 'wg-03b: 부탁 ①',
 cues: [
  {id: 'wg0351', at: '1번은 설비에서 구성 요소를 거쳐', steps: [[null, note(W.QN.slice(0, 1), {at: W.QN_AT})], ['2번은 설비에서 구성 요소를 거쳐', note(W.QN.slice(0, 2), {at: W.QN_AT})], ['3번은 거꾸로 부품에서', note(W.QN, {at: W.QN_AT})]]},
  {id: 'wg0352', at: '1번은 HYD-01로 물을게요', steps: [[null, note([W.QN_SET[0], W.QN[1], W.QN[2]], {at: W.QN_AT})], ['2번은 HYD-02예요', note(W.QN_SET, {at: W.QN_AT})], [END, all(note(W.QN_SET, {at: W.QN_CORNER}), inp)]]},
 ]});
