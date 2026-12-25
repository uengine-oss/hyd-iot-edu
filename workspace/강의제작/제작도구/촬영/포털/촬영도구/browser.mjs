// 녹화용 브라우저를 띄워 두는 상주 프로세스(Playwright Chromium, 헤드리스). 헤드리스 화면 녹화는 CSS 픽셀 크기로 오므로 --force-device-scale-factor를 함께 줘야 1920x1080 프레임이 온다(2026-10-23 실측). 구간 녹화(ctrl.mjs)는 CDP로 붙었다 떨어지므로
// 구간 사이에도 같은 페이지 · 스크롤 · 선택 상태가 유지된다(ego의 작업 공간 역할). 사용: node browser.mjs  (run.sh up · neo4j rec.sh up이 env.sh의 browser_up으로 띄움)
// 클라우드(리눅스)와 이 PC(Windows)에서 같은 파일을 쓴다. Playwright 모듈 자리는 env.mjs가 환경 칸에서 읽고, 여기서 갈리는 것은 글꼴 준비뿐이다.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {ENV,playwright} from './env.mjs';
const {chromium}=playwright();
const HERE=fileURLToPath(new URL('.',import.meta.url));
const WIN=process.platform==='win32';
// 다른 도구(neo4j)도 같은 상주 브라우저를 쓴다: HYD_BROWSER_CONFIG=<그 도구 촬영도구/config.json> node browser.mjs (값은 그 파일의 cdp · viewport).
const CFG=JSON.parse(fs.readFileSync(process.env.HYD_BROWSER_CONFIG||HERE+'config.json','utf8'));
// 페이지는 브라우저 기본 문맥에 둔다(launchPersistentContext, 빈 프로필 폴더 = 임시). 새 문맥(newContext)에 두면 CDP로 붙은 녹화 쪽이
// 내려받은 파일을 이 프로세스의 임시 폴더에서 찾지 못해 saveAs가 ENOENT로 실패한다(2026-11-03 06 촬영 C003a). 기본 문맥은 붙은 쪽이 내려받기 위치를 정한다.
// 글꼴: 학생 Windows 크롬과 같게 그린다. 글꼴은 띄울 때 한 번 정해지므로, 구간을 이어 찍는 도중에는 브라우저를 다시 띄우지 않는다. 띄운 뒤 실제로 그려진 글꼴은 check.mjs로 본다.
//   Windows: Chromium이 시스템 글꼴을 쓰므로 설정이 없다. 맑은 고딕 파일이 없으면 다른 글꼴로 찍히므로 멈춘다.
//   리눅스: 맑은 고딕은 사용자가 올린 파일을 fonts.conf가 읽는 두 글꼴 폴더 가운데 하나의 malgun/에 둔다(fonts.conf 머리말, 포털 촬영준비 「자료 · 글꼴」). 없으면 시스템 설정 그대로 띄우되 학생 화면과 글꼴이 다르다고 남긴다.
const WIN_FONT='C:/Windows/Fonts/malgun.ttf';
if(WIN&&!fs.existsSync(WIN_FONT))throw Error(`맑은 고딕 없음: ${WIN_FONT} — 이 글꼴 없이 찍으면 학생 화면과 글꼴이 달라진다 (browser.mjs)`);
const MALGUN=!WIN&&['/usr/share/fonts','/usr/local/share/fonts'].some(d=>fs.existsSync(d+'/malgun/malgun.ttf'));
if(!WIN&&!MALGUN)console.log(JSON.stringify({warning:'맑은 고딕 없음 — 학생 Windows 화면과 글꼴이 다르게 찍힌다(포털 촬영준비 「자료 · 글꼴」)'}));
// 설정 파일이 깨지면 fontconfig가 조용히 시스템 설정으로 돌아간다(주석 안의 빼기 두 개로 겪음). 띄우기 전에 실제로 맑은 고딕을 고르는지 확인하고, 아니면 멈춘다.
if(MALGUN){const {execFileSync}=await import('node:child_process');
 const got=execFileSync('fc-match',['sans-serif','family'],{env:{...process.env,FONTCONFIG_FILE:HERE+'fonts.conf'},encoding:'utf8',stdio:['ignore','pipe','pipe']}).trim();
 if(!/Malgun Gothic/.test(got))throw Error('fonts.conf가 맑은 고딕을 고르지 않음: '+got);}
// 고를 수 있는 값 둘(없으면 포털 · Neo4j처럼 임시 프로필 · ko-KR): profile = 브라우저를 다시 띄워도 남길 프로필 폴더(그 config 파일 기준 상대 경로 — 웹 VS Code는 사용자 설정을 브라우저 저장소에 둔다),
// locale = 브라우저 언어(웹 VS Code는 브라우저 언어가 한국어면 판이 다른 한국어 팩을 불러 화면 글자가 틀어진다 — vscode 촬영준비 「함정」).
const PROFILE=CFG.profile?path.resolve(path.dirname(process.env.HYD_BROWSER_CONFIG||HERE+'config.json'),CFG.profile):'';
if(PROFILE)fs.mkdirSync(PROFILE,{recursive:true});
const ctx=await chromium.launchPersistentContext(PROFILE,{headless:true,...(MALGUN?{env:{...process.env,FONTCONFIG_FILE:HERE+'fonts.conf'}}:{}),args:[`--remote-debugging-port=${CFG.cdp}`,`--force-device-scale-factor=${CFG.viewport.deviceScaleFactor}`,'--hide-scrollbars','--font-render-hinting=none'],
 viewport:{width:CFG.viewport.width,height:CFG.viewport.height},...(CFG.bypassCSP?{bypassCSP:true}:{}),deviceScaleFactor:CFG.viewport.deviceScaleFactor,locale:CFG.locale||'ko-KR',timezoneId:'Asia/Seoul'});
const page=ctx.pages()[0]||await ctx.newPage();
// 빈 페이지로 시작한다. 각 구간이 자기 화면(GitHub · 포털)을 연다 — 포털이 꺼진 채 README만 찍을 때 여기서 죽었다(2026-10-23).
await page.goto('about:blank');
console.log(JSON.stringify({ready:true,env:ENV,cdp:CFG.cdp,pid:process.pid,url:page.url(),fonts:WIN?'windows(시스템 맑은 고딕)':MALGUN?'windows(fonts.conf)':'system',...(PROFILE?{profile:PROFILE}:{})}));
process.on('SIGTERM',async()=>{await ctx.close();process.exit(0);});
await new Promise(()=>{});
