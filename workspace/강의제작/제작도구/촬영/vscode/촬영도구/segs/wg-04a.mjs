// 07편 구간 04a(첫 페이지 — Codex 요청 ⑤, 리허설은 WG_NOSEND=1): 길잡이 ① 칸 → 부탁 ⑤를 쓰면서 말하고 보냄 → 기다리는 동안 유일 제약이 무엇인지 → 답이 설 때까지(제약을 두 번 돌려도 되게 하는 까닭은 03e의 기다림 말로 옮겼다). Codex가 constraints.cypher를 쓴다.
// 시작: wg-03f 끝 화면. 끝: ⑤ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const GD = P(W.GUIDE);
export default seg({name: 'wg-04a', page: 0, kind: 'ask', guide: null, next: 'wg-04b: constraints.cypher 읽기',
 cues: [
  {id: 'wg0451', at: '유일 제약부터 걸겠습니다', steps: [[null, GD.ring('g1')], [null, along('⑤', [['종류마다 식별자가 겹치지 않게', '써 줘.'], ['두 번 돌려도 오류가', '해 주고,'], ['쿼리를 다 쓰고 나면']])]]},
  {id: 'wg0452'},
  {hold: {lines: [], allow: ['constraints.cypher']}},
 ]});
