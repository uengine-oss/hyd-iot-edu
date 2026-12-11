// 실전반 6회차 VS Code 1 덧붙임편(기한이 지난 정비를 가려내는 계산은 점검 스킬에 든 프로그램으로): 녹화 밖 상태 맞춤 — 통합 VS Code 1편(LABS.sv) 녹화가 끝난 그 폴더에
//   덧붙임 ZIP을 푼다(녹화하지 않는다).
// 부르기: 통합 VS Code 1편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 SD_ADDON=<skill-agent-lab_실전반덧붙임.zip> ./run.sh reset sd-reset.mjs
//   (덧붙임 ZIP 자리는 산출물 실전반/실습/06회차/덧붙임/ 또는 build_session6_projects --dest 사본의 덧붙임/ — 녹화할 판은 부르는 사람이 고른다)
// 이 덧붙임은 폴더 하나가 아니라 이미 있는 data/notes/에 메모 한 장을 더하므로 addon3.mjs의 폴더 검사 대신 파일마다 본다(5회차 xh-reset과 같은 꼴).
//   ZIP 맨 위의 덧붙임 가이드(<랩>_실전반덧붙임_guide.html)는 학생이 랩 폴더 옆에 두는 것이라 풀지 않는다.
// 폴더를 되돌리지 않는다(resetLab을 부르지 않는다) — Codex 대화 · 터미널 · 결과 화면 · 탐색기는 통합반 편 끝 그대로 둔다.
// 멈추는 때(까닭을 댄다): 덧붙임 ZIP 자리가 없다 · 녹화 브라우저에 그 촬영 폴더가 열려 있지 않다 · ZIP 안에 랩 폴더 밖 파일(가이드 말고)이 있다 ·
//   ZIP의 파일이 촬영 폴더에 이미 있다(덧붙임편을 이미 찍은 폴더 — 통합반 편부터 다시 찍는다. sv-reset이 그 파일을 지운다).
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const {LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다(addon3.mjs와 같다)
const lab = LABS.sv.dir, root = path.basename(lab);
const addon = (process.env.SD_ADDON ?? '').replace(/\\/g, '/');
const stop = why => { throw Error('sd 되돌리기: ' + why + ' (segs/sd-reset.mjs)'); };
if (!addon || !fs.statSync(addon, {throwIfNoEntry: false})?.isFile()) stop('SD_ADDON에 실전반 덧붙임 ZIP(' + root + '_실전반덧붙임.zip)을 준다 — 지금 「' + addon + '」');
const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합반 편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합반 편을 끝까지 찍은 그 화면에서 부른다');
const entries = execFileSync(TAR, ['-tf', addon], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e && !e.endsWith('/'));
const inLab = entries.filter(e => e.startsWith(root + '/'));
const stray = entries.filter(e => !e.startsWith(root + '/') && !(e.startsWith(root + '_') && e.endsWith('_guide.html')));
if (!inLab.length || stray.length) stop(addon + ' 안이 ' + root + '/로 시작하는 덧붙임이 아님 — 랩 밖 ' + (stray.join(' · ') || '(랩 파일 없음)'));
const there = inLab.filter(e => fs.existsSync(path.dirname(lab) + '/' + e));
if (there.length) stop('덧붙임 파일이 이미 있음 — ' + there.join(' · ') + ' — 덧붙임편을 이미 찍은 폴더다. 통합반 편부터 다시 찍는다(sv-reset이 지운다)');
execFileSync(TAR, ['-xf', addon, '-C', path.dirname(lab), ...inLab], {encoding: 'utf8'});
console.log('sd: 통합반 편 촬영 폴더 ' + lab + '에 덧붙임 ' + inLab.join(' · ') + '을 ' + addon + '에서 풀어 넣음');
