// 통합 8회차 VS Code 다섯 편의 녹화 밖 상태 맞춤 — na-reset(1편) · nb-reset(2편) · nc-reset(3편) · nd-reset(4편) · ne-reset(5편)이 부른다(녹화하지 않는다).
// 다섯 편이 실습 폴더 하나(LABS.na)를 차례로 이어 쓴다. 1편은 받은 ZIP 그대로 돌리고, 2 ~ 5편은 앞 편이 끝난 파일 · output · 랩 DB를 그대로 두고 화면만 첫 화면으로 돌린다(resetLab keep).
//   실전반 추가 단계(실전_08_07덧)는 통합반 5편을 9장까지 찍은 그 화면에서 nf-reset으로 둘째 페이지만 돌려놓고 잇는다. 두 반의 ZIP이 바이트까지 같아 덧붙일 파일은 없다.
// 1편은 폴더를 통째로 다시 푼다: 뒤 편이 랩 폴더 밖까지 바꾼다 — 정비 요청 서버가 옆의 maintenance-system/에 요청 · 사건 기록을 적고, morning이 어젯밤 값과 업무 표의 줄을, measure가 지난 밤들을 data/에 가져온다.
//   몇 파일만 골라 되살리면 그 가운데 하나가 남아 뒤 편의 번호(MR-2612-007 …)와 경보 수가 어긋난다. 랩 DB는 연결 파일이 있어야 지울 수 있어 그 파일만 남겨 두고 resetLab이 지우게 한다.
// Codex 대화도 다섯 편이 하나를 이어 쓴다(대본 「Codex에서도 하던 대화를 열어 주세요」). 2 ~ 5편은 화면을 돌린 뒤 대화 목록에 남은 그 대화 하나를 연다 — 그래서 이 폴더에서 연 다른 대화(시험 · 버린 take)는 먼저 보관한다.
//   리허설은 Codex에 보내지 않아 열 대화가 없다: NO_CHAT=1을 주면 새 대화 화면 그대로 간다.
// 이 촬영 폴더의 정비 요청 서버(8765)가 켜져 있으면 폴더를 쥐고 있어 1편으로 되돌리지 못하고, 5편은 어느 폴더의 서버든 켜져 있으면 첫 장면(서버를 켠다)과 어긋난다 — 까닭을 대며 멈춘다. 켠 사람이 끈다.
import fs from 'node:fs';
import net from 'node:net';
import {execFileSync} from 'node:child_process';
const {resetLab, LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const LAB = LABS.na, TAR = 'C:/Windows/System32/tar.exe', KEEP = '.lab_connection.json', stop = m => { throw Error(m + ' (segs/night8.mjs)'); };
const 켜짐 = port => new Promise(done => { const s = net.connect({host: '127.0.0.1', port}, () => { s.destroy(); done(true); }); s.on('error', () => done(false)); s.setTimeout(1500, () => { s.destroy(); done(false); }); });
async function 우리서버() {      // 켜져 있는 정비 요청 서버가 이 촬영 폴더의 것인가 — 서버가 제 폴더를 알린다(실습시작/session8_night/request_server.py INFO). 물어도 모르면 멈추는 쪽
 if (!await 켜짐(8765)) return false;
 try {
  const r = await fetch('http://127.0.0.1:8765/mcp', {method: 'POST', headers: {'Content-Type': 'application/json', Accept: 'application/json, text/event-stream'}, body: JSON.stringify({jsonrpc: '2.0', id: 1, method: 'initialize', params: {protocolVersion: '2025-06-18', capabilities: {}, clientInfo: {name: 'night8-reset', version: '1'}}})});
  return String((await r.json())?.result?.serverInfo?.folder ?? LAB.dir).replace(/\\/g, '/').startsWith(LAB.dir.replace(/\/[^/]+$/, '/'));
 } catch { return true; }
}
async function 새대화만() {      // 보관하지 않은 지난 대화가 있으면 새 대화 화면에 「Tasks」 목록이 선다
 const {p, close} = await openPage(0), text = await p.text();
 await close();
 if (text.includes('Tasks')) stop('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive)');
}
async function 하던대화() {      // 대화 줄마다 「Archive chat」 단추가 하나씩 있다(보관.mjs) — 그 단추를 세면 남은 대화 수다
 const {p, close} = await openPage(0);
 try {
  const rows = [];
  for (const f of p.frames()) {
   if (f === p.mainFrame()) continue;
   try { const l = f.locator('[aria-label^="Archive chat"]'); for (let i = 0, n = await l.count(); i < n; i++) if (await l.nth(i).isVisible()) rows.push(l.nth(i)); }
   catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; }
  }
  if (!rows.length && process.env.NO_CHAT === '1') return console.log('na: 열 Codex 대화가 없음 — 리허설이라 새 대화 화면 그대로 간다');
  if (rows.length !== 1) stop('Codex 대화 목록에 남은 대화가 ' + rows.length + '개 — 앞 편에서 하던 대화 하나만 있어야 한다. 나머지는 보관한다(./run.sh archive)');
  const row = rows[0].locator('xpath=ancestor::*[string-length(normalize-space(.)) > 3][1]'), title = (await row.innerText()).split('\n')[0].slice(0, 60);
  await row.click({position: {x: 14, y: 8}});
  for (let k = 0; !(await p.text()).includes('Ask for follow-up changes'); k++) { if (k >= 40) stop('대화 「' + title + '」을 눌러도 20초 안에 열리지 않음'); await p.waitForTimeout(500); }
  await p.waitForTimeout(2500);
  console.log('na: 하던 대화를 엶 — ' + title);
 } finally { await close(); }
}
// 1편의 처음 — 실습 폴더와 옆 폴더 셋(maintenance-system · past-nights · plant-data)을 ZIP 그대로
export async function first8() {
 if (await 우리서버()) stop('이 촬영 폴더의 정비 요청 서버(8765)가 켜져 있음 — 그 터미널에서 끄고 다시 되돌린다');
 const root = LAB.dir.replace(/\/[^/]+$/, ''), name = LAB.dir.split('/').pop();
 if (!fs.existsSync(LAB.dir + '/run.py')) stop('촬영 폴더가 없음 — ' + LAB.zip + '을 ' + root + '에 푼다');
 for (const f of fs.readdirSync(LAB.dir)) if (f !== KEEP) fs.rmSync(LAB.dir + '/' + f, {recursive: true, force: true});      // .env(키)도 여기서 지워진다
 for (const f of fs.readdirSync(root)) if (f !== name) fs.rmSync(root + '/' + f, {recursive: true, force: true});
 execFileSync(TAR, ['-xf', LAB.zip, '-C', root], {encoding: 'utf8'});
 if (fs.existsSync(LAB.dir + '/.env')) stop('ZIP에 .env가 들어 있음 — 키가 든 ZIP이면 쓰지 않는다');
 await resetLab('na', {reload: true});
 await 새대화만();
}
// 2 ~ 5편의 처음 — 파일은 앞 편 끝 그대로. need = 앞 편이 남겼어야 할 파일(하나라도 없으면 앞 편부터 찍는다)
export async function next8(part, need) {
 if (part === '5편' && await 켜짐(8765)) stop('5편: 정비 요청 서버(8765)가 이미 켜져 있음 — 5편 첫 장면이 그 서버를 켜는 것이라, 먼저 켠 터미널에서 끈다');
 const lost = need.filter(f => !fs.existsSync(LAB.dir + '/' + f));
 if (lost.length) stop(part + ': 앞 편이 남긴 파일이 없음 — ' + lost.join(' · ') + '. 앞 편부터 찍거나, 그 편 끝의 랩 파일을 되살린다');
 if (!fs.existsSync(LAB.dir + '/.env')) stop(part + ': .env가 없음 — 1편 2장이 끝난 뒤 채운 키가 지워졌다(실습시작/reference/fill_lab_env.sh)');
 await resetLab('na', {reload: true, keep: true});
 await 하던대화();
}
// 실전반 추가 단계의 처음 — 5편 9장이 둘째 페이지를 보고서로 보내 두었으니 승인 화면으로 돌려놓는다(nf-02b가 거기서 F5를 누른다). 탐색기 · 터미널 둘 · Codex 대화는 그대로 잇는다.
export async function 실전반() {
 if (!await 우리서버()) stop('실전반: 이 촬영 폴더의 정비 요청 서버(8765)가 꺼져 있음 — 통합반 5편을 끝까지 찍은 그 화면에서 부른다');
 if (fs.existsSync(LAB.dir + '/app/features/lead/approval_roles.py')) stop('실전반: approval_roles.py가 이미 있음 — 이 단계를 찍은 폴더다. 그 파일과 11번부터의 초안 · 결정을 걷거나 5편부터 다시 찍는다');
 const {p, close} = await openPage(1);
 try {
  await p.goto('file:///' + LAB.dir + '/output/approvals.html');
  if (!(await p.title()).startsWith('승인 화면')) stop('실전반: 둘째 페이지에 승인 화면이 열리지 않음 — ' + await p.title());
 } finally { await close(); }
 console.log('nf: 둘째 페이지를 승인 화면으로 돌려놓음 — ' + LAB.dir);
}
