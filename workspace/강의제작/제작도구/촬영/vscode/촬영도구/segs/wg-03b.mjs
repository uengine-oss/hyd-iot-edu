// 07편 구간 03b(첫 페이지 — Codex 요청 ①, 리허설은 WG_NOSEND=1): 부탁 ①을 쓰면서 말하고 보냄 → 기다리는 동안 3번을 리턴 필터로 정한 까닭(구석 글상자 ③) → 답이 설 때까지.
// 시작: wg-03a 끝(구석에 질문 글상자). 끝: ① 답이 다 선 화면(글상자는 걷음).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-03b', page: 0, kind: 'ask', guide: null, note: {lines: W.QN_SET, at: W.QN_CORNER}, next: 'wg-03c: ① 답 보기',
 cues: [
  {id: 'wg0353', at: '어디에 쓰이는지부터', steps: [[null, along('①', [['어디에 쓰이는지부터', '필요해.'], ['방금 정한 대로 정답을', '물을 거야.'], ['1번은 센서와 구성 요소', '짝지어서 적고,'], ['센서는 태그로', '「없음」으로.'], ['2번은 구성 요소를 모델에 적힌', '이름으로 적고,'], ['부품은 사내 품번으로', '남겨 줘.'],
   ['3번은 리턴 필터라는 부품으로', '질문이야.'], ['사내 품번으로 물은 줄, 다른 번호', '나와야 해.'], ['없는 번호 줄에는 설비 대신', '적고.'], ['수정본을 반영하기 전 답으로']])]]},
  {id: 'wg0354', at: '3번 부품을 리턴 필터로 정한', steps: [[null, N(3, 'box')], [END, noteOff]]},
  {hold: {lines: []}},
 ]});
