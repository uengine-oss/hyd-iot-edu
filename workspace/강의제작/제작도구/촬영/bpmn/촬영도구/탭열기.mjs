// 떠 있는 크롬 창(창찍기.py가 포트를 열어 띄운 것)에 탭을 하나 더 연다 — 탭이 둘인 창의 사진을 찍을 때.
//   node 탭열기.mjs <포트> <주소> [뒤에]      뒤에 = 새 탭을 뒤에 두고 첫 탭을 그대로 앞에 둔다. 없으면 새 탭이 앞에 온다(탭을 복제한 바로 뒤의 모습)
import { playwright } from '../../포털/촬영도구/env.mjs';
const [, , 포트, 주소, 뒤에] = process.argv; if (!주소) { console.log('사용: node 탭열기.mjs <포트> <주소> [뒤에]'); process.exit(2); }
const b = await playwright().chromium.connectOverCDP(`http://127.0.0.1:${포트}`), s = await b.newBrowserCDPSession(); await s.send('Target.createTarget', { url: 주소, background: 뒤에 === '뒤에' });
await new Promise(r => setTimeout(r, 2500)); console.log('탭', b.contexts()[0].pages().length); process.exit(0);
