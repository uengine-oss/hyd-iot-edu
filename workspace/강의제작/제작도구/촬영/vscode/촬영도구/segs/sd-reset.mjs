// 실전반 6회차 VS Code 1 추가 단계편(기한이 지난 정비를 가려내는 계산은 점검 스킬에 든 프로그램으로): 녹화 밖 확인 — 그 편의 첫 화면이 맞는지만 보고
//   아무것도 바꾸지 않는다(녹화하지 않는다).
// 추가 단계편은 통합 VS Code 1편(LABS.sv) 녹화가 끝난 그 촬영 폴더에서 잇는다. 이 편이 쓰는 아침 담당 메모(extra/followup_memo_overdue.md)는 두 반이 같이 받는
//   실습 ZIP의 랩 맨 위 extra/에 처음부터 들어 있다(2026-12-15 extra 짜임 — 덧붙임 ZIP을 받아 풀던 판을 갈음, 3회차 xj-reset.mjs와 같은 꼴). 학생은 이 편 첫머리에
//   탐색기에서 extra를 연다(단계표 합성/실전_06_04덧 2장).
// 부르기: 통합 VS Code 1편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset sd-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · LABS.sv의 ZIP에 extra/가 없다(extra 짜임 앞의 옛 판 — 생성기 --apply 뒤 새 ZIP을 새 폴더에 풀고
//   LABS를 고친다) · 그 폴더의 extra/가 ZIP과 다르다 · 스킬 자리에 결과 코드(result.py — 통합반 편이 경보 스킬로 옮긴다) 말고 파이썬 프로그램이 이미 있다(이 편이
//   점검 스킬에 더하는 계산 프로그램 — 이 편을 이미 찍은 폴더다. 통합 VS Code 1편부터 다시 찍는다. sv-reset이 스킬 자리를 ZIP 판으로 돌린다).
import fs from 'node:fs';
import path from 'node:path';
const {LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.sv.dir, skills = lab + '/app/features/skills';
const stop = why => { throw Error('sd 되돌리기: ' + why + ' (segs/sd-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 VS Code 1편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 VS Code 1편을 끝까지 찍은 그 화면에서 부른다');
const {files, wrong} = extraAsZip('sv');
if (wrong.length) stop(lab + '/extra/가 받은 ZIP과 다름 — ' + wrong.join(' · ') + ' (통합 VS Code 1편부터 다시 찍는다)');
const programs = fs.existsSync(skills) ? fs.readdirSync(skills, {recursive: true, withFileTypes: true})
 .filter(f => f.isFile() && f.name.endsWith('.py') && f.name !== 'result.py' && !f.parentPath.includes('__pycache__'))
 .map(f => path.relative(lab, path.join(f.parentPath, f.name)).replace(/\\/g, '/')) : [];
if (programs.length) stop('스킬 자리에 파이썬 프로그램이 이미 있음 — ' + programs.join(' · ') + ' — 이 편을 이미 찍은 폴더다. 통합 VS Code 1편부터 다시 찍는다(sv-reset이 스킬 자리를 ZIP 판으로 돌린다)');
console.log('sd: 통합 VS Code 1편 촬영 폴더 ' + lab + ' 그대로 — extra/ ' + files.length + '개 파일이 받은 그대로이고 스킬 자리에 계산 프로그램이 없음(바꾼 것 없음)');
