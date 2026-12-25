// 창찍기.py가 창 없이 켜 둔 크롬에 새 탭 창을 뒤로 열고(열기), 그 탭을 주소로 넘긴다(넘기기). 그냥 켜면 창이 앞으로 나와, 그때 사용자가 치던 글자가 그 창으로 들어간다.
//   node 창열기.mjs <포트> 열기 <x> <폭> <높이>   |   node 창열기.mjs <포트> 넘기기 <주소>
const [, , 포트, 일, ...값] = process.argv, 집 = `http://127.0.0.1:${포트}/json/`, 받기 = p => fetch(집 + p).then(r => r.json());
async function 보내기(주소, method, params) {
  const w = new WebSocket(주소); await new Promise((r, x) => { w.onopen = r; w.onerror = () => x(Error('크롬에 붙지 못함')); });
  const 답 = await new Promise(r => { w.onmessage = e => { const j = JSON.parse(e.data); if (j.id === 1) r(j); }; w.send(JSON.stringify({ id: 1, method, params })); }); w.close();
  if (답.error || 답.result?.errorText) throw Error(JSON.stringify(답.error || 답.result)); }
if (일 === '열기') {
  let v = null; for (let k = 0; k < 80 && !v; k++) { v = await 받기('version').catch(() => null); if (!v) await new Promise(r => setTimeout(r, 150)); } if (!v) throw Error('크롬이 답하지 않는다');
  await 보내기(v.webSocketDebuggerUrl, 'Target.createTarget', { url: 'chrome://newtab', newWindow: true, background: true, left: +값[0], top: 0, width: +값[1], height: +값[2] });
} else await 보내기((await 받기('list')).find(t => t.type === 'page').webSocketDebuggerUrl, 'Page.navigate', { url: 값[0] });
process.exit(0);
