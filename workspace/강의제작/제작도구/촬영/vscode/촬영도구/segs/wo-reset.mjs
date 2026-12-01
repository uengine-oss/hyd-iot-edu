// 06-2편 녹화 밖 되돌리기: 구간 하나를 다시 찍기 전에 그 구간의 시작 상태를 만든다(녹화하지 않는다). 부르기: SEG=<구간> ./run.sh reset wo-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 처음부터 차례로 찍을 때는 부르지 않는다 — 앞 구간 끝 화면이 그대로 다음 구간의 시작이다. 멈춘 take 뒤에 그 구간을 다시 찍을 때만 부른다.
// 하는 일(lab-common.mjs resetLab은 output/을 지우고 ZIP에서 되돌리므로 이 편에는 쓰지 않는다):
//  ① 파일: 앞 첫 페이지 구간의 사본(_wo-<구간> — wo-reset-snap.mjs가 남김)으로 app/features · output을 통째로 바꿔 끼운다(앞 구간 끝과 같은 파일).
//  ② 둘째 페이지 구간: F5 앞의 옛 결과 화면을 둘째 페이지에 띄운다 — 옛 화면을 낸 사본의 result.html로 잠깐 바꿔 끼워 열고, ①의 새 결과로 되돌린다(그 구간의 F5가 새 결과를 읽는다).
//  ③ 첫 페이지 구간: 앞 첫 페이지 구간이 끝난 화면(<work>/_wo/<구간>.end.json — keepEnd가 적음)으로 펼친 폴더 · 탭(차례 그대로) · 앞 탭의 굴린 px를 맞추고 Codex 답을 끝까지 굴린 뒤, 탐색기에서 고른 행과 터미널의 보이는 줄이 같은지 본다.
//     터미널은 되살리지 않는다(다르면 멈춘다) — 그래서 터미널에 명령을 치는 구간은 리허설하지 않고 찍는다.
// Codex 대화는 되돌릴 수 없다 — 요청을 보낸 뒤에 멈춘 take는 다시 보내지 않고 WO_SINCE로 잇는다(판정/녹화모듈_06-2.md 「요청 뒤에 멈췄을 때」).
import fs from 'node:fs/promises';
import path from 'node:path';
import {openPage, folderUrl, VIEW, NAV, WORK} from '../page.mjs';
import {LABS, palette, focusedIn, trustFolder, showCodex, zoneInPage, codexScrollX, codexTop, edScrollX} from './lab-common.mjs';
import {SEGS, SNAP, RESULT, PROMPT} from './wo-common.mjs';

const seg = process.env.SEG ?? '', i = SEGS.findIndex(s => s.name === seg);
if (i < 0) throw Error('SEG=' + seg + ' — 구간 이름(' + SEGS.map(s => s.name).join(' · ') + ') (segs/wo-reset.mjs)');
const S = SEGS[i], LAB = LABS.wo.dir;
const page0Before = k => SEGS.slice(0, k).reverse().find(s => s.page === 0)?.name ?? '00';
const prev0 = page0Before(i);
const snap = name => SNAP + '/_wo-' + name;
// 랩의 글 파일(data · app/features · AGENTS.md · run.py)을 하나씩 열어 맨 위 · 왼쪽 끝으로 올린 뒤 모두 닫는다. VS Code는 닫은 파일의 굴린 자리를 기억해 다음에 그 자리로 연다 —
// 리허설이 아래로 굴려 둔 expected.csv가 녹화에서 11행부터 열려, 짚을 3행이 화면에 없어 멈췄다(r1130-wo02e). 편 첫 화면을 만들 때 늘 하고, 찍는 도중에는 WO_TOPS=1을 주고 되돌릴 때 한다.
async function topAll(p) {
 const files = (await fs.readdir(LAB, {recursive: true})).map(f => f.replace(/\\/g, '/')).filter(f => /^(data\/[^/]+|app\/features\/[^/]+|AGENTS\.md|run\.py)$/.test(f) && /\.(csv|md|py|json)$/.test(f));
 for (const f of files) {
  await palette(p, f, true);
  const name = f.split('/').pop();
  for (let k = 0; k < 30 && await p.evaluate(n => document.querySelector('.tabs-container .tab.active .label-name')?.textContent !== n, name); k++) await p.waitForTimeout(200);
  if (await p.evaluate(n => document.querySelector('.tabs-container .tab.active .label-name')?.textContent !== n, name)) throw Error('맨 위로: ' + f + '을 열지 못함 (segs/wo-reset.mjs topAll)');
  const e = await p.evaluate(() => { const b = [...document.querySelectorAll('.part.editor .editor-instance')].map(x => x.getBoundingClientRect()).find(r => r.width > 0 && r.height > 0); return b && {x: b.x + 300, y: b.y + 200}; });
  await p.mouse.click(e.x, e.y); await focusedIn(p, 'editor', f + ' 맨 위로'); await p.keyboard.press('Control+Home'); await p.waitForTimeout(300);
  const at = await p.evaluate(() => { const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(x => x.getBoundingClientRect().width > 0); return {top: -parseFloat(ed.querySelector('.lines-content').style.top) || 0, left: -parseFloat(ed.querySelector('.lines-content').style.left || '0') || 0}; });
  if (at.top > 0.5 || at.left > 0.5) throw Error('맨 위로: ' + f + '이 맨 위 · 왼쪽 끝으로 가지 않음 ' + JSON.stringify(at) + ' (segs/wo-reset.mjs topAll)');
 }
 await palette(p, 'View: Close All Editors');
 return files.length;
}
await fs.access(snap(prev0)).catch(() => { throw Error('사본 ' + snap(prev0) + '이 없음 — 그 구간을 받아들인 뒤 SEG=' + prev0 + ' ./run.sh reset wo-reset-snap.mjs를 불렀는지 본다 (segs/wo-reset.mjs)'); });
const put = async (from, only = null) => {
 for (const d of only ? ['output'] : ['app/features', 'output']) {
  if (only) { for (const f of only) await fs.copyFile(from + '/output/' + f, LAB + '/output/' + f); continue; }
  await fs.rm(LAB + '/' + d, {recursive: true, force: true}); await fs.cp(from + '/' + d, LAB + '/' + d, {recursive: true});
 }
};
await put(snap(prev0));
const log = {seg, page: S.page, files: '_wo-' + prev0};

if (S.page === 1) {
 // F5 앞에 둘째 페이지가 보이던 화면 = 앞 둘째 페이지 구간이 끝난 화면 = 그 구간 앞 첫 페이지 구간의 사본이 낸 결과(첫 둘째 페이지 구간이면 06-1 끝 _wo-00)
 const j = SEGS.slice(0, i).map((s, k) => [s, k]).reverse().find(([s]) => s.page === 1)?.[1];
 const oldFrom = j == null ? '00' : page0Before(j);
 await put(snap(oldFrom), ['result.html', 'result.json']);
 const {p, close} = await openPage(1);
 await p.cdp('Emulation.setDeviceMetricsOverride', {...VIEW, mobile: false});
 await p.goto(RESULT(), {waitUntil: 'load'}); await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(500);
 log.oldScreen = {from: '_wo-' + oldFrom, title: await p.title()};
 await close();
 await put(snap(prev0), ['result.html', 'result.json']);
 console.log(JSON.stringify(log));
} else {
 const endFile = path.join(WORK, '_wo', prev0 + '.end.json');
 const st = await fs.readFile(endFile, 'utf8').then(JSON.parse, () => null);
 if (!st && seg !== '01') throw Error('끝 기록 ' + endFile + '이 없음 — 앞 구간 ' + prev0 + '을 먼저 찍는다 (segs/wo-reset.mjs)');
 if (!st) {
  // 편 첫 화면(SEG=01, 앞 구간의 끝 기록 00.end.json이 없을 때): 06-1이 끝난 화면을 새로 만든다 — 폴더를 새로 열어 Codex 새 대화, 탭 field_notes.md · equipment.csv, 탐색기 app · data 펼침,
  // 새 터미널에 첫 `python run.py` 출력(output/을 지우고 쳐서 첫 실행 꼴), 둘째 페이지에 그 결과 화면. 편 사이는 편집점이라 06-1 끝 프레임과 픽셀까지 맞추지 않는다.
  // 리허설이 남긴 탭 · 터미널 출력 · 대화를 모두 걷는다(촬영준비 함정 「녹화 브라우저는 하나라서」). Codex 요청은 보내지 않는다.
  await fs.rm(LAB + '/output', {recursive: true, force: true});
  const {p, close} = await openPage(0);
  await p.cdp('Emulation.setDeviceMetricsOverride', {...VIEW, mobile: false});
  await p.goto(await folderUrl(LAB), NAV); await p.waitForSelector('.monaco-workbench', {timeout: 60000}); await p.waitForTimeout(6000);
  await trustFolder(p); await showCodex(p);
  const newChat = t => t.includes('Ask Codex anything') && t.includes('Get Plus') && !t.includes('Worked for');
  for (let k = 0; !newChat(await p.text()); k++) { if (k >= 60) throw Error('편 첫 화면: Codex 새 대화 화면이 60초 안에 뜨지 않음 (segs/wo-reset.mjs)'); await p.waitForTimeout(1000); }
  await p.waitForTimeout(1500);
  await palette(p, 'View: Close All Editors');
  await topAll(p);
  await palette(p, 'File: Collapse Folders in Explorer');
  for (let k = 0; k < 4; k++) {   // 서버가 살려 둔 지난 터미널은 늦게 되살아난다(lab-common resetLab과 같은 까닭)
   await p.waitForTimeout(1500);
   if (k && !(await p.evaluate(() => [...document.querySelectorAll('.terminal-wrapper')].some(w => w.checkVisibility()) || document.querySelectorAll('.terminal-tabs-entry, .single-terminal-tab').length > 0))) break;
   await palette(p, 'Terminal: Kill All Terminals');
  }
  for (const f of ['data/field_notes.md', 'data/equipment.csv']) {
   await palette(p, f, true);
   const name = f.split('/').pop();
   for (let k = 0; k < 30 && await p.evaluate(n => document.querySelector('.tabs-container .tab.active .label-name')?.textContent !== n, name); k++) await p.waitForTimeout(200);
  }
  const folder = (name, level) => p.evaluate(({name, level}) => { const e = [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].find(x => x.getAttribute('aria-level') === String(level) && x.querySelector('.label-name')?.textContent.trim() === name); if (!e) return null; const b = e.getBoundingClientRect(); return {x: b.x + 40, y: b.y + b.height / 2, open: e.getAttribute('aria-expanded') === 'true'}; }, {name, level});
  for (const name of ['data', 'app']) { const r = await folder(name, 1); if (!r) throw Error('편 첫 화면: 탐색기에 폴더 ' + name + '가 없음 (segs/wo-reset.mjs)'); if (!r.open) { await p.mouse.click(r.x, r.y); await p.waitForTimeout(600); } }
  await palette(p, 'Terminal: Create New Terminal');
  const rows = () => p.evaluate(() => [...document.querySelectorAll('.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *) > div')].map(d => d.textContent.replace(/ /g, ' ').trimEnd()).filter(Boolean));
  const promptLast = r => r.length > 0 && r.at(-1).trimEnd().endsWith('ontology-lab>');
  for (let k = 0; !promptLast(await rows()); k++) { if (k >= 40) throw Error('편 첫 화면: 새 터미널의 프롬프트가 뜨지 않음 (segs/wo-reset.mjs)'); await p.waitForTimeout(500); }
  const first = await rows();
  if (first.length !== 1) throw Error('편 첫 화면: 새 터미널의 첫 줄이 프롬프트 하나가 아님 — ' + JSON.stringify(first) + ' (segs/wo-reset.mjs)');
  const t = await p.evaluate(() => { const b = document.querySelector('.terminal-wrapper .xterm-screen')?.getBoundingClientRect(); return b && {x: b.x + b.width / 2, y: b.y + b.height - 8}; });
  await p.mouse.click(t.x, t.y); await p.waitForTimeout(300); await focusedIn(p, 'terminal', '첫 실행 명령');
  await p.keyboard.type('python run.py', {delay: 40}); await p.waitForTimeout(300); await focusedIn(p, 'terminal', '첫 실행 Enter'); await p.keyboard.press('Enter');
  for (let k = 0; ; k++) { const r = await rows(); if (r.includes('결과: output/result.html') && promptLast(r)) break; if (k >= 60) throw Error('편 첫 화면: python run.py가 30초 안에 끝나지 않음 — ' + JSON.stringify(r.slice(-3)) + ' (segs/wo-reset.mjs)'); await p.waitForTimeout(500); }
  await showCodex(p);
  await p.mouse.move(1200, 480); await p.waitForTimeout(800);
  const text = await p.text();
  const out = await p.evaluate(() => ({
   root: document.querySelector('.pane-header[aria-label^="Explorer Section:"]')?.innerText ?? '',
   tabs: [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent), active: document.querySelector('.tabs-container .tab.active .label-name')?.textContent ?? null,
   open: [...document.querySelectorAll('.explorer-folders-view .monaco-list-row[aria-expanded="true"] .label-name')].map(e => e.textContent.trim()),
   terms: document.querySelectorAll('.terminal-tabs-entry').length, restricted: [...document.querySelectorAll('.statusbar-item')].some(e => e.innerText.includes('Restricted Mode')),
  }));
  out.termRows = await rows(); out.codexNew = newChat(text); out.model = /6-Luna\s*Medium/.test(text);
  await p.screenshot({path: path.join(WORK, '_wo', '첫화면.jpg'), type: 'jpeg', quality: 70}).catch(() => {});
  await close();
  const {p: q, close: close1} = await openPage(1);
  await q.cdp('Emulation.setDeviceMetricsOverride', {...VIEW, mobile: false});
  await q.goto(RESULT(), {waitUntil: 'load'}); await q.evaluate(() => scrollTo(0, 0)); await q.waitForTimeout(500);
  out.result = await q.title();
  await close1();
  console.log(JSON.stringify({...log, ui: '편 첫 화면을 새로 만듦', got: out}));
  const bad = [];
  if (!out.root.toLowerCase().includes('ontology-lab')) bad.push('열린 폴더 ' + out.root);
  if (out.tabs.join() !== 'field_notes.md,equipment.csv' || out.active !== 'equipment.csv') bad.push('탭 ' + out.tabs.join(' · '));
  if (out.open.join() !== 'app,data') bad.push('펼친 폴더 ' + out.open.join(' · '));
  if (out.terms > 1) bad.push('터미널 ' + out.terms + '개');
  if (out.restricted) bad.push('Restricted Mode');
  if (!out.codexNew) bad.push('Codex 칸이 새 대화 화면이 아님');
  if (!out.model) bad.push('Codex 모델 표시가 「6-Luna Medium」이 아님 — 서버의 CODEX_HOME을 본다(촬영준비 길 1)');
  if (bad.length) throw Error('편 첫 화면이 다름: ' + bad.join(' · ') + ' (segs/wo-reset.mjs)');
 }
 else {
  const {p, close} = await openPage(0);
  await p.cdp('Emulation.setDeviceMetricsOverride', {...VIEW, mobile: false});
  if (new URL(p.url()).searchParams.get('folder') !== '/' + LAB) { await p.goto(await folderUrl(LAB), NAV); await p.waitForSelector('.monaco-workbench', {timeout: 60000}); await p.waitForTimeout(6000); }
  await trustFolder(p); await showCodex(p);
  for (let k = 0; k < 60 && !(await p.text()).includes('Codex'); k++) await p.waitForTimeout(1000);
  const all = (await fs.readdir(LAB, {recursive: true})).map(f => f.replace(/\\/g, '/')).filter(f => !f.includes('__pycache__'));
  const rel = name => { const h = all.filter(f => f.split('/').pop() === name); if (h.length !== 1) throw Error('탭 「' + name + '」의 파일이 ' + h.length + '개 (segs/wo-reset.mjs)'); return h[0]; };
  if (process.env.WO_TOPS === '1') log.tops = await topAll(p);
  // (폴더 맞추기보다 먼저 — 탭을 누르면 탐색기가 그 파일 자리를 저절로 펼쳐, 리허설이 연 output 폴더가 펼친 채 남았다: 2026-11-29 wo06d) 닫기 전에 옆으로 굴린 탭은 왼쪽 끝으로 — VS Code는 닫은 파일의 굴린 자리를 기억해, 다음에 열 때 옆으로 굴린 채 연다(2026-11-29 wo03c-dry3이 굴린 채 멈춘 classes.csv)
  for (const name of await p.evaluate(() => [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent))) {
   const t = await p.evaluate(n => { const e = [...document.querySelectorAll('.tabs-container .tab')].find(x => x.querySelector('.label-name')?.textContent === n); e?.scrollIntoView({inline: 'center', block: 'nearest'}); const b = e?.getBoundingClientRect(), k = document.querySelector('.part.editor .tabs-container')?.getBoundingClientRect(); return b && k && b.x >= k.x && b.right <= k.right + 1 ? {x: b.x + b.width / 2, y: b.y + b.height / 2} : null; }, name);   // 탭이 열 개를 넘으면 탭 줄 밖(오른쪽)의 탭 자리가 Codex 칸 머리의 「Maximize」 단추에 닿아, 눌렀더니 Codex 칸이 창 가득 커졌다(06g 되돌리기) — 탭을 탭 줄 안으로 들인 뒤 누르고, 안에 없으면 누르지 않는다
   if (!t) continue; await p.mouse.click(t.x, t.y); await p.waitForTimeout(400);
   if (await p.evaluate(edScrollX) <= 0.5) continue;
   const e = await p.evaluate(() => { const b = [...document.querySelectorAll('.part.editor .editor-instance')].map(x => x.querySelector('.editor-scrollable').getBoundingClientRect()).find(r => r.width > 0); return {x: b.x + 200, y: b.y + 40}; });
   await p.mouse.click(e.x, e.y); await p.keyboard.press('Home'); await p.waitForTimeout(400);
   if (await p.evaluate(edScrollX) > 0.5) throw Error('탭 ' + name + '을 왼쪽 끝으로 되돌리지 못함 (segs/wo-reset.mjs)');
  }
  // 펼친 폴더를 먼저 맞춘다 — 탭을 연 뒤에 접으면 탐색기에서 앞 탭 행이 골라진 표시가 사라진다(2026-11-28 wo-02a 되돌리기)
  await palette(p, 'File: Collapse Folders in Explorer');
  for (const f of st.open) {   // 펼친 폴더를 얕은 것부터 다시 편다
   const parts = f.split('/'), name = parts.at(-1), level = parts.length;
   const r = await p.evaluate(({name, level}) => { const e = [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].find(x => x.getAttribute('aria-level') === String(level) && x.querySelector('.label-name')?.textContent.trim() === name); if (!e) return null; const b = e.getBoundingClientRect(); return {x: b.x + 40, y: b.y + b.height / 2, open: e.getAttribute('aria-expanded') === 'true'}; }, {name, level});
   if (!r) throw Error('탐색기에 폴더 ' + f + '가 없음 (segs/wo-reset.mjs)');
   if (!r.open) { await p.mouse.click(r.x, r.y); await p.waitForTimeout(500); }
  }
  await palette(p, 'View: Close All Editors');
  // 탭은 끝 화면의 차례대로 연 뒤 앞 탭을 한 번 더 불러 앞에 둔다 — 앞 탭을 마지막에 새로 열면 탭 줄의 차례가 바뀌어 이음새에서 튄다(새 탭은 앞 탭 오른쪽에 열린다)
  for (const name of [...st.tabs, ...(st.active ? [st.active] : [])]) await palette(p, rel(name), true);
  // (앞 탭을 굴리고 초점을 되살리기 전에 한다 — 뒤에 하면 초점이 터미널에 남는다) 터미널 되살리기(WO_TERM=1 — 그 구간이 터미널에 명령을 친 take를 다시 찍을 때만): 터미널을 닫고 새로 열어, 끝 화면에 보이던 명령들을 차례로 다시 친다.
  // 첫 `python run.py`는 output/이 없을 때의 첫 실행 꼴이라 output/을 지우고 치고, 다 친 뒤 파일을 사본으로 다시 되돌린다. 다시 친 줄이 끝 화면과 다르면(그때와 파일이 달라 출력이 다름 · 위로 밀린 줄) 아래 견주기가 멈춘다.
  if (process.env.WO_TERM === '1' && st.term) {
   // WO_TERM_CMDS=<할 일>,… : 다시 칠 명령을 직접 준다 — 끝 화면 맨 위에 앞 명령의 출력 꼬리만 보이고 그 명령 줄은 위로 밀려 있을 때(예: parts,check)
   const cmds = process.env.WO_TERM_CMDS ? process.env.WO_TERM_CMDS.split(',').map(x => ('python run.py ' + x).trim()) : (st.termRows ?? []).map(l => { const i = l.indexOf(PROMPT); return i >= 0 ? l.slice(i + PROMPT.length).trim() : ''; }).filter(Boolean);
   const rows = () => p.evaluate(() => [...document.querySelectorAll('.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *) > div')].map(d => d.textContent.replace(/ /g, ' ').trimEnd()).filter(Boolean));
   const idle = r => r.length > 0 && r.at(-1).trimEnd().endsWith(PROMPT);
   await fs.rm(LAB + '/output', {recursive: true, force: true});
   for (let k = 0; k < 4; k++) { await p.waitForTimeout(1200); if (k && !(await p.evaluate(() => document.querySelectorAll('.terminal-tabs-entry, .single-terminal-tab').length > 0 || [...document.querySelectorAll('.terminal-wrapper')].some(w => w.checkVisibility())))) break; await palette(p, 'Terminal: Kill All Terminals'); }
   await palette(p, 'Terminal: Create New Terminal');
   for (let k = 0; !idle(await rows()); k++) { if (k >= 40) throw Error('터미널 되살리기: 새 터미널의 프롬프트가 뜨지 않음 (segs/wo-reset.mjs)'); await p.waitForTimeout(500); }
   // WO_TERM_SNAP=<할 일>=<구간>,… : 그 명령을 칠 때의 파일로 잠깐 바꿔 끼운다 — 그 뒤 표가 바뀌어 지금 파일로 치면 출력이 달라지는 명령(예: relations=04f — 그때는 관계 4줄, 지금은 실물 줄까지 5줄)
   const at = Object.fromEntries((process.env.WO_TERM_SNAP ?? '').split(',').filter(Boolean).map(x => x.split('=')));
   const firstRun = (st.termRows ?? []).some(l => l.trimEnd() === '결과: output/result.html');   // 끝 화면에 첫 실행 꼴의 결과 줄(F5 안내 없음)이 있다
   for (const [k, cmd] of cmds.entries()) {
    await put(snap(at[cmd.split(' ').pop()] ?? prev0));
    if (k === 0 && firstRun) await fs.rm(LAB + '/output', {recursive: true, force: true});   // put이 사본의 output을 되살려, 첫 명령이 「열린 화면에서 F5로 새로 고침합니다」 꼴로 찍혀 끝 화면과 달랐다(2026-12-01 SEG=02b) — 첫 실행 꼴이면 첫 명령 앞에 다시 지운다
    const t = await p.evaluate(() => { const b = document.querySelector('.terminal-wrapper .xterm-screen')?.getBoundingClientRect(); return b && {x: b.x + b.width / 2, y: b.y + b.height - 8}; });
    await p.mouse.click(t.x, t.y); await p.waitForTimeout(300); await focusedIn(p, 'terminal', '터미널 되살리기 ' + cmd);
    const n0 = (await rows()).length;
    await p.keyboard.type(cmd, {delay: 30}); await p.waitForTimeout(300); await focusedIn(p, 'terminal', '터미널 되살리기 Enter'); await p.keyboard.press('Enter');
    for (let k = 0; ; k++) { const r = await rows(); if (idle(r) && r.length > n0) break; if (k >= 120) throw Error('터미널 되살리기: ' + cmd + '이 60초 안에 끝나지 않음 (segs/wo-reset.mjs)'); await p.waitForTimeout(500); }
   }
   await put(snap(prev0)); log.term = cmds;
  }
  if (st.active) {   // 앞 탭을 끝 화면과 같은 px로 굴린다. 편집기는 휠 값 크기와 상관없이 휠 한 번에 50px씩 굴러서(2026-11-28 실측) 맨 위에서 휠로 한 번씩 맞춘다
   if (!Number.isFinite(st.scroll)) throw Error('끝 기록에 앞 탭을 굴린 값(scroll)이 없음 — keepEnd가 적은 기록인지 본다: ' + endFile + ' (segs/wo-reset.mjs)');
   const e = await p.evaluate(() => { const b = [...document.querySelectorAll('.editor-instance')].map(x => x.getBoundingClientRect()).find(r => r.width > 0); return {x: b.x + 300, y: b.y + 200}; });
   await p.mouse.click(e.x, e.y); await focusedIn(p, 'editor', '앞 탭 맨 위로'); await p.keyboard.press('Control+Home'); await p.waitForTimeout(300);
   const now = () => p.evaluate(() => -parseFloat([...document.querySelectorAll('.part.editor .editor-instance')].find(x => x.getBoundingClientRect().width > 0).querySelector('.lines-content').style.top));
   for (let k = 0; k < 80; k++) { const d = st.scroll - await now(); if (Math.abs(d) < 0.5) break; await p.mouse.wheel(0, Math.sign(d) * 10); await p.waitForTimeout(250); }
  }
  // 탭 줄을 끝 화면과 같은 값만큼 옆으로 굴린다(탭을 닫고 다시 열면 앞 탭을 보이려고 탭 줄이 제멋대로 굴러, 이음새에서 탭 줄이 두 칸 밀렸다 — wo03e-r1 → wo03f-r2).
  // 탭 줄 위 휠은 한 번에 약 50px씩만 굴러 끝 화면 값(VS Code가 앞 탭을 보이려고 정한 값)에 맞출 수 없어, 녹화 밖인 여기서는 값을 직접 넣는다(넣은 뒤 탭 자리가 끝 화면과 같음을 확인 — 2026-11-29).
  if (Number.isFinite(st.tabsX)) { await p.evaluate(v => { document.querySelector('.part.editor .tabs-container').scrollLeft = v; }, st.tabsX); await p.waitForTimeout(500); }
  await showCodex(p);   // 오른쪽 칸 앞 탭이 되돌리는 사이 저절로 Chat으로 바뀐 적이 있다(2026-11-29 03f · 03l) — 초점을 되살리기 전에 Codex를 다시 앞에 둔다
  // 입력 초점을 끝 화면의 자리로(편집기에 초점이 남으면 커서가 놓인 낱말에 회색 상자가 떠 이음새에서 튄다 — 2026-11-29 02b → 02c). 끝 기록에 focus가 없는 옛 기록은 그 구간이 Codex 부탁 구간이면 codex로 본다.
  // Codex 입력칸을 누르면 대화 칸이 1px 내려가므로, 초점을 먼저 옮기고 그다음에 대화 칸을 맨 아래 자리로 맞춘다.
  const want = st.focus ?? (SEGS.find(s => s.name === prev0)?.ask ? 'codex' : null);
  if (want === 'codex') {
   for (const f of p.frames()) { if (f === p.mainFrame()) continue; try { const l = f.locator('[contenteditable=true]'); if (await l.count() && await l.first().isVisible()) { await l.first().click(); break; } } catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; } }
   await p.waitForTimeout(400);
  } else if (want === 'terminal') {
   const t = await p.evaluate(() => { const b = document.querySelector('.terminal-wrapper .xterm-screen')?.getBoundingClientRect(); return b && {x: b.x + b.width / 2, y: b.y + b.height - 8}; });
   if (!t) throw Error('끝 화면의 초점이 터미널인데 터미널이 없음 (segs/wo-reset.mjs)'); await p.mouse.click(t.x, t.y); await p.waitForTimeout(300);
  }
  const focus = await p.evaluate(zoneInPage);
  if (want && focus !== want) throw Error('입력 초점을 ' + want + '로 되살리지 못함(지금 ' + focus + ') (segs/wo-reset.mjs)');
  const a = await p.evaluate(() => { const b = document.querySelector('.part.auxiliarybar').getBoundingClientRect(); return {x: b.x + b.width / 2, y: b.y + b.height * 0.5}; });
  await p.mouse.move(a.x, a.y); for (let k = 0; k < 12; k++) { await p.mouse.wheel(0, 3000); await p.waitForTimeout(150); }   // Codex 답을 끝까지
  // Codex 답 안에서 옆으로 굴려 둔 표는 왼쪽 끝으로(구간 끝 화면은 늘 옆 굴림 0 — 표를 옆으로 굴리는 구간은 그 구간 안에서 되돌린다, wo-common cxLeft). 리허설이 굴려 둔 채 남긴 것을 지운다.
  // 대화 칸(아래부터 쌓는 column-reverse 칸 — 맨 아래가 굴린 값 0)은 휠로 끝까지 굴리면 1px 더 내려가(양수 0.8) 녹화가 끝난 화면과 1px 어긋났다(2026-11-29 wo02a-r5 → 02b) — 끝 기록의 값(cxTop)으로 둔다.
  // 0으로만 두면, 구간 안에서 답을 굴렸다가 끝까지 되돌린 take(끝 값 0.8) 다음 구간에서 대화 칸이 1px 튀었다(wo06d-r5 → wo07a-r1). cxTop이 없는 옛 기록은 0.
  const cxTop = st.cxTop === null ? null : Number.isFinite(st.cxTop) ? st.cxTop : 0;   // null = 끝 화면에 대화 칸이 없었다(폴더를 다시 연 창 — 작업 목록)
  for (const f of p.frames()) if (f !== p.mainFrame()) await f.evaluate(v => { for (const e of document.querySelectorAll('*')) { if (e.scrollLeft > 0) e.scrollLeft = 0; if (getComputedStyle(e).flexDirection === 'column-reverse' && e.scrollHeight > e.clientHeight + 2) e.scrollTop = v; } }, cxTop).catch(() => {});
  await p.waitForTimeout(300);
  if ((await codexScrollX(p)).length) throw Error('Codex 답의 옆 굴림이 0으로 돌아가지 않음 (segs/wo-reset.mjs)');
  const tops = await codexTop(p);
  // 실제 마우스를 앞 take가 끝난 화살표 자리로(Codex 칸을 굴리느라 답 위에 두면 그 답 아래에 시각 글자가 떠 이음새에서 튀었다 — 2026-11-29 02d → 03a)
  const prevTake = st.take && !st.rehearsal ? await fs.readFile(path.join(WORK, st.take, 'timing.json'), 'utf8').then(JSON.parse, () => null) : null;
  const lastMove = prevTake?.motions?.at(-1);
  if (st.take && !st.rehearsal && !lastMove) throw Error('앞 take ' + st.take + '의 마지막 화살표 자리를 읽지 못함 (segs/wo-reset.mjs)');
  if (lastMove) { await p.mouse.move(lastMove.x, lastMove.y); await p.waitForTimeout(600); }
  // 터미널은 되살리지 않는다 — 지우고 마지막 명령을 다시 치면 줄이 어긋나게 그려지고 앞 명령의 출력도 사라져 이음새에서 튀었다(2026-11-28). 보이는 줄이 끝 화면과 같은지만 보고, 다르면 멈춘다.
  const out = await p.evaluate(() => {
   const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(x => x.getBoundingClientRect().width > 0);
   const path = []; let selected = null;
   for (const e of document.querySelectorAll('.explorer-folders-view .monaco-list-row')) { const l = Number(e.getAttribute('aria-level')); path.length = l - 1; path[l - 1] = e.querySelector('.label-name')?.textContent.trim(); if (e.classList.contains('selected')) selected = path.slice(0, l).join('/'); }
   return {tabs: [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent), active: document.querySelector('.tabs-container .tab.active .label-name')?.textContent ?? null,
    tabsX: document.querySelector('.part.editor .tabs-container')?.scrollLeft ?? null,
    open: (() => { const path = [], out = []; for (const e of document.querySelectorAll('.explorer-folders-view .monaco-list-row')) { const l = Number(e.getAttribute('aria-level')); path.length = l - 1; path[l - 1] = e.querySelector('.label-name')?.textContent.trim(); if (e.getAttribute('aria-expanded') === 'true') out.push(path.slice(0, l).join('/')); } return out; })(),
    aux: (e => e ? (e.querySelector('.action-label')?.getAttribute('aria-label') || e.textContent || '').trim() : null)(document.querySelector('.part.auxiliarybar .composite-bar .action-item.checked')),
    scroll: ed ? -parseFloat(ed.querySelector('.lines-content').style.top) : null, scrollX: ed ? -parseFloat(ed.querySelector('.lines-content').style.left || '0') || 0 : 0, selected, terminal: !!document.querySelector('.terminal-wrapper')?.checkVisibility(),
    termRows: [...document.querySelectorAll('.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *) > div')].map(d => d.textContent.replace(/\u00a0/g, ' ').trimEnd())};
  });
  await close();
  const bad = [], trimRows = r => { const x = [...r]; while (x.length && !x.at(-1)) x.pop(); return x; };   // 맨 끝 빈 줄은 보이지 않는다 — 창을 새로 읽은 뒤 터미널 줄 수가 하나 늘었다(2026-11-29 03l)
  if (!String(out.aux).startsWith('Codex')) bad.push('오른쪽 칸 앞 탭 ' + out.aux + '(Codex여야 한다)');
  if (out.tabs.join() !== st.tabs.join() || out.active !== st.active) bad.push('탭');
  if (st.active && Math.abs(out.scroll - st.scroll) >= 0.5) bad.push('앞 탭 굴린 자리 ' + out.scroll + 'px(끝 화면 ' + st.scroll + 'px)');
  if (Number.isFinite(st.tabsX) && Math.abs(out.tabsX - st.tabsX) >= 1) bad.push('탭 줄 옆 굴림 ' + Math.round(out.tabsX) + 'px(끝 화면 ' + Math.round(st.tabsX) + 'px)');
  if (st.open && out.open.join('|') !== st.open.join('|')) bad.push('펼친 폴더 ' + out.open.join(' · ') + '(끝 화면 ' + st.open.join(' · ') + ')');
  if (out.scrollX > 0.5) bad.push('앞 탭이 옆으로 ' + out.scrollX + 'px 굴려져 있음(구간 끝 화면은 늘 0 — wo-common homeX)');
  if ((out.selected ?? null) !== (st.selected ?? null)) bad.push('탐색기에서 고른 행 ' + out.selected + '(끝 화면 ' + st.selected + ')');
  if (cxTop === null ? tops.length !== 0 : (tops.length !== 1 || Math.abs(tops[0] - cxTop) > 0.1)) bad.push('Codex 대화 칸 굴린 값 ' + tops.join(' · ') + '(끝 화면 ' + cxTop + ')');
  if (out.terminal !== st.term) bad.push('터미널 ' + (out.terminal ? '열림' : '닫힘'));
  else if (st.term && trimRows(out.termRows).join('\n') !== trimRows(st.termRows ?? []).join('\n')) bad.push('터미널의 보이는 줄 — 처음 다른 줄: ' + JSON.stringify(out.termRows.find((r, i) => r !== st.termRows?.[i]) ?? ''));
  console.log(JSON.stringify({...log, ui: '_wo/' + prev0 + '.end.json', want: {tabs: st.tabs, active: st.active, scroll: st.scroll, selected: st.selected, term: st.term}, got: {...out, termRows: undefined}, bad}));
  if (bad.length) throw Error('되돌린 화면이 끝 화면과 다름: ' + bad.join(' · ') + ' — 리허설이 터미널에 명령을 쳤으면 되돌릴 수 없다(그 구간은 리허설 없이 찍는다) (segs/wo-reset.mjs)');
 }
}
