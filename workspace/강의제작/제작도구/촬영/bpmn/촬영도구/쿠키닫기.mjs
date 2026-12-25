// 창찍기.py가 포트를 열어 띄운 크롬의 demo.bpmn.io에서 쿠키를 물어보는 창을 닫는다(이미 써 온 학생의 화면). 쓰는 법: node 쿠키닫기.mjs <포트>
import { playwright } from '../../포털/촬영도구/env.mjs';
const b = await playwright().chromium.connectOverCDP(`http://127.0.0.1:${process.argv[2]}`), p = b.contexts()[0].pages().find(x => /bpmn/.test(x.url())), r = p.getByText('Reject Non-Essential').first();
await r.waitFor({ timeout: 15000 }); await r.click(); await p.waitForTimeout(700); console.log('쿠키 창 닫음', p.url()); process.exit(0);
