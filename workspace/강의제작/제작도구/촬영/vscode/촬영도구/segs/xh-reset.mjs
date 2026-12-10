// 실전반 5회차 VS Code 2 덧붙임편(원인을 없애는 정비를 언제 할지까지 추천하기): 녹화 밖 상태 맞춤 — 통합 VS Code 2편(LABS.ha) 녹화가 끝난 그 폴더에 덧붙임 ZIP을 푼다.
// 부르기: 통합 VS Code 2편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 XH_ADDON=<handover-agent-lab_실전반덧붙임.zip> ./run.sh reset xh-reset.mjs
// 이 덧붙임은 폴더 하나가 아니라 이미 있는 data/business/에 파일 하나(정비 표준 작업 표)를 더하므로 addon3.mjs의 폴더 검사 대신 파일마다 본다.
// 폴더를 되돌리지 않는다(resetLab을 부르지 않는다) — Codex 대화 · 터미널 · 결과 화면 · 탐색기는 통합반 편 끝 그대로 둔다.
// 멈추는 때(까닭을 댄다): 덧붙임 ZIP 자리가 없다 · 녹화 브라우저에 그 촬영 폴더가 열려 있지 않다 · ZIP 안 경로가 촬영 폴더 이름으로 시작하지 않는다 ·
//   ZIP의 파일이 촬영 폴더에 이미 있다(덧붙임편을 이미 찍은 폴더 — 통합반 편부터 다시 찍는다. ha-reset이 그 파일을 지운다).
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const {LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다(addon3.mjs와 같다)
const lab = LABS.ha.dir, root = path.basename(lab);
const addon = (process.env.XH_ADDON ?? '').replace(/\\/g, '/');
const stop = why => { throw Error('xh 되돌리기: ' + why + ' (segs/xh-reset.mjs)'); };
if (!addon || !fs.statSync(addon, {throwIfNoEntry: false})?.isFile()) stop('XH_ADDON에 실전반 덧붙임 ZIP(' + root + '_실전반덧붙임.zip)을 준다 — 지금 「' + addon + '」');
const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합반 편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합반 편을 끝까지 찍은 그 화면에서 부른다');
const entries = execFileSync(TAR, ['-tf', addon], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e && !e.endsWith('/'));
const stray = entries.filter(e => !e.startsWith(root + '/'));
if (!entries.length || stray.length) stop(addon + ' 안이 ' + root + '/로 시작하는 덧붙임이 아님 — 랩 밖 ' + (stray.join(' · ') || '(빈 ZIP)'));
const there = entries.filter(e => fs.existsSync(path.dirname(lab) + '/' + e));
if (there.length) stop('덧붙임 파일이 이미 있음 — ' + there.join(' · ') + ' — 덧붙임편을 이미 찍은 폴더다. 통합반 편부터 다시 찍는다(ha-reset이 지운다)');
execFileSync(TAR, ['-xf', addon, '-C', path.dirname(lab), ...entries], {encoding: 'utf8'});
console.log('xh: 통합반 편 촬영 폴더 ' + lab + '에 덧붙임 ' + entries.join(' · ') + '을 ' + addon + '에서 풀어 넣음');
