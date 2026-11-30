// 통합 2회차 06-1편 구간 03(첫 페이지 — 웹 VS Code): 화면 네 군데(탐색기 · 편집기 · 대화 칸 · 새 터미널) → 랩 폴더의 짜임(글상자 「랩은 늘 이 짜임」과 탐색기 행) → data의 메모와 설비 대장(CSV · 행). Codex를 부르지 않는다.
// 시작: wv-02b 끝(탭 없음, 터미널 닫힘, 탐색기 app · data · AGENTS.md · run.py, output 없음, 빈 Codex 새 대화). 끝: 터미널 열림, data가 펴짐, 편집기에 field_notes.md · equipment.csv(앞).
import {labUi, atPhrase, em, exists, newTerminal, termWait, afterResult} from './lab-common.mjs';
import {LAB, PROMPT, label, twistie, fold, openFile, tabName, lineNo, lines, area, codexInput, gutter, faint, note, pre} from './wv-common.mjs';
const eqLine = n => 'HYD-0' + n + ',';   // equipment.csv 2~6행(HYD-01 · 02 · 03 · 04 · 07)

export default async ctx => {
 const c = await labUi(ctx);
 await pre(ctx, async () => {
  const view = await c.serial(() => ctx.p.evaluate(() => ({tabs: document.querySelectorAll('.tabs-container .tab').length, terminal: !!document.querySelector('.terminal-wrapper')?.checkVisibility(), rows: [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].map(e => e.innerText.trim()).join()})));
  if (view.tabs || view.terminal || view.rows !== 'app,data,AGENTS.md,run.py' || await exists(ctx, LAB + '/output')) throw Error('06-1 시작 화면이 아님 — ./run.sh reset wv-reset.mjs로 맞추고 시작: ' + JSON.stringify(view));
 });
 await c.installPointer(ctx.prev ? null : {x: 900, y: 460});
 await ctx.begin();
 await ctx.say('wv0351', async () => {
  await c.emph(await area(c, ctx, '.part.sidebar'), {shape: 'box'});
  await atPhrase(ctx, '가운데는 파일을 열어서'); await c.emph(await area(c, ctx, '.part.editor'), {shape: 'box'});
  await atPhrase(ctx, '오른쪽은 AI와 대화하는'); await c.emph(em.codex(0.02, 0.01, 0.98, 0.99), {shape: 'box'});
  await atPhrase(ctx, '위쪽 터미널 메뉴에서 새 터미널을'); await newTerminal(c, ctx); await termWait(ctx, PROMPT); await afterResult(ctx);
  await atPhrase(ctx, '아래 터미널과'); await c.emph(em.term(PROMPT), {shape: 'band'});
  await atPhrase(ctx, '오른쪽 대화 칸, 이 둘뿐'); await c.emph(await codexInput(c, ctx), {shape: 'box'});
 }, {at: '왼쪽은 폴더 안의 파일을'});
 await ctx.say('wv0352', async () => {
  await c.emph({sel: '.pane-header[aria-label^="Explorer Section:"] .title'}, {shape: 'underline'});
  await atPhrase(ctx, 'data에는 받은 자료가'); await note(c, 'lab', {n: 1}); await c.emph(label('data'), {shape: 'band'});
  await atPhrase(ctx, 'app은 랩을 돌리는 코드입니다'); await fold(c, ctx, 'app', 1, true);
  await atPhrase(ctx, 'app 안의 ui와 utils는'); await faint(c, ctx, label('ui'), {shape: 'band', at: await twistie(c, ctx, 'ui', 2)}); await faint(c, ctx, label('utils'), {shape: 'band', keep: true, point: false});
  await atPhrase(ctx, '우리가 AI와 함께 채울 폴더는'); await note(c, 'lab', {n: 2}); await c.emph(label('features'), {shape: 'box', at: await twistie(c, ctx, 'features', 2)});
  await atPhrase(ctx, 'AGENTS.md는 AI에게'); await note(c, 'lab', {n: 3}); await c.emph(label('AGENTS.md'), {shape: 'band'});
  await atPhrase(ctx, 'run.py는 랩을 실행할 때'); await note(c, 'lab', {n: 4}); await c.emph(label('run.py'), {shape: 'band'});
  await atPhrase(ctx, 'output이라는 폴더가 생기고'); await c.clearEmph(); await note(c, 'lab', {n: 5});
  await atPhrase(ctx, '오늘은 data 폴더에 든'); await c.note(null); await fold(c, ctx, 'app', 1, false); await fold(c, ctx, 'data', 1, true);
 }, {at: '이 랩의 이름은 ontology-lab이에요'});
 await ctx.say('wv0353', async () => {
  await faint(c, ctx, label('relationships.json'), {shape: 'band', at: await twistie(c, ctx, 'relationships.json', 2)});
  await atPhrase(ctx, '우리는 메모부터 열어 볼게요'); await openFile(c, ctx, 'field_notes.md', 2);
  await atPhrase(ctx, '받는 사람 칸에 설비 지식 정리 담당'); await c.emph(em.line('받는 사람:'), {shape: 'underline'});
  await atPhrase(ctx, '파일을 내보낸 시스템과 적은 사람이');
  await c.emph(em.line('| `equipment.csv`'), {shape: 'underline', phrase: 'CMMS 설비 대장', at: await gutter(c, ctx, await lines(c, ctx, '| `equipment.csv`'))});
  for (const [l, p] of [['| `components.csv`', '설비별 담당자 작성'], ['| `sensors.csv`', 'SCADA 태그 목록 + 점검표'], ['| `spare_parts.csv`', 'ERP 자재'], ['| `part_aliases.csv`', '구매팀']]) await c.emph(em.line(l), {shape: 'underline', phrase: p, keep: true, point: false});
  await atPhrase(ctx, '표도 하나 열어 봅니다'); await openFile(c, ctx, 'equipment.csv', 2);
  await atPhrase(ctx, 'CSV라고 해요'); await c.emph(tabName(), {shape: 'underline', phrase: '.csv'});
  await atPhrase(ctx, '맨 윗줄은 칸 이름이고'); await c.emph(em.line('설비코드,설비명'), {shape: 'band'});
  await atPhrase(ctx, '가로 한 줄이 설비 한 대'); await c.emph(em.line(eqLine(1)), {shape: 'band'});
  await atPhrase(ctx, '왼쪽 숫자가 몇 번째 행인지를'); await c.emph(lineNo(2), {shape: 'box'});
  await atPhrase(ctx, '2행부터 6행까지'); await c.emph(await lines(c, ctx, eqLine(1), eqLine(7)), {shape: 'band'});
 }, {at: 'relationships라는 파일이'});
 return {segment: 'wv-03', next: 'wv-04a: 첫 실행 명령', aiRequests: 0};
};
