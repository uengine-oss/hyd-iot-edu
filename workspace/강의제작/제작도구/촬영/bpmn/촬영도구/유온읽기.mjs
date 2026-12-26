// 포털 「실시간 모니터링」 화면에 지금 보이는 유온을 읽어 한 줄로 낸다(사진_11_03.py 메모가 부른다): node 촬영도구/유온읽기.mjs [설비, 기본 HYD-02]
// 주소는 HYD_PORTAL(기본 http://127.0.0.1:18088/). 녹화 브라우저를 건드리지 않게 따로 띄우고 닫는다. 2초 간격 세 번이 같지 않으면 값이 움직이는 중이라 멈춘다.
import { playwright } from '../../포털/촬영도구/env.mjs';
const 설비 = process.argv[2] || 'HYD-02', 주소 = process.env.HYD_PORTAL || 'http://127.0.0.1:18088/', 브 = await playwright().chromium.launch({ headless: true });
try {
  const p = await 브.newPage({ viewport: { width: 1536, height: 864 } }), 칸 = `#monUnits [data-asset="${설비}"] [data-f="TS1"]`; await p.goto(주소 + '#/trends', { waitUntil: 'domcontentloaded', timeout: 30000 });
  await p.waitForFunction(c => /^\d/.test(document.querySelector(c)?.textContent.trim() || ''), 칸, { timeout: 40000 }); const L = []; for (let i = 0; i < 3; i++) { await p.waitForTimeout(2000); L.push((await p.textContent(칸)).trim()); }
  if (new Set(L).size > 1) throw Error(`${설비} 유온이 움직이는 중이다: ${L.join(' → ')} — 가라앉은 뒤 다시 읽는다`); console.log(L[0]);
} catch (e) { console.error('유온을 읽지 못했다: ' + e.message.split('\n')[0]); process.exitCode = 1; } finally { await 브.close(); }
