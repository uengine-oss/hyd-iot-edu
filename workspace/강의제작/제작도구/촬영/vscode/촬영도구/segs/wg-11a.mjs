// 07편 구간 11a(첫 페이지 — Codex 요청 ⑮, 리허설은 WG_NOSEND=1): Codex 입력칸 → 부탁 ⑮를 쓰면서 말하고 보냄 → 기다리는 동안 스키마에 먼저 정하는 까닭 → 답이 설 때까지. Codex가 schema_additions.csv에 한 줄을 쓴다.
// 시작: wg-10f 끝 화면. 끝: ⑮ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-11a', page: 0, kind: 'ask', guide: 'g3', next: 'wg-11b: 기대 답 1번 고치기 부탁',
 cues: [
  {id: 'wg1151', at: '그 표에 한 줄만 더하면', steps: [[null, inp]]},
  {id: 'wg1152', at: '이름은 status로 해 달라고', steps: [[null, along('⑮', [['이름은 status로 해 달라고', '이름은 status,'], ['자료형은 글자, 필수는 아니라고', '필수는 아니야.'], ['떼어 낸 센서에는 떼어 냄이라고', '적을 거야.'], ['지우지 않고 남겨 두려는']])]]},
  {id: 'wg1166'},
  {hold: {lines: [], allow: ['schema_additions.csv']}},
 ]});
