// 통합 2회차 06-1편 구간 06a(첫 페이지 — 웹 VS Code): 6장 첫머리의 새 큐 wv0651(답이 강사 화면과 같지 않아도 된다는 말) — Codex 패널(빈 입력칸)을 띄운 채 조작 없음. 찍어 둔 wv06a-b1(구간 wv-06b) 앞에 편집점으로 붙이는 짧은 take.
// 시작: 빈 Codex 새 대화가 보이는 화면(찍어 둔 wv05-r1의 끝 화면과 같게 — output이 접힘, 편집기에 field_notes.md · equipment.csv). 끝: 같은 화면. Codex를 부르지 않는다.
import {labUi} from './lab-common.mjs';
import {pre} from './wv-common.mjs';

export default async ctx => {
 const c = await labUi(ctx);
 await pre(ctx, async () => { if (!(await c.serial(() => ctx.p.text())).includes('Ask Codex anything')) throw Error('빈 Codex 새 대화가 아님 — wv05-r1 끝 화면과 같게 맞추고 시작한다 (segs/wv-06a.mjs)'); });
 await c.installPointer(ctx.prev ? null : {x: 900, y: 460});
 await ctx.begin();
 await ctx.say('wv0651');
 return {segment: 'wv-06a', next: 'wv-06b(찍은 것 wv06a-b1): 막연한 부탁', aiRequests: 0};
};
