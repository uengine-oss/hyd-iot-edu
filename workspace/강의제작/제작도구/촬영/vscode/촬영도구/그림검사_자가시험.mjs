// 그림검사 자가시험 — 지금 판(workspace/강의제작/제작도구/촬영/vscode)을 사본으로 떠서 갈래마다 결함을 하나씩 심고,
// 그림검사.mjs가 ① 심은 결함을 잡고 ② 깨끗한 지금 판에서는 같은 것을 내지 않는지 본다. 지금 판 파일은 읽기만 한다(사본 · 출력은 <work>/그림검사/자가시험*).
// 언제: 그림검사.mjs의 판정 셈을 고친 뒤.
//   node 그림검사_자가시험.mjs        종료 0 = 심은 것을 모두 잡음 · 1 = 놓친 것(또는 깨끗한 판에도 있는 것)이 있음 · 2 = 심을 자리를 못 찾음(지금 판 글이 바뀜)
// 심는 것은 아래 PLANTS 표 한 곳이다. 지금 판의 정의가 바뀌어 심을 글이 없으면 멈추므로, 그때는 표의 「찾을 글」을 지금 판에 맞춘다.
// 단계표로만 찍는 구간도 심는다: 사본에서 wv-07.mjs(ROLE을 혼자 부르는 구간)를 지우고 같은 그림을 띄우는 단계표 구간(TABLE)을 --단계표로 준다 — 표 쓰임을 읽지 못하면
// ROLE이 죽은 정의가 되어(죽은 정의는 모양 검사를 건너뛴다) ROLE에 심은 결함을 놓치고, 「없어야」 줄(ROLE 죽은 정의)이 걸린다. 표에 주소만 적고 그리지 않는 DEADFIG는 죽은 정의로 남아야 한다.
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const DOGU = path.dirname(fileURLToPath(import.meta.url));   // 촬영도구
const REAL = path.resolve(DOGU, '..'), WORK = path.resolve(DOGU, JSON.parse(fs.readFileSync(path.join(DOGU, 'config.json'), 'utf8')).work);
const ROOT = path.join(WORK, '그림검사', '자가시험', '뿌리');
const nl = '\\n';   // 정의 글 안의 줄바꿈(소스에 적힌 두 글자 \n)

// [파일(vscode/ 기준), 찾을 글, 바꿀 글, {편, 갈래, 정의, 말에 든 글}] — 갈래마다 하나 이상
const PLANTS = [
 ['촬영도구/segs/wv-common.mjs', "{id: 's2', kind: 'box', at: [690, 430, 380, 130]", "{id: 's2', kind: 'box', at: [690, 430, 420, 130]", {편: 'wv', 갈래: '무리 크기', 정의: 'STEPS', 말: 's2 폭 +40px(기준 380)'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 's3', kind: 'box', at: [1190, 430, 380, 130]", "{id: 's3', kind: 'box', at: [1190, 442, 380, 130]", {편: 'wv', 갈래: '무리 크기', 정의: 'STEPS', 말: 's3 줄 맞춤(위끝) +12px'}],
 ['촬영도구/segs/wv-common.mjs', `text: '맨땅에서${nl}직접 세우기'}`, `text: '맨땅에서${nl}직접 세우기', size: 0.8}`, {편: 'wv', 갈래: '무리 글자 크기', 정의: 'INTRO', 말: 'make 굵기'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 'a2', kind: 'box', at: [1080, 470, 160, 90], text: 'AI'}", `{id: 'a2', kind: 'box', at: [1080, 470, 160, 90], text: '${nl}AI'}`, {편: 'wv', 갈래: '칸 글이 가운데가 아님', 정의: 'ROLE', 말: 'a2 글 가운데'}],   // 앞에 빈 줄이 붙은 글은 칸 아래로 처진다
 ['촬영도구/segs/wv-common.mjs', "{id: 'h2', kind: 'box', at: [1080, 310, 160, 90], text: '사람'}", "{id: 'h2', kind: 'box', at: [1080, 310, 160, 90], text: '사람 · 기획자 · 결정'}", {편: 'wv', 갈래: '뜻밖 줄바꿈', 정의: 'ROLE', 말: 'h2 칸 160×90'}],
 ['촬영도구/segs/wv-common.mjs', "text: '물으면 답이 나오는 지식'", `text: '물으면 답이 나오는 ·${nl}지식'`, {편: 'wv', 갈래: '줄 끝 가운뎃점', 정의: 'SITUATION', 말: 'know의 줄'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 'L1t', kind: 'text', at: [425, 736]", "{id: 'L1t', kind: 'text', at: [380, 736]", {편: 'wv', 갈래: '따로 붙인 글 치우침', 정의: 'LAYERS', 말: 'L1t'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 'k1', kind: 'text', at: [487, 320]", "{id: 'k1', kind: 'text', at: [487, 384]", {편: 'wv', 갈래: '글이 칸 테두리에 걸침', 정의: 'ROLE', 말: 'k1'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 'name', kind: 'text', at: [844, 360]", "{id: 'name', kind: 'text', at: [800, 360]", {편: 'wv', 갈래: '이름표 맞춤', 정의: 'BLACKBOX', 말: 'name'}],
 ['촬영도구/segs/wv-common.mjs', "알고 싶어', size: 0.8}", "알고 싶어', size: 0.5}", {편: 'wv', 갈래: '글자 너무 작음', 정의: 'INSTEAD', 말: 'R1'}],
 ['촬영도구/segs/wv-common.mjs', "'data — 받은 자료(읽기만)'", "'data ≒ 받은 자료(읽기만)'", {편: 'wv', 갈래: '헷갈리는 기호', 정의: '글상자', 말: '「≒」'}],
 ['촬영도구/segs/wv-common.mjs', "route: 'under', drop: 40}", "route: 'under', drop: 16}", {편: 'wv', 갈래: '굽은 화살표 얕음', 정의: 'ROLE', 말: 'ah drop 16'}],
 ['촬영도구/segs/wv-common.mjs', "export const STEPS = {id: '세 걸음', board: [140, 330, 1480, 420]", "export const STEPS = {id: '세 걸음', board: [140, 330, 1480, 620]", {편: 'wv', 갈래: '판 빈자리', 정의: 'STEPS', 말: '여백 위'}],
 ['촬영도구/segs/wv-common.mjs', "export const BLACKBOX = {id: '블랙박스', board: [420, 300, 900, 380]", "export const BLACKBOX = {id: '블랙박스', board: [470, 300, 850, 380]", {편: 'wv', 갈래: '판 밖으로 나감', 정의: 'BLACKBOX', 말: '왼'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 'L2', kind: 'box', at: [330, 540, 560, 110]", "{id: 'L2', kind: 'box', at: [330, 580, 560, 110]", {편: 'wv', 갈래: '고리가 옆 칸을 가로지름', 정의: 'LAYERS', 말: 'L1에 친 고리'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 'r2', kind: 'text', at: [200, 736]", "{id: 'r2', kind: 'text', at: [400, 600]", {편: 'wv', 갈래: '글이 칸 글과 겹침', 정의: 'LAYERS', 말: 'r2'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 'go', kind: 'arrow', from: 'past', to: 'make'},", "{id: 'go', kind: 'arrow', from: 'past', to: 'make'},\n {id: 'zz', kind: 'text', at: [500, 650], text: '안 쓰는 글'}, {id: 'off', kind: 'box', at: [1850, 1000, 200, 100], text: '밖'},", {편: 'wv', 갈래: '죽은 칸', 정의: 'INTRO', 말: 'zz'}],
 [null, null, null, {편: 'wv', 갈래: '그리지 못함', 정의: 'INTRO', 말: 'off'}],   // 바로 위에서 함께 심음(화면 밖 칸)
 [null, null, null, {편: 'wv', 갈래: '칸 글 넘침', 정의: 'ROLE', 말: 'h2 「사람 · 기획자 · 결정」'}],   // 「뜻밖 줄바꿈」의 h2가 석 줄로 칸 높이를 넘는다
 ['촬영도구/segs/wv-common.mjs', "vibe: {lines: ['바이브 코딩", "vibe: {title: '바이브 코딩', lines: ['바이브 코딩", {편: 'wv', 갈래: '글상자 머리 줄', 정의: '글상자', 말: '(있음 6 · 없음 2)'}],
 ['촬영도구/segs/wv-common.mjs', "export const INSTEAD_LEFT", "export const DEADFIG = {id: '안 쓰는 그림', board: [100, 100, 400, 300], items: [{id: 'q1', kind: 'box', at: [150, 150, 200, 100], text: '없음'}]};\nexport const INSTEAD_LEFT", {편: 'wv', 갈래: '죽은 정의', 정의: 'DEADFIG', 말: '안 쓰는 그림'}],
 ['촬영도구/segs/wv-common.mjs', " vibe: {", " zz: {lines: ['안 띄움'], at: [470, 300]},\n vibe: {", {편: 'wv', 갈래: '죽은 글상자', 정의: 'NOTE.zz', 말: 'NOTE.zz'}],
 ['촬영도구/segs/wv-common.mjs', "'모르는 것은 먼저 물어봐 줘'], at: [470, 300]}", "'모르는 것은 먼저 물어봐 줘'], at: [520, 300]}", {편: 'wv', 갈래: '글상자 자리', 정의: '글상자', 말: 'NOTE.tail'}],
 ['촬영도구/segs/wv-common.mjs', "'번호가 여럿인 부품'], at: [470, 300]}", "'번호가 여럿인 부품'], at: [440, 690]}", {편: 'wv', 갈래: '나란한 판 어긋남', 정의: 'MINI', 말: 'NOTE.todo2'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 'g1', kind: 'box', at: [68, 730, 100, 50]", "{id: 'g1', kind: 'box', at: [68, 730, 100, 60]", {편: '편 사이', 갈래: '같은 이름 그림 다름', 정의: '길잡이', 말: 'wv MINI 높이 +10'}],
 ['촬영도구/segs/wv-common.mjs', "{id: 'g2', kind: 'box', at: [186, 730, 100, 50]", "{id: 'g2', kind: 'box', at: [186, 730, 100, 60]", null],
 ['촬영도구/segs/wv-common.mjs', "{id: 'g3', kind: 'box', at: [304, 730, 100, 50]", "{id: 'g3', kind: 'box', at: [304, 730, 100, 60]", null],
 ['촬영도구/segs/wv-01.mjs', "await steps.ring('s1');", "await steps.ring('s1'); await c.emph({pen: 's2'}, {shape: 'box'});", {편: 'wv', 갈래: '칸 글자만 두름', 정의: 'STEPS', 말: "pen: 's2'"}],
 ['촬영도구/segs/wv-01.mjs', "  await layers.hide();\n", "", {편: 'wv', 갈래: '펜 그림 둘이 겹쳐 뜸', 정의: 'SITUATION', 말: '「층 셋」을 걷기 전에'}],
 ['촬영도구/segs/wv-99.mjs', null, "// 큐 파일에 없는 구간 파일(자가시험이 심음)\nexport default async () => ({segment: 'wv-99'});\n", {편: 'wv', 갈래: '안 쓰는 구간 파일', 정의: '구간', 말: 'wv-99.mjs'}],
 ['촬영도구/segs/wv-07.mjs', null, null, {편: 'wv', 갈래: '죽은 정의', 정의: 'ROLE', 말: '', 없어야: true}],   // 지움 — ROLE은 아래 단계표 구간이 띄운다
 ['촬영도구/segs/wo-common.mjs', "'센서 = 초인종'], at: [700, 700]}", "'센서 = 초인종'], at: [300, 700]}", {편: 'wo', 갈래: '글상자와 판 겹침', 정의: 'GUIDE_VS', 말: 'NOTE.seat'}],
 ['촬영도구/segs/wg-common.mjs', "export const THREE = {id: '오늘 할 일 세 칸', board: [450, 250, 880, 270]", "export const THREE = {id: '오늘 할 일 세 칸', board: [450, 250, 880, 231]", {편: 'wg', 갈래: '판 끝에 붙음', 정의: 'THREE', 말: '아래 끝에서'}],
];
const TABLE = ['# 그림검사 자가시험 — 표로만 찍는 구간', '', '- 랩: wv', '', '### 그림 역할', '- 정의: wv-common.mjs#ROLE', '', '### 그림 안씀', '- 정의: wv-common.mjs#DEADFIG', '',
 '### 구간 wv-07', '', '| # | 가이드 | 큐 | 구절 | 단계 | 대상 | 모양 |', '|---|---|---|---|---|---|---|',
 '| 1 |  |  |  | 그림 띄우기 | 역할 |  |', '| 2 |  |  |  | 짚기 | 그림 칸 a2 | 띠 |', '| 3 |  |  |  | 그림 걷기 | 역할 |  |', '| 4 |  |  |  | 구간 끝 |  |  |', ''].join('\n');

// ── 사본 뜨기(지금 판은 읽기만) ──
fs.rmSync(ROOT, {recursive: true, force: true});
const copy = rel => { fs.mkdirSync(path.dirname(path.join(ROOT, rel)), {recursive: true}); fs.copyFileSync(path.join(REAL, rel), path.join(ROOT, rel)); };
for (const f of fs.readdirSync(path.join(REAL, '촬영도구'))) if (f.endsWith('.mjs') || f === 'config.json') copy('촬영도구/' + f);
for (const f of fs.readdirSync(path.join(REAL, '촬영도구/segs'))) if (/^(wv|wo|wg)-.*\.mjs$|^lab-common\.mjs$/.test(f)) copy('촬영도구/segs/' + f);
for (const f of fs.readdirSync(REAL)) if (f.endsWith('_큐.json')) copy(f);
for (const [rel, from, to] of PLANTS) {
 if (!rel) continue;
 const f = path.join(ROOT, rel);
 if (from == null && to == null) { fs.rmSync(f); continue; }
 if (from == null) { fs.writeFileSync(f, to); continue; }
 const s = fs.readFileSync(f, 'utf8'), n = s.split(from).length - 1;
 if (n !== 1) { console.error(`심을 자리를 못 찾음: ${rel}에 「${from}」이 ${n}번 — 지금 판 글이 바뀌었으면 PLANTS 표를 맞춘다`); process.exit(2); }
 fs.writeFileSync(f, s.replace(from, to));
}
fs.mkdirSync(path.join(ROOT, '합성', '표시험'), {recursive: true});
fs.writeFileSync(path.join(ROOT, '합성', '표시험', '단계표.md'), TABLE);

// ── 두 번 돌리기: 깨끗한 지금 판 · 심은 사본 ──
const run = (이름, args) => {
 const r = spawnSync(process.execPath, [path.join(DOGU, '그림검사.mjs'), ...args, '--이름', 이름, '--출력', path.join(WORK, '그림검사', 이름), '--그림판', '없음'], {cwd: DOGU, encoding: 'utf8', maxBuffer: 64 << 20});
 if (r.status === 2 || r.status == null) { console.error(`${이름}: 그림검사가 돌지 못함(종료 ${r.status})\n${r.stderr}${r.stdout.slice(-2000)}`); process.exit(2); }
 return JSON.parse(fs.readFileSync(path.join(WORK, '그림검사', 이름, '그림검사.json'), 'utf8')).결과;
};
const 깨끗 = run('자가시험_깨끗', ['wv', 'wo', 'wg']);
const 심음 = run('자가시험_심음', ['wv@' + ROOT, 'wo@' + ROOT, 'wg@' + ROOT, '--단계표', 'wv=' + path.join(ROOT, '합성', '표시험', '단계표.md')]);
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
const 모든갈래 = new Set(심음.map(r => r.갈래));
const 안심은 = [...모든갈래].filter(g => !갈래들.has(g));
console.log(`\n심은 갈래 ${갈래들.size} · 심은 사본에서 나온 갈래 ${모든갈래.size}` + (안심은.length ? ` — 심지 않았는데 나온 갈래(지금 판 실물에서 나온 것): ${안심은.join(' · ')}` : ' — 나온 갈래는 모두 심은 갈래'));
console.log(bad ? `놓침 ${bad}` : '자가시험 통과 — 심은 결함을 모두 잡고, 깨끗한 판에는 같은 것이 없다');
process.exit(bad ? 1 : 0);
