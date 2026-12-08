// 대화 보관 — 녹화 전에 이 촬영의 시험 대화(시험 · 리허설 · 버린 take가 남긴 대화) 하나를 Codex 확장 화면에서 보관한다(촬영준비 길 4 「대화 보관」). 녹화 밖 상태 맞춤이다.
// 부르기: ./run.sh archive "<대화 줄 글 앞머리>"   — Codex 칸의 대화 목록(새 대화 화면 아래 「Tasks」나 칸 위 「Recent tasks」)에 그 글로 보이는 줄이 정확히 하나여야 한다.
// 하는 일: 그 줄에 커서를 올려 「Archive chat」 단추(aria-label)를 누르고 「Confirm」을 누른 뒤, 그 줄이 목록에서 사라졌는지 본다. 다른 대화는 건드리지 않는다.
// 대화가 Codex 칸에 열려 있으면 엔진이 그 대화를 잠가 보관이 실패하므로, 먼저 칸 위 「New chat」을 눌러 새 대화 화면으로 바꾼다.
// 멈추는 때: 그 글의 줄이 없거나 여럿 · 「New chat」 · 「Archive chat」 · 「Confirm」이 하나가 아님 · 5초 안에 줄이 사라지지 않음.
import {openPage} from './page.mjs';

const gone = e => /detached|destroyed|closed|navigat/i.test(String(e?.message ?? e));
// 웹뷰 프레임 안에서 보이는 요소들(Codex 칸은 웹뷰 iframe 안이다)
async function visible(p, make) {
 const hits = [];
 for (const f of p.frames()) {
  if (f === p.mainFrame()) continue;
  try { const l = make(f), n = await l.count(); for (let i = 0; i < n; i++) if (await l.nth(i).isVisible()) hits.push(l.nth(i)); }
  catch (e) { if (!gone(e)) throw e; }
 }
 return hits;
}

export async function archive(row) {
 if (!row || !row.trim()) throw Error('보관할 대화 줄의 글 앞머리를 준다: ./run.sh archive "<글>" (촬영도구/보관.mjs)');
 const {p, close} = await openPage(0);
 try {
  // 대화가 Codex 칸에 열려 있으면(입력칸이 「Ask for follow-up changes」) 엔진이 그 대화를 잠가 보관이 실패하므로, 칸 위 「New chat」 단추 하나를 눌러 새 대화 화면(「Ask Codex anything」)으로 먼저 바꾼다
  if ((await p.text()).includes('Ask for follow-up changes')) {
   const nc = await visible(p, f => f.locator('[aria-label^="New chat"]'));
   if (nc.length !== 1) throw Error(`대화가 열려 있는데 「New chat」 단추가 ${nc.length}개 — 하나여야 한다 (촬영도구/보관.mjs)`);
   await nc[0].click();
   for (let k = 0; !(await p.text()).includes('Ask Codex anything'); k++) { if (k >= 20) throw Error('「New chat」을 눌러도 10초 안에 새 대화 화면이 뜨지 않음 (촬영도구/보관.mjs)'); await p.waitForTimeout(500); }
   await p.waitForTimeout(800);
  }
  const rows = () => visible(p, f => f.getByText(row, {exact: false}));
  const r = await rows();
  if (r.length !== 1) throw Error(`Codex 칸에 「${row}」로 보이는 대화 줄이 ${r.length}개 — 하나여야 한다(새 대화 화면 아래 「Tasks」 목록에서 찾는다) (촬영도구/보관.mjs)`);
  await r[0].hover();
  await p.waitForTimeout(600);
  // 이 판 Codex 칸은 대화 줄마다 「Archive chat」 단추를 늘 그려 두고(투명도로만 숨김 — Playwright는 보이는 것으로 센다) 커서를 올린 줄의 단추만 드러낸다.
  // 그래서 목록 전체에서 세지 않고, 그 대화 글을 품은 가장 가까운 줄(단추를 가진 첫 조상) 안의 단추 하나를 누른다
  const own = r[0].locator('xpath=ancestor::*[.//*[starts-with(@aria-label,"Archive chat")]][1]').locator('[aria-label^="Archive chat"]');
  const n = await own.count();
  if (n !== 1) throw Error(`「${row}」 대화 줄 안의 「Archive chat」 단추가 ${n}개 — 하나여야 한다 (촬영도구/보관.mjs)`);
  await own.click();
  await p.waitForTimeout(800);
  const ok = await visible(p, f => f.getByText('Confirm', {exact: true}));
  if (ok.length !== 1) throw Error(`「Confirm」이 ${ok.length}개 (촬영도구/보관.mjs)`);
  await ok[0].click();
  for (let k = 0; ; k++) {
   if (!(await rows()).length) break;
   if (k >= 10) throw Error(`보관한 뒤 5초가 지나도 「${row}」 줄이 남아 있음 — 대화가 Codex 칸에 열려 있으면 엔진이 잠가 보관이 실패한다(촬영준비 「함정」) (촬영도구/보관.mjs)`);
   await p.waitForTimeout(500);
  }
  return {archived: row};
 } finally { await close(); }
}
