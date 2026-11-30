// 07편 구간 01(첫 페이지): 여는 말 → 오늘 할 일 세 칸(펜 그림) · 우리 몫 한 줄 → 그림을 걷고 왼쪽 아래 길잡이로. 조작은 그림뿐이다.
// 시작: SEG=wg-01 ./run.sh reset wg-reset.mjs — graph-lab 폴더가 열린 웹 VS Code, 탐색기 접힘, 편집기 탭 없음, 터미널 열림(빈 프롬프트), Codex 새 대화. 끝: 길잡이가 뜬 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const THREE = P(W.THREE), GD = P(W.GUIDE);
export default seg({name: 'wg-01', page: 0, kind: 'say', next: 'wg-02a: 첫 python run.py',
 check: async (c, ctx) => {
  const v = await c.serial(() => ctx.p.evaluate(() => ({tabs: document.querySelectorAll('.tabs-container .tab').length, term: !!document.querySelector('.terminal-wrapper')?.checkVisibility(), open: document.querySelectorAll('.explorer-folders-view .monaco-list-row[aria-expanded="true"]').length})));
  if (v.tabs || !v.term || v.open) throw Error('wg-01: 첫 화면이 아님(탭 ' + v.tabs + ' · 터미널 ' + v.term + ' · 펼친 폴더 ' + v.open + ') — SEG=wg-01 ./run.sh reset wg-reset.mjs');
  if (!(await c.serial(() => ctx.p.text())).includes('Ask Codex anything')) throw Error('wg-01: Codex 새 대화 화면이 아님');
 },
 cues: [
  {id: 'wg0151'},
  {id: 'wg0152', at: '먼저 모델 파일에 든', steps: [[null, THREE.draw('s1')], ['그다음 보전팀의 질문을', THREE.draw('s2')], ['마지막으로, 보전팀이', THREE.draw('s3')], ['우리 몫입니다', THREE.draw('mine')], [END, all(THREE.hide(), GD.show('g1', 'g2', 'g3'))]]},
 ]});
