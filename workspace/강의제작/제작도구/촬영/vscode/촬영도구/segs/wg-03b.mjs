// 07편 구간 03b(첫 페이지 — Codex 요청 ①, 리허설은 WG_NOSEND=1): 부탁 ①(1번 정답만)을 쓰면서 말하고 보냄 — 「먼저 1번입니다」에서 구석 질문 글상자 ① 줄 테두리 → 기다리는 동안 2번을 모델 이름으로 받는 까닭(늘) → 답이 설 때까지.
// 시작: wg-03a 끝(구석에 질문 글상자, 입력 초점 Codex — 새 대화 화면). 끝: ① 답이 다 선 화면(글상자는 다음 구간이 다시 띄운다).
// 쓰는 사이의 테두리(「먼저 1번입니다」)는 다음 조각을 쓰기 시작할 때 지워진다 — 그 조각은 「붙은 센서와」에서 시작해 테두리가 한 문장쯤 보인다(글은 말보다 조금 늦게 따라온다).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-03b', page: 0, kind: 'ask', guide: null, note: {lines: W.QN_SET, at: W.QN_CORNER}, next: 'wg-03c: ① 답 보기 · 부탁 ②',
 cues: [
  {id: 'wg0353', at: '어디에 쓰이는지부터', steps: [[null, along('①', [['어디에 쓰이는지부터', '필요해.'], ['정답은 질문마다 하나씩', '1번이야.'], {at: '먼저 1번입니다', do: N(1, 'box')}, ['붙은 센서와', '보여 줘.'], ['표는 센서마다 한 줄로', '적어 줘.'],
   ['센서는 태그로', '「없음」으로.'], ['수정본을 반영하기 전 답으로', '해 주고,'], ['파일은 고치지 말라고']])]]},
  {id: 'wg0364'},
  {hold: {lines: []}},
 ]});
