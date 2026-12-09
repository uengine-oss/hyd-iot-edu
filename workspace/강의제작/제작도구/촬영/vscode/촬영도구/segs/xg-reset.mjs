// 실전반 2회차 07 덧붙임편(돌아가는 그래프에 새 설비 더하기): 녹화 밖 상태 맞춤 — 그 편의 첫 화면을 만든다(녹화하지 않는다).
// 덧붙임편은 통합반 07편 녹화가 끝난 그 촬영 폴더(LABS.wn)에서 잇는다. 실전반 실습 ZIP은 통합반과 바이트까지 같은 한 벌이고, 실전반은 「실전반 덧붙임 ZIP」을
//   하나 더 받아 덧붙임 단계(가이드 09절)에서 풀어 넣는다(코딩랩 K-10 — 사용자 2026-12-10 「통합반 7단계, 실전반 = 통합반에 + 1단계 더」).
//   그래서 이 모듈은 폴더도 랩 DB도 되돌리지 않는다(resetLab을 부르지 않는다) — Codex 대화 · 터미널 · 랩 DB(07에서 넣은 그래프) · Neo4j Browser는 통합 07편 끝(wn-07)
//   그대로 두고, 학생이 09절에서 하듯 덧붙임 ZIP을 실습 ZIP을 풀었던 자리(촬영 폴더의 부모)에 풀어 랩 폴더에 합친다(넓힌 스키마 표 둘 · 질문 목록 · 답안지는 바꾸고,
//   new_unit/은 더한다). 덧붙임편의 부탁은 07에서 연 그 대화에 잇는다.
// 부르기: 통합 07편 마지막 구간(wn-07)을 찍은 뒤 같은 녹화 브라우저에서 XG_ADDON=<graph-lab_실전반덧붙임.zip> ./run.sh reset xg-reset.mjs
// 멈추는 때(까닭을 댄다): XG_ADDON이 없거나 파일이 아니다 · 녹화 브라우저에 그 폴더가 열려 있지 않다 · 그 폴더에 new_unit/이 이미 있거나 바꿀 파일이 실습 ZIP 판이
//   아니다(덧붙임편을 이미 찍은 폴더 — 통합 07편부터 다시 찍는다. wn-reset이 되돌린다) · 덧붙임 ZIP 안 경로가 촬영 폴더 이름(graph-lab/)으로 시작하지 않는다.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const {LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다(lab-common resetLab과 같다)
const lab = LABS.wn.dir, root = path.basename(lab), NEW = 'new_unit';
const addon = (process.env.XG_ADDON ?? '').replace(/\\/g, '/');
const stop = why => { throw Error('xg 되돌리기: ' + why + ' (segs/xg-reset.mjs)'); };
if (!addon || !fs.statSync(addon, {throwIfNoEntry: false})?.isFile()) stop('XG_ADDON에 실전반 덧붙임 ZIP(graph-lab_실전반덧붙임.zip)을 준다 — 지금 「' + addon + '」');

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 07편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 07편을 끝까지 찍은 그 화면에서 부른다');
if (fs.existsSync(lab + '/' + NEW)) stop(lab + '/' + NEW + '이 이미 있음 — 덧붙임편을 이미 찍은 폴더다. 통합 07편부터 다시 찍는다(wn-reset이 되돌린다)');

const entries = execFileSync(TAR, ['-tf', addon], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e && !e.endsWith('/'));
const inLab = entries.filter(e => e.startsWith(root + '/')), stray = entries.filter(e => e.includes('/') && !e.startsWith(root + '/'));
if (!inLab.length || stray.length) stop(addon + ' 안 경로가 ' + root + '/로 시작하지 않음 — ' + (stray.join(' · ') || '랩 파일 없음'));
// 바꿀 파일은 지금 실습 ZIP 판이어야 한다 — 이미 바뀌었으면 덧붙임편을 찍은 폴더다
const replaced = inLab.filter(e => !e.startsWith(root + '/' + NEW + '/'));
const own = execFileSync(TAR, ['-tf', LABS.wn.zip], {encoding: 'utf8'}).split(/\r?\n/);
const moved = replaced.filter(e => !own.includes(e) || !fs.readFileSync(lab + '/' + e.slice(root.length + 1)).equals(execFileSync(TAR, ['-xOf', LABS.wn.zip, e], {maxBuffer: 1 << 26})));
if (moved.length) stop('바꿀 파일이 실습 ZIP 판이 아님 — ' + moved.join(' · ') + ' (덧붙임편을 이미 찍은 폴더이거나 LABS.wn의 ZIP이 그 폴더의 판이 아니다)');

execFileSync(TAR, ['-xf', addon, '-C', path.dirname(lab), ...inLab], {encoding: 'utf8'});
console.log('xg: 통합 07편 촬영 폴더 ' + lab + '에 덧붙임 ' + inLab.length + '개 파일(바꿈 ' + replaced.length + ' · ' + NEW + '/ 더함)을 ' + addon + '에서 풀어 넣음');
