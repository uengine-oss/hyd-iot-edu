// 07편 구간 11c(첫 페이지 — ⑯ 답 보기 + Codex 요청 ⑰, 리허설은 WG_NOSEND=1): ⑯ 답이 1번에 더한 줄(밑줄) → 부탁 ⑰(기대 답 3번 줄들 고치기 · 새 번호 줄 더하기)을 쓰면서 말하고 보냄
//   → 기다리는 동안 다음에 받을 수정 쿼리 이야기(늘) → 답이 설 때까지. Codex가 expected.csv를 고친다. 찾는 글은 FIND.wg1168(녹화한 ⑯ 답 — 대본 「Codex 답에 맞출 큐」 wg1168 첫 문장).
// 입력칸 누르기는 「이어서 3번입니다」에서 — 바로 누르면 짚은 밑줄이 곧 지워진다. 그래서 첫 조각(「이번엔 3번이야. 내 선택대로 …」)은 「제가 고른 대로 반영한 뒤의 정답으로 3번」에서 쓴다.
// 시작: wg-11b 끝(⑯ 답이 선 화면). 끝: ⑰ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-11c', page: 0, kind: 'ask', guide: 'g3', next: 'wg-11d: 고친 기대 답 보기 · 부탁 ⑱',
 cues: [
  {id: 'wg1168', at: '1번에 센서와 상태를', steps: [[null, X(F.wg1168.added, 'underline', {clipOk: true})], ['이어서 3번입니다', pause(0)], [null, along('⑰', [['제가 고른 대로 반영한 뒤의 정답으로 3번', '고치고,'], ['새로 생긴 팬 베어링 번호로', '넣어 줘.'], ['꼴은 지금 3번 줄들과']])]]},
  {id: 'wg1155'},
  {hold: {lines: [], allow: ['expected.csv']}},
 ]});
