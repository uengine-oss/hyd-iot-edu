// 녹화하지 않고 조작의 시간만 잰다 — 화면이 말을 따라가지 못하는 큐를 녹화 전에 찾는다. 음성이 있으면 산 길이로, 없으면 글자 수(1분 422자)로 셈한다.
//   SEAT=<자리> node 시간재기.mjs <편> <구간,…> [--진짜속도]      먼저 rec.sh up과 앞 구간 리허설(화면은 앞 구간 끝이어야 한다). SEAT가 없으면 config.json의 브라우저다
// 기다림은 0.3초만 진짜로 기다리고 나머지는 시계만 넘긴다(40분짜리 편이 몇 분에 끝난다). 토큰 페이지처럼 화면이 저 혼자 움직이는 구간은 --진짜속도로 잰다.
// 찍히는 것: 큐마다 「말 길이 · 조작이 말보다 늦게 끝난 만큼 · 말하는 순간보다 늦게 시작한 구절」. 0.6초 안쪽의 늦음은 적지 않는다.
import fs from 'node:fs/promises'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url'; import { playwright } from '../../포털/촬영도구/env.mjs';
const 여기 = path.dirname(fileURLToPath(import.meta.url)), [, , 편, 구간들, 옵] = process.argv; if (!구간들) { console.log('사용: SEAT=1 node 시간재기.mjs <편> <구간,…> [--진짜속도]'); process.exit(2); }
const 크게 = /화면 = '크게'/.test(await fs.readFile(path.join(여기, '..', 편 + '.mjs'), 'utf8')) ? 'config_크게.json' : 'config.json', 밑 = JSON.parse(await fs.readFile(path.join(여기, 크게), 'utf8'));
process.env.HYD_BROWSER_CONFIG = process.env.SEAT ? path.join(path.resolve(여기, 밑.work), 'seat' + process.env.SEAT, 크게) : path.join(여기, 크게); const 설정 = JSON.parse(await fs.readFile(process.env.HYD_BROWSER_CONFIG, 'utf8'));
let 넘김 = 0; const 진짜 = Date.now.bind(Date), 최대 = 옵 === '--진짜속도' ? Infinity : 300; Date.now = () => 진짜() + 넘김;
const sleep = async ms => { const r = Math.min(ms, 최대); await new Promise(k => setTimeout(k, r)); 넘김 += ms - r; };
const { highlighter } = await import('../../포털/촬영도구/hl.mjs'), { seg } = await import('./구간.mjs'), 큐파일 = path.join(여기, '..', 편 + '_큐.json'), 큐들 = JSON.parse(await fs.readFile(큐파일, 'utf8')).cues;
const 브 = await playwright().chromium.connectOverCDP(`http://127.0.0.1:${설정.cdp}`), p = 브.contexts()[0].pages()[0], s = await p.context().newCDPSession(p), v = 설정.viewport; p.cdp = (m, a) => s.send(m, a); await p.cdp('Emulation.setDeviceMetricsOverride', { width: v.width, height: v.height, deviceScaleFactor: v.deviceScaleFactor, mobile: false });
const 둘 = path.join(path.resolve(여기, 밑.work), '시간재기', 편); await fs.mkdir(둘, { recursive: true }); const 산 = path.resolve(여기, 밑.audio); let 지금 = null, 말끝 = 0, 손끝 = 0; const 늦은 = {};
for (const c of 큐들) { const a = await fs.readFile(path.join(산, c.id + '.json'), 'utf8').then(JSON.parse).catch(() => null); await fs.writeFile(path.join(둘, c.id + '.json'), JSON.stringify({ duration_ms: a?.text === c.text ? a.duration_ms : Math.round(c.text.replace(/\s/g, '').length / 422 * 60000) })); }
const 처음 = Date.now(), ctx = { p, sleep, rehearsal: false, cueFile: 큐파일, audio: 둘, virtualPointer: { x: 760, y: 430 }, recordMotion() {}, recordClick() {}, hl: highlighter({ clock: () => Date.now() - 처음, cue: () => 지금 }), begin: async () => {}, 늦음: (q, 구절, ms) => { if (ms > 600) (늦은[q] ||= []).push(`「${구절}」 ${(ms / 1000).toFixed(1)}초`); },
  say: async (id, fn, 옵) => { 지금 = id; const c = JSON.parse(await fs.readFile(path.join(둘, id + '.json'), 'utf8')), w = Math.max(말끝, 손끝) + 옵.gap - Date.now(); if (w > 0) await sleep(w); const t0 = Date.now(); 말끝 = t0 + c.duration_ms; if (fn) await fn(); 손끝 = Date.now(); const 넘 = 손끝 - 말끝;
    console.log(id, '말', (c.duration_ms / 1000).toFixed(1).padStart(5) + '초', 넘 > 600 ? `· 조작이 ${(넘 / 1000).toFixed(1)}초 늦게 끝난다` : '', 늦은[id] ? '· 늦은 구절 ' + 늦은[id].join(' ') : ''); } };
await p.mouse.move(760, 430); for (const n of 구간들.split(',').map(Number)) await seg(ctx, n); console.log('모두', ((Date.now() - 처음) / 60000).toFixed(1) + '분(진짜로 걸린 시간', ((진짜() - 처음) / 60000).toFixed(1) + '분)'); process.exit(0);
