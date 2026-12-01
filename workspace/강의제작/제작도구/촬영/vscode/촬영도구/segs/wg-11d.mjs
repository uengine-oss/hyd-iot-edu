// 07편 구간 11d(첫 페이지 — 고친 기대 답 보기 + Codex 요청 ⑱, 리허설은 WG_NOSEND=1): 고친 expected.csv의 줄(불용 · 떼어 냄 · 새 번호 줄) → 부탁 ⑱(1번 쿼리가 상태도 돌려주게)을 쓰면서 말하고 보냄
//   → 기다리는 동안 열과 속성의 짝부터 받는 까닭(늘) → 답이 설 때까지. Codex가 query.cypher 1번을 고친다. 찾는 글은 FIND.wg1156(Codex가 고친 줄에 맞춘다 — 대본 「Codex 답에 맞출 큐」).
// 시작: wg-11c 끝(⑰ 답이 선 화면). 끝: ⑱ 답이 다 선 화면, expected.csv 탭.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const n = F.wg1156;
export default seg({name: 'wg-11d', page: 0, kind: 'ask', guide: 'g3', next: 'wg-11e: 상태 조각 보기 · 부탁 ⑲',
 cues: [
  {id: 'wg1156', at: '리턴 필터를 쓰는 설비 가운데', steps: [[null, all(open('expected.csv', 3), LP(n.h07, n.status, 'underline'))], ['팬 진동 센서의 상태가 떼어 냄으로', ED(n.ts, 'underline')], ['새 번호로 묻는 줄도', L(n.added, 'band')], ['기대 답에 상태가 생겼으니', pause(0)], [null, along('⑱', [['1번 쿼리도 그 상태를 돌려주게', '고쳐 줘.'], ['열 이름은 기대 답에 적은 대로']])]]},
  {id: 'wg1173'},
  {hold: {lines: [], allow: ['query.cypher']}},
 ]});
