// 07편 구간 11b(첫 페이지 — Codex 요청 ⑭, 리허설은 WG_NOSEND=1): schema_additions.csv에 들어간 줄 → 부탁 ⑭를 쓰면서 말하고 보냄 → 기다리는 동안 기대 답을 고치는 때 · 고치는 쿼리 이야기 → 답이 설 때까지. Codex가 expected.csv를 고친다.
// 시작: wg-11a 끝(⑬ 답이 선 화면). 끝: ⑭ 답이 다 선 화면. 찾는 글은 FIND.wg1209(Codex가 적은 줄에 맞춘다).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-11b', page: 0, kind: 'ask', guide: 'g3', next: 'wg-11c: 고친 정답표 보기',
 cues: [
  {id: 'wg1153', at: '스키마에 더하는 표에', steps: [[null, all(open('schema_additions.csv', 3), L(F.wg1209.row, 'band'))], ['기대 답은 수정본을 반영하기 전의', pause(0)], [null, along('⑭', [['제가 고른 대로 반영한 뒤의 정답으로', '고쳐 줘.'], ['새로 생긴 번호로 묻는 줄과', '더 넣어 줘.'], ['상태를 보는 줄에는 그 설비의', '「없음」으로.'], ['반영한 뒤에 종류마다']])]]},
  {id: 'wg1154'},
  {id: 'wg1155'},
  {hold: {lines: [], allow: ['expected.csv']}},
 ]});
