// 통합 7회차 VS Code 다섯 편의 녹화 밖 상태 맞춤 — qz-reset(7-1) · br-reset(7-2) · rp-reset(7-3) · sk-reset(7-4) · my-reset(7-5) · s7-end(다 찍은 뒤 거두기)가 부른다(녹화하지 않는다).
// 실습 폴더 셋(LABS qz · br · sk)을 쓴다. 7-3은 7-2의 폴더를, 7-5는 7-4의 폴더를 앞 편이 끝난 그대로 이어 써, 화면만 첫 화면으로 돌린다(resetLab keep).
// 녹화용 홈(HOME): 로그인(~/.hyd-course/login)과 넣은 스킬(~/.agents/skills)은 실습 폴더 밖 홈에 남는다. 이 PC의 진짜 홈과 섞이지 않게, 녹화 터미널의 USERPROFILE을 HOME으로 두는 설정을
//   이 회차 동안만 녹화 브라우저에 얹는다(prep의 「더」). 자리는 문서 스킬 촬영 폴더 옆(D:/HYD-Practice/skp-<해시>/haneul)이고, 넣기 명령이 그 자리를 터미널에 찍어 폴더 이름을 대본 my0407의 이름(김하늘)으로 둔다.
//   Codex는 홈을 환경 값이 아니라 윈도우 계정에서 찾아 HOME의 스킬을 보지 못한다(2026-12-24 시험) → 7-4 · 7-5는 학생 역 계정 폴더(CODEX_HOME)의 skills/make-document를 HOME의 그 자리에 잇는다(junction).
//   그래서 sk-reset · my-reset · s7-end는 CODEX_HOME을 주어 부른다. 다 찍으면 s7-end가 설정과 이음을 거둔다 — 남으면 그 계정으로 도는 다른 시험이 이 스킬을 본다. HOME은 지우지 않는다(로그인이 들어 있다 — 촬영 폴더를 지울 때 함께 지운다).
// 칸막이: 7-2 · 7-3은 회사 구글 계정으로 찍는다(사용자 2026-12-25). 녹화 터미널의 에이전트에게 연습 메일 · 일정만 보이게, HOME의 칸막이(실습시작/reference/session7_guard.py)를 터미널 환경에 얹는다.
//   두고 켜는 일은 작업 폴더의 녹화준비/칸막이켜기.py가 하고(메일 원본이 답하는 까닭도 그 머리말), 칸막이가 없으면 되돌리기가 멈춘다 — 끼지 않은 채 돌면 진짜 회사 일정이 화면과 LLM으로 간다.
// 노션 「7회차 실습」 · 드라이브 폴더 · 연습 메일처럼 계정 쪽에 있는 것은 여기서 보지 못한다 — 단계표 머리의 알림대로 녹화 전에 사람이 본다.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const {resetLab, LABS, dropStrayFeatures} = await import('./lab-common.mjs');
const {openPage, CFG} = await import('../page.mjs');
const {prep} = await import('../prep.mjs');
export const HOME = LABS.sk.dir.replace(/[^/]+$/, 'haneul'), SKILL = HOME + '/.agents/skills/make-document';
const GUARD = HOME + '/칸막이', ENV = 'terminal.integrated.env.windows', TAR = 'C:/Windows/System32/tar.exe', login = n => HOME + '/.hyd-course/login/' + n, stop = m => { throw Error(m + ' (segs/personal7.mjs)'); };
const 이음 = () => process.env.CODEX_HOME ? path.join(process.env.CODEX_HOME, 'skills', 'make-document') : stop('CODEX_HOME이 없음 — 학생 역 계정 폴더를 주어 부른다(CODEX_HOME=<값> ./run.sh reset …)');
const 잇기 = l => { fs.mkdirSync(path.dirname(l), {recursive: true}); fs.symlinkSync(SKILL.replaceAll('/', '\\'), l, 'junction'); };
const 이음인가 = l => { const s = fs.lstatSync(l, {throwIfNoEntry: false}); if (s && !s.isSymbolicLink()) stop(l + '이 이음(junction)이 아니라 진짜 폴더 — 손대지 않는다'); return !!s; };
const 칸막이 = key => { if (key !== 'br') return {}; if (!fs.existsSync(GUARD + '/guard.json')) stop('br: 칸막이가 없음 — 회사 계정으로 찍으니 녹화준비/칸막이켜기.py 켜기를 먼저 돌린다'); return {PYTHONPATH: (GUARD + '/site').replaceAll('/', '\\'), TRIAL_GUARD: (GUARD + '/guard.json').replaceAll('/', '\\')}; };
// 로그인: 있어야 = 앞 편이 해 둔 것, 없어야 = 이 편이 로그인 장면을 찍을 것. 지우지 않고 그 이름을 대며 멈춘다(사람이 랩에서 python run.py logout으로 거둔다)
function 로그인보기(key, 있어야, 없어야) {
 const miss = 있어야.filter(n => !fs.existsSync(login(n))), left = 없어야.filter(n => fs.existsSync(login(n)));
 if (miss.length) stop(key + ': 앞 편에서 해 둔 로그인이 없음 — ' + miss.map(login).join(' · '));
 if (left.length) stop(key + ': 앞 로그인이 남아 있어 로그인 장면을 찍을 수 없음 — ' + left.map(login).join(' · ') + '. 랩에서 python run.py logout으로 거둔다');
}
async function 화면(key, dir, o) {
 for (const d of ['AppData/Local', 'AppData/Roaming']) fs.mkdirSync(HOME + '/' + d, {recursive: true});   // 이 둘이 없으면 PowerShell이 제 기록(Microsoft/…/ModuleAnalysisCache)을 지금 폴더 — 실습 폴더 — 에 만들어 탐색기에 학생에게 없는 폴더가 선다(2026-12-25 연습)
 const r = await prep(dir, {[ENV]: {...CFG.settings[ENV], USERPROFILE: HOME.replaceAll('/', '\\'), ...칸막이(key)}});
 console.log(key + ': 녹화 터미널의 홈 ' + HOME + (r.settings.length ? ' — 바꾼 설정 ' + r.settings.join(' · ') : ' (그대로)'));
 await resetLab(key, {reload: true, ...o});
 const {p, close} = await openPage(0), text = await p.text();
 await close();
 if (text.includes('Tasks')) stop('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive)');
}
// 편의 처음(7-1 · 7-2 · 7-4): 실습 폴더를 ZIP 그대로 돌린다. app/ 랩은 app/features와 AGENTS.md를 ZIP에서 다시 꺼내고 Codex가 새로 만든 것을 지운다. app/이 없는 문서 스킬 폴더는 통째로 비우고 다시 푼다.
export async function reset7(key, {있어야 = [], 없어야 = [], top = []}) {
 const {dir, zip, bare} = LABS[key], root = dir.split('/').pop() + '/';
 로그인보기(key, 있어야, 없어야);
 if (fs.existsSync(dir + '/.env')) { fs.rmSync(dir + '/.env'); console.log(key + ': 앞 녹화 · 리허설이 남긴 .env를 지움'); }
 let restore = [];
 if (bare) {
  for (const f of fs.readdirSync(dir)) fs.rmSync(dir + '/' + f, {recursive: true, force: true});
  execFileSync(TAR, ['-xf', zip, '-C', dir.slice(0, -root.length)]);
  for (const d of [SKILL, HOME + '/.agents/make-document_이전']) fs.rmSync(d, {recursive: true, force: true});   // 앞 녹화 · 리허설이 녹화용 홈에 넣은 것
  const l = 이음(); if (!이음인가(l)) 잇기(l);
 } else {
  restore = [...execFileSync(TAR, ['-tf', zip], {encoding: 'utf8'}).split(/\r?\n/).filter(f => f.startsWith(root + 'app/features/') && !f.endsWith('/')).map(f => f.slice(root.length)), 'AGENTS.md'];
  dropStrayFeatures(key); top = ['.env.example', ...top];
 }
 await 화면(key, dir, {restore, top});
}
// 앞 편의 폴더를 이어 쓰는 편의 처음(7-3 · 7-5): 파일은 그대로, 화면만
export async function next7(key, {있어야 = [], 넣은스킬 = false, top = []}) {
 로그인보기(key, 있어야, []);
 if (넣은스킬 && !fs.existsSync(SKILL + '/SKILL.md')) stop(key + ': 7-4에서 넣은 스킬이 없음 — ' + SKILL + '. 7-4부터 찍는다');
 if (넣은스킬 && !이음인가(이음())) 잇기(이음());      // s7-end가 이음만 거뒀다(다른 회차가 그 계정을 쓰는 동안) — 넣은 스킬은 홈에 그대로 있다
 await 화면(key, LABS[key].dir, {keep: true, top});
}
// 다 찍은 뒤: 녹화 터미널의 홈 설정을 기본으로 돌리고 이음을 거둔다(이음만 지우고 HOME의 스킬은 둔다)
export async function end7() {
 const l = 이음(); if (이음인가(l)) fs.unlinkSync(l);
 const r = await prep(LABS.sk.dir);
 console.log('거둠: 이음 ' + (이음인가(l) ? '남음' : '없음') + ' · 되돌린 설정 ' + (r.settings.join(' · ') || '없음'));
}
