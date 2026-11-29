import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, closeFolder, reopenFolder, ask, send, IU, X, XK, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, TOP, TOPS, TITLE, ASK, FIND: F} = W;
// 07편 구간 04f(첫 페이지): Codex가 적은 expected.csv를 열어 읽고(wg0416), 고쳐 달라고 한 곳을 확인하고(wg0486), 근거 칸의 틀린 줄 번호를 원자료와 맞춰 본다(wg0487). 찾는 글은 FIND.wg0416 · 0486 · 0487(녹화 답 wg04e-r1에 맞춘다).
// 시작: wg-04e 끝. 끝: expected.csv 탭이 앞에 열린 화면(다음 구간은 근거 칸 고침 부탁 R5).
const f = F.wg0416, g = F.wg0486, h = F.wg0487;
export default seg({name: 'wg-04f', page: 0, kind: 'view', next: 'wg-04g: 근거 칸 고침 부탁',
 cues: [
  {id: 'wg0416', at: '적힌 파일을 열어', steps: [[null, open('expected.csv', 3)], ['한 줄이 물음 하나', EDL(f.first, f.last, 'band')], ['몇 번 질문을, 어떤 값으로', L(f.head, 'underline')], ['볼 열이라는 칸에', LP(f.first, f.both, 'box')]]},
  {id: 'wg0486', at: '이제 고쳐 달라고 한 곳부터', steps: [['두 번째 질문 줄은', LP(g.q2, g.name)], ['구동 모터 자리는', LP(g.q2, g.none, 'underline', {keep: true})],
   ['세 번째 질문의 커플링 줄에는', all(L(g.rotex), L(g.cpl, 'band', {keep: true}))], ['가동이 넷, HYD-07만', LP(g.rotex, g.h07, 'underline', {keep: true})], ['사내 품번으로 묻는 줄과', all(L(g.cpl), L(g.x, 'band', {keep: true}))]]},
  {id: 'wg0487', at: '근거 칸도 한 곳', steps: [[null, LP(g.rotex, h.rotexBasis)], ['구성 요소 표의 35행은', all(tab('components.csv'), L(h.r35))], ['HYD-04의 커플링은', L(h.r33, 'band', {keep: true})],
   ['리턴 필터 줄들도', all(tab('expected.csv'), LP(h.hirf, h.hirfBasis))], ['이것도 고쳐 달라고', edSee(f.head, {line: f.head})]]},   // 근거 칸을 보려고 옆으로 굴린 편집기를 구간 안에서 왼쪽 끝으로 되돌린다
 ]});
