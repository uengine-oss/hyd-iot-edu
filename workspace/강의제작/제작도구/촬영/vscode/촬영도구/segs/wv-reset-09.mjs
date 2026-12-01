// 통합 2회차 06-1편: 9장(wv-09) 앞의 녹화 밖 상태 맞춤 — 8장 답이 든 대화(찍어 둔 wv08-b2의 Codex 대화)를 Codex 칸에 다시 연다. 녹화하지 않고 Codex에 부탁을 보내지 않는다.
// 부르기: CODEX_HOME=<그 대화가 있는 녹화 계정 — 촬영준비 길 1의 학생 역 CODEX_HOME> ./run.sh reset wv-reset-09.mjs
// 앞 차례: 새 3 · 4장(과 wv0651)을 찍은 뒤의 첫 페이지(탭 field_notes.md · equipment.csv, 터미널에 첫 실행 출력, 빈 Codex 새 대화). 3 · 4장과 wv0651은 그 대화를 보관한 채 찍으므로(wv-reset.mjs) 여기서 보관을 푼다.
// 하는 일: ① 그 대화가 보관돼 있으면 엔진(config.json settings의 chatgpt.cliExecutable)으로 codex unarchive ② Codex 칸 위 「Recent tasks」를 눌러 목록을 불러오고
// ③ 그 목록에서 대화 행(화면 맨 위에 그려진 것 — 같은 글이 가려진 다른 목록에도 있다)을 눌러 연다 ④ 답의 「다섯 파일은 모두」가 보일 때까지 기다린다.
// 창을 새로 고치지 않는다(터미널 · 탭이 그대로 남는다). 다시 연 대화는 앞부분이 「previous message」로 접혀 그려지고, 입력칸 아래 「Work locally」 옆에 쓴 양(%)이 보인다(2026-12-01 리허설 — wv08-b2 끝 화면과 다른 점).
// 연 대화는 엔진이 잠가(CODEX_HOME/thread-writer-locks) 그동안 codex archive가 「failed to archive session」으로 실패한다 — 다시 보관하려면 ./run.sh down 뒤에 한다(2026-12-01).
import fs from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
const {openPage, CFG, WORK} = await import('../page.mjs');
const ID = '01a2221c-f3b8-7313-833d-34d047d60ba6', ASKED = '보전팀이 자주 묻는 것에', ANSWER = '다섯 파일은 모두';
const home = process.env.CODEX_HOME;
if (!home) throw Error('CODEX_HOME이 없음 — 8장 대화가 있는 녹화 계정을 준다(CODEX_HOME=D:/HYD-Practice/<계정> ./run.sh reset wv-reset-09.mjs) (segs/wv-reset-09.mjs)');
const where = async () => { for (const d of ['sessions', 'archived_sessions']) for (const f of await fs.readdir(home + '/' + d, {recursive: true}).catch(() => [])) if (f.includes(ID)) return d; return null; };
let at = await where();
if (!at) throw Error(home + '에 대화 ' + ID + '의 기록이 없음 — 녹화 계정을 확인한다 (segs/wv-reset-09.mjs)');
if (at === 'archived_sessions') {
 const exe = CFG.settings['chatgpt.cliExecutable'].replace('{work}', WORK);
 execFileSync(exe, ['unarchive', ID], {env: {...process.env, CODEX_HOME: home}, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe']});
 at = await where();
 if (at !== 'sessions') throw Error('codex unarchive 뒤에도 대화가 sessions/에 없음: ' + at + ' (segs/wv-reset-09.mjs)');
}
const {p, close} = await openPage(0);
try {
 if (!(await p.text()).includes(ANSWER)) {
  let pressed = false;
  for (const f of p.frames()) { const l = f.locator('[aria-label^="Recent tasks"]'); try { if (await l.count() === 1 && await l.isVisible()) { await l.click({timeout: 5000}); pressed = true; break; } } catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; } }
  if (!pressed) throw Error('Codex 칸에 「Recent tasks」 단추가 없음 — 빈 Codex 새 대화 화면에서 부른다 (segs/wv-reset-09.mjs)');
  await p.waitForTimeout(2500);
  const rows = [];
  for (const f of p.frames()) {
   try {
    const l = f.getByText(ASKED, {exact: false}), n = await l.count();
    for (let i = 0; i < n; i++) if (await l.nth(i).isVisible() && await l.nth(i).evaluate(e => { const b = e.getBoundingClientRect(), t = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2); return !!t && (e.contains(t) || t.contains(e)); })) rows.push(l.nth(i));
   } catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; }
  }
  if (rows.length !== 1) throw Error('작업 목록에서 8장 대화 행이 ' + rows.length + '개 보임 (segs/wv-reset-09.mjs)');
  await rows[0].click({timeout: 5000});
  for (let k = 0; k < 30 && !(await p.text()).includes(ANSWER); k++) await p.waitForTimeout(1000);
 }
 if (!(await p.text()).includes(ANSWER)) throw Error('대화를 열어도 답의 「' + ANSWER + '」이 보이지 않음 (segs/wv-reset-09.mjs)');
 await p.waitForTimeout(1500);
 console.log(JSON.stringify({conversation: ID, opened: true, tabs: await p.evaluate(() => [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent))}));
} finally { await close(); }
