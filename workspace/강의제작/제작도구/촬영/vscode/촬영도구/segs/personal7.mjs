// 통합 7회차 VS Code 세 편(qz 퀴즈 · rp 보고서 · br 아침 브리핑)의 녹화 밖 상태 맞춤 — qz-reset · rp-reset · br-reset.mjs가 부른다(녹화하지 않는다).
// 하는 일은 lab-common.mjs의 resetLab(LABS의 그 촬영 폴더 열기 · 신뢰 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 지우기)에 이 회차 것 셋을 더한다:
//   app/features의 ZIP 파일과 AGENTS.md를 ZIP에서 다시 꺼내고(Codex가 설정 · 지시를 고치고 명세 · 스킬을 새로 만든다 — 새로 만든 것은 dropStrayFeatures가 지운다), .env를 지우고(키 넣는 장면을 찍는다),
//   이 PC의 로그인 자리(~/.hyd-course/login)를 본다 — 로그인은 랩 폴더 밖에 남아, 앞 시험의 것이 있으면 점검이 「있다」로 나와 로그인 장면을 찍을 수 없다. 지우지 않고 그 이름을 대며 멈춘다(사람이 보고 옮긴다).
// 노션 「7회차 실습」 · 드라이브 폴더 · 연습 메일처럼 계정 쪽에 있는 것은 여기서 보지 못한다 — 단계표 머리의 알림대로 녹화 전에 사람이 본다.
import fs from 'node:fs';
import os from 'node:os';
import {execFileSync} from 'node:child_process';
const {resetLab, LABS, dropStrayFeatures} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
export async function reset7(key, {logins, top}) {
 const {dir, zip} = LABS[key], root = dir.split('/').pop() + '/';
 const left = logins.filter(n => fs.existsSync(os.homedir() + '/.hyd-course/login/' + n));
 if (left.length) throw Error(key + ': 이 PC에 앞 로그인이 남아 있음 — ~/.hyd-course/login/ 아래 ' + left.join(' · ') + '. 로그인 장면을 찍으려면 랩에서 python run.py logout으로 거두거나 옆으로 옮긴다 (segs/personal7.mjs)');
 if (fs.existsSync(dir + '/.env')) { fs.rmSync(dir + '/.env'); console.log(key + ': 앞 녹화 · 리허설이 남긴 .env를 지움'); }
 const files = execFileSync('C:/Windows/System32/tar.exe', ['-tf', zip], {encoding: 'utf8'}).split(/\r?\n/).filter(f => f.startsWith(root + 'app/features/') && !f.endsWith('/')).map(f => f.slice(root.length));
 dropStrayFeatures(key);
 await resetLab(key, {reload: true, restore: [...files, 'AGENTS.md'], top: ['.env.example', ...top]});
 const {p, close} = await openPage(0), text = await p.text();
 await close();
 if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/personal7.mjs)');
}
