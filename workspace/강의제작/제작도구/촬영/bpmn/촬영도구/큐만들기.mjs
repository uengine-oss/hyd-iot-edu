// 확정 대본과 편 파일(../<편>.mjs)에서 녹화기가 읽는 큐 파일 ../<편>_큐.json을 만든다. 손으로 고치지 않는다 — 대본이나 편 파일을 고치고 다시 돌린다.
//   node 큐만들기.mjs <편> [--확인]      --확인은 rec.sh가 부를 때 말수를 줄인다
// 대본 표의 한 줄(| 큐 | 발화 | 조작 |)이 큐 하나이고 글은 발화 칸 그대로다. 「## 절」 하나가 구간 하나다(편 파일의 함께 = { 3: 2 }는 3절을 2절과 한 번에 찍는다).
// 한 절 안에서 페이지가 바뀌면(포털 → bpmn.io → 포털) 나눔 = { nd0502: 51, nd0504: 52 }로 그 큐부터 구간을 가른다 — 갈린 구간마다 준비에서 페이지를 열고 g.층.끝화면(앞 구간)으로 덮어 잇는다. 절이 바뀌면 다시 절 번호다.
// 쉼: 큐 사이 1.3초 · 구간 사이 2.3초. 편 파일의 쉼 = { 큐 id: '결과 뒤' | '잇기' }로 그 큐 뒤의 쉼을 바꾼다(2.0 · 0.6초 — 「영상」 「말 사이 쉼」).
// 멈춘다: 대본의 큐에 조작이 없을 때(말만 하는 큐는 null로 적는다), 대본에 없는 큐가 편 파일에 있을 때, 같은 큐가 두 번 나올 때, 때('…') 구절이 발화에 없거나 두 번 나올 때.
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const 여기 = path.dirname(fileURLToPath(import.meta.url)), [, , 이름, 옵] = process.argv; if (!이름) { console.log('사용: node 큐만들기.mjs <편>'); process.exit(2); }
const 쉼표 = { 큐: 1.3, 구간: 2.3, '결과 뒤': 2.0, 잇기: 0.6 };
const 편 = await import(pathToFileURL(path.join(여기, '..', 이름 + '.mjs')).href), 대본길 = path.resolve(여기, '../../../../산출물/통합반/실습', 편.대본);
const 글 = fs.readFileSync(대본길, 'utf8').replace(/\r/g, '').split('# 촬영 본문 끝')[0], 줄 = []; let 절 = 0, 절이름 = '';
for (const l of 글.split('\n')) { const h = /^## (\d+)\. (.+)$/.exec(l); if (h) { 절 = +h[1]; 절이름 = h[2]; continue; } const m = /^\| *([a-z]{2}\d{4}) *\| (.+) \| (.*) \|$/.exec(l); if (m) 줄.push({ id: m[1], 글: m[2].trim(), 조작: m[3].trim(), 절, 절이름 }); }
const 탈 = [], 있는 = new Set(); for (const z of 줄) { if (있는.has(z.id)) 탈.push(`${z.id}: 두 번 나온다`); 있는.add(z.id); if (!(z.id in 편.큐)) 탈.push(`${z.id}: 편 파일에 조작이 없다`); }
for (const k of Object.keys(편.큐)) if (!있는.has(k)) 탈.push(`${k}: 대본에 없는 큐`); for (const k of Object.keys(편.쉼 || {})) if (!있는.has(k)) 탈.push(`${k}: 쉼 표에만 있는 큐`); for (const [k, n] of Object.entries(편.나눔 || {})) { if (!있는.has(k)) 탈.push(`${k}: 나눔 표에만 있는 큐`); if (줄.some(z => (편.함께?.[z.절] ?? z.절) === n)) 탈.push(`나눔 ${k}: 구간 번호 ${n}이 절 번호와 겹친다`); }
let 앞절 = null, 쉴 = 쉼표.구간, 나눈 = null; const cues = 줄.map(z => {
  if (앞절 !== z.절) 나눈 = null; 나눈 = 편.나눔?.[z.id] ?? 나눈; const 구간 = 나눈 ?? 편.함께?.[z.절] ?? z.절, fn = 편.큐[z.id], 코드 = fn ? fn.toString() : null;
  for (const m of (코드 || '').matchAll(/때\((['"`])(.+?)\1\)/g)) { const n = z.글.split(m[2]).length - 1; if (n !== 1) 탈.push(`${z.id}: 구절 「${m[2]}」이 발화에 ${n}번`); }
  const gap = 앞절 !== null && 앞절 !== z.절 ? 쉼표.구간 : 쉴; 앞절 = z.절; 쉴 = 쉼표[편.쉼?.[z.id] || '큐'];
  return { id: z.id, segment: 구간, section: `${z.절}. ${z.절이름}`, text: z.글, gap, 조작: z.조작, ops: 코드 ? [['코드', 코드]] : [] }; });
if (탈.length) { console.log('멈춤\n' + 탈.join('\n')); process.exit(1); }
const 나갈 = path.join(여기, '..', 이름 + '_큐.json'), 새 = JSON.stringify({ voice_id: '1PdAOcPlPTz12RwMyFVp', model_id: 'eleven_v4', read_as: 편.읽는소리 || {}, 편: 이름, note: `${편.대본}에서 bpmn/촬영도구/큐만들기.mjs로 만든다 — 손으로 고치지 않는다.`, cues }, null, 1) + '\n';
if (!fs.existsSync(나갈) || fs.readFileSync(나갈, 'utf8') !== 새) fs.writeFileSync(나갈, 새);
if (옵 !== '--확인') { const 구간들 = [...new Set(cues.map(c => c.segment))]; console.log(path.basename(나갈), cues.length + '큐', '구간', 구간들.join(' '), '말', cues.reduce((s, c) => s + c.text.length, 0) + '자', '조작 없는 큐', cues.filter(c => !c.ops.length).length); }
