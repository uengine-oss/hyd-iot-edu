// 그림검사 자가시험 — 지금 판(workspace/강의제작/제작도구/촬영/vscode)을 사본으로 떠서 갈래마다 결함을 하나씩 심고,
// 그림검사.mjs가 ① 심은 결함을 잡고 ② 깨끗한 지금 판에서는 같은 것을 내지 않는지 본다. 지금 판 파일은 읽기만 한다(사본 · 출력은 <work>/그림검사/자가시험*).
// 언제: 그림검사.mjs의 판정 셈을 고친 뒤.
//   node 그림검사_자가시험.mjs        종료 0 = 심은 것을 모두 잡음 · 1 = 놓친 것(또는 깨끗한 판에도 있는 것)이 있음 · 2 = 심을 자리를 못 찾음(지금 판 글이 바뀜)
// 심는 것은 아래 PLANTS(정의 모듈) · TABLE_PLANTS(단계표) 두 표다. 지금 판의 정의나 표가 바뀌어 심을 글이 없으면 멈추므로, 그때는 그 표의 「찾을 글」을 지금 판에 맞춘다.
// 06-1(wb)은 단계표로만 찍는다: 깨끗한 판과 심은 사본 모두 06-1 편 폴더의 단계표를 --단계표로 주고, 사본의 표에는 고리 · 칸 짚기 · 글상자 줄을 더하고 그림 걷기 줄 하나를 빼서 심는다.
// 표에서 쓰임을 읽지 못하면 그림이 모두 죽은 정의가 되어(죽은 정의는 모양 검사를 건너뛴다) 모양에 심은 결함을 놓치고, 「없어야」 줄(ROLE 죽은 정의)이 걸린다.
// 표에 주소만 적고 그리지 않는 DEADFIG는 죽은 정의로 남아야 한다. 글상자 갈래는 글상자를 모듈에 두는 06-2(wo)에 심는다.
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const DOGU = path.dirname(fileURLToPath(import.meta.url));   // 촬영도구
const REAL = path.resolve(DOGU, '..'), WORK = path.resolve(DOGU, JSON.parse(fs.readFileSync(path.join(DOGU, 'config.json'), 'utf8')).work);
const ROOT = path.join(WORK, '그림검사', '자가시험', '뿌리');
const TABLE = '합성/통합_02_06-1/단계표.md';   // 06-1 편 폴더의 단계표(vscode/ 기준)
const nl = '\\n';   // 정의 글 안의 줄바꿈(소스에 적힌 두 글자 \n)
const WB = '촬영도구/segs/wb-common.mjs';

// [파일(vscode/ 기준), 찾을 글, 바꿀 글, {편, 갈래, 정의, 말에 든 글}] — 갈래마다 하나 이상
const PLANTS = [
 [WB, "{id: 'f5', kind: 'box', at: [F.x2[1], F.y[1], F.w, F.h]", "{id: 'f5', kind: 'box', at: [F.x2[1], F.y[1], F.w, F.h + 12]", {편: 'wb', 갈래: '무리 크기', 정의: 'SITUATION', 말: 'f5 높이 +6px'}],   // 아랫줄은 f4 · f5 둘뿐이라 대부분이 없다 — 둘의 가운데값과의 차(±6)로 둘 다 낸다
 [WB, "{id: 'f3', kind: 'box', at: [F.x[2], F.y[0], F.w, F.h]", "{id: 'f3', kind: 'box', at: [F.x[2], F.y[0] + 12, F.w, F.h]", {편: 'wb', 갈래: '무리 줄 맞춤', 정의: 'SITUATION', 말: 'f3 줄 맞춤(위끝) +12px'}],
 [WB, "text: '여러 문서에서 뽑은 지식'}", "text: '여러 문서에서 뽑은 지식', size: 0.8}", {편: 'wb', 갈래: '무리 글자 크기', 정의: 'LAYERS', 말: 'L3 굵기'}],
 [WB, "text: 'AI'}", `text: '${nl}AI'}`, {편: 'wb', 갈래: '칸 글이 가운데가 아님', 정의: 'ROLE', 말: 'a 글 가운데'}],   // 앞에 빈 줄이 붙은 글은 칸 아래로 처진다
 [WB, "text: '사람'}", "text: '사람 · 기획자 · 결정자 · 판단자'}", {편: 'wb', 갈래: '뜻밖 줄바꿈', 정의: 'ROLE', 말: 'h 칸 180×100'}],
 [null, null, null, {편: 'wb', 갈래: '칸 글 넘침', 정의: 'ROLE', 말: 'h 「사람 · 기획자 · 결정자 · 판단자」'}],   // 바로 위의 h가 석 줄로 칸 높이를 넘는다
 [WB, `text: '물으면 바로${nl}답이 나오는 지식'`, `text: '물으면 바로 ·${nl}답이 나오는 지식'`, {편: 'wb', 갈래: '줄 끝 가운뎃점', 정의: 'SITUATION', 말: 'know의 줄'}],
 [WB, "{id: 'in', kind: 'arrow', from: 'ask', to: 'bb'}, {id: 'ex', kind: 'arrow', from: 'bb', to: 'out'},",
  "{id: 'in', kind: 'arrow', from: 'ask', to: 'bb'}, {id: 'ex', kind: 'arrow', from: 'bb', to: 'out'},\n {id: 'bt', kind: 'text', at: [800, 485], text: '속'}, {id: 'zz', kind: 'text', at: [500, 640], text: '안 쓰는 글'}, {id: 'off', kind: 'box', at: [1850, 1000, 200, 100], text: '밖'},",
  {편: 'wb', 갈래: '따로 붙인 글 치우침', 정의: 'BLACKBOX', 말: 'bt'}],   // bt는 표가 그린다(TABLE_PLANTS) — 빈 칸 bb 안에서 왼쪽으로 치우친 글
 [null, null, null, {편: 'wb', 갈래: '죽은 칸', 정의: 'BLACKBOX', 말: 'zz'}],   // 바로 위에서 함께 심음(표가 그리지 않는 글)
 [null, null, null, {편: 'wb', 갈래: '그리지 못함', 정의: 'BLACKBOX', 말: 'off'}],   // 바로 위에서 함께 심음(화면 밖 칸)
 [WB, "{id: 'upL', kind: 'text', at: [792, 283]", "{id: 'upL', kind: 'text', at: [680, 400]", {편: 'wb', 갈래: '글이 칸 테두리에 걸침', 정의: 'ROLE', 말: 'upL'}],
 [WB, "{id: 'name', kind: 'text', at: [844, 360]", "{id: 'name', kind: 'text', at: [800, 360]", {편: 'wb', 갈래: '이름표 맞춤', 정의: 'BLACKBOX', 말: 'name'}],
 [WB, "text: '이렇게 말하는 대신   →   이렇게', size: 0.85}", "text: '이렇게 말하는 대신   →   이렇게', size: 0.5}", {편: 'wb', 갈래: '글자 너무 작음', 정의: 'INSTEAD', 말: 'ttl'}],
 [WB, "'강점 · 약점 · 고칠 점으로 나눠", "'강점 · 약점 ≒ 고칠 점으로 나눠", {편: 'wb', 갈래: '헷갈리는 기호', 정의: 'INSTEAD', 말: '「≒」'}],
 [WB, "route: 'under', drop: 45}", "route: 'under', drop: 16}", {편: 'wb', 갈래: '굽은 화살표 얕음', 정의: 'ROLE', 말: 'down drop 16'}],
 [WB, "board: [104, 290, 902, 624]", "board: [104, 90, 902, 824]", {편: 'wb', 갈래: '판 빈자리', 정의: 'LAYERS', 말: '여백 위'}],
 [WB, "board: [420, 300, 900, 380]", "board: [470, 300, 850, 380]", {편: 'wb', 갈래: '판 밖으로 나감', 정의: 'BLACKBOX', 말: '왼'}],
 [WB, "{id: 'L2', kind: 'box', at: [330, 540, 560, 110]", "{id: 'L2', kind: 'box', at: [330, 580, 560, 110]", {편: 'wb', 갈래: '고리가 옆 칸을 가로지름', 정의: 'LAYERS', 말: 'L1에 친 고리'}],   // 고리는 표가 친다(TABLE_PLANTS)
 [WB, "{id: 'r2', kind: 'text', at: [200, 736]", "{id: 'r2', kind: 'text', at: [500, 610]", {편: 'wb', 갈래: '글이 칸 글과 겹침', 정의: 'LAYERS', 말: 'r2'}],
 [WB, "export const INSTEAD = {", "export const DEADFIG = {id: '안 쓰는 그림', board: [100, 100, 400, 300], items: [{id: 'q1', kind: 'box', at: [150, 150, 200, 100], text: '없음'}]};\nexport const INSTEAD = {", {편: 'wb', 갈래: '죽은 정의', 정의: 'DEADFIG', 말: '안 쓰는 그림'}],
 ['촬영도구/segs/wb-99.mjs', null, "// 표에 없는 구간 파일(자가시험이 심음)\nexport default async () => ({segment: 'wb-99'});\n", {편: 'wb', 갈래: '안 쓰는 구간 파일', 정의: '구간', 말: 'wb-99.mjs'}],
 [null, null, null, {편: 'wb', 갈래: '죽은 정의', 정의: 'ROLE', 말: '', 없어야: true}],   // ROLE은 표의 wb-07이 그린다 — 표 쓰임을 읽으면 죽은 정의가 아니다
 [null, null, null, {편: 'wb', 갈래: '칸 글자만 두름', 정의: 'ROLE', 말: "pen: 'a'"}],   // 표에서 심음(TABLE_PLANTS)
 [null, null, null, {편: 'wb', 갈래: '펜 그림 둘이 겹쳐 뜸', 정의: 'SITUATION', 말: '「층 셋」을 걷기 전에'}],   // 표에서 심음(그림 걷기 줄을 뺌)
 [null, null, null, {편: 'wb', 갈래: '나란한 판 어긋남', 정의: 'ROLE', 말: '「판 옆 글상자」'}],   // 표에서 심음(판 옆에 위끝이 10px 어긋난 글상자 — 표의 글상자는 첫 줄로 불린다)
 ['촬영도구/segs/wo-common.mjs', "cq: {title: '역량 질문', lines:", "cq: {lines:", {편: 'wo', 갈래: '글상자 머리 줄', 정의: '글상자', 말: '(있음 4 · 없음 2)'}],
 ['촬영도구/segs/wo-common.mjs', "'parts · check · query'], at: [450, 700]}", "'parts · check · query'], at: [520, 700]}", {편: 'wo', 갈래: '글상자 자리', 정의: '글상자', 말: 'NOTE.self'}],
 ['촬영도구/segs/wo-common.mjs', " seat: {lines:", " zz: {lines: ['안 띄움'], at: [450, 700]},\n seat: {lines:", {편: 'wo', 갈래: '죽은 글상자', 정의: 'NOTE.zz', 말: 'NOTE.zz'}],
 ['촬영도구/segs/wo-common.mjs', "'센서 = 초인종'], at: [700, 700]}", "'센서 = 초인종'], at: [300, 700]}", {편: 'wo', 갈래: '글상자와 판 겹침', 정의: 'GUIDE_VS', 말: 'NOTE.seat'}],
 ['촬영도구/segs/wg-common.mjs', "export const THREE = {id: '오늘 할 일 세 칸', board: [450, 250, 880, 270]", "export const THREE = {id: '오늘 할 일 세 칸', board: [450, 250, 880, 231]", {편: 'wg', 갈래: '판 끝에 붙음', 정의: 'THREE', 말: '아래 끝에서'}],
 ['촬영도구/segs/wg-common.mjs', "{id: 'g1', kind: 'box', at: [68, 730, 100, 50]", "{id: 'g1', kind: 'box', at: [68, 730, 100, 60]", {편: '편 사이', 갈래: '같은 이름 그림 다름', 정의: '길잡이', 말: 'wg GUIDE 높이 +10'}],
 ['촬영도구/segs/wg-common.mjs', "{id: 'g2', kind: 'box', at: [186, 730, 100, 50]", "{id: 'g2', kind: 'box', at: [186, 730, 100, 60]", null],
 ['촬영도구/segs/wg-common.mjs', "{id: 'g3', kind: 'box', at: [304, 730, 100, 50]", "{id: 'g3', kind: 'box', at: [304, 730, 100, 60]", null],
];
// 사본 단계표에 심는 것: [찾을 글, 바꿀 글] — 바꾼 뒤 구간마다 # 칸을 1부터 다시 매긴다(자리 큐 이름이 # 칸에서 나온다)
const TABLE_PLANTS = [
 ['### 그림 INSTEAD\n- 정의: wb-common.mjs#INSTEAD\n', '### 그림 INSTEAD\n- 정의: wb-common.mjs#INSTEAD\n\n### 그림 안씀\n- 정의: wb-common.mjs#DEADFIG\n\n### 글상자 판옆\n- 자리: 1290, 205\n1. 판 옆 글상자\n2. 위끝이 판과 10px 어긋남\n'],
 ['| 4 | | | | 그림 그리기 | LAYERS r2 | |\n', '| 4 | | | | 그림 그리기 | LAYERS r2 | |\n| 0 | | | | 그림 고리 | LAYERS L1 | |\n'],
 ['| 7 | | | | 그림 걷기 | LAYERS | |\n', ''],
 ['| 3 | | | | 그림 그리기 | BLACKBOX name | |\n', '| 3 | | | | 그림 그리기 | BLACKBOX name bt | |\n'],
 ['| 2 | | | | 그림 그리기 | ROLE a ak | |\n', '| 2 | | | | 그림 그리기 | ROLE a ak | |\n| 0 | | | | 짚기 | 그림 칸 a | 테두리 |\n'],
 ['| 4 | | | | 그림 그리기 | ROLE down downL aj | |\n', '| 4 | | | | 그림 그리기 | ROLE down downL aj | |\n| 0 | | | | 글상자 | 판옆 | |\n| 0 | | | | 글상자 걷기 | | |\n'],
];

// ── 사본 뜨기(지금 판은 읽기만) ──
fs.rmSync(ROOT, {recursive: true, force: true});
const copy = rel => { fs.mkdirSync(path.dirname(path.join(ROOT, rel)), {recursive: true}); fs.copyFileSync(path.join(REAL, rel), path.join(ROOT, rel)); };
for (const f of fs.readdirSync(path.join(REAL, '촬영도구'))) if (f.endsWith('.mjs') || f === 'config.json') copy('촬영도구/' + f);
for (const f of fs.readdirSync(path.join(REAL, '촬영도구/segs'))) if (/^(wb|wo|wg)-.*\.mjs$|^lab-common\.mjs$/.test(f)) copy('촬영도구/segs/' + f);
for (const f of fs.readdirSync(REAL)) if (f.endsWith('_큐.json')) copy(f);
const 못찾음 = (rel, from, n) => { console.error(`심을 자리를 못 찾음: ${rel}에 「${from}」이 ${n}번 — 지금 판 글이 바뀌었으면 심는 표를 맞춘다`); process.exit(2); };
for (const [rel, from, to] of PLANTS) {
 if (!rel) continue;
 const f = path.join(ROOT, rel);
 if (from == null) { fs.writeFileSync(f, to); continue; }
 const s = fs.readFileSync(f, 'utf8'), n = s.split(from).length - 1;
 if (n !== 1) 못찾음(rel, from, n);
 fs.writeFileSync(f, s.replace(from, to));
}
// 사본 단계표: 부탁 글 · 그림 화면 같은 상대 경로가 사본 자리에서도 지금 판 파일을 가리키게 절대 경로로 바꾼 뒤 심는다
let table = fs.readFileSync(path.join(REAL, TABLE), 'utf8').replace(/\r/g, '');
table = table.replace(/^- 부탁 글: (.+)$/m, (_, p) => '- 부탁 글: ' + path.resolve(path.dirname(path.join(REAL, TABLE)), p).replace(/\\/g, '/'));
for (const [from, to] of TABLE_PLANTS) { const n = table.split(from).length - 1; if (n !== 1) 못찾음(TABLE, from.trim(), n); table = table.replace(from, to); }
let k = 0;
table = table.split('\n').map(l => /^### 구간 /.test(l) ? (k = 0, l) : /^\| \d+ \|/.test(l) ? l.replace(/^\| \d+ \|/, `| ${++k} |`) : l).join('\n');
fs.mkdirSync(path.dirname(path.join(ROOT, TABLE)), {recursive: true});
fs.writeFileSync(path.join(ROOT, TABLE), table);

// ── 두 번 돌리기: 깨끗한 지금 판 · 심은 사본 ──
const run = (이름, args) => {
 const r = spawnSync(process.execPath, [path.join(DOGU, '그림검사.mjs'), ...args, '--이름', 이름, '--출력', path.join(WORK, '그림검사', 이름), '--그림판', '없음'], {cwd: DOGU, encoding: 'utf8', maxBuffer: 64 << 20});
 if (r.status === 2 || r.status == null) { console.error(`${이름}: 그림검사가 돌지 못함(종료 ${r.status})\n${r.stderr}${r.stdout.slice(-2000)}`); process.exit(2); }
 return JSON.parse(fs.readFileSync(path.join(WORK, '그림검사', 이름, '그림검사.json'), 'utf8')).결과;
};
const 깨끗 = run('자가시험_깨끗', ['wb', 'wo', 'wg', '--단계표', 'wb=' + path.join(REAL, TABLE)]);
const 심음 = run('자가시험_심음', ['wb@' + ROOT, 'wo@' + ROOT, 'wg@' + ROOT, '--단계표', 'wb=' + path.join(ROOT, TABLE)]);
const hit = (rs, w) => rs.filter(r => r.편 === w.편 && r.갈래 === w.갈래 && r.정의 === w.정의 && r.말.includes(w.말));
let bad = 0;
const 갈래들 = new Set();
for (const [, , , w] of PLANTS) {
 if (!w) continue;
 const a = hit(심음, w), b = hit(깨끗, w);
 if (w.없어야) { if (a.length) { bad++; console.log(`✗ [${w.갈래}] ${w.편} ${w.정의} — 없어야 하는데 심은 사본에서 ${a.length}건: ${a[0].말.slice(0, 120)}`); } else console.log(`✓ [${w.갈래} 없음] ${w.편} ${w.정의} — 단계표 구간의 쓰임을 읽음`); continue; }
 갈래들.add(w.갈래);
 if (a.length && !b.length) console.log(`✓ [${w.갈래}] ${w.편} ${w.정의} — ${a[0].말.slice(0, 150)}`);
 else { bad++; console.log(`✗ [${w.갈래}] ${w.편} ${w.정의} 「${w.말}」 — 심은 사본에서 ${a.length}건 · 깨끗한 판에서 ${b.length}건${b.length ? ' (깨끗한 판에도 있음: ' + b[0].말.slice(0, 120) + ')' : ''}`); }
}
// 돌리지 못한 구간은 통과로 끝나면 안 된다: 06-1을 단계표 없이 주면 구간 모듈이 없어 종료 2여야 한다
const 못돌림 = spawnSync(process.execPath, [path.join(DOGU, '그림검사.mjs'), 'wb', '--이름', '자가시험_못돌림', '--출력', path.join(WORK, '그림검사', '자가시험_못돌림'), '--그림판', '없음'], {cwd: DOGU, encoding: 'utf8', maxBuffer: 64 << 20});
if (못돌림.status === 2) console.log('✓ [돌리지 못함] wb — 단계표 없이 주면 구간을 돌리지 못해 종료 2'); else { bad++; console.log(`✗ [돌리지 못함] wb — 단계표 없이 준 06-1이 종료 ${못돌림.status}로 끝남(2여야 한다)`); }
const 모든갈래 = new Set(심음.map(r => r.갈래));
const 안심은 = [...모든갈래].filter(g => !갈래들.has(g));
console.log(`\n심은 갈래 ${갈래들.size} · 심은 사본에서 나온 갈래 ${모든갈래.size}` + (안심은.length ? ` — 심지 않았는데 나온 갈래(지금 판 실물에서 나온 것): ${안심은.join(' · ')}` : ' — 나온 갈래는 모두 심은 갈래'));
console.log(bad ? `놓침 ${bad}` : '자가시험 통과 — 심은 결함을 모두 잡고, 깨끗한 판에는 같은 것이 없다');
process.exit(bad ? 1 : 0);
