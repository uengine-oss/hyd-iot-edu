// 편 파일의 때('구절')가 그 큐의 말에 꼭 한 번, 차례대로 나오는지 본다(브라우저 없이) — 대본을 고친 뒤 리허설 전에 돌린다. 쓰는 법: node 구절검사.mjs [편 …](없으면 모두)
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const 밑 = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), 편들 = process.argv.slice(2).length ? process.argv.slice(2) : fs.readdirSync(밑).filter(f => /^통합_.*\.mjs$/.test(f)).map(f => f.slice(0, -4)); let 나쁨 = 0;
for (const 이름 of 편들) {
  const 편 = await import(pathToFileURL(path.join(밑, 이름 + '.mjs')).href), 큐들 = JSON.parse(fs.readFileSync(path.join(밑, 이름 + '_큐.json'), 'utf8')).cues; let 수 = 0;
  for (const q of 큐들) { const fn = 편.큐[q.id]; if (!fn) continue; let 앞 = -1;
    for (const [, 글] of fn.toString().matchAll(/(?<![\w가-힣])때\('((?:[^'\\]|\\.)*)'\)/g)) { 수++; const 구 = 글.replace(/\\'/g, "'"), i = q.text.indexOf(구); const 흠 = i < 0 ? '말에 없다' : q.text.indexOf(구, i + 1) >= 0 ? '두 번 나온다' : i <= 앞 ? '차례가 거꾸로다' : ''; if (흠) { 나쁨++; console.log(`${이름} ${q.id} 「${구}」 ${흠}`); } else 앞 = i; } }
  console.log(이름, '구절', 수); }
console.log(나쁨 ? `걸린 곳 ${나쁨}` : '걸린 곳 없음'); process.exit(나쁨 ? 1 : 0);
