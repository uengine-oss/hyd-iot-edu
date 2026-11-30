// 07편 녹화 밖 상태 — 사본(saveState)과 되돌리기(resetTo). 녹화하지 않는다. 부르기(촬영도구 폴더, Git Bash):
//   SEG=<구간> ./run.sh reset wg-save.mjs    그 구간을 녹화해 받아들인 직후 — 랩 폴더(app/features · output)와 화면 상태(탭 · 펼친 폴더 · 터미널 끝 명령 · 결과 화면)를 촬영 폴더 옆 _<구간>/에 남긴다
//   SEG=<구간> ./run.sh reset wg-reset.mjs   그 구간의 시작 상태를 만든다 — 리허설(dry)이나 실패한 take 뒤. 바로 앞 구간의 사본이 있어야 한다(SEG=wg-01은 처음부터)
//   REBUILD=1 … wg-reset.mjs                  랩 DB를 늘 다시 만든다(기본은 그 구간이 랩 DB 단계를 바꾸는 명령을 칠 때 · 연결된 랩 DB가 없을 때만)
// 랩 DB를 다시 만드는 명령은 녹화 밖에서 이 PC의 파이썬으로 --no-open을 붙여 돌린다(학생 화면이 아니다).
// 터미널은 되살리지 않는다 — 지우고 끝 명령을 다시 치면 줄이 어긋나게 그려지고 앞 명령의 출력도 사라져 이음새에서 튀었다(06-2 2026-11-28). 보이는 줄이 사본과 같은지만 보고 다르면 멈춘다.
//   그래서 터미널 명령을 치는 구간의 리허설은 WG_NOCMD=1로 한다. 녹화한 take가 명령을 친 뒤 멈췄으면 RETYPE=1 … wg-reset.mjs로 새 터미널에 끝 명령을 학생과 같은 글자로 다시 쳐 보고, 보이는 줄이 사본과 같을 때만 쓴다(다르면 멈춘다).
// Codex 대화는 되돌릴 수 없다(대화 하나로 이어진다 — 보낸 부탁은 대화에 남는다). 그래서 Codex 요청 구간의 리허설은 WG_NOSEND=1로 보내기 직전까지만 하고, 이 되돌리기는 입력칸만 비운다.
import fs from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {resetLab, palette, trustFolder, showCodex, focusedIn, zoneInPage, codexScrollX, codexTop, edScrollX} from './lab-common.mjs';
import {openPage, folderUrl, NAV, VIEW, WORK} from '../page.mjs';
import {LAB, ROOT, RESULT, snapDir, ORDER, STAGES, FEATURES, PROMPT} from './wg-common.mjs';

const PY = 'D:/work/study/hyd-iot-edu-system/.venv314/Scripts/python.exe';   // 녹화 밖 명령의 파이썬(랩은 3.13 이상 표준 라이브러리만 쓴다)
const MARK = ROOT + '/_승인말.txt';
// 탭 이름 → 랩 폴더 안 경로(탭의 title에 경로가 없을 때). 구간 끝에 열려 있을 수 있는 파일만 — schema.json · graph.json은 여는 구간 안에서 닫는다.
const NAMES = {'sensors.csv': 'data/sensors.csv', 'components.csv': 'data/components.csv', 'equipment.csv': 'data/equipment.csv', 'equipment_changes.csv': 'data/changes/2026-10-20/equipment_changes.csv', 'sensor_changes.csv': 'data/changes/2026-10-20/sensor_changes.csv',
 ...Object.fromEntries(FEATURES.map(f => [f.split('/').pop(), f]))};
const stop = why => { throw Error(why + ' (segs/wg-state.mjs)'); };
const idx = seg => { const i = ORDER.findIndex(o => o.seg === seg); if (i < 0) stop('ORDER에 없는 구간: ' + seg + ' — SEG=<구간 이름(wg-02a 꼴)>'); return i; };
const exists = f => fs.stat(f).then(() => true, () => false);
const py = args => {
 try { return execFileSync(PY, ['run.py', ...args, '--no-open'], {cwd: LAB, env: {...process.env, PYTHONUTF8: '1'}, encoding: 'utf8', timeout: 180000}); }
 catch (e) { stop('녹화 밖 명령 python run.py ' + args.join(' ') + ' 실패(종료 ' + e.status + '): ' + String(e.stdout ?? '').slice(-400) + String(e.stderr ?? '').slice(-400)); }
};
const docker = (...a) => execFileSync('docker', a, {encoding: 'utf8'}).trim();

// ── 랩 DB ──
async function dbRemove() {
 const st = await fs.readFile(LAB + '/.lab_connection.json', 'utf8').then(JSON.parse, () => null);
 if (!st) return null;
 if (docker('ps', '-a', '-q', '--filter', 'name=^/' + st.container + '$')) {
  const label = docker('inspect', '--format', '{{index .Config.Labels "hyd.practice.id"}}', st.container);
  if (label !== st.id) stop('연결 파일과 컨테이너 라벨이 다름 — 지우지 않음: ' + st.container);
  docker('rm', '-f', '-v', st.container);
  if (docker('ps', '-a', '-q', '--filter', 'name=^/' + st.container + '$')) stop('랩 DB 컨테이너가 지워지지 않음: ' + st.container);
 }
 await fs.rm(LAB + '/.lab_connection.json');
 return st.container;
}
const dbAlive = async () => { const st = await fs.readFile(LAB + '/.lab_connection.json', 'utf8').then(JSON.parse, () => null); return !!st && docker('ps', '-q', '--filter', 'name=^/' + st.container + '$') !== ''; };
// stage까지 다시 만든다: 지우고 → db → constraints → load → update(지금의 기능 파일로)
async function dbBuild(stage) {
 const gone = await dbRemove(), k = STAGES.indexOf(stage), ran = [];
 for (const [n, cmd] of [[1, 'db'], [2, 'constraints'], [3, 'load'], [4, 'update']]) if (k >= n) { py([cmd]); ran.push(cmd); }
 return {removed: gone, ran, stage};
}

// ── 파일 ──
async function restoreFeatures(snap) {
 const dir = LAB + '/app/features';
 for (const f of await fs.readdir(dir)) if (f !== '__pycache__') await fs.rm(dir + '/' + f, {recursive: true, force: true});
 await fs.cp(snap + '/features', dir, {recursive: true});
}
async function restoreOutput(snap) {
 await fs.rm(LAB + '/output', {recursive: true, force: true});
 if (await exists(snap + '/output')) await fs.cp(snap + '/output', LAB + '/output', {recursive: true});
}

// ── 화면(첫 페이지 웹 VS Code) ──
const measure = p => p.evaluate(PROMPT => {
 const rows = [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].map(e => ({level: +e.getAttribute('aria-level'), name: e.innerText.replace(/\s*[\\/]\s*/g, '/').trim(), exp: e.getAttribute('aria-expanded'), sel: e.classList.contains('selected')}));
 const stack = [], expanded = []; let selected = null;   // selected = 탐색기에서 고른 행(앞 탭 파일 — 이음새에서 고른 표시가 튀지 않게 견준다)
 for (const r of rows) { const parts = r.name.split('/'); stack.length = r.level - parts.length; parts.forEach((n, i) => { stack[r.level - parts.length + i] = n; });   // 합친 폴더 줄(changes\\2026-10-20)은 마지막 칸의 깊이에 놓인다 — 칸마다 그 깊이에 적는다
  if (r.exp === 'true') expanded.push(stack.slice(0, r.level).join('/')); if (r.sel) selected = stack.slice(0, r.level).join('/'); }
 const tabs = [...document.querySelectorAll('.tabs-container .tab')].map(t => ({name: t.querySelector('.label-name')?.textContent ?? '', active: t.classList.contains('active'), title: t.getAttribute('title') ?? t.querySelector('[title]')?.getAttribute('title') ?? ''}));
 // 터미널 줄은 보이는 터미널 하나에서만 — 터미널이 둘이면 숨은 쪽도 줄을 그려 두어, 모든 칸을 읽으면 두 터미널의 줄이 섞였다(07 13장: 폴더를 다시 열어 터미널이 둘)
 const vrows = [...document.querySelectorAll('.terminal-wrapper')].find(w => w.getBoundingClientRect().height > 0)?.querySelectorAll('.xterm-rows:not(.terminal-sticky-scroll *) > div') ?? [];
 const term = [...vrows].map(d => d.textContent.replace(/\u00a0/g, ' ').trimEnd()).filter(l => l.includes(PROMPT + ' python')).pop();
 const termRows = [...vrows].map(d => d.textContent.replace(/ /g, ' ').trimEnd());
 const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(e => e.getBoundingClientRect().width > 0);
 const aux = (e => e ? (e.querySelector('.action-label')?.getAttribute('aria-label') || e.textContent || '').trim() : null)(document.querySelector('.part.auxiliarybar .composite-bar .action-item.checked'));
 return {expanded, tabs, term: term ? term.slice(term.indexOf(PROMPT) + PROMPT.length).trim() : null, termRows, terminal: [...document.querySelectorAll('.terminal-wrapper')].some(w => w.checkVisibility()), folder: new URL(location.href).searchParams.get('folder'),
  scroll: ed ? -parseFloat(ed.querySelector('.lines-content')?.style.top ?? 'NaN') : null, tabsX: document.querySelector('.part.editor .tabs-container')?.scrollLeft ?? null, selected, aux};
}, PROMPT).then(async m => ({...m, focus: await p.evaluate(zoneInPage), cxTop: (await codexTop(p))}));
const tabPath = t => { const m = t.title.replace(/\\/g, '/').match(/graph-lab\/(.+)$/); const p = m ? m[1] : NAMES[t.name]; if (!p) stop('탭 「' + t.name + '」의 경로를 알 수 없음 — wg-state.mjs NAMES에 더한다'); return p; };
// 보이는 터미널의 줄(페이지 안에서 부르는 함수 글 — evaluate에 넘긴다)
const VIS_ROWS = "([...document.querySelectorAll('.terminal-wrapper')].find(w => w.getBoundingClientRect().height > 0)?.querySelectorAll('.xterm-rows:not(.terminal-sticky-scroll *) > div') ?? [])";
const waitPrompt = async p => { for (let k = 0; k < 60; k++) { if (await p.evaluate('[...' + VIS_ROWS + '].some(d => d.textContent.includes(' + JSON.stringify(PROMPT) + '))')) return; await p.waitForTimeout(500); } stop('새 터미널의 프롬프트(' + PROMPT + ')가 30초 안에 뜨지 않음'); };
// n = 열 터미널 수(TERMS) — 폴더를 닫았다 다시 연 뒤에는 서버가 살려 둔 터미널과 새 터미널 둘이 목록에 있어(오른쪽에 터미널 목록이 뜨고 줄 수도 16 — 하나면 목록이 없고 15줄) 그 끝 화면을 되살릴 때 2를 준다(07 13c)
async function terminalFresh(p, n = 1) {
 for (let k = 0; k < 4; k++) { await palette(p, 'Terminal: Kill All Terminals'); await p.waitForTimeout(1500); if (!(await p.evaluate(() => document.querySelectorAll('.terminal-tabs-entry, .single-terminal-tab').length || document.querySelector('.terminal-wrapper')?.checkVisibility()))) break; }
 for (let k = 0; k < n; k++) { await palette(p, 'Terminal: Create New Terminal'); await waitPrompt(p); await p.waitForTimeout(1000); }
}
async function typeInTerminal(p, text) {
 const r = await p.evaluate(P => { const l = [...([...document.querySelectorAll('.terminal-wrapper')].find(w => w.getBoundingClientRect().height > 0)?.querySelectorAll('.xterm-rows:not(.terminal-sticky-scroll *) > div') ?? [])].filter(d => d.textContent.includes(P)).pop(); const b = l.getBoundingClientRect(); return {x: b.x + 420, y: b.y + b.height / 2}; }, PROMPT);
 await p.mouse.click(r.x, r.y); await focusedIn(p, 'terminal', '터미널 명령 ' + text);
 const t0 = Date.now(); await p.keyboard.type(text, {delay: 10}); await focusedIn(p, 'terminal', '터미널 Enter'); await p.keyboard.press('Enter');
 for (;;) {
  const m = await fs.stat(LAB + '/output/result.json').then(s => s.mtimeMs, () => 0), last = await p.evaluate(() => [...([...document.querySelectorAll('.terminal-wrapper')].find(w => w.getBoundingClientRect().height > 0)?.querySelectorAll('.xterm-rows:not(.terminal-sticky-scroll *) > div') ?? [])].map(d => d.textContent.replace(/\u00a0/g, ' ').trimEnd()).filter(Boolean).pop() ?? '');
  if (m >= t0 - 300 && last.endsWith(PROMPT)) return;
  if (Date.now() - t0 > 120000) stop('터미널 명령이 120초 안에 끝나지 않음: ' + text);
  await p.waitForTimeout(300);
 }
}
async function codexTidy(p) {
 for (const f of p.frames()) {   // 리허설(WG_NOSEND=1)이 넣어 둔 부탁 글을 지운다
  if (f === p.mainFrame()) continue;
  try { const l = f.locator('[contenteditable=true]'); if (!(await l.count()) || !(await l.first().isVisible())) continue;
   if (((await l.first().textContent()) ?? '').trim()) { await l.first().click(); await p.keyboard.press('Control+a'); await p.keyboard.press('Backspace'); await p.waitForTimeout(300); if (((await l.first().textContent()) ?? '').trim()) stop('Codex 입력칸이 비지 않음'); } }
  catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; }
 }
 const a = await p.evaluate(() => { const b = document.querySelector('.part.auxiliarybar')?.getBoundingClientRect(); return b && {x: b.x + b.width / 2, y: b.y + b.height * 0.45}; });
 if (!a) stop('Codex 패널이 열려 있지 않음');
 await p.mouse.move(a.x, a.y); for (let k = 0; k < 6; k++) { await p.mouse.wheel(0, 3000); await p.waitForTimeout(250); }   // 답 끝으로(요청 구간이 끝난 화면처럼)
}
async function uiRestore(p, ui, hist = []) {
 if (ui.folder?.toLowerCase() !== ('/' + LAB).toLowerCase()) stop('사본의 화면이 이 랩 폴더가 아님: ' + ui.folder);   // 「Open Recent」로 다시 연 폴더는 드라이브 글자가 소문자로 남는다(07 wg13a-r1)
 const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;
 if (open !== '/' + LAB) { await p.goto(await folderUrl(LAB), NAV); await p.waitForSelector('.monaco-workbench', {timeout: 60000}); await p.waitForTimeout(6000); await trustFolder(p); await showCodex(p); }
 // 입력칸 안내 글(새 대화 화면 「Ask Codex anything」 · 대화가 있는 화면 「Ask for follow-up changes」)이 보이면 Codex 칸이 뜬 것이다. 리허설(WG_NOSEND=1)이 입력칸에 부탁 글을 남겼으면 안내 글이 가려지므로, 입력칸이 보이면 먼저 비운다(codexTidy)
 for (let k = 0; ; k++) { const tx = await p.text(); if (tx.includes('Ask Codex anything') || tx.includes('Ask for follow-up')) break; if (k % 5 === 4) await codexTidy(p).catch(() => {}); if (k >= 60) stop('Codex 패널이 60초 안에 뜨지 않음'); await p.waitForTimeout(1000); }
 await palette(p, 'View: Close All Editors');
 await palette(p, 'File: Collapse Folders in Explorer'); await p.waitForTimeout(800);
 await palette(p, 'File: Refresh Explorer'); await p.waitForTimeout(1000);   // 한 번 펼친 폴더는 접어도 합친 꼴(changes\\2026-10-20)로 남는다 — 새로 고치면 처음 꼴(changes)로 돌아간다(07 wg04a-d1)
 for (const path of ui.expanded) {   // 위 폴더부터 차례로 편다
  for (let k = 0; ; k++) {
   const r = await p.evaluate(path => {
    const rows = [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')], stack = []; let pre = null;
    for (const e of rows) {
     const lv = +e.getAttribute('aria-level'), parts = e.innerText.replace(/\s*[\\/]\s*/g, '/').trim().split('/');
     stack.length = lv - parts.length; parts.forEach((n, i) => { stack[lv - parts.length + i] = n; });
     const here = stack.slice(0, lv).join('/'), b = (e.querySelector('.label-name') ?? e).getBoundingClientRect(), at = {x: b.x + 10, y: b.y + b.height / 2, exp: e.getAttribute('aria-expanded')};
     if (here === path) return at;
     if (path.startsWith(here + '/') && at.exp === 'false') pre = {...at, pre: here};   // 합친 줄이 접혀 있으면 앞 칸 이름만 보인다
    }
    return pre;
   }, path);
   if (!r || k >= 3) stop('탐색기에서 펼칠 폴더를 찾지 못함: ' + path);
   if (r.exp !== 'true') { await p.mouse.click(r.x, r.y); await p.waitForTimeout(800); }
   if (!r.pre) break;
  }
 }
 for (const t of ui.tabs) {
  const path = tabPath(t), name = path.split('/').pop();
  await palette(p, path, true);
  for (let k = 0; k < 30 && await p.evaluate(n => document.querySelector('.tabs-container .tab.active .label-name')?.textContent !== n, name); k++) await p.waitForTimeout(200);
  const e = await p.evaluate(() => { const b = [...document.querySelectorAll('.editor-instance')].map(x => x.getBoundingClientRect()).find(r => r.width > 0 && r.height > 0); return b && {x: b.x + 300, y: b.y + 200}; });
  if (!e) stop('되돌리기: ' + path + '를 열지 못함');
  await p.mouse.click(e.x, e.y); await focusedIn(p, 'editor', path + ' 맨 위로'); await p.keyboard.press('Control+Home'); await p.waitForTimeout(300);
 }
 const act = ui.tabs.find(t => t.active);
 if (act && !(await p.evaluate(n => document.querySelector('.tabs-container .tab.active .label-name')?.textContent === n, act.name))) {
  const b = await p.evaluate(n => { const e = [...document.querySelectorAll('.tabs-container .tab .label-name')].find(x => x.textContent === n); e?.closest('.tab')?.scrollIntoView({inline: 'nearest', block: 'nearest'}); const r = e?.getBoundingClientRect(); return r && {x: r.x + r.width / 2, y: r.y + r.height / 2}; }, act.name);   // 탭이 여럿이면 앞에 둘 탭이 탭 줄 밖에 있어 눌리지 않았다(07 wg-12c) — 먼저 들인다(탭 줄 굴림 값은 아래에서 끝 화면 값으로 맞춘다)
  await p.waitForTimeout(300);
  if (!b) stop('앞에 둘 탭이 없음: ' + act.name); await p.mouse.click(b.x, b.y); await p.waitForTimeout(500);
 }
 if (act) {   // 앞 탭을 끝 화면과 같은 px로 굴린다 — 편집기는 휠 값 크기와 상관없이 휠 한 번에 50px씩 굴러(촬영준비 함정) 맨 위에서 휠로 맞춘다(06-2 wo-reset.mjs와 같다)
  if (!Number.isFinite(ui.scroll)) stop('사본에 앞 탭을 굴린 값(scroll)이 없음 — 그 구간을 받아들인 뒤 SEG=<구간> ./run.sh reset wg-save.mjs로 다시 남긴다');
  const e = await p.evaluate(() => { const b = [...document.querySelectorAll('.editor-instance')].map(x => x.getBoundingClientRect()).find(r => r.width > 0); return {x: b.x + 300, y: b.y + 200}; });
  await p.mouse.click(e.x, e.y); await focusedIn(p, 'editor', '앞 탭 맨 위로'); await p.keyboard.press('Control+Home'); await p.waitForTimeout(300);
  const now = () => p.evaluate(() => -parseFloat([...document.querySelectorAll('.part.editor .editor-instance')].find(x => x.getBoundingClientRect().width > 0).querySelector('.lines-content').style.top));
  for (let k = 0; k < 80; k++) { const d = ui.scroll - await now(); if (Math.abs(d) < 0.5) break; await p.mouse.wheel(0, Math.sign(d) * 10); await p.waitForTimeout(250); }
 }
 // 탭 줄을 끝 화면과 같은 값만큼 옆으로 — 탭을 닫고 다시 열면 앞 탭을 보이려고 탭 줄이 제멋대로 굴러 이음새에서 두 칸 밀렸다(06-2 wo03e-r1 → 03f-r2). 탭 줄 위 휠은 약 50px씩만 굴러 녹화 밖인 여기서 값을 넣는다
 if (Number.isFinite(ui.tabsX)) { await p.evaluate(v => { document.querySelector('.part.editor .tabs-container').scrollLeft = v; }, ui.tabsX); await p.waitForTimeout(500); }
 if (!Array.isArray(ui.termRows)) stop('사본에 터미널의 보이는 줄(termRows)이 없음 — 그 구간을 받아들인 뒤 SEG=<구간> ./run.sh reset wg-save.mjs로 다시 남긴다');
 if (+process.env.RETYPE >= 1) {   // 녹화한 take가 명령을 친 뒤 멈췄을 때만(위 머리말) — 새 터미널에 끝 명령을 다시 친다. 결과는 아래에서 보이는 줄로 판정한다
  // RETYPE=N(2 이상)은 그 구간 앞까지 친 명령 가운데 끝 N개를 차례로 친다 — 보이는 줄이 앞 명령의 출력에서 시작하면 끝 명령 하나로는 위쪽 줄이 비었다(07 wg04h-r1 뒤: python run.py 출력 + python run.py db)
  await terminalFresh(p, +process.env.TERMS || 1);
  const list =+process.env.RETYPE === 1 ? (ui.term ? [ui.term] : []) : hist.slice(-process.env.RETYPE);
  if (+process.env.RETYPE > 1 && list.at(-1) !== ui.term) stop('RETYPE=' + process.env.RETYPE + '의 끝 명령(' + list.at(-1) + ')이 사본의 끝 명령(' + ui.term + ')과 다름');
  for (const t of list) {
   if (t === 'python run.py') await fs.rm(LAB + '/output', {recursive: true, force: true});   // 첫 실행 줄(F5 안내가 없는 결과 줄)을 그대로 다시 찍는다
   await typeInTerminal(p, t);
  }
  // 사본의 맨 아래가 빈 줄이면 — 15줄로 뜬 터미널이 뒤에 16줄로 늘며 맨 아래에 빈 줄을 더한 화면이다(터미널이 하나 → 둘). 다시 친 터미널은 프롬프트가 맨 아래라 한 줄 위로 밀려 보이므로,
  // 한 줄 적게 고정했다가 풀어 같은 일을 겪게 한다(Terminal: Set Fixed Dimensions — 열은 비우고 줄만, 다음에 둘 다 비우면 칸에 맞춰 다시 늘며 맨 아래에 빈 줄이 생긴다. 07 13c 앞 실측)
  const vis = await p.evaluate('[...' + VIS_ROWS + "].map(d => d.textContent.replace(/\\u00a0/g, ' ').trimEnd())");
  if (ui.termRows.at(-1) === '' && vis.at(-1) !== '' && vis.length === ui.termRows.length) {
   const dims = async row => { await palette(p, 'Terminal: Set Fixed Dimensions'); await p.waitForTimeout(600); await p.keyboard.press('Enter'); await p.waitForTimeout(600); if (row) await p.keyboard.type(row); await p.keyboard.press('Enter'); await p.waitForTimeout(1200); };
   await dims(String(vis.length - 1)); await dims('');
  }
 }
 await codexTidy(p);
 await showCodex(p);   // 오른쪽 칸 앞 탭이 되돌리는 사이 저절로 Chat으로 바뀐 적이 있다(06-2 03f · 03l)
 // 입력 초점을 끝 화면의 자리로 — 편집기에 초점이 남으면 커서가 놓인 낱말에 회색 상자가 떠 이음새에서 튀었다(06-2 02b → 02c). Codex 입력칸을 누르면 대화 칸이 1px 내려가므로 초점을 먼저 옮긴다
 if (ui.selected && !ui.tabs.length && (await measure(p)).selected !== ui.selected) {
  const at = await p.evaluate(path => { let stack = []; for (const e of document.querySelectorAll('.explorer-folders-view .monaco-list-row')) { const lv = +e.getAttribute('aria-level'), parts = e.innerText.replace(/\s*[\\/]\s*/g, '/').trim().split('/'); stack.length = lv - parts.length; parts.forEach((n, i) => { stack[lv - parts.length + i] = n; }); if (stack.slice(0, lv).join('/') === path) { const b = (e.querySelector('.label-name') ?? e).getBoundingClientRect(); return {x: b.x + 10, y: b.y + b.height / 2}; } } return null; }, ui.selected);
  if (!at) stop('탐색기에서 골라 둘 행을 찾지 못함: ' + ui.selected);
  await p.mouse.click(at.x, at.y); await p.waitForTimeout(800);
  // 탭의 닫기 단추로 닫는다 — 열었다 닫은 파일의 행이 골라진 채 남는다(3장 끝 graph.json). 명령(Close All Editors)으로 닫으면 고름까지 지워졌다
  const x = await p.evaluate(() => { const t = document.querySelector('.tabs-container .tab.active .tab-actions .action-label')?.getBoundingClientRect(); return t && {x: t.x + t.width / 2, y: t.y + t.height / 2}; });
  if (!x) stop('골라 둘 행을 연 탭의 닫기 단추가 없음: ' + ui.selected);
  await p.mouse.move(x.x, x.y); await p.waitForTimeout(300); await p.mouse.click(x.x, x.y); await p.waitForTimeout(600);
 }
 // 사본에 고른 행이 없는데 리허설 등이 탐색기 행을 골라 두었으면, 탐색기에 초점을 주고 Esc로 고름을 지운다(그 뒤 초점은 아래에서 끝 화면의 자리로 되살린다)
 if (!ui.selected && await p.evaluate(() => !!document.querySelector('.explorer-folders-view .monaco-list-row.selected'))) { await palette(p, 'File: Focus on Files Explorer'); await p.keyboard.press('Escape'); await p.waitForTimeout(400); }
 if (ui.focus === 'codex') {
  for (const f of p.frames()) { if (f === p.mainFrame()) continue; try { const l = f.locator('[contenteditable=true]'); if (await l.count() && await l.first().isVisible()) { await l.first().click(); break; } } catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; } }
  await p.waitForTimeout(400);
 } else if (ui.focus === 'terminal') {
  const t = await p.evaluate(() => { const b = [...document.querySelectorAll('.terminal-wrapper')].find(w => w.getBoundingClientRect().height > 0)?.querySelector('.xterm-screen')?.getBoundingClientRect(); return b && {x: b.x + b.width / 2, y: b.y + b.height - 8}; });
  if (!t) stop('끝 화면의 초점이 터미널인데 터미널이 없음'); await p.mouse.click(t.x, t.y); await p.waitForTimeout(300);
 } else if (ui.focus === 'none') {   // 끝 화면에 입력 초점이 없었으면 푼다 — 되살리느라 누른 탐색기에 초점이 남으면 고른 행에 초점 테두리가 생긴다
  await p.evaluate(() => document.activeElement?.blur()); await p.waitForTimeout(200);
 }
 // Codex 대화 칸(아래부터 쌓는 column-reverse — 맨 아래가 0)은 휠로 끝까지 굴리면 0.8px 더 내려간다. 끝 화면의 값으로 둔다(0으로만 두다 06-2 wo06d-r5 → wo07a-r1에서 대화 칸이 1px 튀었다)
 // 대화가 아직 없는 화면(첫 부탁 앞 — 새 대화 화면)은 대화 칸이 없어 빈 목록이다. 그때는 지금도 없어야 하고 굴릴 것이 없다(06-2 wo-reset.mjs와 같다)
 if (!Array.isArray(ui.cxTop) || ui.cxTop.length > 1) stop('사본의 Codex 대화 칸 굴린 값(cxTop)이 ' + JSON.stringify(ui.cxTop) + ' — SEG=<구간> ./run.sh reset wg-save.mjs로 다시 남긴다');
 for (const f of p.frames()) if (f !== p.mainFrame()) await f.evaluate(v => { for (const e of document.querySelectorAll('*')) { if (e.scrollLeft > 0) e.scrollLeft = 0; if (v !== null && getComputedStyle(e).flexDirection === 'column-reverse' && e.scrollHeight > e.clientHeight + 2) e.scrollTop = v; } }, ui.cxTop.length ? ui.cxTop[0] : null).catch(() => {});
 await p.waitForTimeout(300);
 if (ui.pointer) { await p.mouse.move(ui.pointer.x, ui.pointer.y); await p.waitForTimeout(600); }   // 실제 마우스를 앞 take가 끝난 화살표 자리로(답 위에 두면 그 답 아래에 시각 글자가 떠 이음새에서 튀었다 — 06-2 02d → 03a)
 const now = await measure(p);
 const bad = [];
 if (!String(now.aux).startsWith('Codex')) bad.push('오른쪽 칸 앞 탭 ' + now.aux + '(Codex여야 한다)');
 if (act && Math.abs(now.scroll - ui.scroll) >= 0.5) bad.push('앞 탭 굴린 자리 ' + now.scroll + 'px(사본 ' + ui.scroll + 'px)');
 if (Number.isFinite(ui.tabsX) && Math.abs(now.tabsX - ui.tabsX) >= 1) bad.push('탭 줄 옆 굴림 ' + Math.round(now.tabsX) + 'px(사본 ' + Math.round(ui.tabsX) + 'px)');
 if ((now.selected ?? null) !== (ui.selected ?? null)) bad.push('탐색기에서 고른 행 ' + now.selected + '(사본 ' + ui.selected + ')');
 if ((ui.focus === 'codex' || ui.focus === 'terminal' || ui.focus === 'none') && now.focus !== ui.focus) bad.push('입력 초점 ' + now.focus + '(사본 ' + ui.focus + ')');
 if (now.cxTop.length !== ui.cxTop.length || (ui.cxTop.length && Math.abs(now.cxTop[0] - ui.cxTop[0]) > 0.1)) bad.push('Codex 대화 칸 굴린 값 ' + JSON.stringify(now.cxTop) + '(사본 ' + JSON.stringify(ui.cxTop) + ')');
 if ((await codexScrollX(p)).length || await p.evaluate(edScrollX) > 0.5) bad.push('옆으로 굴린 칸이 남음(Codex 답 표 · 편집기 — 구간 끝 화면은 늘 0)');
 if (JSON.stringify([now.expanded, now.tabs.map(t => t.name), now.tabs.find(t => t.active)?.name]) !== JSON.stringify([ui.expanded, ui.tabs.map(t => t.name), ui.tabs.find(t => t.active)?.name])) bad.push('탐색기 · 탭');
 // 랩 DB를 다시 만들면(REBUILD=1 · 단계가 바뀌는 되돌리기) docker가 포트를 새로 고른다(랩 app/utils/db.py의 `-p 127.0.0.1::7474`). 그 뒤 다시 친 python run.py db의 Browser · Connect URL 줄은 포트 숫자만 다를 수밖에 없으므로
 // 그 숫자를 빼고 견주고, 숫자만 다른 줄은 portDiff로 알린다 — 그 이음새는 합성에서 짧게 겹쳐 녹인다(영상 V-5, 07 2026-12-01 03a → 03b)
 const port = rs => rs.map(r => r.replace(/(127\.0\.0\.1(?::|%3A))\d+/g, '$1#'));
 if (now.terminal !== ui.terminal) bad.push('터미널 ' + (now.terminal ? '열림' : '닫힘'));
 else if (JSON.stringify(port(now.termRows)) !== JSON.stringify(port(ui.termRows))) bad.push('터미널의 보이는 줄 — 처음 다른 줄: ' + JSON.stringify(now.termRows.find((r, k) => r !== ui.termRows[k]) ?? ''));
 if (bad.length) stop('되돌린 화면이 사본과 다름: ' + bad.join(' · ') + ' — 리허설이 터미널에 명령을 쳤으면 되돌릴 수 없다(WG_NOCMD=1로 리허설한다 · 녹화 take가 명령 뒤에 멈췄으면 RETYPE=1). 사본 ' + JSON.stringify({...ui, termRows: undefined}) + ' · 지금 ' + JSON.stringify({...now, termRows: undefined}));
 const portDiff = now.termRows.filter((r, k) => r !== ui.termRows[k]);
 return {...now, termRows: undefined, ...(portDiff.length ? {portDiff} : {})};
}

// ── 둘째 페이지(결과 화면) ──
const lastResult = i => { for (let k = i - 1; k >= 0; k--) if (ORDER[k].page === 1) return ORDER[k]; return null; };
async function page1Restore(p0, i, snap) {
 const r = lastResult(i); if (!r) return null;
 const rs = snapDir(r.seg), st = JSON.parse(await fs.readFile(rs + '/state.json', 'utf8').catch(() => stop('앞 결과 화면 구간 ' + r.seg + '의 사본이 없음')));
 const pages = p0.context().pages(); if (pages.length < 2) stop('녹화 브라우저에 둘째 페이지가 없음 — ' + r.seg + '를 먼저 찍는다');
 const p1 = pages[1];
 await fs.mkdir(LAB + '/output', {recursive: true});
 await fs.copyFile(rs + '/output/result.html', LAB + '/output/result.html');   // 그 구간이 끝날 때 둘째 페이지에 떠 있던 화면
 await p1.goto(RESULT); await p1.waitForTimeout(800);
 await p1.evaluate(y => scrollTo(0, y), st.page1?.scrollY ?? 0); await p1.waitForTimeout(300);
 await restoreOutput(snap);   // 디스크의 결과 파일은 앞 구간 끝의 것(F5로 새로 읽을 화면)
 return {page1: r.seg, scrollY: st.page1?.scrollY ?? 0};
}

// ── 사본 ──
// 그 구간을 녹화한 가장 새 take(오류 없음)와 그 take가 끝난 화살표 자리 — 되돌리기가 실제 마우스를 그 자리에 둔다
async function lastTake(seg) {
 let best = null;
 for (const d of await fs.readdir(WORK, {withFileTypes: true})) {
  if (!d.isDirectory()) continue;
  const f = WORK + '/' + d.name + '/timing.json', st = await fs.stat(f).catch(() => null);
  if (!st || (best && st.mtimeMs <= best.m)) continue;
  const t = JSON.parse(await fs.readFile(f, 'utf8'));
  if (t.result?.segment !== seg || t.error) continue;
  const m = t.motions?.at(-1); best = {m: st.mtimeMs, take: d.name, pointer: m ? {x: m.x, y: m.y} : null};
 }
 return best;
}
export async function saveState(seg) {
 const i = idx(seg), o = ORDER[i], dir = snapDir(seg);
 await fs.rm(dir, {recursive: true, force: true}); await fs.mkdir(dir, {recursive: true});
 await fs.cp(LAB + '/app/features', dir + '/features', {recursive: true, filter: s => !s.includes('__pycache__')});
 if (await exists(LAB + '/output')) await fs.cp(LAB + '/output', dir + '/output', {recursive: true});
 const {p, close} = await openPage(0);
 try {
  const ui = await measure(p), pages = p.context().pages();
  if (o.page === 0) { const t = await lastTake(seg); if (!t && process.env.SAVE_NOTAKE !== '1') stop(seg + '을 녹화한 take(timing.json의 result.segment · 오류 없음)를 ' + WORK + '에서 찾지 못함 — 리허설(dry) 뒤의 사본이면 SAVE_NOTAKE=1을 준다'); ui.take = t?.take ?? null; ui.pointer = t?.pointer ?? null; }   // SAVE_NOTAKE=1: 녹화한 take 없이(리허설 뒤) 남긴다 — 화살표 자리는 비운다(되돌리기가 화살표를 옮기지 않는다)
  const page1 = pages[1] ? {url: decodeURI(pages[1].url()), scrollY: await pages[1].evaluate(() => scrollY).catch(() => 0)} : null;
  const conn = await fs.readFile(LAB + '/.lab_connection.json', 'utf8').then(JSON.parse, () => null);
  if (STAGES.indexOf(o.db) > 0 && !conn) stop(seg + ' 뒤에는 랩 DB가 있어야 하는데(' + o.db + ') 연결 파일이 없음');
  const state = {seg, time: new Date().toISOString(), db: o.db, container: conn?.container ?? null, ui, page1};
  await fs.writeFile(dir + '/state.json', JSON.stringify(state, null, 1));
  console.log(JSON.stringify({saved: dir, db: o.db, tabs: ui.tabs.map(t => t.name), expanded: ui.expanded, term: ui.term, page1}));
 } finally { await close(); }
}

// ── 되돌리기 ──
// 파일과 랩 DB만(녹화 브라우저를 쓰지 않는다): 바로 앞 구간 사본의 기능 파일로 되돌리고, 그 구간이 랩 DB 단계를 바꾸면(또는 연결된 랩 DB가 없으면 · REBUILD=1) 앞 구간 끝의 단계로 다시 만든다.
export async function prepFiles(seg) {
 const i = idx(seg);
 if (i === 0) stop('wg-01은 처음부터 — prepFiles가 아니라 resetTo');
 const prev = ORDER[i - 1], target = ORDER[i], snap = snapDir(prev.seg);
 const st = JSON.parse(await fs.readFile(snap + '/state.json', 'utf8').catch(() => stop('앞 구간 ' + prev.seg + '의 사본이 없음 — 그 구간을 찍어 받아들인 뒤 SEG=' + prev.seg + ' ./run.sh reset wg-save.mjs')));
 const out = {seg, from: prev.seg};
 await restoreFeatures(snap);
 const need = STAGES.indexOf(prev.db) > 0 && !(await dbAlive());
 if (target.db !== prev.db || need || process.env.REBUILD === '1') out.db = await dbBuild(prev.db);
 await restoreOutput(snap);
 return {i, target, snap, st, out};
}
export async function resetTo(seg) {
 if (idx(seg) === 0) return fullStart();
 const {i, target, snap, st, out} = await prepFiles(seg);
 const {p, close} = await openPage(0);
 try {
  await p.cdp('Emulation.setDeviceMetricsOverride', {...VIEW, mobile: false});   // 녹화와 같은 화면 값(resetLab과 같다)
  if (target.page === 0) out.ui = await uiRestore(p, st.ui, ORDER.slice(0, i).flatMap(o => o.cmds));
  await restoreOutput(snap);
  if (seg !== 'wg-02b') out.result = await page1Restore(p, i, snap);
 } finally { await close(); }
 const m = await fs.readFile(MARK, 'utf8').catch(() => null);
 if (m && idx(m.split(' ')[0]) >= i) { await fs.rm(MARK); out.approveMark = '지움(' + m.split(' ')[0] + '에서 말한 기록)'; }
 console.log(JSON.stringify(out));
 return out;
}
// 편의 시작: 촬영 폴더를 새 상태로(lab-common resetLab — 랩 DB · output · 기능 파일을 ZIP 그대로, 새 대화) → 지난 사본과 승인 말 기록을 지움 → 터미널 하나를 연다.
async function fullStart() {
 // top = 이 편이 여는 파일을 맨 위 · 왼쪽 끝으로 올려 닫는다 — VS Code는 닫은 파일의 굴린 자리를 기억해, 리허설이 굴려 둔 자리로 다시 연다(06-2 r1130-wo02e: expected.csv가 11행부터 열려 멈췄다)
 await resetLab('wg', {reload: true, restore: FEATURES, top: [...FEATURES, 'data/sensors.csv', 'data/components.csv', 'data/equipment.csv']});
 for (const d of await fs.readdir(ROOT)) if (d.startsWith('_wg-')) await fs.rm(ROOT + '/' + d, {recursive: true, force: true});
 await fs.rm(MARK, {force: true});
 const {p, close} = await openPage(0);
 try {
  await p.cdp('Emulation.setDeviceMetricsOverride', {...VIEW, mobile: false});
  await terminalFresh(p);
  const ui = await measure(p);
  if (ui.tabs.length || ui.expanded.length || !ui.terminal) stop('첫 화면 확인 실패: ' + JSON.stringify(ui));
  console.log(JSON.stringify({seg: 'wg-01', start: true, ui}));
 } finally { await close(); }
}
