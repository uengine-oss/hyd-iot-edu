// 07편 구간 09e(첫 페이지 — Codex 요청 ⑫, 리허설은 WG_NOSEND=1): ⑪ 답의 까닭(other_codes · 근거 줄 링크)을 짚음 → 부탁 ⑫를 쓰면서 말하고 보냄 → 기다리는 동안 OR · CASE를 미리 → 답이 설 때까지. Codex가 query.cypher 3번을 넓힌다.
// 입력칸 누르기(쓰면서 말하기의 첫 걸음)는 「까닭을 알았으니」까지 미룬다 — 바로 누르면 짚은 밑줄이 곧 지워진다(11-30 wg09e의 other_codes 밑줄 0.1초).
// 시작: wg-09d 끝(⑪ 답이 선 화면). 끝: ⑫ 답이 다 선 화면. 찾는 글은 FIND.wg1005(녹화한 ⑪ 답의 근거 줄에 맞춘다). 쿼리에 OR · CASE가 아닌 꼴이 오면 wg0958 · wg0955를 그 낱말로 맞춘다.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-09e', page: 0, kind: 'ask', guide: 'g2', next: 'wg-09f: 넓힌 쿼리 읽기',
 cues: [
  {id: 'wg0954', at: '다른 번호를 모아 둔 목록 속성에', steps: [[null, X(F.wg1005.why, 'underline')], ['들어 있다고 하네요', X(F.wg1005.link, 'underline', {clipOk: true})], ['까닭을 알았으니', pause(0)], [null, along('⑫', [['다른 번호로도 찾게 넓혀 달라고', '넓혀 줘.'], ['찾는 자리는 부품에 모아 둔', '목록에서만 찾고,'], ['여러 덩어리로 나누지 말고', '쓰고,'], ['없는 번호면 아무것도 안 나오게', '돌려줘.'], ['열 이름은 지금 그대로']])]]},
  {id: 'wg0958'},
  {hold: {lines: [], allow: ['query.cypher']}},
 ]});
