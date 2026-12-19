// 실전반 6회차 VS Code 1 추가 단계편(기한이 지난 정비를 가려내는 계산은 점검 스킬에 든 프로그램으로): 녹화 밖 상태 맞춤 — 통합 VS Code 1편 끝 화면에 실전반 몫을 얹는다(녹화하지 않는다).
// 추가 단계편은 통합 VS Code 1편(LABS.sv — 통합반 ZIP) 녹화가 끝난 그 촬영 폴더와 끝 화면에서 잇고, 이 모듈이 실전반 ZIP(LABS.sv.plus)에만 있는 몫 — 아침 담당 메모
//   extra/followup_memo_overdue.md · 규칙 파일 끝 줄 — 을 얹는다(lab-common plusOverlay, 두 반은 반마다 ZIP을 받는다 — 2026-12-16). 학생은 이 편 2장에서 extra를 처음 연다.
//   탐색기 · 터미널 · 결과 화면 · Codex 대화는 통합 VS Code 1편 끝 그대로이고 탐색기에 extra가 새로 보인다. 5회차 xn-reset.mjs와 같은 꼴이다.
// 부르기: 통합 VS Code 1편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset sd-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · 실전반 ZIP에 통합반 ZIP과 다른 파일이 없다(plus가 실전반 ZIP이 아님) · 실전반 몫이 app/features 안에 있다 ·
//   스킬 자리에 결과 코드(result.py — 통합반 편이 경보 스킬로 옮긴다) 말고 파이썬 프로그램이 이미 있다(이 편이 점검 스킬에 더하는 계산 프로그램 — 이 편을 이미 찍은 폴더다.
//   통합 VS Code 1편부터 다시 찍는다. sv-reset이 스킬 자리를 ZIP 판으로 돌린다).
import fs from 'node:fs';
import path from 'node:path';
const {LABS, plusOverlay} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.sv.dir, skills = lab + '/app/features/skills';
const stop = why => { throw Error('sd 되돌리기: ' + why + ' (segs/sd-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 VS Code 1편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 VS Code 1편을 끝까지 찍은 그 화면에서 부른다');
const programs = fs.existsSync(skills) ? fs.readdirSync(skills, {recursive: true, withFileTypes: true})
 .filter(f => f.isFile() && f.name.endsWith('.py') && f.name !== 'result.py' && !f.parentPath.includes('__pycache__'))
 .map(f => path.relative(lab, path.join(f.parentPath, f.name)).replace(/\\/g, '/')) : [];
if (programs.length) stop('스킬 자리에 파이썬 프로그램이 이미 있음 — ' + programs.join(' · ') + ' — 이 편을 이미 찍은 폴더다. 통합 VS Code 1편부터 다시 찍는다(sv-reset이 스킬 자리를 ZIP 판으로 돌린다)');
const {put, same} = plusOverlay('sv');
if (!put.length && !same.length) stop('실전반 ZIP에 통합반 ZIP과 다른 파일이 없음 — LABS.sv.plus가 실전반 ZIP인지 본다');
console.log('sd: 통합 VS Code 1편 촬영 폴더 ' + lab + '에 실전반 몫을 얹음(스킬 자리에 계산 프로그램 없음) — ' + [...put, ...same.map(f => f + '(이미 그 판)')].join(' · '));
