// 07편 구간 11g(첫 페이지): ⑳이 쓴 update.cypher의 설비 수정 쿼리(반영할 것 줄 · MATCH · SET) → 터미널에 python run.py update. 찾는 글은 FIND.wg1216(녹화한 쿼리 글자에 맞춘다).
// 대본 「Codex 답에 맞출 큐」: wg1159는 ⑳ 답을 본 뒤에 말을 맞추고 음성을 산다 — 지금 말과 FIND는 12-01 r1201f-wg11f 답의 꼴(MATCH 아래 SET 두 줄, FOREACH · CASE 없음 — 11-30 녹화는 SET을 FOREACH · CASE로 감쌌다).
// 시작: wg-11f 끝(⑳ 답이 선 화면). 끝: 터미널에 update 출력. 랩 DB: 적재 → 수정본 반영.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const q = F.wg1216;
export default seg({name: 'wg-11g', page: 0, kind: 'view', guide: 'g3', next: 'wg-11h: 결과 화면 F5',
 cues: [
  {id: 'wg1159', at: '쿼리가 다 써졌네요', steps: [[null, open('update.cypher', 3)], ['설비를 고치는 쿼리 하나만', L(q.marks[0], 'band')], ['맨 위 반영할 것 줄에는', LP(q.marks[0], q.mark0, 'underline')], ['Asset을 MATCH로 찾습니다', ED(q.match, 'underline')],
   ['그 아래 SET 두 줄이', ED(q.set, 'underline')], [null, ED(q.set2, 'underline', {keep: true})]]},   // 2026-12-01 r1201f-wg11f 답은 SET 두 줄뿐(FOREACH · CASE 없음) — 그 마디를 말과 함께 뺌
  {id: 'wg1160', at: 'python run.py update로', steps: [[null, cmd('python run.py update')], [END, enter], [null, ran()]]},
 ]});
