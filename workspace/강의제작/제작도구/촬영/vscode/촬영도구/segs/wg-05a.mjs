// 07편 구간 05a(첫 페이지 — Codex 요청 ④, 리허설은 WG_NOSEND=1): 다섯 경우 글상자 → Codex 입력칸 → 부탁 ④를 쓰면서 말하고 보냄 → 기다리는 동안 글상자 다섯 줄을 하나씩 → 답이 설 때까지(글상자는 다음 구간 첫머리에서 걷는다).
// 시작: wg-04b 끝 화면. 끝: ④ 답이 다 선 화면, 글상자가 떠 있다.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-05a', page: 0, kind: 'ask', guide: 'g1', next: 'wg-05b: 예측 받기 · probe',
 cues: [
  {id: 'wg0551', at: '다섯 가지 경우를 Codex에게', steps: [[null, note(W.FIVE, {at: W.FIVE_AT})], [END, inp]]},
  {id: 'wg0558', at: '예측만 하면 되니까', steps: [[null, along('④', [['예측만 하면 되니까', '예측해 줘.'], ['같은 노드를 CREATE로 두 번', '두 번 넣을 때,'], ['MERGE에 이름까지 적었는데', '살짝 다를 때,'], ['id를 대문자로 잘못', '적었을 때,'], ['화살표를 거꾸로 넣었을 때', '넣었을 때,'],
   ['끝 노드가 아직 없는 관계를', '넣었을 때 —'], ['막는지 받아 주는지만 묻지 않고', '빠지는지를'], ['까닭을 붙여서 한 줄씩만']])]]},
  {id: 'wg0559', at: '다섯 가지를 하나씩 예측해 보세요', steps: [[null, N(1, 'box')], [null, pause(450)], [null, N(2, 'box')], [null, pause(450)], [null, N(3, 'box')], ['오류를 내고 막을지', N(4, 'box')], [null, pause(450)], [null, N(5, 'box')]]},
  {hold: {lines: []}},
 ]});
