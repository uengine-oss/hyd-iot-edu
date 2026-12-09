// 실전반 2회차 06-2 덧붙임편(설비가 늘 때와 질문이 늘 때): 녹화 밖 상태 맞춤 — 그 편의 첫 화면을 만든다(녹화하지 않는다).
// 덧붙임편은 통합반 06-2편 녹화가 끝난 그 촬영 폴더(LABS.wd)에서 잇는다. 실전반 실습 ZIP은 통합반과 바이트까지 같은 한 벌이고, 실전반은 「실전반 덧붙임 ZIP」을
//   하나 더 받아 덧붙임 단계(가이드 09절)에서 풀어 넣는다(코딩랩 K-10 — 사용자 2026-12-10 「실전반은 말그대로 똑같은데 + 단계가 더있는거잖아요」).
//   그래서 이 모듈은 폴더를 되돌리지 않는다(resetLab을 부르지 않는다) — Codex 대화 · 터미널 · 결과 화면 · 탐색기는 통합 06-2편 끝(wd-09) 그대로 두고,
//   학생이 09절에서 하듯 덧붙임 ZIP을 실습 ZIP을 풀었던 자리(촬영 폴더의 부모)에 풀어 랩 폴더에 합친다. 덧붙임편의 09 · 10 부탁은 06-2에서 연 그 대화에 잇는다.
// 부르기: 통합 06-2편 마지막 구간(wd-09)을 찍은 뒤 같은 녹화 브라우저에서 XD_ADDON=<ontology-lab_실전반덧붙임.zip> ./run.sh reset xd-reset.mjs
//   (덧붙임 ZIP 자리는 산출물 실전반/실습/02회차/덧붙임/ 또는 build_session2_projects --dest 사본의 덧붙임/ — 찍을 판을 부르는 사람이 고른다)
// 멈추는 때(까닭을 댄다): XD_ADDON이 없거나 파일이 아니다 · 녹화 브라우저에 그 폴더가 열려 있지 않다 · 그 폴더에 new_unit/이 이미 있다(덧붙임편을 이미 찍은
//   폴더 — 통합 06-2편부터 다시 찍는다. wd-reset이 new_unit/을 지운다) · 덧붙임 ZIP 안 경로가 촬영 폴더 이름(ontology-lab/)으로 시작하지 않거나 new_unit/ 밖의 랩 파일이 들었다.
// 06-2편을 끝까지 찍었는지는 보지 않는다 — 그 판단은 Codex가 쓴 파일의 꼴에 기대게 되어 맞는 폴더에서도 멈출 수 있다. 06-2편 끝 화면에서 부르는 것은 부르는 사람이 지킨다.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const {LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다 — Git의 GNU tar는 D:를 원격 주소로 읽고 zip을 못 푼다(lab-common resetLab과 같다)
const lab = LABS.wd.dir, root = path.basename(lab), NEW = 'new_unit';
const addon = (process.env.XD_ADDON ?? '').replace(/\\/g, '/');
const stop = why => { throw Error('xd 되돌리기: ' + why + ' (segs/xd-reset.mjs)'); };
if (!addon || !fs.statSync(addon, {throwIfNoEntry: false})?.isFile()) stop('XD_ADDON에 실전반 덧붙임 ZIP(ontology-lab_실전반덧붙임.zip)을 준다 — 지금 「' + addon + '」');

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 06-2편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 06-2편을 끝까지 찍은 그 화면에서 부른다');
if (fs.existsSync(lab + '/' + NEW)) stop(lab + '/' + NEW + '이 이미 있음 — 덧붙임편을 이미 찍은 폴더다. 통합 06-2편부터 다시 찍는다(wd-reset이 ' + NEW + '/을 지운다)');

const entries = execFileSync(TAR, ['-tf', addon], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e && !e.endsWith('/'));
const inLab = entries.filter(e => e.startsWith(root + '/')), stray = entries.filter(e => e.includes('/') && !e.startsWith(root + '/'));
const notUnit = inLab.filter(e => !e.startsWith(root + '/' + NEW + '/'));
if (!inLab.length || stray.length || notUnit.length) stop(addon + ' 안이 ' + root + '/' + NEW + '/만 담은 덧붙임이 아님 — 랩 밖 ' + (stray.join(' · ') || '없음') + ' · new_unit 밖 ' + (notUnit.join(' · ') || '없음'));

execFileSync(TAR, ['-xf', addon, '-C', path.dirname(lab), ...inLab], {encoding: 'utf8'});
console.log('xd: 통합 06-2편 촬영 폴더 ' + lab + '에 덧붙임 ' + inLab.length + '개 파일(' + NEW + '/)을 ' + addon + '에서 풀어 넣음');
