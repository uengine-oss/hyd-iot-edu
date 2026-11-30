// 07편 구간 03d(첫 페이지 — Codex 요청 ②, 리허설은 WG_NOSEND=1): 부탁 ②를 쓰면서 말하고 보냄 → 기다리는 동안 「답이 달라도 내용을 본다」 → 답이 설 때까지. Codex가 expected.csv를 쓴다.
// 시작: wg-03c 끝. 끝: ② 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-03d', page: 0, kind: 'ask', guide: null, next: 'wg-03e: python run.py expected',
 cues: [
  {id: 'wg0359', at: '그대로 기대 답으로 받겠다고', steps: [[null, along('②', [['그대로 기대 답으로 받겠다고', '맞네.'], ['expected 파일을 먼저 열어 보고', '적어 줘.'], ['1번은 짝마다 한 줄로 모으고', '모으고,'], ['그 칸에는 오일 쿨러는']])]]},
  {id: 'wg0360'},
  {hold: {lines: [], allow: ['expected.csv']}},
 ]});
