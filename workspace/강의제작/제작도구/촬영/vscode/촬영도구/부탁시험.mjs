// 부탁 시험 — 녹화 전에, 고치거나 더한 부탁을 유료 시험 계정의 시험 대화(대화복사.py가 녹화 대화에서 그 지점까지 옮긴 대화)에 보내
//   Codex가 다음 단계로 이어 갈 답을 내는지 본다(영상_실습 길 13). 화면은 없다 — 학생 역 턴 도구 실습시작/reference/rehearsal_turn.sh로 보내고,
//   부탁마다 시험 폴더에서 Codex가 바꾼 파일과 그 뒤 학생이 칠 명령의 결과를 표 하나로 모은다. 녹화(run.sh rec)가 아니다.
// 쓰는 법(Git Bash, 이 폴더에서). 환경 변수 CODEX_BIN · CODEX_MODEL · CODEX_REASONING은 rehearsal_turn.sh와 같고(모델 · 추론은 녹화와 같게 — 코딩랩 길 6), 계정은 대화복사.json이 정한다.
//   node 부탁시험.mjs 차례 <시험 폴더> <단계표> [<부탁 번호> …] [--마른]
//      <시험 폴더>는 대화복사.py가 <시험 이름>/<원래 폴더 이름>에 만든 랩 폴더(옆에 대화복사.json). 표의 부탁(「부탁 <번호> (끝)」 줄 — 표 차례)을 하나씩 그 대화에 보내고, 부탁마다 그 부탁 뒤 · 다음 부탁 앞의
//      「명령 「…」」 줄을 시험 폴더에서 친다. 번호를 주면 그 부탁만 준 차례대로 보낸다. 부탁 글은 표 머리 「- 부탁 글:」이 가리키는 글이다(단계실행.mjs 부탁글 — 녹화가 읽는 글과 같다).
//   node 부탁시험.mjs 갈래 <대화> <지점> <계정> <시험 이름 머리> <부탁 글 파일 …> --폴더 <랩 폴더> [--덮기 <폴더> …] [--명령 「칠 글」 …] [--마른]
//      같은 지점에서 부탁 글 파일(.txt — 글 하나)마다 대화복사.py로 따로 옮겨(시험 이름 <머리>-<파일 이름>) 그 갈래의 글 하나를 보내고 --명령을 친다.
//      한 갈래가 멈춰도 다른 갈래는 돈다(갈래끼리 견주는 시험이다). <대화> · <지점> · <계정> · --폴더 · --덮기는 대화복사.py와 같다.
//   node 부탁시험.mjs --자가시험
//      흉내 Codex(rehearsal_turn.sh가 부르는 꼴만 받는 bash 파일)와 흉내 계정 · 흉내 기록으로 두 길과 멈추는 때를 저장소 밖 임시 자리에서 돌린다(진짜 Codex를 부르지 않는다).
// 결과: 차례는 <시험 이름>/부탁시험/<시각>/결과.md, 갈래는 <머리>-결과-<시각>.md — 부탁 · 보낸 글 머리 · 답 요지 · Codex가 바꾼 파일 · 명령 결과 · 판정 한 줄씩과 턴 기록 자리(luna_log/turnNN.*).
// 판정은 사람이 읽을 자리를 고르는 기계 판정이다 — 「이 답으로 다음 단계를 할 수 있나」(영상_실습 V-13)는 사람이 답과 바뀐 파일을 읽고 정한다.
//   이어 감 = 턴이 끝났고 명령이 모두 0으로 끝남 · 볼 곳 = Codex가 바꾼 파일 없이 답이 물음으로 끝남(되물음인지 읽는다) ·
//   멈춤 = 턴 실패(rehearsal_turn.sh가 0이 아님 — 모델 · 추론 · 대화 id 불일치 포함) 또는 명령이 0이 아님. 차례에서 멈춤이면 그 뒤 부탁은 보내지 않는다(막힌 판 위의 답은 쓸 데가 없고 한도만 쓴다).
// 명령은 「python …」 꼴만 친다(이 PC의 .venv314 파이썬으로 — 랩은 표준 라이브러리만 쓴다). 결과 화면이 사용자 화면에 뜨지 않게 BROWSER를 아무것도 안 하는 프로그램으로 둔다(rehearsal_turn.sh와 같다).
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {표읽기, 부탁글, 단계} from './단계실행.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url)).replace(/\\/g, '/');
const ROOT = path.resolve(HERE, '../../../../../..').replace(/\\/g, '/');
const TURN = ROOT + '/workspace/강의제작/제작도구/실습시작/reference/rehearsal_turn.sh';
const PY = ROOT + '/.venv314/Scripts/python.exe';
const COPY = HERE + '/대화복사.py';
const NOOP_BROWSER = 'C:\\Program Files\\Git\\usr\\bin\\true.exe';
const SKIP = new Set(['luna_log', '__pycache__', '.lab_connection.json', '랩_연결.json']);

class 멈춤 extends Error {}
const stop = msg => { throw new 멈춤('[부탁시험] ' + msg); };
const head = (s, n = 70) => String(s ?? '').replace(/\s+/g, ' ').trim().slice(0, n);
const stamp = () => { const d = new Date(), z = n => String(n).padStart(2, '0'); return `${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}-${z(d.getHours())}${z(d.getMinutes())}${z(d.getSeconds())}`; };   // 이 PC 시각

// 폴더의 파일 지문(상대 경로 → sha1). 턴 기록 · 캐시 · 랩 DB 연결 파일은 뺀다
function 지문(dir) {
 const out = new Map();
 const walk = d => { for (const e of fs.readdirSync(d, {withFileTypes: true})) { if (SKIP.has(e.name)) continue; const p = d + '/' + e.name; if (e.isDirectory()) walk(p); else out.set(path.relative(dir, p).replace(/\\/g, '/'), crypto.createHash('sha1').update(fs.readFileSync(p)).digest('hex')); } };
 walk(dir);
 return out;
}
const 바뀜 = (a, b) => [...[...b.keys()].filter(k => !a.has(k)).map(k => '+' + k), ...[...b.keys()].filter(k => a.has(k) && a.get(k) !== b.get(k)).map(k => '~' + k), ...[...a.keys()].filter(k => !b.has(k)).map(k => '-' + k)];

// 표 → [{no, text, cmds: [명령 글 …], line}] (표 차례 — 보내는 자리는 그 부탁의 (끝) 줄, 명령은 그 뒤 다음 부탁의 (끝) 줄 앞까지)
export function 표부탁(file) {
 const t = 표읽기(file), asks = 부탁글(t);
 if (!asks) stop(file + ': 표 머리에 「- 부탁 글:」이 없다 — 보낼 글을 찾을 수 없다');
 const out = [];
 for (const s of t.segs.values()) for (const r of s.rows) {
  if (r.kind === '부탁') { const a = 단계['부탁'](r.target); if (a.upto !== null) continue; if (asks[a.ask] == null) stop(path.basename(file) + ':' + r.no + ': 부탁 글에 「' + a.ask + '」이 없다'); out.push({no: a.ask, text: asks[a.ask], cmds: [], line: r.no}); }
  else if (r.kind === '명령' && out.length) out.at(-1).cmds.push(단계['명령'](r.target).text);
 }
 if (!out.length) stop(file + ': 표에 「부탁 <번호> (끝)」 줄이 없다');
 return out;
}

function 명령(lab, text) {
 const w = text.match(/"[^"]*"|\S+/g).map(x => x.replace(/^"|"$/g, ''));
 if (!['python', 'py'].includes(w[0])) stop('명령은 「python …」 꼴만 친다: ' + text);
 const r = spawnSync(PY, w.slice(1), {cwd: lab, encoding: 'utf8', env: {...process.env, BROWSER: NOOP_BROWSER}, timeout: 600000});
 const outText = ((r.stdout || '') + (r.stderr || '')).trim();
 return {text, code: r.status ?? -1, last: head(outText.split('\n').filter(Boolean).at(-1) ?? (r.error ? String(r.error) : ''), 110)};
}

function 환경(home, dry) {
 const need = ['CODEX_BIN', 'CODEX_MODEL', 'CODEX_REASONING'].filter(k => !process.env[k]);
 if (need.length && !dry) stop('환경 변수가 없다: ' + need.join(' · ') + ' — 모델 · 추론은 녹화와 같게(코딩랩 길 6, vscode 촬영준비 「자료」의 Codex 모델) 적어 부른다');
 return {...process.env, CODEX_HOME: home};
}

// 부탁 하나: 글 파일을 쓰고 rehearsal_turn.sh로 그 대화에 보낸 뒤, 바뀐 파일 · 명령 결과 · 판정을 돌려준다
function 보내기({lab, id, home, no, text, cmds, dir}) {
 const promptFile = dir + '/' + no + '.txt';
 fs.writeFileSync(promptFile, text + '\n', 'utf8');
 const before = 지문(lab), logdir = path.dirname(lab) + '/luna_log';
 const r = spawnSync('bash', [TURN, lab, promptFile, id], {encoding: 'utf8', env: 환경(home, false), timeout: 1700000});
 const turns = fs.existsSync(logdir) ? fs.readdirSync(logdir).filter(f => /^turn\d+\.log$/.test(f)).sort() : [];
 const log = turns.length ? logdir + '/' + turns.at(-1) : null;
 const answer = (log && fs.existsSync(log.replace(/\.log$/, '.last.txt'))) ? fs.readFileSync(log.replace(/\.log$/, '.last.txt'), 'utf8') : '';
 const changed = 바뀜(before, 지문(lab));
 const row = {no, sent: head(text), answer: head(answer, 90), changed, log, cmds: [], verdict: ''};
 if (r.status !== 0) { row.verdict = '멈춤 — 턴 실패: ' + head((r.stderr || r.stdout || String(r.error ?? '')).trim().split('\n').at(-1), 120); return row; }
 for (const c of cmds) { const x = 명령(lab, c); row.cmds.push(x); if (x.code !== 0) { row.verdict = '멈춤 — 명령 실패: ' + c + ' → ' + x.last; return row; } }
 row.verdict = !changed.length && /[?？]\s*$/.test(answer.trim()) ? '볼 곳 — Codex가 바꾼 파일 없이 물음으로 끝남(되물음인지 읽는다)' : '이어 감';
 return row;
}

function 표로(title, rows, extra) {
 const esc = s => String(s).replace(/\|/g, '\\|');
 const lines = ['# ' + title, '', ...extra, '', '| 부탁 | 보낸 글 머리 | 답 요지 | Codex가 바꾼 파일 | 명령 결과 | 판정 |', '|---|---|---|---|---|---|'];
 for (const r of rows) lines.push('| ' + [r.no, r.sent, r.answer, r.changed.join(' ') || '없음', r.cmds.map(c => c.text + ' → ' + c.code + (c.code ? ' ' + c.last : '')).join('<br>') || '—', r.verdict].map(esc).join(' | ') + ' |');
 lines.push('', '턴 기록: ' + rows.map(r => r.no + ' ' + (r.log ?? '없음')).join(' · '));
 return lines.join('\n') + '\n';
}

function 복사정보(test) {
 const f = path.dirname(test) + '/대화복사.json';
 if (!fs.existsSync(f)) stop(test + ': 옆에 대화복사.json이 없다 — 시험 대화는 대화복사.py로 만든다');
 const c = JSON.parse(fs.readFileSync(f, 'utf8'));
 if (path.resolve(c['폴더']) !== path.resolve(test)) stop(f + ': 폴더가 ' + c['폴더'] + ' — 준 시험 폴더(' + test + ')가 아니다');
 return c;
}

export function 차례(test, table, pick = [], dry = false) {
 test = path.resolve(test).replace(/\\/g, '/');
 if (!fs.existsSync(test)) stop('시험 폴더가 없다: ' + test);
 const c = 복사정보(test);
 let asks = 표부탁(table);
 if (pick.length) { const by = new Map(asks.map(a => [a.no, a])); asks = pick.map(n => by.get(n) ?? stop('표에 부탁 ' + n + '이 없다 — 있는 부탁: ' + [...by.keys()].join(' · '))); }
 console.log(`시험 대화 ${c.id}(${c['계정']}, 원래 대화의 ${c['지점']}째 답까지) · 시험 폴더 ${test}`);
 for (const a of asks) console.log(`  부탁 ${a.no}(${a.text.length}자) 「${head(a.text, 60)}」 → 명령 ${a.cmds.length ? a.cmds.map(x => '「' + x + '」').join(' ') : '없음'}`);
 if (dry) { 환경(c['계정'], true); console.log('마른 실행 — 보내지 않았다'); return null; }
 const dir = path.dirname(test) + '/부탁시험/' + stamp();
 fs.mkdirSync(dir, {recursive: true});
 const rows = [];
 for (const a of asks) {
  const row = 보내기({lab: test, id: c.id, home: c['계정'], no: a.no, text: a.text, cmds: a.cmds, dir});
  rows.push(row);
  console.log(`  ${a.no}: ${row.verdict} · 바뀐 파일 ${row.changed.join(' ') || '없음'} · 답 「${row.answer}」`);
  if (row.verdict.startsWith('멈춤')) { const left = asks.slice(asks.indexOf(a) + 1).map(x => x.no); if (left.length) console.log('  보내지 않은 부탁: ' + left.join(' · ')); break; }
 }
 const md = 표로('부탁 시험 — 차례', rows, [`- 시험 대화: ${c.id} · 계정 ${c['계정']} · 원래 ${c['원래']}의 ${c['지점']}째 답까지`, `- 시험 폴더: ${test}`, `- 단계표: ${path.resolve(table)}`, `- 모델 ${process.env.CODEX_MODEL} · 추론 ${process.env.CODEX_REASONING}`]);
 fs.writeFileSync(dir + '/결과.md', md, 'utf8');
 console.log('결과: ' + dir + '/결과.md');
 return rows;
}

export function 갈래(src, point, home, headDir, files, {lab, covers = [], cmds = [], dry = false, practice = null}) {
 if (!lab) stop('--폴더(시험 폴더에 복사할 랩 폴더)가 없다');
 const variants = files.map(f => { if (!fs.existsSync(f)) stop('부탁 글 파일이 없다: ' + f); const text = fs.readFileSync(f, 'utf8').trim(); if (!text) stop('부탁 글 파일이 비었다: ' + f); return {name: path.basename(f).replace(/\.[^.]+$/, ''), text}; });
 const names = variants.map(v => v.name);
 if (new Set(names).size !== names.length) stop('부탁 글 파일 이름이 겹친다: ' + names.join(' · '));
 const rows = [];
 for (const v of variants) {
  const rootDir = path.resolve(headDir + '-' + v.name).replace(/\\/g, '/');
  const args = [COPY, src, String(point), home, rootDir, '--폴더', lab, ...covers.flatMap(c => ['--덮기', c]), ...(dry ? ['--마른'] : []), ...(practice ? ['--연습자리', practice] : [])];
  const r = spawnSync(PY, args, {encoding: 'utf8', env: {...process.env, PYTHONUTF8: '1'}});
  if (r.status !== 0) stop('갈래 ' + v.name + ' 대화 복사가 멈췄다: ' + (r.stderr || r.stdout).trim());
  console.log(`갈래 ${v.name}: ${(r.stdout.match(/^새 대화: .*$/m) ?? [''])[0]}`);
  console.log(`  보낼 글(${v.text.length}자) 「${head(v.text, 60)}」 → 명령 ${cmds.length ? cmds.map(x => '「' + x + '」').join(' ') : '없음'}`);
  if (dry) continue;
  const test = JSON.parse(fs.readFileSync(rootDir + '/대화복사.json', 'utf8'))['폴더'];
  const c = 복사정보(test), dir = rootDir + '/부탁시험/' + stamp();
  fs.mkdirSync(dir, {recursive: true});
  const row = 보내기({lab: test, id: c.id, home: c['계정'], no: v.name, text: v.text, cmds, dir});
  rows.push(row);
  console.log(`  ${row.verdict} · 바뀐 파일 ${row.changed.join(' ') || '없음'} · 답 「${row.answer}」`);
 }
 if (dry) { 환경(home, true); console.log('마른 실행 — 복사도 보내기도 하지 않았다'); return null; }
 const out = path.resolve(headDir + '-결과-' + stamp() + '.md');
 fs.writeFileSync(out, 표로('부탁 시험 — 갈래', rows, [`- 원래 대화: ${src} · ${point}째 답까지 · 시험 계정 ${home}`, `- 갈래: ${names.join(' · ')} (갈래마다 따로 옮긴 대화)`, `- 모델 ${process.env.CODEX_MODEL} · 추론 ${process.env.CODEX_REASONING}`]), 'utf8');
 console.log('결과: ' + out);
 return rows;
}

// ── 자가시험: 흉내 Codex로 두 길과 멈추는 때를 돈다(진짜 Codex를 부르지 않는다) ──
const FAKE = `#!/usr/bin/env bash
# 부탁시험 자가시험의 흉내 Codex — rehearsal_turn.sh가 부르는 꼴(exec … resume <id> --model … -c model_reasoning_effort=… -o <답 파일> <글>)만 받는다
args=("$@"); out=; model=; eff=; sid=
for ((i=0;i<\${#args[@]};i++)); do
  case "\${args[$i]}" in
    -o) out=\${args[$((i+1))]};;
    --model) model=\${args[$((i+1))]};;
    -c) v=\${args[$((i+1))]}; case "$v" in model_reasoning_effort=*) eff=\${v#model_reasoning_effort=}; eff=\${eff//\\"/};; esac;;
    resume) sid=\${args[$((i+1))]};;
  esac
done
prompt=\${args[$((\${#args[@]}-1))]}
[ -n "\${FAKE_WRONG_ID:-}" ] && sid=01a20000-0000-7000-8000-00000000ffff
printf 'OpenAI Codex v0-fake\\n--------\\nworkdir: %s\\nmodel: %s\\nreasoning effort: %s\\nsession id: %s\\n--------\\nuser\\n%s\\n' "$(pwd -W)" "$model" "$eff" "$sid" "$prompt"
if [[ "$prompt" =~ WRITE:([A-Za-z0-9_.]+)=([A-Za-z0-9]+) ]]; then printf '%s\\n' "\${BASH_REMATCH[2]}" > "\${BASH_REMATCH[1]}"; ans="\${BASH_REMATCH[1]} written."; else ans="Which one should I pick?"; fi
printf 'codex\\n%s\\ntokens used\\n1\\n%s\\n' "$ans" "$ans"
printf '%s\\n' "$ans" > "$(cygpath -u "$out")"
`;

function 자가시험() {
 const root = fs.mkdtempSync(path.join(os.tmpdir(), '부탁시험_자가시험_')).replace(/\\/g, '/');
 const fails = [], check = (ok, what, got) => { console.log((ok ? '  통과 · ' : '  실패 · ') + what + (ok || got === undefined ? '' : ' — ' + JSON.stringify(got).slice(0, 300))); if (!ok) fails.push(what); };
 const saved = {...process.env};
 try {
  const prac = root + '/HYD-Practice', srcLab = prac + '/wdp-00000000/lab';
  fs.mkdirSync(srcLab, {recursive: true});
  fs.writeFileSync(srcLab + '/run.py', 'import sys, os\nmiss = [f for f in sys.argv[1:] if not os.path.exists(f)]\nprint("없음: " + " ".join(miss) if miss else "다 있음")\nsys.exit(1 if miss else 0)\n');
  fs.writeFileSync(srcLab + '/.lab_connection.json', '{"id":"x"}');
  const old = '01a20000-0000-7000-8000-000000000001', w = path.resolve(srcLab);
  const rows = [{type: 'session_meta', payload: {id: old, session_id: old, cwd: w}}, {type: 'event_msg', payload: {type: 'task_started'}},
   {type: 'response_item', payload: {type: 'message', role: 'user', content: [{type: 'input_text', text: '첫 부탁'}]}}, {type: 'turn_context', payload: {cwd: w}},
   {type: 'event_msg', payload: {type: 'task_complete', last_agent_message: '첫 답'}}];
  const srcHome = prac + '/_codex_src', dstHome = prac + '/_codex_dst', rollout = srcHome + '/sessions/2026/12/08/rollout-2026-12-08T01-00-00-' + old + '.jsonl';
  fs.mkdirSync(path.dirname(rollout), {recursive: true});
  fs.mkdirSync(dstHome, {recursive: true});
  fs.writeFileSync(dstHome + '/auth.json', '{}');
  fs.mkdirSync(dstHome + '/sessions/2026/12/01', {recursive: true});   // 대화복사.py가 시험 계정의 요금제(plan_type)를 기록에서 읽는다 — 유료여야 한다
  fs.writeFileSync(dstHome + '/sessions/2026/12/01/rollout-2026-12-01T00-00-00-01a20000-0000-7000-8000-0000000000aa.jsonl', JSON.stringify({type: 'event_msg', payload: {type: 'token_count', rate_limits: {plan_type: 'plus'}}}) + '\n');
  fs.writeFileSync(rollout, rows.map(r => JSON.stringify(r)).join('\n') + '\n');
  const before = fs.readFileSync(rollout);
  const fake = root + '/fakecodex';
  fs.writeFileSync(fake, FAKE.replace(/\r/g, ''), {mode: 0o755});
  Object.assign(process.env, {CODEX_BIN: fake, CODEX_MODEL: 'gpt-6-luna', CODEX_REASONING: 'medium'});
  // 부탁 글(대본 꼴 「### 부탁 글」)과 표: ① a.txt를 쓰게 · ② b.txt · ③ 되물음(파일 없음 → 명령 실패) · ④ 보내지 않아야 함
  fs.writeFileSync(root + '/대본.md', '# 흉내 대본\n\n### 부탁 글\n① 첫째 WRITE:a.txt=1 적어 줘\n② 둘째 WRITE:b.txt=2 적어 줘\n③ 셋째는 먼저 물어봐\n④ 넷째 WRITE:d.txt=4 적어 줘\n');
  const T = r => '| ' + r.join(' | ') + ' |';
  const tbl = ['# 흉내 단계표', '', '- 랩: zz', '- 부탁 글: 대본.md', '- 랩 DB: 없음', '', '### 구간 zz-01', T(['#', '가이드', '큐', '구절', '단계', '대상', '모양']), T(['---', '---', '---', '---', '---', '---', '---']),
   T(['1', '', '', '', '부탁', '① (끝)', '']), T(['2', '', '', '', '명령', '「python run.py a.txt」', '']), T(['3', '', '', '', '엔터', '', '']),
   T(['4', '', '', '', '부탁', '② 「둘째」', '']), T(['5', '', '', '', '부탁', '② (끝)', '']), T(['6', '', '', '', '명령', '「python run.py b.txt」', '']), T(['7', '', '', '', '엔터', '', '']),
   T(['8', '', '', '', '부탁', '③ (끝)', '']), T(['9', '', '', '', '명령', '「python run.py c.txt」', '']), T(['10', '', '', '', '부탁', '④ (끝)', ''])];
  fs.writeFileSync(root + '/단계표.md', tbl.join('\n') + '\n');
  const asks = 표부탁(root + '/단계표.md');
  check(asks.map(a => a.no + ':' + a.cmds.join(',')).join(' ') === '①:python run.py a.txt ②:python run.py b.txt ③:python run.py c.txt ④:', '표에서 부탁 차례 · 부탁마다 그 뒤 명령', asks.map(a => [a.no, a.cmds]));
  const copy = (name, extra = []) => spawnSync(PY, [COPY, rollout, '1', dstHome, name, '--폴더', srcLab, '--연습자리', prac, ...extra], {encoding: 'utf8', env: {...process.env, PYTHONUTF8: '1'}});
  // ① 차례: ①② 이어 감, ③ 멈춤(되물음 → 명령 실패), ④는 보내지 않는다
  const A = prac + '/2026-12-08_자가/case-a/lab', ca = copy(path.dirname(A));
  check(ca.status === 0, '대화복사로 시험 대화 만듦', ca.stderr || ca.stdout);
  const r1 = 차례(A, root + '/단계표.md');
  check(r1?.length === 3 && r1[0].verdict === '이어 감' && r1[1].verdict === '이어 감', '①② 이어 감', r1?.map(r => r.verdict));
  check(r1?.[0].changed.join() === '+a.txt' && r1?.[1].changed.join() === '+b.txt', 'Codex가 바꾼 파일', r1?.map(r => r.changed));
  check(r1?.[2].verdict.startsWith('멈춤 — 명령 실패') && r1?.[2].changed.length === 0, '③ 되물음 뒤 명령 실패로 멈춤', r1?.[2]);
  const turns = fs.readdirSync(path.dirname(A) + '/luna_log').filter(f => /^turn\d+\.prompt\.txt$/.test(f)).length;
  check(turns === 3, '멈춘 뒤 ④는 보내지 않음(턴 셋)', turns);
  check(!fs.existsSync(A + '/.lab_connection.json'), '시험 폴더에 랩 DB 연결 파일이 없음');
  check(fs.existsSync(path.dirname(A) + '/luna_log/turn03.before/run.py'), '턴마다 보내기 전 실습 폴더 사본(rehearsal_turn.sh turnNN.before)');
  // ② 대화 id가 다르면 턴 실패로 멈춘다(rehearsal_turn.sh가 실행 머리의 session id를 본다)
  process.env.FAKE_WRONG_ID = '1';
  const r2 = 차례(A, root + '/단계표.md', ['④']);
  delete process.env.FAKE_WRONG_ID;
  check(r2?.length === 1 && r2[0].verdict.startsWith('멈춤 — 턴 실패') && /준 id/.test(r2[0].verdict), '대화 id 불일치는 턴 실패로 멈춤', r2?.[0]?.verdict);
  // ③ 마른 실행은 보내지 않는다
  const n0 = fs.readdirSync(path.dirname(A) + '/luna_log').length;
  차례(A, root + '/단계표.md', [], true);
  check(fs.readdirSync(path.dirname(A) + '/luna_log').length === n0, '마른 실행은 보내지 않음');
  // ④ 갈래: 같은 지점에서 갈래마다 따로 옮긴 대화로 보낸다
  fs.writeFileSync(root + '/v1.txt', '갈래 하나 WRITE:x.txt=1 적어 줘\n');
  fs.writeFileSync(root + '/v2.txt', '갈래 둘은 먼저 물어봐\n');
  const r4 = 갈래(rollout, 1, dstHome, prac + '/2026-12-08_자가/갈래', [root + '/v1.txt', root + '/v2.txt'], {lab: srcLab, cmds: ['python run.py x.txt'], practice: prac});
  check(r4?.length === 2 && r4[0].verdict === '이어 감' && r4[1].verdict.startsWith('멈춤 — 명령 실패'), '갈래 둘 — 하나 이어 감 · 하나 멈춤(다른 갈래는 계속 돈다)', r4?.map(r => r.verdict));
  const ids = ['v1', 'v2'].map(n => JSON.parse(fs.readFileSync(prac + '/2026-12-08_자가/갈래-' + n + '/대화복사.json', 'utf8')).id);
  check(ids[0] !== ids[1] && ids.every(i => i !== old), '갈래마다 새 대화 id', ids);
  check(fs.existsSync(prac + '/2026-12-08_자가/갈래-v1/lab/x.txt') && !fs.existsSync(prac + '/2026-12-08_자가/갈래-v2/lab/x.txt'), '갈래끼리 시험 폴더가 따로');
  check(Buffer.compare(before, fs.readFileSync(rollout)) === 0 && !fs.existsSync(srcLab + '/a.txt') && !fs.existsSync(srcLab + '/x.txt'), '원래 대화 기록과 녹화 폴더는 그대로');
  // ⑤ 깨뜨린 입력: 대화복사.json이 없는 폴더 · 표에 없는 부탁 번호 · 환경 변수 없음
  const bad = (what, fn, why) => { try { fn(); check(false, '깨뜨림 ' + what + ': 멈추지 않음'); } catch (e) { check(e instanceof 멈춤 && e.message.includes(why), '깨뜨림 ' + what, e.message); } };
  bad('대화복사.json 없음', () => 차례(srcLab, root + '/단계표.md', [], true), '대화복사.json이 없다');
  bad('표에 없는 부탁', () => 차례(A, root + '/단계표.md', ['⑨'], true), '표에 부탁 ⑨이 없다');
  delete process.env.CODEX_MODEL;
  bad('모델 환경 변수 없음', () => 차례(A, root + '/단계표.md', ['④']), 'CODEX_MODEL');
 } finally {
  for (const k of Object.keys(process.env)) if (!(k in saved)) delete process.env[k];
  Object.assign(process.env, saved);
  fs.rmSync(root, {recursive: true, force: true});
 }
 if (fails.length) { console.log('부탁시험 자가시험 실패 ' + fails.length + '건: ' + fails.join(' · ')); process.exit(1); }
 console.log('부탁시험 자가시험 통과');
}

// ── 명령줄 ──
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
 const [cmd, ...a] = process.argv.slice(2);
 try {
  if (cmd === '--자가시험') 자가시험();
  else if (cmd === '차례') {
   const dry = a.includes('--마른'), pos = a.filter(x => x !== '--마른');
   if (pos.length < 2) stop('쓰는 법: node 부탁시험.mjs 차례 <시험 폴더> <단계표> [<부탁 번호> …] [--마른]');
   const rows = 차례(pos[0], pos[1], pos.slice(2), dry);
   if (rows?.some(r => r.verdict.startsWith('멈춤'))) process.exitCode = 1;
  } else if (cmd === '갈래') {
   const o = {covers: [], cmds: [], dry: false}, pos = [];
   for (let i = 0; i < a.length; i++) {
    if (a[i] === '--마른') o.dry = true;
    else if (['--폴더', '--덮기', '--명령'].includes(a[i])) { const v = a[++i]; if (v == null) stop(a[i - 1] + ' 뒤에 값이 없다'); if (a[i - 1] === '--폴더') o.lab = v; else if (a[i - 1] === '--덮기') o.covers.push(v); else o.cmds.push(v.replace(/^「|」$/g, '')); }
    else if (a[i].startsWith('--')) stop('모르는 선택: ' + a[i]);
    else pos.push(a[i]);
   }
   if (pos.length < 5 || !/^\d+$/.test(pos[1])) stop('쓰는 법: node 부탁시험.mjs 갈래 <대화> <지점> <계정> <시험 이름 머리> <부탁 글 파일 …> --폴더 <랩 폴더> [--덮기 <폴더> …] [--명령 「칠 글」 …] [--마른]');
   const rows = 갈래(pos[0], Number(pos[1]), pos[2], pos[3], pos.slice(4), o);
   if (rows?.some(r => r.verdict.startsWith('멈춤'))) process.exitCode = 1;
  } else stop('쓰는 법: node 부탁시험.mjs 차례 … | 갈래 … | --자가시험 (머리말)');
 } catch (e) {
  if (e instanceof 멈춤) { console.error(e.message); process.exit(2); }
  throw e;
 }
}
