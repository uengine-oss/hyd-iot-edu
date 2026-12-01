// 07편 구간 11f(첫 페이지 — ⑲ 답 보기 + Codex 요청 ⑳, 리허설은 WG_NOSEND=1): ⑲ 답의 짝 표(Asset.id · Asset.name · Asset.status · Sensor.limit) → Codex 입력칸 → 부탁 ⑳(update.cypher)을 쓰면서 말하고 보냄
//   → 기다리는 동안 보낸 말풍선의 구절을 짚으며 쿼리에서 볼 것 둘(늘) → 답이 설 때까지. Codex가 update.cypher를 쓴다. 찾는 글은 FIND.wg1171(녹화한 ⑲ 답 — ⑲ 글은 녹화 밖에서 보내 보지 않았다, 대본 「Codex 답에 맞출 큐」).
// Codex가 애매한 줄을 물어 오면 그 자리에서 멈추고(뒤 부탁을 보내지 않는다) 영상 V-13대로 정한다.
// 시작: wg-11e 끝(⑲ 답이 선 화면). 끝: ⑳ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const t = F.wg1171;
export default seg({name: 'wg-11f', page: 0, kind: 'ask', guide: 'g3', next: 'wg-11g: update.cypher 읽기',
 cues: [
  {id: 'wg1171', at: '짝지은 표가 왔네요', steps: [[null, X(t.table, 'box', {clipOk: true})], ['설비코드 열로 설비 노드를', X(t.id, 'underline', {clipOk: true})], ['설비명 열과 상태 열은', X(t.name, 'underline', {clipOk: true})], [null, XK(t.status, 'underline', {clipOk: true})],
   ['한계 열은 센서의 limit', X(t.limit, 'underline', {clipOk: true})], ['이 짝대로 쿼리를', inp]]},
  {id: 'wg1167', at: '기다리면서 말씀드린 조건들을', steps: [[null, along('⑳', [['기다리면서 말씀드린 조건들을', '써 줘.'], ['먼저 볼 자료는 수정본 표 세 개로', '보면 돼.'], ['반영할 것 줄에', '적어 줘.'], ['식별자로 노드를 찾아서', '고치고,'], ['설비 코드 같은 값은 쿼리에 직접', '받아 와.'],
   ['수로 담을 값은 수로 바꾸고', '건드리지 마.'], ['안 쓰는 설비와 떼어 낸 센서는', '적어 줘.'], ['애매한 줄이 있으면 먼저']])]]},
  {id: 'wg1158', at: '새 번호가 이미 있으면', steps: [[null, X('다시 더하지 않게', 'underline')], ['관계를 건드리지 말라고 한 건', X('관계는 건드리지 마', 'underline')], ['쿼리에서는 두 가지를', clr]]},
  {hold: {lines: [], allow: ['update.cypher']}},
 ]});
