// 07편 구간 05c(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 실험 카드 다섯(거절 둘 · 오류 없이 받아 줌 둘 · 만든 관계 0개) → 넣는 쿼리를 시키는 법 글상자. 찾는 글은 FIND.wg0606.
// 시작: 둘째 페이지에 04c의 결과 화면(유일 제약 걸기), output/result.html = probe. 끝: 같은 화면(글상자는 걷음). wg0556의 끝 문장은 녹화한 예측과 실제가 어떻게 달랐는지 그대로 맞춘다.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const k = F.wg0606, card = (i, o = {}) => ({card: k.cards[i], cardHas: true, ...o});
export default seg({name: 'wg-05c', page: 1, kind: 'result', next: 'wg-06a: 넣는 쿼리 부탁',
 cues: [
  {id: 'wg0553', at: '첫 번째, CREATE로 같은 줄을', before: f5(TITLE.probe), steps: [[null, R(card(0), 'box')], ['두 번째에서 DB가 거절했습니다', R(card(0, {css: '.badge'}), 'underline')]]},
  {id: 'wg0554', at: '두 번째가 바로 그 MERGE', steps: [[null, R(card(1), 'box')], ['DB는 거절했습니다', R(card(1, {css: '.badge'}), 'underline')]]},
  {id: 'wg0555', at: '세 번째는 속성 이름 id를', steps: [[null, R(card(2), 'box')], ['DB는 그대로 받았고', R(card(2, {css: '.badge'}), 'underline')], ['네 번째는 화살표를 거꾸로', R(card(3), 'box')], ['모델의 방향대로 물으면 0행', R(card(3, {phrase: k.says[3]}), 'underline')]]},
  {id: 'wg0556', at: '마지막은 끝 노드가 아직 없는', steps: [[null, R(card(4), 'box')], ['만들어진 관계는 0개예요', R(card(4, {phrase: '만든 관계는 0개입니다'}), 'underline')]]},
  {id: 'wg0557', at: 'MERGE로 쓰게 하고', steps: [[null, note(W.SUM.slice(0, 1), {at: 'tr'})], ['괄호 안에는 식별자만', note(W.SUM.slice(0, 2), {at: 'tr'})], ['노드를 먼저 넣은 다음에', note(W.SUM.slice(0, 3), {at: 'tr'})], ['화살표 방향과 속성 이름은', note(W.SUM.slice(0, 4), {at: 'tr'})], ['넣은 뒤에는 개수를', note(W.SUM, {at: 'tr'})], [END, noteOff]]},
 ]});
