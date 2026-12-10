// 통합 3회차 실전반 덧붙임편(05덧 · 06덧) 되돌리기가 함께 쓰는 한 가지: 통합반 편 녹화가 끝난 그 촬영 폴더에 실전반 덧붙임 ZIP을 풀어 넣는다(녹화하지 않는다).
// 실전반 실습 ZIP은 통합반과 바이트까지 같은 한 벌이고, 실전반은 덧붙임 ZIP을 하나 더 받아 덧붙임 단계에서 실습 ZIP을 풀었던 자리(촬영 폴더의 부모)에 푼다(코딩랩 「실전반 덧붙임」).
// 그래서 폴더를 되돌리지 않는다(resetLab을 부르지 않는다) — Codex 대화 · 터미널 · 결과 화면 · 탐색기는 통합반 편 끝 그대로 둔다. 2회차 xd-reset.mjs와 같은 꼴이다.
// 멈추는 때(까닭을 댄다): 덧붙임 ZIP 자리가 없거나 파일이 아니다 · 녹화 브라우저에 그 촬영 폴더가 열려 있지 않다 · 덧붙임 폴더가 이미 있다(덧붙임편을 이미 찍은 폴더 —
//   통합반 편부터 다시 찍는다. ca-reset · cj-reset이 그 폴더를 지운다) · 덧붙임 ZIP 안 경로가 촬영 폴더 이름으로 시작하지 않거나 덧붙임 폴더 밖의 랩 파일이 들었다.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const {LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다 — Git의 GNU tar는 D:를 원격 주소로 읽고 zip을 못 푼다(lab-common resetLab과 같다)

export async function unpackAddon(key, folder, envName, who) {
 const lab = LABS[key].dir, root = path.basename(lab);
 const addon = (process.env[envName] ?? '').replace(/\\/g, '/');
 const stop = why => { throw Error(who + ' 되돌리기: ' + why + ' (segs/' + who + '-reset.mjs)'); };
 if (!addon || !fs.statSync(addon, {throwIfNoEntry: false})?.isFile()) stop(envName + '에 실전반 덧붙임 ZIP(' + root + '_실전반덧붙임.zip)을 준다 — 지금 「' + addon + '」');
 const {p, close} = await openPage(0);
 const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
 await close();
 if (open !== '/' + lab) stop('녹화 브라우저에 통합반 편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합반 편을 끝까지 찍은 그 화면에서 부른다');
 if (fs.existsSync(lab + '/' + folder)) stop(lab + '/' + folder + '이 이미 있음 — 덧붙임편을 이미 찍은 폴더다. 통합반 편부터 다시 찍는다(' + key + '-reset이 ' + folder + '/을 지운다)');
 const entries = execFileSync(TAR, ['-tf', addon], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e && !e.endsWith('/'));
 const inLab = entries.filter(e => e.startsWith(root + '/')), stray = entries.filter(e => e.includes('/') && !e.startsWith(root + '/'));
 const notUnit = inLab.filter(e => !e.startsWith(root + '/' + folder + '/'));
 if (!inLab.length || stray.length || notUnit.length) stop(addon + ' 안이 ' + root + '/' + folder + '/만 담은 덧붙임이 아님 — 랩 밖 ' + (stray.join(' · ') || '없음') + ' · ' + folder + ' 밖 ' + (notUnit.join(' · ') || '없음'));
 execFileSync(TAR, ['-xf', addon, '-C', path.dirname(lab), ...inLab], {encoding: 'utf8'});
 console.log(who + ': 통합반 편 촬영 폴더 ' + lab + '에 덧붙임 ' + inLab.length + '개 파일(' + folder + '/)을 ' + addon + '에서 풀어 넣음');
}
