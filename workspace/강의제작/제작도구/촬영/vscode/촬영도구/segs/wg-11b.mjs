// 07편 구간 11b(첫 페이지 — ⑮ 답 보기 + Codex 요청 ⑯, 리허설은 WG_NOSEND=1): schema_additions.csv에 들어간 줄 → 부탁 ⑯(기대 답 1번에 센서와 상태를 짝지은 줄)을 쓰면서 말하고 보냄
//   → 기다리는 동안(둘 다 늘) 기대 답을 고치는 때 · 1번 쿼리도 상태를 돌려줘야 하는 까닭 → 답이 설 때까지. Codex가 expected.csv를 고친다. 찾는 글은 FIND.wg1209(Codex가 적은 줄에 맞춘다).
// 입력칸 누르기는 「기대 답은 수정본을 반영하기 전의」까지 미룬다 — 바로 누르면 그 줄의 띠가 곧 지워진다(11-30 wg09e). 그래서 첫 조각은 그 뒤 「제가 고른 대로 반영한 뒤의 정답으로」에서 쓴다.
// 시작: wg-11a 끝(⑮ 답이 선 화면). 끝: ⑯ 답이 다 선 화면, schema_additions.csv 탭.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-11b', page: 0, kind: 'ask', guide: 'g3', next: 'wg-11c: 기대 답 3번 고치기 부탁',
 cues: [
  {id: 'wg1153', at: '스키마에 더하는 표에', steps: [[null, all(open('schema_additions.csv', 3), L(F.wg1209.row, 'band'))], ['기대 답은 수정본을 반영하기 전의', pause(0)], [null, along('⑯', [['제가 고른 대로 반영한 뒤의 정답으로', '고칠 거야.'], ['이번에도 질문마다 하나씩', '1번이야.'], ['떼어 낸 센서의 상태가 보이는', '넣어 줘.'], ['볼 열 이름은 센서 더하기 상태로', '하고,'], ['그 줄에는 HYD-01의 센서를', '다 적고,'], ['상태가 없는 센서는']])]]},
  {id: 'wg1154'},
  {id: 'wg1172'},
  {hold: {lines: [], allow: ['expected.csv']}},
 ]});
