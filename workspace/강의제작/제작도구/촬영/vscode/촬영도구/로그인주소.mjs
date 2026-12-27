// 녹화 터미널에 찍힌 로그인 주소를 읽는다 — `python run.py login notion` · `setup` · `login google`이 동의 화면을 띄운다는 줄에서 구간이 끝난 뒤(qz-01b · br-01a · br-03c), 그 주소를 앱 안 브라우저로 연다.
// 왜: 녹화 터미널은 브라우저를 띄우지 않게 해 두었고(config.json의 BROWSER), 녹화 브라우저에는 회사 구글 · 노션 로그인이 없다. 랩이 터미널에 「이 주소를 브라우저 주소 칸에 붙여 넣습니다」로 주소를 찍으므로 그것을 쓴다.
//   터미널은 긴 주소를 여러 줄로 꺾어 그린다 — 주소가 시작한 줄부터 빈 줄 앞까지 잇는다.
// 부르기(녹화 브라우저가 떠 있을 때):  node 로그인주소.mjs [적을 파일]        파일을 주지 않으면 D:/HYD-Practice/skp-3756c37a/haneul/로그인주소.txt
// 멈추는 때: 보이는 터미널에 주소가 없음, 주소에 state · redirect_uri가 없음(덜 이어짐), 돌아올 자리가 이 PC(127.0.0.1)가 아님.
import fs from 'node:fs';
export function 잇기(줄들) {
 const i = 줄들.findLastIndex(s => s.trimStart().startsWith('https://')); if (i < 0) throw Error('보이는 터미널에 로그인 주소가 없음 — 터미널을 맨 아래로 내린다 (로그인주소.mjs)');
 const 조각 = []; for (const s of 줄들.slice(i)) { const t = s.trim(); if (!t || /\s/.test(t)) break; 조각.push(t); }
 const u = new URL(조각.join('')), 돌아올 = u.searchParams.get('redirect_uri') ?? '';
 if (!u.searchParams.get('state') || !/^http:\/\/127\.0\.0\.1:\d+\/callback$/.test(돌아올)) throw Error('주소가 덜 이어졌거나 돌아올 자리가 이 PC가 아님 — 줄 ' + 조각.length + ' · redirect_uri ' + (돌아올 || '없음') + ' (로그인주소.mjs)');
 return u.href;
}
if (process.argv[1]?.endsWith('로그인주소.mjs')) {
 const V = new URL('./page.mjs', import.meta.url);
 const {openPage} = await import(V.href), {p, close} = await openPage(0);
 const 줄들 = await p.evaluate(() => { const w = [...document.querySelectorAll('.terminal-wrapper')].find(w => w.getBoundingClientRect().height > 0); return w ? [...w.querySelectorAll('.xterm-rows:not(.terminal-sticky-scroll *) > div')].map(d => d.textContent.replaceAll(String.fromCharCode(160), ' ')) : []; });
 await close();
 const 주소 = 잇기(줄들), 파일 = process.argv[2] ?? 'D:/HYD-Practice/skp-3756c37a/haneul/로그인주소.txt';
 fs.writeFileSync(파일, 주소 + '\n'); console.log(new URL(주소).host, '글자', 주소.length, '→', 파일); process.exit(0);
}
