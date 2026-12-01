// 07편 구간 10c(첫 페이지 — Codex 요청 ⑬, 리허설은 WG_NOSEND=1): Codex 입력칸 → 부탁 ⑬(남길 때 · 지울 때를 표 하나로 — 줄 넷 · 칸 셋 · 추천 한 줄)을 쓰면서 말하고 보냄
//   → 기다리는 동안(셋 다 늘) 지운다는 것이 그래프에서 어떤 일인지 · 바뀐 값만 고치는 까닭 · 수정본의 HYD-07 줄(글상자 「변경: 수정」) → 답이 설 때까지.
// 시작: wg-10a 끝 화면. 끝: ⑬ 답이 다 선 화면(글상자는 wg1063 끝에서 걷는다).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const h7 = F.wg1063;
export default seg({name: 'wg-10c', page: 0, kind: 'ask', guide: 'g3', next: 'wg-10d: 견줌 표 보기 · 고르기',
 cues: [
  {id: 'wg1053', at: '덜컥 고르기 전에', steps: [[null, inp]]},
  {id: 'wg1060', at: '아직은 묻기만 하는 거라', steps: [[null, along('⑬', [['아직은 묻기만 하는 거라', '고치지 말고,'], ['상태로 남길 때와 지울 때를', '견줘 줘.'], ['줄은 설비와 센서를', '네 줄이야.'], ['칸에는 1번이나 3번', '달라지는지,'], ['그래프를 보는 사람이', '되는지,'], ['남기려면 스키마에', '해 줘.'], ['맨 아래에 추천도']])]]},
  {id: 'wg1054'},
  {id: 'wg1062'},
  {id: 'wg1063', at: '저도 수정본을 다시 볼게요', steps: [[null, note(h7.note, {at: W.QN_AT})], ['변경 칸이', N(h7.how, 'underline')], [END, noteOff]]},
  {hold: {lines: []}},
 ]});
