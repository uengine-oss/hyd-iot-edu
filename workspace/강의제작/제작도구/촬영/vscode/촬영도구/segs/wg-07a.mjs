// 07편 구간 07a(첫 페이지 — Codex 요청 ⑧, 리허설은 WG_NOSEND=1): 길잡이 ② 칸 → Codex 입력칸 → 부탁 ⑧을 쓰면서 말하고 보냄 → 기다리는 동안 한계를 비워 둔 칸 이야기 → 답이 설 때까지. Codex가 query.cypher를 쓴다.
// 시작: wg-06d 끝 화면. 끝: ⑧ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const GD = P(W.GUIDE);
export default seg({name: 'wg-07a', page: 0, kind: 'ask', guide: 'g1', next: 'wg-07b: query.cypher 1번 읽기',
 cues: [
  {id: 'wg0751', at: '모델이 그래프 DB에 다 들어갔으니', steps: [[null, GD.ring('g2')], ['그러니 1번 질문만 먼저', inp]]},
  {id: 'wg0755', at: '설비 코드를 하나 받아서', steps: [[null, along('⑧', [['설비 코드를 하나 받아서', '돌려줘.'], ['열 이름은 기대 답에 적은', '해 주고,'], ['구성요소 더하기 센서처럼 이어 적은', '나눠 줘.'], ['한계가 없는 센서는 0으로', '비워 둬.'], ['2번과 3번은 결과를 보고']])]]},
  {id: 'wg0752'},
  {hold: {lines: [], allow: ['query.cypher']}},
 ]});
