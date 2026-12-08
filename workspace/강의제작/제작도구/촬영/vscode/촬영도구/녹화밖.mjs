// 녹화 밖 보기 · 손보기 — 녹화하지 않고 녹화 브라우저를 읽거나 손본다(촬영준비 길 6). 부르기는 run.sh가 한다:
//   ./run.sh answer [줄 수]   첫 페이지 Codex 칸의 답 안 요소(문단 p · 제목 h2 · h3 · 굵은 글 strong · 목록 li · 표 table · 코드 칸 code · 인라인 코드 span[class*=inlineMarkdown])를
//                             차례대로 글 머리와 함께 찍는다(기본 끝 60줄). 답 보기 구간의 짚기 대상 「Codex 답 「CSS」 「든 글」」을 고를 때 쓴다. 읽기만 한다.
//   ./run.sh cards [장수 「맨 위 카드 쿼리 줄에 든 글」 …]   둘째 페이지 Neo4j Browser의 결과 카드를 맨 위부터 찍는다. 장수와 글을 주면 맨 위 카드부터 그 장수만큼 카드의
//                             「Remove frame」 단추로 닫는다 — 버린 take가 쌓은 카드를 걷어 앞 구간 끝의 카드 차례로 되돌릴 때 쓴다(Browser 구간은 되살리기를 쓰지 않는다).
//                             닫으려는 카드의 쿼리 줄에 준 글이 하나도 없으면 그 카드에서 멈춘다(앞 구간이 쌓은 카드를 닫지 않게).
import {openPage} from './page.mjs';

const [cmd, ...args] = process.argv.slice(2);
const one = t => (t ?? '').replace(/\s+/g, ' ').trim();

if (cmd === 'answer') {
 const {p, close} = await openPage(0);
 try {
  const n = Number(args[0] || 60);
  let found = false;
  for (const f of p.frames()) {
   if (f === p.mainFrame()) continue;
   const rows = await f.evaluate(() => {
    const sel = 'p, h2, h3, strong, li, table, code, span[class*=inlineMarkdown]';
    return [...document.querySelectorAll(sel)].filter(e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0; }).map(e => {
     const b = e.getBoundingClientRect(), tag = e.matches('span[class*=inlineMarkdown]') ? 'span[class*=inlineMarkdown]' : e.tagName.toLowerCase();
     return tag + '\t@' + Math.round(b.y) + ' 높이 ' + Math.round(b.height) + '\t' + e.textContent.replace(/\s+/g, ' ').trim().slice(0, 90);
    });
   }).catch(() => []);
   if (rows.length) { found = true; console.log(rows.slice(-n).join('\n')); }
  }
  if (!found) throw Error('Codex 칸 웹뷰에서 답 요소를 찾지 못함 — 첫 페이지 오른쪽 칸이 Codex 탭인지 본다 (촬영도구/녹화밖.mjs)');
 } finally { await close(); }
} else if (cmd === 'cards') {
 const {p, close} = await openPage(1);
 try {
  if (!p.url().includes('/browser')) throw Error('둘째 페이지가 Neo4j Browser가 아님: ' + p.url().slice(0, 80) + ' (촬영도구/녹화밖.mjs)');
  const list = () => p.evaluate(() => [...document.querySelectorAll('[data-testid="frame"]')].map(f => (f.querySelector('[data-testid="frame-command"]')?.innerText ?? '').replace(/\s+/g, ' ').trim()));
  const show = async () => console.log((await list()).map((t, i) => i + '  ' + t.slice(0, 110)).join('\n'));
  const n = Number(args[0] || 0), want = args.slice(1);
  if (n && !want.length) throw Error('닫을 카드의 쿼리 줄에 든 글을 하나 이상 준다: ./run.sh cards <장수> "<글>" … (촬영도구/녹화밖.mjs)');
  for (let k = 0; k < n; k++) {
   const top = (await list())[0] ?? '';
   if (!want.some(w => top.includes(w))) throw Error(`맨 위 카드가 닫을 카드가 아님(${k}장 닫은 뒤): ${top.slice(0, 100)} (촬영도구/녹화밖.mjs)`);
   const btn = p.locator('[data-testid="frame"]').first().locator('button[aria-label="Remove frame"]');
   if (await btn.count() !== 1) throw Error(`맨 위 카드의 「Remove frame」 단추가 ${await btn.count()}개 (촬영도구/녹화밖.mjs)`);
   await btn.click();
   for (let w = 0; one((await list())[0]) === one(top) && (await list()).length; w++) { if (w >= 20) throw Error('카드를 닫았는데 10초 안에 사라지지 않음 (촬영도구/녹화밖.mjs)'); await p.waitForTimeout(500); }
   console.log('닫음  ' + top.slice(0, 110));
  }
  await show();
 } finally { await close(); }
} else {
 throw Error('녹화밖.mjs answer [줄 수] | cards [장수 「글」 …] — run.sh answer · run.sh cards로 부른다');
}
