// 떠 있는 크롬 창(창찍기.py가 포트를 열어 띄운 것)의 토큰 페이지에 .bpmn 파일을 끌어다 놓은 것처럼 연다. 쓰는 법: node 파일놓기.mjs <포트> <파일> [토큰 | 그림]
import fs from 'node:fs'; import path from 'node:path'; import { playwright } from '../../포털/촬영도구/env.mjs';
const [, , 포트, 파일] = process.argv, b = await playwright().chromium.connectOverCDP(`http://127.0.0.1:${포트}`), p = b.contexts()[0].pages().find(x => /bpmn/.test(x.url()));
const h = await p.evaluateHandle(([t, n]) => { const d = new DataTransfer(); d.items.add(new File([t], n, { type: 'application/xml' })); return d; }, [fs.readFileSync(파일, 'utf8'), path.basename(파일)]);
for (const e of ['dragenter', 'dragover', 'drop']) { await p.dispatchEvent('body', e, { dataTransfer: h }); await p.waitForTimeout(80); } await p.waitForTimeout(1200); console.log('열림', p.url()); process.exit(0);
