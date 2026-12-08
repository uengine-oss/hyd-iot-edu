// 단계표 초안 — 학생 가이드(HTML)의 절마다 단계표(꼴은 단계실행.mjs 머리말)의 구간 하나를 뽑는다. 큐 · 구절은 비운다(녹화는 말 없이 조작만 하고, 녹화 전에 시험 답으로 쓴 대본을 녹화 답에 맞춘 뒤 묶는다 — 단계실행.mjs 「대본 전」 길).
// 언제: 새 편의 단계표를 처음 만들 때 한 번. 작업자는 뽑은 초안을 가이드와 한 줄씩 맞대어 구간을 나누고(되돌릴 수 없는 조작은 결과까지 한 구간 — 영상 길 15), 짚기 · 글상자 · 시작 · 화살표 ·
//   부탁 조각(쓰면서 말할 자리마다 「부탁 <번호> 「조각 끝 글」」 줄)을 더한 뒤 `node 단계실행.mjs 검사 <단계표>`로 본다. 초안 그대로 찍지 않는다.
// 쓰는 법(이 폴더에서): node 단계표초안.mjs <가이드.html> <랩 접두> <새 단계표.md> [절 번호,…(예 01,02)]
// 뽑는 것 — 단계실행.mjs 가이드읽기가 읽은 절마다:
//   「뭐부터 해야 할까?」 항목 → 표 위 「가이드 할 일」 목록(번호 <절>-<항목>). 그 가운데 「새 터미널(New Terminal)」이 든 항목 → 새 터미널 줄,
//     항목에 「열」이 들고 `이름`(code)이 랩 촬영 폴더 data/ 안의 파일이면 → 파일 열기 data/<이름> 줄(학생이 원자료를 열어 보는 자리 — 후보이니 작업자가 가린다).
//   터미널 글 묶음 → 명령 「글」 · 엔터 · 실행 기다림 「output/result.html」(〃 — 랩 run.py가 끝에 찍는 줄의 글 — 옛 랩은 「결과: …」, 2회차 새 랩은 「결과 화면: …」),
//   Codex 글 묶음 → (바로 앞 안내가 「새 대화」로 시작하면 새 대화) · 부탁 <번호> (끝) · 답 기다림. 부탁 번호는 <절>-<그 절 몇째 Codex 글>이고, 표 머리 「부탁 글」이 이 가이드를 가리킨다.
// 새 단계표 파일이 이미 있으면 덮어쓰지 않고 멈춘다. 모르는 꼴의 글 묶음 · 없는 절 · LABS에 없는 접두는 멈춘다. 쓴 뒤 단계실행.mjs의 검사와 같은 셈으로 읽어 보고, 틀리면 그 줄을 대며 종료 1.
import fs from 'node:fs';
import path from 'node:path';
import {가이드읽기, 글만, 표읽기, 계획, 표오류} from './단계실행.mjs';
import {LABS} from './segs/lab-common.mjs';

const [guide, key, out, only] = process.argv.slice(2);
const die = why => { console.error(why); process.exit(1); };
if (!guide || !key || !out) die('쓰는 법: node 단계표초안.mjs <가이드.html> <랩 접두> <새 단계표.md> [절 번호,…]');
const lab = LABS[key] ?? die('LABS에 없는 접두: ' + key + ' (segs/lab-common.mjs)');
if (!fs.existsSync(guide)) die('가이드가 없음: ' + guide);
if (fs.existsSync(out)) die('새 단계표 파일이 이미 있음(덮어쓰지 않는다): ' + out);
const html = fs.readFileSync(guide, 'utf8'), secs = 가이드읽기(html);
const want = only ? only.split(',').map(x => x.trim().padStart(2, '0')) : null;
for (const w of want ?? []) if (!secs.some(s => s.no === w)) die('가이드에 절 ' + w + '이 없음 — 있는 절: ' + secs.map(s => s.no).join(' '));
const dataFiles = new Set((fs.existsSync(lab.dir + '/data') ? fs.readdirSync(lab.dir + '/data', {withFileTypes: true}) : []).filter(d => d.isFile()).map(d => d.name));
const cell = s => String(s).replace(/\|/g, '\\|');
const L = ['# ' + 글만(/<h1>([\s\S]*?)<\/h1>/.exec(html)?.[1] ?? path.basename(guide)) + ' — 단계표 초안', '',
 path.basename(guide) + '에서 뽑았다. 큐 · 구절은 대본을 쓴 뒤 채운다(비운 채 찍으면 대본 전 길 — 단계실행.mjs 머리말). 구간 나눔 · 짚기 · 글상자 · 시작 · 화살표 · 부탁 조각은 작업자가 채운다.', '',
 '- 랩: ' + key, ...(fs.existsSync(lab.dir + '/app/utils/db.py') ? [] : ['- 랩 DB: 없음']), '- 부탁 글: ' + path.relative(path.dirname(path.resolve(out)), path.resolve(guide)).replace(/\\/g, '/'), ''];
let total = 0;
for (const s of secs.filter(s => !want || want.includes(s.no))) {
 L.push('## ' + s.no + ' ' + s.title, '', '가이드 할 일:');
 for (const t of s.todo) L.push('- ' + s.no + '-' + t.k + ' · ' + t.text);
 const rows = [], row = (g, kind, target = '', phrase = '') => rows.push([rows.length + 1, g, '', phrase, kind, target, '']);
 for (const t of s.todo) {
  const g = s.no + '-' + t.k;
  if (/새 터미널\(New Terminal\)/.test(t.text)) row(g, '새 터미널');
  if (/열/.test(t.text)) for (const m of t.html.matchAll(/<code>([^<]+)<\/code>/g)) { const n = 글만(m[1]).replace(/^data\//, ''); if (dataFiles.has(n)) row(g, '파일 열기', 'data/' + n); }
 }
 for (const b of s.blocks) {
  const g = s.no + ' ' + b.kind + ' ' + b.key.split('-')[1];
  if (b.kind === '명령') { row(g, '명령', '「' + b.text + '」'); row('〃', '엔터'); row('〃', '실행 기다림', '「output/result.html」', '〃'); }
  else { if (/^새 대화/.test(b.before)) row(g, '새 대화'); row(g, '부탁', b.key + ' (끝)'); row('〃', '답 기다림'); }
 }
 L.push('', '### 구간 ' + key + '-' + s.no, '- 페이지: 0', '- 화살표: 900, 460', '', '| # | 가이드 | 큐 | 구절 | 단계 | 대상 | 모양 |', '|---|---|---|---|---|---|---|');
 for (const r of rows) L.push('| ' + r.map(cell).join(' | ') + ' |');
 L.push(''); total += rows.length;
}
fs.writeFileSync(out, L.join('\n'));
const t = 표읽기(out); let bad = 0;
for (const name of t.segs.keys()) try { const P = 계획(t, name); console.log('✓ ' + name + ' — ' + P.mode + ' · 줄 ' + P.rows.length + ' · 부탁 ' + P.aiRequests); } catch (e) { if (!(e instanceof 표오류)) throw e; bad++; console.log('✗ ' + name + '\n    ' + e.message.split('\n').join('\n    ')); }
console.log('초안 ' + out + ' — 절 ' + t.segs.size + ' · 줄 ' + total);
process.exit(bad ? 1 : 0);
