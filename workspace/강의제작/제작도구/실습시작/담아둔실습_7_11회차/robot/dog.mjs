// 로봇 개의 세상. node dog.mjs → http://localhost:8137 (물리: MuJoCo, 걷기 두뇌: 딥마인드가 공개한 go1_policy)
import load from '@mujoco/mujoco'; import * as ort from 'onnxruntime-web'; import fs from 'node:fs'; import http from 'node:http'; import path from 'node:path'; import {fileURLToPath} from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), PORT = Number(process.env.PORT || 8137), FAST = Number(process.env.FAST || 1);
ort.env.wasm.numThreads = 1; const mj = await load();
const 깃발 = [{이름: '빨간 깃발', 색: '#e5484d', x: 4, y: 1.6}, {이름: '파란 깃발', 색: '#2f6bff', x: 2.6, y: -2.6}, {이름: '노란 깃발', 색: '#f5b60a', x: -2.4, y: 2.4}, {이름: '집', 색: '#7a8aa8', x: 0, y: 0}];
const m = (mj.MjModel.from_xml_string ?? mj.MjModel.loadFromXML).call(mj.MjModel, fs.readFileSync(path.join(HERE, 'go1.xml'), 'utf8')), d = new mj.MjData(m); mj.mj_resetDataKeyframe(m, d, 0);
const sess = await ort.InferenceSession.create(fs.readFileSync(path.join(HERE, 'go1_policy.onnx'))), home = Array.from(m.key_qpos.slice(7, 19)); let last = new Float32Array(12);
const id = (t, n) => mj.mj_name2id(m, mj.mjtObj[t].value, n), L = m.sensor_adr[id('mjOBJ_SENSOR', 'local_linvel')], G = m.sensor_adr[id('mjOBJ_SENSOR', 'gyro')], imu = id('mjOBJ_SITE', 'imu');
const 몸 = ['trunk', ...['FR', 'FL', 'RR', 'RL'].flatMap(l => [`${l}_hip`, `${l}_thigh`, `${l}_calf`])], 번 = 몸.map(n => id('mjOBJ_BODY', n));
let cmd = {vx: 0, vy: 0, wz: 0, left: 0, done: null}, 엎드림 = 0, 엎드릴까 = 0; const 듣는 = new Set(), 소식 = o => 듣는.forEach(r => r.write(`data: ${JSON.stringify(o)}\n\n`));
const LIE = [0, 1.35, -2.65]; const 방향 = () => { const q = d.qpos; return Math.atan2(2 * (q[3] * q[6] + q[4] * q[5]), 1 - 2 * (q[5] ** 2 + q[6] ** 2)) };
async function tick() {
  const R = d.site_xmat.slice(imu * 9, imu * 9 + 9), o = new Float32Array(48); o.set(d.sensordata.slice(L, L + 3), 0); o.set(d.sensordata.slice(G, G + 3), 3); o.set([-R[6], -R[7], -R[8]], 6);
  for (let i = 0; i < 12; i++) { o[9 + i] = d.qpos[7 + i] - home[i]; o[21 + i] = d.qvel[6 + i]; o[33 + i] = last[i] } o.set([cmd.vx, cmd.vy, cmd.wz], 45);
  const r = await sess.run({[sess.inputNames[0]]: new ort.Tensor('float32', o, [1, 48])}); last = Float32Array.from(r[sess.outputNames[0]].data);
  엎드림 += (엎드릴까 - 엎드림) * .05; for (let i = 0; i < 12; i++) { const w = last[i] * .5 + home[i]; d.ctrl[i] = w * (1 - 엎드림) + LIE[i % 3] * 엎드림 }
  for (let i = 0; i < 5; i++) mj.mj_step(m, d);
  if (cmd.left > 0) { cmd.left -= .02; if (cmd.left <= 0) { const f = cmd.done; cmd = {vx: 0, vy: 0, wz: 0, left: 0, done: null}; setTimeout(() => f?.(), 500 / FAST) } }
}
const 둥 = (v, n = 2) => Number(v.toFixed(n));
function 보기() {
  const q = d.qpos, h = 방향(); return {'내 자리': {x: 둥(q[0]), y: 둥(q[1])}, '넘어졌나': q[2] < .16 && !엎드릴까, '엎드려 있나': !!엎드릴까,
    '보이는 것': 깃발.map(f => { const dx = f.x - q[0], dy = f.y - q[1], a = ((Math.atan2(dy, dx) - h) * 57.2958 + 540) % 360 - 180; return {이름: f.이름, '거리(m)': 둥(Math.hypot(dx, dy)), '내 앞에서 몇 도': `${Math.abs(a) < 3 ? '거의 정면' : (a > 0 ? '왼쪽 ' : '오른쪽 ') + Math.abs(Math.round(a)) + '도'}`} })}}
let n = 0; (async function loop() { const t = Date.now(); for (let i = 0; i < FAST; i++) await tick(); if (++n % 2 === 0) 소식({p: 번.map(b => [...d.xpos.slice(b * 3, b * 3 + 3), ...d.xquat.slice(b * 4, b * 4 + 4)].map(v => 둥(v, 4)))}); setTimeout(loop, Math.max(0, 20 - (Date.now() - t))) })();
const 종류 = {'.html': 'text/html', '.stl': 'model/stl', '.js': 'text/javascript', '.json': 'application/json'}, 몸글 = q => new Promise(r => { let s = ''; q.on('data', c => s += c).on('end', () => r(s ? JSON.parse(s) : {})) });
http.createServer(async (q, s) => {
  const u = decodeURIComponent(q.url.split('?')[0]), 답 = o => { s.writeHead(200, {'Content-Type': 'application/json; charset=utf-8'}); s.end(JSON.stringify(o)) };
  if (u === '/stream') { s.writeHead(200, {'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache'}); 듣는.add(s); s.write(`data: ${JSON.stringify({깃발})}\n\n`); q.on('close', () => 듣는.delete(s)); return }
  if (u === '/look') { 소식({말: '둘러보기'}); return 답(보기()) }
  if (u === '/say') { const b = await 몸글(q); 소식({외침: String(b.text || '').slice(0, 80)}); return 답({ok: true}) }
  if (u === '/pose') { const b = await 몸글(q); 엎드릴까 = b.down ? 1 : 0; 소식({말: b.down ? '엎드리기' : '일어서기'}); return setTimeout(() => 답(보기()), 1300 / FAST) }
  if (u === '/title') { const b = await 몸글(q); 소식({제목: b.text}); return 답({ok: true}) }
  if (u === '/walk') { const b = await 몸글(q), c = (v, k) => Math.max(-k, Math.min(k, Number(v) || 0)), sec = Math.max(.2, Math.min(4, Number(b.seconds) || 1)); 엎드릴까 = 0;
    const f = c(b.forward, 1), y = c(b.left, .5), w = c(b.turn_left, 1.5); 소식({말: [f && `${f > 0 ? '앞으로' : '뒤로'} ${Math.abs(f)}`, y && `${y > 0 ? '왼쪽' : '오른쪽'} 옆걸음 ${Math.abs(y)}`, w && `${w > 0 ? '왼쪽' : '오른쪽'}으로 돌기`].filter(Boolean).join(' · ') + ` · ${둥(sec, 1)}초`});
    cmd.done?.(); return new Promise(r => { cmd = {vx: f, vy: y, wz: w, left: sec, done: r} }).then(() => 답(보기())) }
  const f = path.join(HERE, u === '/' ? 'view.html' : u); if (!f.startsWith(HERE) || !fs.existsSync(f)) { s.writeHead(404); return s.end() } s.writeHead(200, {'Content-Type': 종류[path.extname(f)] || 'application/octet-stream'}); fs.createReadStream(f).pipe(s)
}).listen(PORT, '127.0.0.1', () => console.log(`로봇 개가 http://localhost:${PORT} 에 있습니다`));
