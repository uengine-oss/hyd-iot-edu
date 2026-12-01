// 통합 2회차 06-1편: 11장(wv-11) 앞의 녹화 밖 상태 맞춤 — 찍어 둔 10장 take wv10-b1의 끝 화면을 만든다. 녹화하지 않고 Codex에 부탁을 보내지 않는다.
// 부르기: ./run.sh reset wv-reset-11.mjs — 새 9장(wv-09)을 찍은 뒤, 8장 대화가 Codex 칸에 열린 채로.
// wv10-b1 끝 화면(작업/촬영/vscode/wv10-b1/frames/000894.jpg): 탭 field_notes.md · equipment.csv · components.csv · sensors.csv(앞 field_notes.md, 1행 아래로 8행부터 — 7행이 붙박이 제목 줄 밑),
// 탐색기의 field_notes.md 선택, 커서 Ln 1 · Col 1, Codex 답 끝. 새 9장은 components.csv를 열지 않고 메모를 17 ~ 27행으로 굴린 채 끝나므로 여기서 그 모습으로 맞춘다.
// 화살표는 옮기지 않는다 — 녹화는 '{x:522.8,y:190.3}'(wv10-b1 마지막 화살표 자리, CSS px)를 앞 구간 자리로 준다.
const {openPage} = await import('../page.mjs');
const {palette} = await import('./lab-common.mjs');
const {answerScroll, closeTabNamed} = await import('./wv-common.mjs');
const WANT = ['field_notes.md', 'equipment.csv', 'components.csv', 'sensors.csv'];
const {p, close} = await openPage(0);
try {
 const tabs = () => p.evaluate(() => [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent));
 const now = await tabs();
 if (!now.includes(WANT[0]) || !(await p.text()).includes('다섯 파일은 모두')) throw Error('새 9장 끝 화면이 아님(탭 ' + now.join(' · ') + ' · 8장 답이 Codex 칸에 있어야 한다) (segs/wv-reset-11.mjs)');
 // field_notes.md만 남기고 닫은 뒤 wv10-b1의 차례대로 연다 — VS Code는 새 탭을 지금 앞 탭의 바로 오른쪽에 열므로, 앞 탭을 하나씩 옮겨 가며 연다
 for (const t of now) if (t !== WANT[0]) await closeTabNamed(p, t);
 await palette(p, WANT[0], true);
 for (const t of WANT.slice(1)) await palette(p, t, true);
 await palette(p, WANT[0], true);
 if ((await tabs()).join() !== WANT.join()) throw Error('탭 차례가 ' + (await tabs()).join(' · ') + ' — wv10-b1 끝은 ' + WANT.join(' · ') + ' (segs/wv-reset-11.mjs)');
 // 메모를 맨 위로 둔 뒤 한 줄씩 내린다(Ctrl+Down은 커서를 두고 화면만 한 화면 줄씩 굴린다) — 붙박이 제목 줄(1행) 바로 밑에 보이는 첫 줄이 8행이 될 때까지.
 // 줄 수로 세지 않는다: 6행이 두 화면 줄로 꺾여 「여섯 번」이 모자랐다(2026-12-01).
 const e = await p.evaluate(() => { const b = [...document.querySelectorAll('.editor-instance')].map(x => x.getBoundingClientRect()).find(r => r.width > 0 && r.height > 0); return b && {x: b.x + 300, y: b.y + 200}; });
 await p.mouse.click(e.x, e.y); await p.keyboard.press('Control+Home'); await p.waitForTimeout(400);
 const under = () => p.evaluate(() => {   // 붙박이 줄 밑에 보이는 첫 화면 줄의 행 번호(꺾인 둘째 줄이면 0)
  const vis = x => x.getBoundingClientRect().height > 0;
  const ed = [...document.querySelectorAll('.editor-instance')].find(vis), st = ed.querySelector('.sticky-widget'), top = st && vis(st) ? st.getBoundingClientRect().bottom : ed.querySelector('.editor-scrollable').getBoundingClientRect().top;
  const row = [...ed.querySelectorAll('.view-lines .view-line')].filter(vis).map(x => x.getBoundingClientRect().top).filter(y => y >= top - 2).sort((a, b) => a - b)[0];
  const num = [...ed.querySelectorAll('.margin-view-overlays .line-numbers')].filter(vis).find(x => Math.abs(x.getBoundingClientRect().top - row) < 3);
  return num ? Number(num.textContent.trim()) : 0;
 });
 for (let k = 0; k < 15 && await under() !== 8; k++) { await p.keyboard.press('Control+ArrowDown'); await p.waitForTimeout(150); }
 if (await under() !== 8) throw Error('메모를 내려도 붙박이 줄 밑 첫 줄이 8행이 되지 않음: ' + await under() + ' (segs/wv-reset-11.mjs)');
 await p.waitForTimeout(500);
 await answerScroll({serial: f => f()}, {p, cueId: '(wv-reset-11)'}, 'end');
 const view = await p.evaluate(() => {
  const vis = [...document.querySelectorAll('.editor-instance .margin-view-overlays .line-numbers')].filter(x => x.getBoundingClientRect().height > 0).map(x => ({n: Number(x.textContent.trim()), y: x.getBoundingClientRect().top})).filter(x => x.n).sort((a, b) => a.y - b.y);
  return {active: document.querySelector('.tabs-container .tab.active .label-name')?.textContent, lines: vis.slice(0, 3).map(x => x.n), cursor: [...document.querySelectorAll('.statusbar-item')].map(x => x.textContent.trim()).find(t => /^Ln \d+, Col \d+/.test(t))};
 });
 if (view.active !== WANT[0] || view.cursor !== 'Ln 1, Col 1') throw Error('메모가 wv10-b1 끝 모습이 아님: ' + JSON.stringify(view) + ' (segs/wv-reset-11.mjs)');
 console.log(JSON.stringify({tabs: await tabs(), ...view}));
} finally { await close(); }
