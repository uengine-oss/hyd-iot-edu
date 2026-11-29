import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, closeFolder, reopenFolder, ask, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, TOP, TOPS, TITLE, ASK, FIND: F} = W;
// 07편 구간 04d(첫 페이지): 후보 표의 근거 칸, 질문 1 맨 윗줄을 sensors.csv에서 열어 맞춰 본다. 찾는 글은 FIND.wg0412 · 0413.
// 시작: wg-04c 끝. 끝: sensors.csv · components.csv가 열린 화면(닫지 않는다 — 대본 조작 칸). wg0481 ~ wg0483은 녹화 답 R3의 틀린 곳 셋을 짚는다.
const f = F.wg0413, g = F.wg0481, h = F.wg0482;
export default seg({name: 'wg-04d', page: 0, kind: 'view', next: 'wg-04e: 적어 달라는 부탁',
 cues: [
  {id: 'wg0412', at: '줄마다 끝에 근거가', steps: [[null, XR(F.wg0412.basis, F.wg0412.row)]]},
  {id: 'wg0413', at: '먼저 첫 번째 질문의 맨 윗줄', steps: [[null, all(XL(F.wg0412.row), X(f.pair, 'band', {clipOk: true}))], ['근거라고 한 센서 표를', open('sensors.csv', 2)], ['HYD-01은 2행부터 11행까지', EDL(f.first, f.last, 'band')],
   ['맨 윗줄의 유온 센서는', LP(f.first, f.cell, 'underline')], [null, LP(f.first, f.tag, 'underline', {keep: true})], ['답에도 오일 쿨러와', X(f.one)], ['두 줄 아래는 센서와 한계의 짝', X(f.none)]]},
  // 녹화 답 wg04c-r1(R3)의 틀린 곳 셋을 원자료와 모델로 짚는다(대본 wg0481 ~ wg0483) — 표는 칸보다 넓어 오른쪽이 잘리므로 줄 띠는 clipOk, 잘린 값은 XR로 옆으로 굴려 짚고 XL로 되돌린다
  {id: 'wg0481', at: '두 번째 질문 줄로', steps: [[null, X(g.row, 'band', {clipOk: true})], ['부품이 없는 모터도', XR(g.none, g.row)],
   ['바로 위 첫 번째 질문에서는', all(XL(g.row), X(g.q1))], ['그냥 쿨러, 팬', XK(g.raw, 'underline', {clipOk: true})],
   ['설계 때 같은 모델의', all(open('graph.json', 3), edSee(g.model))], ['모델 파일을 열어 보면', ED(g.model)], ['무엇에 무엇이 들어가는지는', closeTab('graph.json')]]},   // 187행까지 굴리는 데 몇 초가 걸려 한 문장 앞에서 연다 — 닫기는 까닭을 다 말한 뒤(wg04d-r1은 밑줄이 0.03초)
  {id: 'wg0482', at: '이제 세 번째 질문입니다', steps: [[null, X(h.row, 'band', {clipOk: true})], ['이 부품을 HYD-07이 쓰고', XK(h.ans)], ['구성 요소 표에서', open('components.csv', 2)],
   ['HYD-01과 HYD-02에는', L(h.cpl[0])], [null, L(h.cpl[1], 'band', {keep: true})], ['HYD-03에는 방금 물은', LP(h.cpl[2], h.rotex, 'underline', {keep: true})],
   ['아래로 내려가면', L(h.cpl[3])], [null, L(h.cpl[4], 'band', {keep: true})], ['물을 부품을 HYD-07에서', X(h.head)],
   ['리턴 필터를 다른 표기로', X(h.hirf, 'band', {clipOk: true})], [null, XK(h.rf, 'band', {clipOk: true})],
   ['리턴 필터 줄을 따라', all(L(h.rtn[0], 'band', {up: true}), L(h.rtn[1], 'band', {keep: true}), L(h.rtn[2], 'band', {keep: true}), async (c, ctx) => { await ctx.sleep(1500); })], ['역시 다섯 대가', all(L(h.rtn[3], 'band', {keep: true}), L(h.rtn[4], 'band', {keep: true}))]]},   // 8 · 18 · 27행과 35 · 42행은 한 화면에 들지 않는다 — 말에 맞춰 두 번에(wg04d-r1은 앞 셋이 0.5초)
  {id: 'wg0483', at: '세 번째 질문 표에는 빠진', steps: [[null, X(F.wg0483.table, 'box', {clipOk: true})], ['물을 값 칸을 보면', all(...F.wg0483.asks.map((q, k) => k ? XK(q) : X(q)))], ['빠진 줄이 하나 더', X(F.wg0483.gap, 'band')]]},
 ]});
