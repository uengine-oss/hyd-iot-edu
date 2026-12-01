// 통합 2회차 06-1편 구간 06a(첫 페이지 — 웹 VS Code): 6장 첫머리의 새 큐 wv0651(답이 강사 화면과 같지 않아도 된다는 말) — Codex 패널(빈 입력칸)을 띄운 채 조작 없음. 찍어 둔 wv06a-b1(구간 wv-06b) 앞에 편집점으로 붙이는 짧은 take.
// 시작: 빈 Codex 새 대화가 보이는 화면(찍어 둔 wv05-r1의 끝 화면과 같게 — output이 접힌 채 선택됨, 편집기에 field_notes.md · equipment.csv(앞)). 끝: 같은 화면. Codex를 부르지 않는다.
// 녹화 전(화면에 남지 않는다): 새 4장(wv-04a)의 첫 실행으로 생긴 output은 접혀 있지만 선택되지 않았다 — 찍어 둔 wv06a-b1 첫 화면은 output이 접힌 채 선택돼 있으므로
// 접기 칸을 눌러 그 모습을 만들고, 화살표(run.sh가 앞 구간 wv05-r1:77800의 끝 자리에 그려 둔 것)를 그 자리로 되돌린다(settle과 같은 길).
import {labUi} from './lab-common.mjs';
import {pre, twistie} from './wv-common.mjs';

export default async ctx => {
 const c = await labUi(ctx);
 await pre(ctx, async () => {
  const text = await c.serial(() => ctx.p.text());
  if (!text.includes('Ask Codex anything') || text.includes('보전팀이 자주 묻는 것에')) throw Error('빈 Codex 새 대화가 아니거나 작업 목록에 8장 대화가 보임 — 8장 대화를 보관하고 wv05-r1 끝 화면과 같게 맞춘 뒤 시작한다 (segs/wv-06a.mjs)');
  const look = () => c.serial(() => ctx.p.evaluate(() => {
   const r = [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].find(e => e.getAttribute('aria-level') === '1' && e.querySelector('.label-name')?.textContent.trim() === 'output');
   return {tabs: [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent).join(), active: document.querySelector('.tabs-container .tab.active .label-name')?.textContent, open: r?.getAttribute('aria-expanded') ?? null, picked: r?.getAttribute('aria-selected') ?? null};
  }));
  let s = await look();
  if (s.tabs !== 'field_notes.md,equipment.csv' || s.active !== 'equipment.csv' || s.open === null) throw Error('wv-06a 시작 상태가 아님(새 4장 끝 화면이 아니다): ' + JSON.stringify(s) + ' (segs/wv-06a.mjs)');
  const q0 = await c.serial(() => ctx.p.evaluate(() => { const r = document.getElementById('recording-pointer')?.getBoundingClientRect(); return r ? {x: r.x, y: r.y} : null; }));
  for (let k = 0; k < 3 && !(s.open === 'false' && s.picked === 'true'); k++) { const q = await twistie(c, ctx, 'output', 1); await c.serial(() => ctx.p.mouse.click(q.x, q.y)); await ctx.sleep(600); s = await look(); }   // 누를 때마다 펴짐 · 접힘이 바뀌고 그 행이 선택된다
  if (!(s.open === 'false' && s.picked === 'true')) throw Error('wv-06a: output을 접힌 채 선택된 모습으로 만들지 못함 ' + JSON.stringify(s) + ' (segs/wv-06a.mjs)');
  if (q0) await c.serial(() => ctx.p.mouse.move(q0.x, q0.y));
 });
 await c.installPointer(ctx.prev ? null : {x: 900, y: 460});
 await ctx.begin();
 await ctx.say('wv0651');
 return {segment: 'wv-06a', next: 'wv-06b(찍은 것 wv06a-b1): 막연한 부탁', aiRequests: 0};
};
