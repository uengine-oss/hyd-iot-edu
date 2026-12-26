// 새 구조 코딩 랩(README · data · app · output) 앞 구간들이 함께 쓰는 짚기 도구와 녹화 밖 되돌리기. 조작 층은 ../ui.mjs.
// 온톨로지 파트 두 반의 8편(i206 · i207 · i305 · i306 · p207~p209 · p305)이 쓴다.
// 터미널 줄을 짚으려면 촬영용 웹 VS Code의 terminal.integrated.gpuAcceleration이 off여야 한다(촬영준비 길 4).
// 구간 모듈은 조작 층을 labUi(ctx)로 받는다. labUi는 ../ui.mjs의 vscode(ctx)에 세 가지를 더한다.
//  ① 짚기 · 클릭 · 타이핑 · 키마다 ctx.report에 {cue, op, target, fail, why}를 남긴다(run.sh dry의 dry.json이 큐 · 조작을 센다 — ../ctrl.mjs dryRun).
//     대상이 그 영역(편집기 · 터미널 · 화면) 밖이면 fail을 남기고 멈춘다. 대상을 못 찾으면 찾는 함수가 멈춘다(dry.json error).
//  ② 글 · 키를 보내기 직전에 입력 초점을 본다. 터미널 글은 터미널, 편집기 글은 편집기에서만, Enter는 터미널 · 탐색기 · 명령 창에서만 보낸다.
//     Codex 웹뷰(iframe)나 다른 곳에 초점이 있으면 fail로 멈춘다 — 글이 Codex 입력칸으로 가서 전송되지 않게 한다.
//  ③ ctx.say를 감싸 지금 큐의 글을 들고 있다. 한 큐 안의 둘째 조작은 고정 sleep 대신 atPhrase(ctx, '구절')로 그 구절 자리에 한다.
//     녹화(말 없는 녹화 — ../ctrl.mjs)는 말을 기다리지 않는다: atPhrase는 앞 조작 뒤 화면이 서기를 기다려(ctx.settle) 그 자리에 닻 phrase를 남기고 바로 조작한다.
//     말에 맞춘 쉼 · 시점(구간 쉼 · 큐 쉼 · 구절 · 쓰면서 말하기의 글 조각 · 기다림 말 · 결과 뒤 쉼)은 닻에 값으로 남고, 합칠 때 음성 길이 · 말 시각으로 다시 셈한다(닻의 꼴은 ../ctrl.mjs 머리말).
//     dry는 at 구절이 큐 파일의 글에 차례대로 있는지 본다. 말만 하는 큐는 op 'say' 한 줄로 세어, dry.json의 cues가 그 구간의 큐 수와 같다.
//  ④ 강조 · 펜 그림 · 글상자(../draw.mjs — c.emph · c.clearEmph · c.pen · c.note)도 조작으로 세어 ctx.report에 op 'emph' · 'pen' · 'note'로 남긴다.
//     자주 짚는 대상은 아래 em.line · em.term · em.row · em.codex로 만든다.

import fs from 'node:fs/promises';
import {readFileSync, existsSync, readdirSync, rmSync, writeFileSync, mkdirSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {vscode, TYPE_MS} from '../ui.mjs';
import {openPage, folderUrl, VIEW, NAV} from '../page.mjs';

// 페이지가 읽는 화면 폭(innerWidth). 녹화 브라우저의 실제 픽셀 폭 2304를 배율로 나눈 값이다(../config.json viewport — 1843 × 1.2497은 올림되어 2304가 되고, 페이지는 1844로 읽는다).
const VIEW_W = Math.round(Math.ceil(VIEW.width * VIEW.deviceScaleFactor) / VIEW.deviceScaleFactor);
export const page = (lab, file = 'output/result.html') => 'file:///' + lab + '/' + file;

// 랩마다 촬영 폴더 · 정본 ZIP · app/features 시작 파일 수 · 큐 JSON. 촬영 폴더 경로는 이 표 한 곳에만 둔다(구간 모듈 · 되돌리기는 LABS.<접두>.dir을 읽는다).
// readme: false = README.md가 없는 랩(2회차 새 판). 되돌리기가 편집기를 모두 닫은 화면으로 끝낸다.
// 큐 id는 `<접두>-<구간 2자리><번호>`(i206-0101)이거나 `<영문 접두><장 2자리><번호 2자리>`(wb0301)다 — cueKey가 접두와 구간을 가른다.
// 촬영 폴더는 ZIP을 새로 푼 D:/HYD-Practice/<접두>p-<ZIP sha256 앞 8자리>/<랩>이다. 작업 폴더가 아니라 ZIP 판에 묶여 있어 `동기화.py 정리 --실행`이 지우지 않는다(CLAUDE.md 1절).
// ZIP이 바뀌면 resetLab이 멈춘다. 그때 표를 고치는 작업자는 새 ZIP을 새 폴더에 풀어 이 표를 고치고, 옛 폴더를 그 안 랩 DB(.lab_connection.json의 id와 라벨 hyd.practice.id가 같은 컨테이너, docker rm -f -v)와 함께 지운다.
const OUT = 'D:/work/피지컬_AI_사관학교/workspace/강의제작/산출물/';
export const LABS = {
 i206: {dir: 'D:/HYD-Practice/i206p-de28cdbd/ontology-lab', zip: OUT + '통합반/실습/02회차/랩/ontology-lab.zip', features: 13, cues: '통합_02_06_온톨로지설계_큐.json'},
 i207: {dir: 'D:/HYD-Practice/i207p-3b60ca65/graph-lab', zip: OUT + '통합반/실습/02회차/랩/graph-lab.zip', features: 6, cues: '통합_02_07_그래프구현_큐.json'},
 i305: {dir: 'D:/HYD-Practice/i305p-72d62c92/action-criteria-lab', zip: OUT + '통합반/실습/03회차/랩/action-criteria-lab.zip', features: 7, cues: '통합_03_05_조치기준_큐.json'},
 i306: {dir: 'D:/HYD-Practice/i306p-35a16aa0/judgement-lab', zip: OUT + '통합반/실습/03회차/랩/judgement-lab.zip', features: 5, cues: '통합_03_06_판정기능과성과견주기_큐.json'},
 p207: {dir: 'D:/HYD-Practice/p207p-2a7e8165/ontology-lab', zip: OUT + '실전반/실습/02회차/랩/ontology-lab.zip', features: 5, cues: '실전_02_07_온톨로지설계_큐.json'},
 p208: {dir: 'D:/HYD-Practice/p208p-0b761866/graph-lab', zip: OUT + '실전반/실습/02회차/랩/graph-lab.zip', features: 5, cues: '실전_02_08_그래프구현_큐.json'},
 p209: {dir: 'D:/HYD-Practice/p209p-d3849a15/condition-table-lab', zip: OUT + '실전반/실습/02회차/랩/condition-table-lab.zip', features: 5, cues: '실전_02_09_조치조건표_큐.json'},
 p305: {dir: 'D:/HYD-Practice/p305p-a187ceba/action-review-lab', zip: OUT + '실전반/실습/03회차/랩/action-review-lab.zip', features: 5, cues: '실전_03_05_조치검토_큐.json'},
 // wb = 새 06-1(바이브 코딩 모범 패턴) · wd = 새 06-2(질문에 답하는 스키마 짓기) — 설계 랩을 편마다 따로 푼 폴더에서 편 폴더의 단계표(합성/통합_02_06-1 · 06-2/단계표.md)로 찍는다.
 // 06-2는 새 대화로 열어 06-1의 대화를 잇지 않으므로, 06-1 대화가 06-2의 새 대화 화면 「Tasks」 목록에 뜨지 않게 폴더를 나눈다. 큐 파일은 대본을 쓴 뒤 큐만들기.py가 만든다(그 전에는 없어도 단계표가 대본 전이면 찍힌다 — 단계실행.mjs 큐파일).
 wb: {dir: 'D:/HYD-Practice/wbp-bc451b14/ontology-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/ontology-lab_v107_bc451b14.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/ontology-lab_실전_v107_c7606433.zip', features: 4, cues: '통합_02_06-1_바이브코딩모범패턴_큐.json', readme: false, extra: false},
 wd: {dir: 'D:/HYD-Practice/wdp-bc451b14/ontology-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/ontology-lab_v107_bc451b14.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/ontology-lab_실전_v107_c7606433.zip', features: 4, cues: '통합_02_06-2_스키마짓기_큐.json', readme: false, extra: false},
 // wn = 07(스키마대로 원자료를 그래프 DB에 넣는 기능, 편 폴더 합성/통합_02_07새) · xd · xg = 실전반 06-2 · 07 추가 단계편(편 폴더 합성/실전_02_06-2덧 · 실전_02_07덧).
 // wb · wd · wn의 ZIP은 녹화한 판(통합반 v107 — 반마다 나눈 ZIP이라 extra/가 없다: extra: false)을 녹화 원본 자리에 복사해 둔 것이고, plus는 그때의 실전반 ZIP이다. 산출물의 ZIP은 v108이고 다른 곳은 AGENTS.md 첫 줄의
 // 「PowerShell에서는 Get-Content -Encoding UTF8로 읽는다」 하나와 가이드의 06-1 부탁 글 둘뿐이다(2026-12-17) — 규칙 파일 안은 영상에 나오지 않아 06-2 · 07은 다시 찍지 않았고, 06-1은 7장부터 새 규칙 파일과 새 부탁 글로 다시 찍었다. 추가 단계편은 통합반 편을 끝까지 찍은
 // 그 촬영 폴더(wd · wn)에서 이어 찍으므로 xd · xg 줄도 같은 폴더를 가리키고, 되돌리기 xd-reset · xg-reset이 그 폴더에 실전반 몫을 얹는다(3회차 ca · xa와 같은 꼴).
 wn: {dir: 'D:/HYD-Practice/wnp-60033586/graph-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/graph-lab_v107_60033586.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/graph-lab_실전_v107_01301e84.zip', features: 6, cues: '통합_02_07_넣는기능_큐.json', readme: false, extra: false},
 xd: {dir: 'D:/HYD-Practice/wdp-bc451b14/ontology-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/ontology-lab_v107_bc451b14.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/ontology-lab_실전_v107_c7606433.zip', features: 4, cues: '실전_02_06-2덧_새설비넓히기_큐.json', readme: false, extra: false},
 xg: {dir: 'D:/HYD-Practice/wnp-60033586/graph-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/graph-lab_v107_60033586.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/graph-lab_실전_v107_01301e84.zip', features: 6, cues: '실전_02_07덧_새설비더하기_큐.json', readme: false, extra: false},
 // wo = 이미 낸 옛 06-2(v64 설계 랩, 구간 모듈 segs/wo-*.mjs)를 찍은 폴더다. 새 06-2(wd)가 그 영상을 갈음하므로, 새 판을 학생에게 낸 뒤 이 줄 · wo-*.mjs · 그 폴더를 함께 지운다(그 전까지는 옛 판을 고칠 길로 둔다).
 // 07(wg)은 이 폴더의 모델을 가져가지 않고 그래프 랩 ZIP에 든 모델을 쓴다(07 대본 wg0202).
 // wo · wg의 ZIP은 녹화한 판(v68-lab)을 녹화 원본 자리에 복사해 둔 것이다(2026-12-01): 산출물의 ZIP은 v69-lab(가드레일)으로 바뀌어 촬영 폴더 지문(12a5d8ec · f8e42da6)과 다르다. 영상 화면에 나오는 빈 틀 · 자료 · AGENTS.md 앞줄은 v69와 같은 바이트다.
 wo: {dir: 'D:/HYD-Practice/wvp-12a5d8ec/ontology-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/ontology-lab_v68_12a5d8ec.zip', features: 7, cues: '통합_02_06-2_온톨로지설계_큐.json', readme: false},
 wg: {dir: 'D:/HYD-Practice/wgp-f8e42da6/graph-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/graph-lab_v68_f8e42da6.zip', features: 7, cues: '통합_02_07_그래프구현과검증_큐.json', readme: false},
 // ws = 06-2 4장을 랩 한 바퀴 5분으로 줄인 예시(판정/샘플5분_대본.md). 폴더는 06-2 2 · 3장을 학생 역 Codex로 마친 상태로 만든 뒤 쓰고(app/features의 표를 Codex가 채웠다), 그 상태의 사본을 옆 폴더 _3장끝/에 둔다.
 // resetLab은 output/을 지우므로 첫 구간(결과 화면) 전에 녹화 밖에서 python run.py design을 다시 돌린다. 요청 구간을 다시 찍으려면 _3장끝/의 features를 되돌려 놓는다.
 ws: {dir: 'D:/HYD-Practice/wsp-c9e8ebbb/ontology-lab', zip: OUT + '통합반/실습/02회차/랩/ontology-lab.zip', features: 6, cues: '통합_02_샘플5분_큐.json', readme: false},
 // ca · cj = 새 3회차 05 · 06(편 폴더 합성/통합_03_05 · 통합_03_06). 2026-12-16부터 반마다 실습 ZIP이 달라(통합반 = 실전반 − 실전반 몫, workspace 269e041d)
 // 촬영 폴더는 통합반 ZIP(extra: false)이고, plus는 덧붙이는 반(실전반)의 ZIP이다. 실전반 영상은 통합반 영상에 덧붙임을 이어 붙인 한 영상이라(강의 README 「이 강의」) 공통 편은 한 번만 찍고,
 // 덧붙임 편(실전_03_05덧 · 실전_03_06덧, 구간 · 큐 머리 xa · xj — 같은 접두)의 되돌리기가 그 폴더에 실전반 몫(extra/ · 규칙 파일 끝 줄 — plusOverlay)을 얹은 뒤 그 끝 화면에서 잇는다.
 // ZIP이 바뀌면 새 폴더에 풀어 zip · dir를 함께 고친다. 옛 3회차 줄(i305 · i306 · p305 · p307 · p308)은 옛 판 지울 목록에 든다.
 // ca의 ZIP은 녹화한 판(v32)이다. 산출물 판(통합반 v34 · 실전반 v35)과는 app/utils/tables.py(조건에 번호와 이름을 함께 적어도 알림 없이 읽음) · 가이드 · 실전반 규칙 파일 끝 줄이 다르다 —
 //   표 읽기가 다른 05 결과 화면 두 구간(ca-09c · ca-10)은 v34 표 읽기로 다시 만든 결과로 찍었다.
 ca: {dir: 'D:/HYD-Practice/cap-89438b41/action-criteria-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_3회차/통합반-action-criteria-lab-v32.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_3회차/실전반-action-criteria-lab-v32.zip', features: 4, cues: '통합_03_05_SOP와결정표_큐.json', readme: false, extra: false},
 cj: {dir: 'D:/HYD-Practice/cjp-4d650915/judgement-lab', zip: OUT + '통합반/실습/03회차/랩/judgement-lab.zip', plus: OUT + '실전반/실습/03회차/랩/judgement-lab.zip', features: 6, cues: '통합_03_06_판단기능과성과견주기_큐.json', readme: false, extra: false},
 // ie · ib · iu = 4회차 VS Code 1~4의 랩 폴더 셋(추출 · 넣기 · 갱신). VS Code 1 = ie(합성/통합_04_04) · VS Code 2 = ib(통합_04_05 — 이을 자리와 볼 줄) · VS Code 3 = ib(통합_04_06 — 검토와 넣기, 2의 끝에서 잇는다) · VS Code 4 = iu(통합_04_07 — 갱신)이다.
 // is = VS Code 5(통합_04_08 — 매뉴얼 열아홉 편으로 돌려 보기). 편 폴더는 영상마다 하나이고, 단계표 한 장이 랩 폴더 하나를 받는다.
 // 반마다 실습 ZIP이 달라(위 ca · cj와 같은 꼴) 촬영 폴더는 통합반 ZIP(extra: false)이고 plus는 실전반 ZIP이다. 덧붙임 편(실전_04_04덧 · 04_06덧 · 04_07덧, 구간 · 큐 머리 xe · xl · xu)의
 // 되돌리기(segs/ingest4.mjs overlayExtra4)가 통합반 편 끝 폴더에 실전반 몫(extra/ · 규칙 파일 · 추가 단계에서만 치는 명령)을 얹은 뒤 그 끝 화면에서 잇는다.
 // 그 편 첫 부탁에서 Codex가 extra/의 자료를 data/의 같은 자리에 넣으므로, ie · ib · iu 되돌리기는 ZIP과 다른 파일을 모두 ZIP 판으로 돌린다.
 // cues는 그 랩의 첫 영상 큐 파일이다(통합_04_06 표와 덧 표는 표 머리 「- 큐 파일:」로 제 큐 파일을 준다). 큐 파일은 녹화 뒤 큐만들기.py가 만든다.
 // 지금 ZIP은 확정 대본에 맞춘 실습시작(workspace 628bfb79, 넣기 랩은 부탁 05-1에 판정 표에 새 줄을 넣으라는 말을 더한 판)으로 지은 판을 녹화ZIP_4회차/에 옮긴 것이다(2026-12-22, 이름 끝이 sha256 앞 8자리). 산출물에 --apply한 뒤 바이트가 같으면 zip · plus만 그 자리로 고치고, 바뀌면 새 폴더에 풀어 dir도 고친다.
 // iu의 ZIP(앞 실습 몫 — 넣는 기능 · 판정 표)은 강사 판이다. 통합_04_06 녹화 판으로 다시 지어 그래프 이름을 이을지는 그 편을 녹화한 뒤에 정하고, 다시 지으면 새 폴더에 풀어 이 줄을 고친다.
 ie: {dir: 'D:/HYD-Practice/iep-e9b818c2/ingest-extract-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_4회차/통합반-ingest-extract-lab-98252a5c.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_4회차/실전반-ingest-extract-lab-f72efcae.zip', features: 4, cues: '통합_04_04_매뉴얼골라나누고뽑기_큐.json', readme: false, extra: false},
 ib: {dir: 'D:/HYD-Practice/ibp-36c5fb22/ingest-load-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_4회차/통합반-ingest-load-lab-f1349f78.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_4회차/실전반-ingest-load-lab-64618462.zip', features: 12, cues: '통합_04_05_이을자리찾고볼줄고르기_큐.json', readme: false, extra: false},
 iu: {dir: 'D:/HYD-Practice/iup-0dba36ba/ingest-update-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_4회차/통합반-ingest-update-lab-0dba36ba.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_4회차/실전반-ingest-update-lab-71590887.zip', features: 13, cues: '통합_04_07_새매뉴얼로갱신하기_큐.json', readme: false, extra: false},
 is: {dir: 'D:/HYD-Practice/isp-a170cea9/ingest-update-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_4회차보기/ingest-update-lab_열아홉편_a170cea9.zip', features: 14, cues: '통합_04_08_열아홉편으로돌려보기_큐.json', readme: false, extra: false},
 // ag · ha = 새 5회차 VS Code 1 · 2(원인 후보를 좁히는 에이전트 만들기 · 할 일까지 추천해 넘기게 키우기, 편 폴더 합성/통합_05_04 · 통합_05_06).
 // 실전반 덧붙임 편(실전_05_04덧 · 실전_05_06덧, 구간 · 큐 머리 xn · xh)도 같은 접두를 써서 통합반 편 녹화가 끝난 촬영 폴더에서 이어 찍는다. 두 반은 반마다 실습 ZIP을 받아(2026-12-16 「반으로 나누셈」) 촬영 폴더는 통합반 ZIP이고, 덧붙임 자료(extra/)와 그것을 가리키는 규칙 파일 끝 줄은 실전반 ZIP(plus)에만 있다 — 덧붙임 편 되돌리기가 그 몫을 얹은 뒤 잇는다(3회차 ca와 같은 꼴, extra: false).
 // 두 반 ZIP은 녹화 전 시험을 마친 시험 사본(build_session5_projects --dest, 5회차 작업 폴더 랩_w17 — 2026-12-22 확정 대본의 새 장면(걸음 한도 · 기준 바꾸기 · 찾은 문제 고치기)이 든 가이드, 조치 방법마다 매뉴얼 절 · 첫머리 글이 든 그래프)을 녹화ZIP_5회차/에 옮긴 것이다. 산출물에 --apply한 뒤 바이트가 같으면 zip · plus만 그 자리로 고치고, 바뀌면 새 폴더에 풀어 dir도 고친다.
 ag: {dir: 'D:/HYD-Practice/agp-f653dd5e/cause-agent-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_5회차/통합반-cause-agent-lab-w26.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_5회차/실전반-cause-agent-lab-w26.zip', features: 4, cues: '통합_05_04_원인후보좁히는에이전트_큐.json', readme: false, extra: false},
 ha: {dir: 'D:/HYD-Practice/hap-de1a1896/handover-agent-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_5회차/통합반-handover-agent-lab-w25.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_5회차/실전반-handover-agent-lab-w25.zip', features: 6, cues: '통합_05_06_할일까지추천하게키우기_큐.json', readme: false, extra: false},
 // sv · mv = 새 6회차 VS Code 1 · 2(경보 방법을 스킬로 나누고 점검 스킬 더하기 · 점검 기록 도구를 MCP 서버로 짓고 여러 에이전트에 연결하기, 편 폴더 합성/통합_06_04 · 통합_06_06).
 // 실전반 덧붙임 편(실전_06_04덧 · 실전_06_06덧, 구간 · 큐 머리 sd · md)도 같은 접두를 써서 통합반 편 녹화가 끝난 촬영 폴더에서 이어 찍는다.
 // sv는 5회차 ag와 같은 꼴이다 — 촬영 폴더는 통합반 ZIP(extra: false)이고, 실전반 ZIP(plus)에만 있는 몫(extra/followup_memo_overdue.md · 규칙 파일 끝 줄)은 sd-reset.mjs가 얹는다.
 // mv는 실전반에만 주는 자료가 없어 두 반 ZIP이 바이트까지 같다(plus 없음) — md는 되돌리기 없이 그 끝 화면에서 그대로 잇는다.
 // app/features 안에 폴더(skills/ · maintenance_team/)가 있어 features는 맨 위 항목 수다. mv ZIP은 랩 폴더 옆에 정비 시스템(maintenance-system/)을 함께 담아, 같은 자리에 함께 푼다.
 // ZIP은 정본 생성기(2026-12-24 — 가이드를 웹으로만 내어 ZIP에서 뺀 판)로 지은 것(build_session6_projects --dest)을 녹화ZIP_6회차/에 옮긴 것이다(이름 끝은 통합반 ZIP sha256 앞 8자리). 2026-12-24 녹화는 이 폴더의 app/ui/agent_page.py만 새 판(에이전트가 쉼표로 이어 쓴 글도 표로 보인다)으로 바꿔 넣고 했고, 산출물의 ZIP과 다른 파일은 그것 하나다. 한 구간만 다시 찍을 때는 터미널에 보이는 폴더 이름이 앞뒤와 이어지게 이 폴더를 그대로 쓰고, 편 전체를 새로 찍을 때만 산출물 ZIP으로 바꾼다.
 sv: {dir: 'D:/HYD-Practice/svp-ef6c36a1/skill-agent-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_6회차/통합반-skill-agent-lab-ef6c36a1.zip', plus: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_6회차/실전반-skill-agent-lab-ef6c36a1.zip', features: 10, cues: '통합_06_04_경보방법을스킬로나누고점검스킬더하기_큐.json', readme: false, extra: false},
 mv: {dir: 'D:/HYD-Practice/mvp-3d69b482/mcp-agent-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_6회차/mcp-agent-lab-3d69b482.zip', features: 9, cues: '통합_06_06_점검기록도구를MCP서버로짓고여러에이전트에연결하기_큐.json', readme: false, extra: false},
 // qz · br · sk = 7회차 VS Code 다섯 편의 실습 폴더 셋 — 퀴즈(7-1) · 업무(7-2와 7-3) · 문서 스킬(7-4와 7-5), 편 폴더 합성/통합_07_01 ~ 05. 뒤 편(7-3 · 7-5)은 앞 편이 끝난 파일을 그대로 쓰며 화면만 되돌리고(resetLab keep)
 // 단계표 머리 「- 큐 파일:」로 제 큐 파일을 준다. 두 반이 같은 ZIP을 받는다(덧붙임 없음). br ZIP은 생성기의 배포/ 판을
 // 녹화 원본 자리에 복사해 둔 것이라 남에게 주거나 올리지 않는다. sk는 data/ · make-document/만 있는 폴더라 bare: true(app/ · run.py를 찾지 않는다). 로그인과 넣은 스킬은 녹화용 홈에 남는다(personal7.mjs).
 qz: {dir: 'D:/HYD-Practice/qzp-8e8a9d3d/quiz-agent-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_7회차/quiz-agent-lab-8e8a9d3d.zip', features: 2, cues: '통합_07_01_퀴즈에이전트_큐.json', readme: false, extra: false},
 br: {dir: 'D:/HYD-Practice/brp-619297af/office-agent-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_7회차/office-agent-lab-619297af.zip', features: 4, cues: '통합_07_02_회사원의금요일_오전_큐.json', readme: false, extra: false},
 sk: {dir: 'D:/HYD-Practice/skp-3756c37a/document-skill-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_7회차/document-skill-lab-3756c37a.zip', features: 0, bare: true, cues: '통합_07_04_가져가는스킬_써보기_큐.json', readme: false, extra: false},
 // na = 8회차 VS Code 다섯 편과 실전반 추가 단계가 차례로 이어 쓰는 실습 폴더 하나(편 폴더 합성/통합_08_03 ~ 07 · 실전_08_07덧, 큐 머리 na ~ ne · nf). 편마다 단계표 머리 「- 큐 파일:」로 제 큐 파일을 준다.
 // 두 반이 같은 ZIP을 받는다(덧붙임 자료 없음). ZIP은 랩 폴더 옆에 정비 시스템 · 지난 밤 · 어젯밤 자료를 함께 담아 같은 자리에 함께 푼다. 되돌리기는 night8.mjs 머리말. app/features 안에 폴더가 있어 features는 맨 위 항목 수다.
 na: {dir: 'D:/HYD-Practice/nap-0dda044b/night-alarm-lab', zip: 'D:/work/피지컬_AI_사관학교/작업/촬영/vscode/녹화ZIP_8회차/night-alarm-lab-0dda044b.zip', features: 8, cues: '통합_08_03_경보묶기_큐.json', readme: false, extra: false},
};
// 쉼(영상 V-14). 큐 사이 쉼 cue는 ../ctrl.mjs의 기본 gap과 같은 값이고, labUi의 ctx.say가 큐마다 이 값을 gap으로 준다.
// 구간 경계: 구간 끝 말 뒤 tail(400ms)을 두고 끝나고, 다음 구간의 첫 큐는 앞 말이 없어 gap이 먹지 않는다 — 그래서 01이 아닌 구간의 첫 큐 앞에 segment − tail을 쉬어 경계 쉼을 segment로 맞춘다.
// 녹화는 이 쉼을 자지 않고 닻에 값으로 남긴다(큐 시작 cue_start의 gap · lead, 결과 뒤 settled의 rest, 구간 끝 seg_end의 tail) — 합칠 때 그 값으로 쉰다.
export const PAUSE = {cue: 1300, result: 2000, segment: 2300, tail: 400};
// 말에 맞춘 쉼 ms: 녹화는 앞 조작 뒤 화면이 서기를 기다려 그 자리에 rest로 남기고(합칠 때 쉰다), 리허설은 말이 없으니 쉬지 않는다.
export const rest = (ctx, ms) => ctx.silent ? ctx.settle({rest: ms}) : null;
// 조작 결과(열린 탭 · 터미널 프롬프트 · 실행 출력)가 화면에 뜬 것을 확인한 뒤 다음 말 전에 쉰다(리허설은 결과가 그려지도록 실제로 쉰다)
export const afterResult = ctx => ctx.silent ? rest(ctx, PAUSE.result) : ctx.sleep(PAUSE.result);
// 지금 큐의 말이 끝난 뒤에 할 조작 앞: 녹화는 화면이 서기를 기다려 닻 speech_end를 남긴다(합칠 때 그 큐의 말 끝까지 그 자리를 멈춰 늘린다). 리허설은 기다리지 않는다.
export async function speechEnd(ctx) { if (!ctx.silent) return; await ctx.settle(); ctx.anchor('speech_end'); }
// 구간 끝(구간 모듈이 남은 그림을 걷기 직전): 화면이 선 뒤 지금 큐의 말 끝을 적고, 화면이 다시 설 때까지(../ctrl.mjs ctx.stand — Codex가 일하는 중에 끝나는 구간 06-2 wo-04d · wo-06d도
// 잠깐씩 서는 틈을 기다린다) 기다려 구간 끝을 적는다 — 맞추기가 남은 말만큼 그 화면을 멈춰 늘린다. 한도 안에 서지 않으면 seg_end에 still: false(measure.py가 짚는다).
// 돌려주는 값 = 자를 자리(result.cut — 합칠 때 그 자리에 tail만큼 더 보인 뒤가 끝). 리허설은 null(자를 자리가 없다). ../단계조작.mjs 끝맺기(단계 실행기 · wo-common · wg-common 구간 틀)가 부른다.
export async function segEnd(ctx) { if (!ctx.silent) return null; await speechEnd(ctx); const s = await ctx.stand(); return Math.round(ctx.anchor('seg_end', {tail: PAUSE.tail, always: true, ...(s.still ? {} : {still: false})}).rec); }
export const cueKey = id => { const m = /^([a-z]+\d*)-(\d{2})/.exec(id) || /^([a-z]+)(\d{2})\d{2}$/.exec(id); if (!m) throw Error('큐 id 꼴이 아님: ' + id + ' (segs/lab-common.mjs cueKey)'); return {key: m[1], seg: m[2]}; };
const labOf = key => { const l = LABS[key]; if (!l) throw Error('LABS에 없는 접두: ' + key + ' (segs/lab-common.mjs)'); return l; };

// 찾는 함수가 돌려준 좌표에 이름과 그 대상이 보여야 할 영역(box)을 붙여 둔다. labUi의 짚기 · 클릭이 같은 좌표를 받으면 이 이름과 영역으로 잰다.
const aimed = (ctx, name, q) => { (ctx.__aims ??= []).push({...q, name}); if (ctx.__aims.length > 16) ctx.__aims.shift(); return {x: q.x, y: q.y}; };
// 터미널에서 글이 text를 담은 마지막 줄의 앞쪽
export const termLine = (c, ctx, text) => c.serial(() => ctx.p.evaluate(text => {
 const rows = [...document.querySelectorAll('.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *)')].find(r => r.closest('.terminal-wrapper').getBoundingClientRect().height > 0);
 if (!rows) throw Error('터미널 줄을 DOM에서 읽을 수 없음 — terminal.integrated.gpuAcceleration을 off로');
 const l = [...rows.children].filter(d => d.textContent.includes(text)).pop();
 if (!l) throw Error('터미널 줄 없음: ' + text);
 const b = l.getBoundingClientRect(), w = rows.closest('.terminal-wrapper').getBoundingClientRect();
 return {x: b.x + 120, y: b.y + b.height / 2, box: {left: w.left, top: w.top, right: w.right, bottom: w.bottom}};
}, text)).then(q => aimed(ctx, '터미널 줄 ~' + text, q));
// 터미널 굴리기 — 터미널은 DOM에 보이는 줄만 그린다. 출력이 터미널 높이보다 길어 짚을 줄이 화면 밖일 때, 터미널 위에서 휠(한 번에 세 줄쯤)을 굴려 그 줄을 칸 위쪽에 세운다.
// 보인다 = 그 줄이 터미널 칸 안에 있고, 위에 붙어 남는 명령 줄(sticky scroll — 굴려도 맨 위에 서는 「PS …> python run.py …」)에 덮이지 않는다.
// 덮인 줄까지 보인다고 치면 굴림이 그 줄을 맨 윗줄에 세워 명령 줄 밑에 숨기고, 그 줄의 강조가 명령 줄 위에 그려졌다(07덧 xg0403 · 화면 대조 12-16).
const termView = (c, ctx, text) => c.serial(() => ctx.p.evaluate(text => {
 const w = [...document.querySelectorAll('.terminal-wrapper')].find(w => w.getBoundingClientRect().height > 0); if (!w) throw Error('보이는 터미널이 없음');
 const wb = w.getBoundingClientRect(), st = [...w.querySelectorAll('.terminal-sticky-scroll')].map(e => e.getBoundingClientRect()).filter(b => b.height > 0);
 const top = Math.max(wb.top, ...st.map(b => b.bottom)) - 1, rows = [...w.querySelectorAll('.xterm-rows:not(.terminal-sticky-scroll *) > div')].map(d => ({t: d.textContent.replace(/\u00a0/g, ' '), b: d.getBoundingClientRect()}));
 const shown = rows.filter(r => r.b.top >= top && r.b.bottom <= wb.bottom + 1);
 return {at: text == null ? -1 : shown.findIndex(r => r.t.includes(text)), last: rows.map(r => r.t.trimEnd()).filter(Boolean).at(-1) ?? '', key: rows.map(r => r.t).join('\n'), x: wb.x + wb.width * 0.6, y: wb.y + wb.height / 2};
}, text));
// 휠 한 번 — 줄이 바뀌어 그려질 때까지(0.3초 안) 기다려 다음 화면을 돌려준다. 바뀌지 않으면 끝에 닿은 것이다(moved: false)
//   k = 잇달아 굴리는 수(터미널은 휠 값이 커도 한 번에 세 줄이다). 열 번을 굴려도 찾지 못하면 네 번씩(열두 줄) 굴린다 — 칸이 열여섯 줄이라 줄을 건너뛰지 않는다. 여섯 서버의 도구 목록(370줄, 7회차 VS Code 2)은 세 줄씩 여든 번으로 맨 위에 닿지 않았고 영상에서도 길었다(2026-12-26)
const termWheel = async (c, ctx, text, v, down, k = 1) => {
 await c.serial(async () => { for (let i = 0; i < k; i++) await ctx.p.mouse.wheel(0, down ? 120 : -120); }); await ctx.sleep(110);
 for (let i = 0; ; i++) { const n = await termView(c, ctx, text); if (n.key !== v.key) return {...n, moved: true}; if (i >= 5) return {...n, moved: false}; await ctx.sleep(40); }
};
// 그 줄이 보이게 굴린다. 맨 아래에 있으면 위로 찾고, 이미 위로 굴려 둔 터미널이면 먼저 아래로 찾는다 — 전에는 늘 위로만 찾아, 다음 결과로 내려가려면 「터미널 맨 아래로」를 거쳐야 했고
//   볼 자리를 지나 맨 아래까지 내려갔다가 다시 올라오는 것이 영상에 찍혔다(2회차 07 · 07덧, 화면 대조 12-17 — 말이 나올 때 엉뚱한 질문의 결과가 보였다).
//   top이면 그 줄이 이미 보여도 칸 위쪽에 설 때까지 내린다 — 이어지는 여러 줄을 한 화면에서 함께 짚을 때(8회차 5편 morning의 「사건 1 ~ 4」는 열다섯 줄짜리 칸에서 둘만 보였다)
export async function termScrollTo(c, ctx, text, prompt, top = false) {
 let v = await termView(c, ctx, text); if (v.at >= 0 && !(top && v.at > 2)) return;
 await c.move(v.x, v.y); await c.gate();
 const atEnd = () => v.last.endsWith(prompt);
 for (let n = 0; n < 80 && v.at < 0 && !atEnd() && v.moved !== false; n++) v = await termWheel(c, ctx, text, v, true, n < 10 ? 1 : 4);
 if (v.at >= 0) {   // 아래에서 들어온 줄은 칸 맨 아래에 걸린다 — 위쪽에 설 때까지 더 내리고, 지나쳤으면 한 번 되돌린다
  while (v.at > 2 && !atEnd()) { const n = await termWheel(c, ctx, text, v, true); if (!n.moved) break; if (n.at < 0) { v = await termWheel(c, ctx, text, n, false); break; } v = n; }
  if (v.at < 0) throw Error('터미널을 내리다 줄을 지나침: ' + text + ' (segs/lab-common.mjs termScrollTo)');
  return;
 }
 v.moved = true; for (let n = 0; n < 80 && v.at < 0 && v.moved; n++) v = await termWheel(c, ctx, text, v, false, n < 10 ? 1 : 4);   // 넣기 출력(90줄, 2회차 07 load)의 맨 위 절은 20번으로 닿지 않았다(2026-12-16)
 if (v.at < 0) throw Error('터미널을 굴려도 줄이 보이지 않음: ' + text);
}
// 위로 굴린 터미널을 맨 아래(보이는 마지막 줄이 빈 프롬프트, prompt가 null이면 명령이 도는 중이라 더 내려가지 않을 때)까지 휠로 내린다 — 다음 명령은 프롬프트 줄을 눌러 치고, 구간 끝 화면은 늘 맨 아래다(단계실행 「터미널 맨 아래로」)
export async function termScrollDown(c, ctx, prompt) {
 let v = await termView(c, ctx, null); const atEnd = () => prompt != null && v.last.endsWith(prompt); if (atEnd()) return;
 await c.move(v.x, v.y); await c.gate();
 for (let n = 0; n < 80 && !atEnd(); n++) { v = await termWheel(c, ctx, null, v, true, n < 10 ? 1 : 4); if (!v.moved) break; }
 if (prompt != null && !atEnd()) throw Error('터미널을 굴려도 맨 아래(빈 프롬프트 「' + prompt + '」)로 가지 않음');
}
// 보이는 터미널에 text가 담긴 줄이 뜰 때까지 기다린다(뒤에 가려진 터미널의 줄은 세지 않는다 — 둘째 터미널을 열 때 첫 터미널의 프롬프트를 보고 지나갔다, 6회차 VS Code 2)
export const termWait = (ctx, text, timeout = 15000) => ctx.waitFor('[...([...document.querySelectorAll(".terminal-wrapper")].find(w => w.getBoundingClientRect().height > 0)?.querySelectorAll(".xterm-rows:not(.terminal-sticky-scroll *) > div") ?? [])].some(d => d.textContent.includes(' + JSON.stringify(text) + '))', timeout);
// 편집기에서 글이 text로 시작하는 줄의 앞쪽(영역 = 편집기의 보이는 줄 칸 — 미리 그려 둔 줄이라도 그 칸 밖이면 화면 밖이다)
export const lineAt = (c, ctx, text) => c.serial(() => ctx.p.evaluate(text => {
 const l = [...document.querySelectorAll('.editor-instance .view-lines .view-line')].find(e => e.textContent.replace(/\u00a0/g, ' ').startsWith(text));
 if (!l) throw Error('줄 없음: ' + text);
 const b = l.getBoundingClientRect(), w = (l.closest('.editor-scrollable') || l.closest('.monaco-editor')).getBoundingClientRect();
 return {x: b.x + 60, y: b.y + b.height / 2, box: {left: w.left, top: w.top, right: w.right, bottom: w.bottom}};
}, text)).then(q => aimed(ctx, '편집기 줄 ' + text, q));
// 탐색기 맨 위 랩 폴더 이름
export const rootHeader = (c, ctx) => c.serial(() => ctx.p.evaluate(() => { const b = document.querySelector('.pane-header[aria-label^="Explorer Section:"] .title').getBoundingClientRect(); return {x: b.x + 20, y: b.y + b.height / 2}; })).then(q => aimed(ctx, '탐색기 폴더 이름', q));
// 탐색기 줄의 접기 화살표 쪽(이름 위에 오래 두면 경로 툴팁이 아래 줄을 가린다 — 촬영준비 함정)
export const row = async (c, name, level) => { const q = await c.explorerRow(name, level); return aimed(c.ctx ?? {}, '탐색기 ' + name, {x: q.x - 34, y: q.y, box: c.ctx?.__aims?.at(-1)?.box}); };
// 탐색기 행 찾기(페이지 안에서 부르는 글) — name은 이름이거나 랩 폴더 기준 경로(「extra/model」). 경로면 그 행의 조상 행 이름까지 맞는 행만 고른다:
// 이름 · 깊이만으로는 data/model과 extra/model처럼 같은 깊이의 같은 이름 폴더를 가르지 못해 07덧 1장 「폴더 펴기 extra/model」이 멈췄다(2026-12-16).
// 조상은 목록에서 그 행보다 위에 있는 한 단계 얕은 행이다(탐색기는 펼친 차례대로 그린다).
const ROWS_IN_PAGE = "((name, level) => { const parts = String(name).split('/'), leaf = parts.at(-1), stack = [], out = []; for (const e of document.querySelectorAll('.explorer-folders-view .monaco-list-row')) { const l = Number(e.getAttribute('aria-level')), n = e.querySelector('.label-name')?.textContent.trim(); stack.length = Math.max(0, l - 1); stack[l - 1] = n; if (l === Number(level) && n === leaf && parts.slice(0, -1).every((q, i) => stack[l - parts.length + i] === q)) out.push(e); } return out; })";
const rowsJs = (name, level) => ROWS_IN_PAGE + '(' + JSON.stringify(name) + ', ' + JSON.stringify(level) + ')';
export const rowSeen = (ctx, name, level) => ctx.waitFor(String(name).includes('/') ? rowsJs(name, level) + '.length === 1' : '[...document.querySelectorAll(".explorer-folders-view .monaco-list-row")].some(e => e.getAttribute("aria-level") === "' + level + '" && e.innerText.trim() === ' + JSON.stringify(name) + ')', 15000);
// 결과 화면: 표에서 첫 칸 글이 name인 줄의 n번째 칸 · 글이 text로 시작하는 제목
export const cell = (c, ctx, name, n = 0) => c.serial(() => ctx.p.evaluate(({name, n}) => {
 const tr = [...document.querySelectorAll('tr')].filter(r => r.cells[0]?.textContent.trim() === name);
 if (tr.length !== 1) throw Error('표 줄이 ' + tr.length + '개: ' + name);
 const b = tr[0].cells[n].getBoundingClientRect(); return {x: b.x + 30, y: b.y + b.height / 2};
}, {name, n})).then(q => aimed(ctx, '표 ' + name + ' 칸 ' + n, q));
export const heading = (c, ctx, text, sel = 'h3') => c.serial(() => ctx.p.evaluate(({text, sel}) => { const e = [...document.querySelectorAll(sel)].find(x => x.textContent.startsWith(text)); if (!e) throw Error('제목 없음: ' + text); const b = e.getBoundingClientRect(); return {x: b.x + 40, y: b.y + b.height / 2}; }, {text, sel})).then(q => aimed(ctx, '제목 ' + text, q));
export const inView = (q, h = 1037) => { if (q.y < 0 || q.y > h - 10) throw Error('화면 밖 대상: ' + JSON.stringify(q)); return q; };
export const exists = (ctx, path) => ctx.fs.stat(path).then(() => true, () => false);

// 01구간 첫 화면 검사: README.md 탭, 랩 폴더 이름, 화면 폭 · 배율(../config.json viewport), output 없음, 빈 Codex 새 대화, 신뢰됨, 오류 상자 없음.
// 화면 글은 ctx.p.text()로 읽는다 — Codex 새 대화 화면의 글은 웹뷰 iframe 안에 있어 바깥 문서의 DOM으로는 읽히지 않는다(../page.mjs).
export async function firstView(c, ctx, root) {
 const view = await c.serial(() => ctx.p.evaluate(() => ({
  w: innerWidth, h: innerHeight, dpr: devicePixelRatio,
  title: document.querySelector('.tabs-container .tab.active .label-name')?.textContent,
  root: document.querySelector('.pane-header[aria-label^="Explorer Section:"]')?.innerText,
  rows: [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].map(e => e.innerText.trim()),
  terminal: [...document.querySelectorAll('.terminal-wrapper')].some(w => w.checkVisibility()),
 })));
 if (view.title !== 'README.md' || view.root?.toLowerCase() !== root || view.w !== VIEW_W || Math.abs(view.dpr - 1.25) > 0.01 || view.rows.includes('output') || view.terminal) throw Error('첫 화면 조건 불일치(화면 폭 기대 ' + VIEW_W + '): ' + JSON.stringify(view));
 const snap = await c.serial(() => ctx.p.text());
 if (!isNewChat(snap) || snap.includes('Intelligence') || snap.includes('Restricted Mode') || snap.includes('Unable to send message')) throw Error('빈 Codex 새 대화 · 모델 · 폴더 신뢰를 먼저 확인합니다.');
 return view;
}

// Codex 칸이 빈 새 대화 화면인가: 입력칸 안내 글이 있고 앞 답의 「Worked for Ns」 줄이 없다. 계정의 요금제와 상관없는 글만 본다 — 무료 계정에만 있는 「Get Plus」 단추로
//   알아보던 판은 Plus로 올린 계정에서 되돌리기가 60초 뒤 멈췄다(2026-12-19 luna2).
export const isNewChat = t => t.includes('Ask Codex anything') && !t.includes('Worked for');

// 결과 화면 공간의 시작: 방금 쓴 결과 파일을 다시 읽고 크기를 확인한다(녹화 전).
export async function resultView(c, ctx, lab, title, file) {
 await c.serial(() => ctx.p.goto(page(lab, file))); await ctx.sleep(800);
 await c.serial(() => ctx.p.evaluate(() => scrollTo(0, 0)));
 const view = await c.serial(() => ctx.p.evaluate(() => ({w: innerWidth, h: innerHeight, dpr: devicePixelRatio, title: document.title, sw: document.documentElement.scrollWidth})));
 if (view.w !== VIEW_W || Math.abs(view.dpr - 1.25) > 0.01 || view.sw > view.w || !view.title.startsWith(title)) throw Error('결과 화면 조건 불일치: ' + JSON.stringify(view));
 return view;
}

// 페이지 안에서 실행: 지금 입력 초점이 있는 곳. Codex 채팅은 웹뷰 iframe이라 초점이 iframe 요소로 보인다.
// 구간 끝 화면을 되돌리기가 그대로 맞추려고 재는 값(06-2 wo-reset · 07 wg-state가 함께 쓴다)
// 페이지 안: 앞에 보이는 편집기를 옆으로 굴린 값(px — .lines-content의 left가 그 값만큼 음수다)
export function edScrollX() {
 const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(e => e.getBoundingClientRect().width > 0);
 return ed ? -parseFloat(ed.querySelector('.lines-content')?.style.left || '0') || 0 : 0;
}
export const codexScrollX = (p) => Promise.all(p.frames().filter(f => f !== p.mainFrame()).map(f => f.evaluate(() => [...document.querySelectorAll('*')].filter(e => e.scrollLeft > 0).map(e => Math.round(e.scrollLeft))).catch(() => []))).then(r => r.flat());
// Codex 대화 칸(아래부터 쌓는 column-reverse 칸 — 맨 아래가 0)의 굴린 값. 휠로 끝까지 굴리면 맨 아래보다 1px(0.8 CSS px) 더 내려가 양수가 된다 — 구간 끝 기록이 이 값을 남기고 되돌리기가 그 값으로 맞춘다(0으로만 맞추다 wo06d-r5 → wo07a-r1에서 대화 칸이 1px 튀었다).
export const codexTop = (p) => Promise.all(p.frames().filter(f => f !== p.mainFrame()).map(f => f.evaluate(() => [...document.querySelectorAll('*')].filter(e => getComputedStyle(e).flexDirection === 'column-reverse' && e.scrollHeight > e.clientHeight + 2).map(e => e.scrollTop)).catch(() => []))).then(r => r.flat());
export const zoneInPage = () => {
 const a = document.activeElement;
 if (!a || a === document.body) return 'none';
 if (a.tagName === 'IFRAME' || a.closest('.part.auxiliarybar, .webview')) return 'codex';
 if (a.closest('.quick-input-widget')) return 'quick';
 if (a.closest('.terminal-wrapper')) return a.classList.contains('xterm-helper-textarea') ? 'terminal' : 'terminal-other';
 if (a.closest('.part.editor .monaco-editor')) return 'editor';
 if (a.closest('.explorer-folders-view')) return 'explorer';
 return 'other ' + a.tagName.toLowerCase() + '.' + String(a.className).slice(0, 40);
};
const zoneOK = {typeKeys: ['terminal'], type: ['editor'], Enter: ['terminal', 'explorer', 'quick'], key: ['terminal', 'explorer', 'quick', 'editor']};

// ── 녹화 밖에서 웹 VS Code에 명령을 보내는 길(되돌리기 resetLab · 화면 준비 ../prep.mjs가 쓴다). p = ../page.mjs가 준 페이지 ──
// 글 · Enter를 보내기 직전에 초점을 본다 — 초점이 Codex 웹뷰에 있으면 그 글과 Enter가 Codex 입력칸으로 간다.
export const focusedIn = async (p, want, what) => { const z = await p.evaluate(zoneInPage); if (z !== want) throw Error('녹화 밖 조작: ' + what + ' 앞 입력 초점이 ' + want + '이 아니라 ' + z + ' — 보내지 않고 멈춤'); };
// F1 명령 창에 name을 넣고 Enter. file = true면 명령 창의 「>」를 지워 파일 찾기로 쓴다.
export async function palette(p, name, file = false) {
 const focused = (want, what) => focusedIn(p, want, what);
 await p.keyboard.press('Escape'); await p.keyboard.press('Escape');   // 겹쳐 뜬 신뢰 화면 · 메뉴를 먼저 닫는다(떠 있으면 F1이 먹지 않았다)
 const f = await p.evaluate(() => { const e = document.querySelector('.part.sidebar .composite.title .title-label'); const b = e?.getBoundingClientRect(); return b ? {x: b.x + b.width / 2, y: b.y + b.height / 2} : {x: 900, y: 300}; });   // 신뢰 편집기 위를 누르면 그 안의 링크가 눌려 F1이 먹지 않았다 — 탐색기 머리 글자를 누른다
 // 폴더를 연 직후에는 Codex 웹뷰(iframe)가 늦게 떠서 초점을 가져가, F1이 웹뷰로 가고 명령 창이 뜨지 않았다(회귀 dry i306 · p209 · p308 되돌리기, 2026-11-11).
 // 그래서 탐색기 머리를 눌러 초점을 바탕으로 옮기고 F1을 누른 뒤, 보이는 명령 창 입력칸이 초점을 받을 때까지 기다리고, 못 받으면 세 번까지 다시 한다.
 for (let t = 0; t < 3 && await p.evaluate(zoneInPage) !== 'quick'; t++) {
  if (t) { await p.keyboard.press('Escape'); await p.waitForTimeout(1000); }
  await p.mouse.click(f.x, f.y);
  if (await p.evaluate(zoneInPage) === 'codex') await p.evaluate(() => document.activeElement?.blur());
  await p.keyboard.press('F1');
  for (let k = 0; k < 30 && await p.evaluate(zoneInPage) !== 'quick'; k++) await p.waitForTimeout(100);
 }
 await focused('quick', 'F1 명령 ' + name);
 if (file) await p.keyboard.press('Control+a');   // 명령 창의 「>」를 지우면 파일 찾기가 된다
 await p.keyboard.insertText(name); await p.waitForTimeout(700);
 await focused('quick', 'F1 명령 ' + name); await p.keyboard.press('Enter'); await p.waitForTimeout(1500);
}

// 오른쪽 칸의 탭 「Chat | Codex」 가운데 Codex를 앞에 둔다(학생 화면처럼 두 탭이 다 있고, 새 프로필은 Chat이 앞에 있다). Codex 탭이 없으면 멈춘다.
// 오른쪽 칸에서 앞에 있는 탭의 이름(Codex · Chat …) — 없으면 null
export const auxFront = p => p.evaluate(() => { const e = [...document.querySelectorAll('.part.auxiliarybar .composite-bar .action-item.checked')][0]; return e ? (e.querySelector('.action-label')?.getAttribute('aria-label') || e.textContent || '').trim() : null; });
export async function showCodex(p) {
 const tab = () => p.evaluate(() => { const e = [...document.querySelectorAll('.part.auxiliarybar .composite-bar .action-item')].find(x => (x.querySelector('.action-label')?.getAttribute('aria-label') || x.textContent || '').trim().startsWith('Codex')); if (!e) return null; const b = e.getBoundingClientRect(); return {x: b.x + b.width / 2, y: b.y + b.height / 2, on: e.classList.contains('checked')}; });
 let t = null; for (let k = 0; k < 20 && !(t = await tab()); k++) await p.waitForTimeout(1000);
 if (!t) throw Error('오른쪽 칸에 Codex 탭이 없음 — 확장과 폴더 신뢰를 본다(촬영준비 길 2 · 3) (segs/lab-common.mjs showCodex)');
 if (!t.on) { await p.mouse.click(t.x, t.y); await p.waitForTimeout(4000); if (!(await tab())?.on) throw Error('Codex 탭이 앞에 오지 않음 (segs/lab-common.mjs showCodex)'); }
}

// 폴더 신뢰(촬영준비 길 3): 상태 표시줄에 Restricted Mode가 있으면 Workspace Trust 편집기의 Trust 단추를 좌표로 누르고, 그 표시가 사라진 뒤 창을 새로 고친다. 이미 신뢰한 폴더면 아무것도 하지 않는다.
// 그 폴더에 지난 터미널이 살아 있으면 웹 VS Code가 그것을 되살리려고 「Do you trust the authors of the files in this folder?」 창을 편집기 위에 늦게 띄운다.
// 그 창이 떠 있는 동안에는 편집기의 Trust 단추가 눌리지 않으므로, 떠 있으면 그 창의 「Trust Folder & Continue」를 누른다(같은 신뢰다).
export async function trustFolder(p) {
 for (let k = 0; k < 10 && !(await p.evaluate(() => document.querySelectorAll('.statusbar-item').length)); k++) await p.waitForTimeout(1000);
 const restricted = () => p.evaluate(() => [...document.querySelectorAll('.statusbar-item')].some(e => e.innerText.includes('Restricted Mode')));
 const button = (sel, text) => p.evaluate(({sel, text}) => { const x = [...document.querySelectorAll(sel)].find(e => e.textContent.trim() === text && e.getBoundingClientRect().width > 0); const r = x?.getBoundingClientRect(); return r ? {x: r.x + r.width / 2, y: r.y + r.height / 2} : null; }, {sel, text});
 if (!(await restricted())) return false;
 await palette(p, 'Workspaces: Manage Workspace Trust');
 let pressed = false;
 for (const t0 = Date.now(); await restricted(); await p.waitForTimeout(500)) {
  if (Date.now() - t0 > 20000) throw Error('폴더 신뢰를 주지 못함 — 20초 뒤에도 Restricted Mode (segs/lab-common.mjs trustFolder)');
  const d = await button('.monaco-dialog-box .monaco-button', 'Trust Folder & Continue');
  if (d) { await p.mouse.click(d.x, d.y); continue; }
  if (pressed) continue;
  const b = await button('.monaco-button', 'Trust');
  if (!b) throw Error('Workspace Trust 편집기의 Trust 단추가 보이지 않음 (segs/lab-common.mjs trustFolder)');
  await p.mouse.click(b.x, b.y); pressed = true;
 }
 // 신뢰를 준 그 창에서는 Codex 패널에 웹뷰가 생기지 않았다(새 폴더 i206 되돌리기가 60초 기다려도 「Ask Codex anything」 없음, 새로 고치니 4초 만에 뜸 — 2026-11-11). 신뢰 뒤에 창을 한 번 새로 고친다.
 await p.reload(NAV); await p.waitForSelector('.monaco-workbench', {timeout: 60000}); await p.waitForTimeout(3000);
 return true;
}

// 되돌리기 앞: Codex가 그 랩 app/features에 새로 만든 파일 · 폴더(ZIP에 없는 것 — 결과를 채우는 코드, 6회차 skills/ 아래 새 스킬 폴더 같은)를 지운다. 남으면 resetLab이 파일 수로 멈춘다.
// app/features 아래 경로로 견준다 — 6회차처럼 그 안에 폴더(skills/ · maintenance_team/)가 있는 랩에서 이름만 견주면 ZIP에 있는 폴더까지 지운다.
// ZIP에 있는 파일은 건드리지 않는다(되살리기는 resetLab의 restore가 한다). 편마다 <접두>-reset.mjs가 부른다.
export function dropStrayFeatures(key) {
 const {dir: lab, zip} = labOf(key), root = lab.split('/').pop(), feat = lab + '/app/features', head = root + '/app/features/';
 const listed = execFileSync('C:/Windows/System32/tar.exe', ['-tf', zip], {encoding: 'utf8'}).split(/\r?\n/)
  .filter(e => e.startsWith(head) && e.length > head.length).map(e => e.slice(head.length).replace(/\/$/, ''));
 if (!listed.length) throw Error(key + ': ' + zip + ' 안에 ' + head + ' 파일이 없음 (segs/lab-common.mjs dropStrayFeatures)');
 const keep = new Set(listed.flatMap(e => e.split('/').map((_, i, a) => a.slice(0, i + 1).join('/'))));   // ZIP의 파일과 그 위 폴더들
 const walk = rel => {
  for (const f of readdirSync(rel ? feat + '/' + rel : feat, {withFileTypes: true})) {
   if (f.name === '__pycache__') continue;
   const r = rel ? rel + '/' + f.name : f.name;
   if (!keep.has(r)) { rmSync(feat + '/' + r, {recursive: true}); console.log(key + ': ZIP에 없는 app/features/' + r + '을 지움'); }
   else if (f.isDirectory()) walk(r);
  }
 };
 if (existsSync(feat)) walk('');
}

// 덧붙임편 되돌리기(xd · xg) 앞: 촬영 폴더의 랩 맨 위 extra/(덧붙임편이 쓰는 자료 — 덧붙임을 잇는 반의 실습 ZIP에 처음부터 든다, 2회차 2026-12-15)가 그 ZIP에 든 그대로인가.
// → {files: ZIP의 extra/ 파일(랩 폴더 기준 경로), wrong: 걸린 것 목록}. 폴더는 바꾸지 않는다.
// LABS 줄이 extra: false(덧붙임 자료가 없는 반의 ZIP — 2026-12-16 반마다 나눔부터 통합반)이면 ZIP에 extra/가 없어야 하고(있으면 멈춘다), 폴더의 extra/ 파일은 모두 「더 생김」이다.
// 그 밖의 줄에서 ZIP에 extra/가 없으면(extra 짜임 앞의 옛 판) 그 까닭을 대며 멈춘다.
export function extraAsZip(key) {
 const {dir: lab, zip, extra = true} = labOf(key), root = lab.split('/').pop(), head = root + '/extra/', TAR = 'C:/Windows/System32/tar.exe';
 const files = execFileSync(TAR, ['-tf', zip], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e.startsWith(head) && !e.endsWith('/')).map(e => e.slice(root.length + 1));
 if (!extra && files.length) throw Error(key + ': LABS 줄이 extra: false(덧붙임 자료가 없는 반)인데 ' + zip + ' 안에 ' + head + '이 있음 — 덧붙임을 잇는 반의 ZIP을 가리킨다. 그 반의 ZIP과 줄을 맞춘다 (segs/lab-common.mjs extraAsZip)');
 if (extra && !files.length) throw Error(key + ': ' + zip + ' 안에 ' + head + '이 없음 — extra 짜임 앞의 옛 판이거나 덧붙임 자료가 없는 반의 ZIP이다(그 반이면 LABS 줄에 extra: false). 옛 판이면 생성기 --apply 뒤 새 ZIP을 새 폴더에 풀고 LABS를 고친다 (segs/lab-common.mjs extraAsZip)');
 const want = new Set(files), wrong = [];
 for (const f of files) {
  if (!existsSync(lab + '/' + f)) { wrong.push(f + ' 없음'); continue; }
  if (!readFileSync(lab + '/' + f).equals(execFileSync(TAR, ['-xOf', zip, root + '/' + f], {maxBuffer: 1 << 26}))) wrong.push(f + ' 바뀜');
 }
 if (existsSync(lab + '/extra')) for (const f of readdirSync(lab + '/extra', {recursive: true, withFileTypes: true}))
  if (f.isFile()) { const r = path.relative(lab, path.join(f.parentPath, f.name)).replace(/\\/g, '/'); if (!want.has(r)) wrong.push(r + ' 더 생김'); }
 return {files, wrong};
}

// 덧붙임편 되돌리기(xa · xj) — 반마다 ZIP이 다를 때: 공통 편을 찍은 통합반 촬영 폴더에, LABS 줄 plus(덧붙이는 반의 ZIP)에만 있거나 바이트가 다른 랩 폴더 안 파일(실전반 몫 —
// extra/ · 규칙 파일 끝 줄)을 얹는다. 두 ZIP은 실전반 몫 밖이 바이트까지 같다(생성기 same_zip). 얹을 파일이 app/features 안이면 학생이 Codex와 채운 것을 덮게 되니 멈춘다.
// → {put: 얹은 파일(랩 폴더 기준 경로), same: 이미 그 판이라 그대로 둔 것}. 녹화 밖 상태 맞춤이다 — 그 편의 첫 화면 탐색기에 extra가 새로 보인다.
export function plusOverlay(key) {
 const {dir: lab, zip, plus} = labOf(key), root = lab.split('/').pop(), TAR = 'C:/Windows/System32/tar.exe';
 if (!plus) throw Error(key + ': LABS 줄에 plus(덧붙이는 반의 ZIP)가 없음 (segs/lab-common.mjs plusOverlay)');
 const list = z => new Set(execFileSync(TAR, ['-tf', z], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e.startsWith(root + '/') && !e.endsWith('/')));
 const read = (z, e) => execFileSync(TAR, ['-xOf', z, e], {maxBuffer: 1 << 26});
 const base = list(zip), put = [], same = [];
 for (const e of list(plus)) {
  const body = read(plus, e);
  if (base.has(e) && read(zip, e).equals(body)) continue;   // 두 반 공통 파일
  const rel = e.slice(root.length + 1);
  if (rel.startsWith('app/features/')) throw Error(key + ': 덧붙이는 반 ZIP에만 다른 ' + rel + '이 app/features 안에 있음 — 공통 편에서 채운 파일을 덮게 된다. 생성기의 실전반 몫을 본다 (segs/lab-common.mjs plusOverlay)');
  const f = lab + '/' + rel;
  if (existsSync(f) && readFileSync(f).equals(body)) { same.push(rel); continue; }
  mkdirSync(path.dirname(f), {recursive: true}); writeFileSync(f, body); put.push(rel);
 }
 return {put, same};
}

// 녹화 밖 되돌리기(녹화하지 않는다, 부르기: ../run.sh reset <편>-reset.mjs). key = LABS의 접두. 녹화 브라우저의 첫 페이지에 그 랩 폴더를 열고(처음이면 신뢰), 터미널을 닫고, README.md 하나만 남기고, 폴더를 접는다.
// output/ · 실행 캐시를 지우고, 랩 DB(.lab_connection.json의 ID와 컨테이너 라벨이 같을 때만) 하나를 그 익명 볼륨과 함께 지운다(docker rm -f -v).
// 촬영 폴더 이름의 해시가 정본 ZIP의 sha256 앞 8자리와 다르거나, app/features 파일 수가 시작본과 다르면 멈춘다 — 그때는 ZIP을 새 폴더에 새로 풀고 LABS를 고친다.
// restore = 녹화 구간이 고치는 학생 파일(랩 폴더 기준 경로) — 같은 ZIP에서 그 파일만 다시 꺼내 원본으로 돌린다.
// top = 녹화 구간이 열어 아래로 굴리는 파일(랩 폴더 기준 경로). VS Code는 닫은 파일의 스크롤 자리를 기억해 다음 take에서 그 자리로 다시 연다(회귀 dry p209-02, 2026-11-11) — 열어서 맨 위로 올린 뒤 닫는다.
// reload = 같은 폴더가 열려 있어도 창을 새로 고친다(Codex 패널이 지난 대화 대신 새 대화 화면으로 돌아온다).
// keep = 학생 파일 · output/ · 랩 DB를 앞 편이 끝난 그대로 두고 화면만 첫 화면으로 돌린다 — 같은 폴더를 이어 쓰는 뒤 편의 처음(7회차 7-3 · 7-5).
export async function resetLab(key, {restore = [], top = [], reload = false, keep = false} = {}) {
 if (keep && restore.length) throw Error(key + ': 되돌리기 — keep(파일을 그대로 둠)과 restore(ZIP에서 다시 꺼냄)를 함께 주지 않는다 (segs/lab-common.mjs resetLab)');
 const {dir: lab, zip, features, readme = true, bare = false} = labOf(key), root = lab.split('/').pop();
 const {execFileSync} = await import('node:child_process');
 const {createHash} = await import('node:crypto');
 const sha = createHash('sha256').update(await fs.readFile(zip)).digest('hex').slice(0, 8);
 if (!lab.includes('p-' + sha + '/')) throw Error(key + ': 촬영 폴더 ' + lab + '가 지금 ZIP(sha256 ' + sha + ')을 푼 폴더가 아님 — D:/HYD-Practice/' + key + 'p-' + sha + '/에 새로 풀고 segs/lab-common.mjs LABS를 고친다');
 await fs.stat(lab + (bare ? '/' : readme ? '/README.md' : '/run.py')).catch(() => { throw Error(key + ': 촬영 폴더가 없음 — ' + zip + '을 ' + lab.slice(0, -root.length - 1) + '에 푼다'); });
 const {p, close} = await openPage(0);
 // 웹 VS Code 말고는 이 편이 아직 쓰지 않는 페이지라 닫는다(둘째 페이지는 그 편의 둘째 페이지 구간이 새로 연다). 시험 때 연 Browser · 결과 화면 페이지가 닫히지 않고
 // 녹화 내내 돌아 이동 중 프레임이 끊겼다(07 녹화 때 여덟 페이지). 닫은 뒤에도 남으면 그 주소를 대며 멈춘다.
 for (const q of p.context().pages()) if (q !== p) await q.close();
 const 남은페이지 = p.context().pages().filter(q => q !== p);
 if (남은페이지.length) throw Error('되돌리기: 녹화 브라우저 페이지가 닫히지 않음 — ' + 남은페이지.map(q => q.url().slice(0, 90)).join(' · '));
 await p.cdp('Emulation.setDeviceMetricsOverride', {...VIEW, mobile: false});
 const state = keep ? null : await fs.readFile(lab + '/.lab_connection.json', 'utf8').then(JSON.parse, () => null);
 if (state) {
  // 연결 파일이 가리키는 컨테이너가 이미 없으면(밖에서 지워짐) 지울 것이 없으니 남은 연결 파일만 지운다. 이름이 정확히 같은 컨테이너를 찾고, docker가 응답하지 않으면 그대로 멈춘다
  const there = execFileSync('docker', ['ps', '-a', '--filter', 'name=^/' + state.container + '$', '--format', '{{.Names}}'], {encoding: 'utf8'}).trim();
  if (there) {
   const label = execFileSync('docker', ['inspect', '--format', '{{index .Config.Labels "hyd.practice.id"}}', state.container], {encoding: 'utf8'}).trim();
   if (label !== state.id) throw Error('연결 파일과 컨테이너 라벨이 다름 — 지우지 않음');
   execFileSync('docker', ['rm', '-f', '-v', state.container], {encoding: 'utf8'});
  } else console.log(key + ': 연결 파일의 랩 DB ' + state.container + '는 이미 없음 — 연결 파일만 지운다');
  await fs.rm(lab + '/.lab_connection.json');
 }
 if (restore.length) {   // Windows tar(bsdtar)가 zip을 푼다 — Git의 GNU tar는 D:를 원격 주소로 읽고 zip을 못 푼다
  execFileSync('C:/Windows/System32/tar.exe', ['-xf', zip, '-C', lab.slice(0, -root.length - 1), ...restore.map(r => root + '/' + r)], {encoding: 'utf8'});
 }
 // 되살린 뒤에 센다 — Codex가 파일을 스킬 폴더로 옮기는 편(6회차 sv)은 되살리기 전에 두 개가 비어 있다. 이때도 다르면 ZIP에 없는 파일이 남았거나 restore에 빠진 파일이 있는 것이다
 const n = bare || keep ? features : (await fs.readdir(lab + '/app/features')).filter(f => f !== '__pycache__').length;   // bare = app/가 없는 폴더(7회차 문서 스킬) — 그 편의 되돌리기가 ZIP을 통째로 다시 푼다
 if (n !== features) throw Error('app/features 파일 수 ' + n + '가 시작본 ' + features + '과 다름 — ZIP을 새로 푼다');
 if (!keep) await fs.rm(lab + '/output', {recursive: true, force: true});
 for (const d of await fs.readdir(lab, {recursive: true})) if (d.replace(/\\/g, '/').endsWith('__pycache__')) await fs.rm(lab + '/' + d, {recursive: true, force: true});
 // 같은 이름의 랩 폴더가 여럿이라(ontology-lab · graph-lab) 이름이 아니라 주소의 folder 값으로 지금 열린 폴더를 가린다
 const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 막 띄운 녹화 브라우저는 about:blank다
 if (open === '/' + lab && reload) { await p.reload(NAV); await p.waitForSelector('.monaco-workbench', {timeout: 60000}); await p.waitForTimeout(6000); }
 if (open !== '/' + lab) {
  await p.goto(await folderUrl(lab), NAV);
  await p.waitForSelector('.monaco-workbench', {timeout: 60000}); await p.waitForTimeout(6000);
 }
 const command = (name, file = false) => palette(p, name, file);
 const focused = (want, what) => focusedIn(p, want, what);
 await trustFolder(p);
 // 폴더를 연 직후 Codex 웹뷰는 늦게 떠서 뜨는 순간 초점을 가져간다(회귀 dry p308 되돌리기가 두 번 「F1 앞 초점 codex」로 멈춤, 2026-11-11).
 // 신뢰가 있는 폴더에서 새 대화 화면 글이 뜰 때까지 기다린 뒤에 명령을 보낸다(Restricted Mode에서는 Codex가 꺼져 있으므로 신뢰 뒤에 기다린다).
 // 처음 여는 폴더는 오른쪽 칸에 Chat 탭이 앞에 있어 Codex 글이 뜨지 않는다 — Codex 탭을 먼저 앞에 둔 뒤 기다린다(wvp-c9e8ebbb 첫 되돌리기가 60초 뒤 멈춤, 2026-11-27).
 await showCodex(p);
 for (let k = 0; ; k++) { if (isNewChat(await p.text())) break; if (k >= 60) throw Error('되돌리기: Codex 새 대화 화면이 60초 안에 뜨지 않음'); await p.waitForTimeout(1000); }
 await p.waitForTimeout(1000);
 // 폴더를 바꾼 직후에는 Welcome 탭이 늦게 뜬다 — 다 뜬 뒤에 닫는다
 for (let k = 0; k < 15 && !(await p.evaluate(() => document.querySelectorAll('.tabs-container .tab').length)); k++) await p.waitForTimeout(1000);
 await p.waitForTimeout(1500);
 await command('View: Close All Editors');
 // 신뢰 편집기 · Welcome을 먼저 닫은 뒤에 연다(남아 있으면 그 편집기 칸을 눌러 초점이 신뢰 편집기의 목록으로 갔다 — 회귀 dry p308 되돌리기)
 for (const f of top) {
  await command(f, true);
  const name = f.split('/').pop();
  for (let k = 0; k < 30 && await p.evaluate(n => document.querySelector('.tabs-container .tab.active .label-name')?.textContent !== n, name); k++) await p.waitForTimeout(200);
  const e = await p.evaluate(() => { const b = [...document.querySelectorAll('.editor-instance')].map(x => x.getBoundingClientRect()).find(r => r.width > 0 && r.height > 0); return b && {x: b.x + 300, y: b.y + 200}; });   // 줄 묶음(.view-lines)은 굴린 만큼 화면 위로 밀려 있다 — 편집기 칸을 누른다
  if (!e) throw Error('되돌리기: ' + f + '를 열지 못함');
  await p.mouse.click(e.x, e.y); await focused('editor', f + ' 맨 위로'); await p.keyboard.press('Control+Home'); await p.waitForTimeout(500);
 }
 if (top.length) await command('View: Close All Editors');
 await command('File: Collapse Folders in Explorer');
 // 폴더를 다시 열면 VS Code가 그 폴더의 지난 터미널을 늦게 되살린다 — 다른 정리를 마친 뒤 보이는 터미널이 없어질 때까지 닫는다.
 // 터미널 칸이 닫힌 창(새 프로필)에서는 되살아난 터미널이 화면에 없다가, 녹화 구간이 새 터미널을 열 때 목록에 경고 표시와 함께 나타난다. 그래서 보이는 터미널이 없어도 닫는 명령을 한 번은 보낸다.
 for (let k = 0; k < 4; k++) {
  await p.waitForTimeout(1500);
  if (k && !(await p.evaluate(() => [...document.querySelectorAll('.terminal-wrapper')].some(w => w.checkVisibility()) || document.querySelectorAll('.terminal-tabs-entry, .single-terminal-tab').length > 0))) break;
  await command('Terminal: Kill All Terminals');
 }
 // 다른 랩 폴더 창(앞 편 · 시험)의 터미널은 창이 닫혀도 서버의 터미널 호스트(serve-web의 node.exe)가 살려 두어, 화면에 없는 PowerShell이 녹화 내내 돌았다(07 녹화 때 넷).
 // 이 창의 터미널을 모두 닫은 지금 그 호스트 밑에 남은 셸은 모두 지난 창의 것이라 끈다(서버를 띄운 code-server.cmd는 부모가 code-tunnel.exe라 들지 않는다). 끈 뒤에도 남으면 그 셸을 대며 멈춘다.
 const 서버셸 = () => JSON.parse(execFileSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command',
  "[Console]::OutputEncoding = [Text.Encoding]::UTF8; $all = @{}; Get-CimInstance Win32_Process | ForEach-Object { $all[$_.ProcessId] = $_ }; " +
  "$s = @($all.Values | Where-Object { $_.Name -match '^(powershell|pwsh|cmd)\\.exe$' -and $all[$_.ParentProcessId] -and $all[$_.ParentProcessId].Name -eq 'node.exe' -and $all[$_.ParentProcessId].CommandLine -match 'serve-web' } | ForEach-Object { [pscustomobject]@{pid = $_.ProcessId; start = $_.CreationDate.ToString('HH:mm:ss')} }); " +
  "ConvertTo-Json -Compress -InputObject $s"], {encoding: 'utf8'}).trim() || '[]');
 const 지난셸 = 서버셸();
 for (const s of 지난셸) execFileSync('taskkill', ['/PID', String(s.pid), '/T', '/F'], {encoding: 'utf8'});
 if (지난셸.length) { await p.waitForTimeout(1000); console.log(key + ': 지난 창의 터미널 셸 ' + 지난셸.length + '개를 끔 — ' + 지난셸.map(s => s.start).join(' · ')); }
 const 남은셸 = 서버셸();
 if (남은셸.length) throw Error('되돌리기: 웹 VS Code 서버 밑 셸이 남음 — ' + 남은셸.map(s => 'PID ' + s.pid + '(' + s.start + ' 시작)').join(', '));
 if (readme) {
 const r = await p.evaluate(() => { const e = [...document.querySelectorAll('.explorer-folders-view .monaco-list-row .label-name')].find(x => x.textContent.trim() === 'README.md'); const b = e.getBoundingClientRect(); return {x: b.x + b.width / 2, y: b.y + b.height / 2}; });
 await p.mouse.click(r.x, r.y); await focused('explorer', 'README 열기'); await p.keyboard.press('Enter'); await p.waitForTimeout(1500);
 await p.mouse.click(r.x + 600, 500); await focused('editor', 'README 맨 위로'); await p.keyboard.press('Control+Home');
 }
 await showCodex(p);
 // 빈 입력칸에서 Enter가 눌리면 Codex가 「Unable to send message」 상자를 띄운다(요청은 나가지 않는다) — 있으면 OK로 닫는다.
 for (let k = 0; (await p.text()).includes('Unable to send message'); k++) {   // 웹뷰가 자리 잡기 전에는 단추 크기가 0이라 누를 수 없다 — 잠시 뒤 다시
  if (k >= 10) throw Error('Codex 「Unable to send message」 상자를 닫지 못함');
  if (k) await p.waitForTimeout(1000);
  await p.clickText('OK').catch(e => { if (k >= 9) throw e; });   // 아직 못 누르면 다시 재고, 끝내 못 누르면 그 까닭으로 멈춘다
 }
 const out = await p.evaluate(() => ({
  root: document.querySelector('.pane-header[aria-label^="Explorer Section:"]')?.innerText,
  tabs: [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent),
  rows: [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].map(e => e.innerText.trim()),
  terminal: [...document.querySelectorAll('.terminal-wrapper')].some(w => w.checkVisibility()),
  restricted: [...document.querySelectorAll('.statusbar-item')].some(e => e.innerText.includes('Restricted Mode')),
  screenReader: [...document.querySelectorAll('.statusbar-item')].some(e => e.innerText.includes('Screen Reader')),
 }));
 out.codex = false;
 for (let k = 0; k < 20 && !out.codex; k++) {   // 폴더를 바꾼 직후에는 Codex 웹뷰가 늦게 뜬다 — 고정 대기 대신 화면 글을 기다린다
  const snap = await p.text();
  out.codex = isNewChat(snap);
  if (!out.codex) await p.waitForTimeout(1000);
 }
 console.log(JSON.stringify(out));
 await close();
 if (out.root?.toLowerCase() !== root || out.tabs.join() !== (readme ? 'README.md' : '') || out.terminal || out.restricted || out.screenReader || (!keep && out.rows.includes('output')) || !out.codex) throw Error('시작 상태 확인 실패');
 return out;
}

// ── 여러 편이 같은 꼴로 하는 조작 ──
// 위 메뉴 줄의 Terminal → New Terminal(조작만, 큐는 부르는 쪽이 준다). 메뉴 줄은 촬영준비 길 4의 설정(window.menuBarVisibility visible)으로 편다 — ☰ 단추만 있으면 Terminal 단추를 못 찾아 멈춘다
// plus면 터미널 칸 오른쪽 위 + 단추로(이미 터미널이 열려 있을 때 — 말이 「더하기 단추」라고 부르는 자리), 아니면 위쪽 메뉴로 연다. 새 터미널이 앞에 설 때까지 기다린다.
export async function newTerminal(c, ctx, plus = false) {
 await c.serial(() => ctx.p.evaluate(() => { for (const w of document.querySelectorAll('.terminal-wrapper')) w.__old = true; }));
 const up = () => ctx.waitFor('(w => !!w && !w.__old)([...document.querySelectorAll(".terminal-wrapper")].find(w => w.getBoundingClientRect().height > 0))', 15000);
 if (plus) { await c.clickSel('.part.panel .title-actions .action-label.codicon-plus'); return up(); }
 const shown = text => ctx.waitFor('[...document.querySelectorAll(".monaco-menu .action-label, .context-view .action-label")].some(e => e.textContent.trim() === ' + JSON.stringify(text) + ' && e.getBoundingClientRect().width > 0)', 5000);   // 메뉴가 그려진 뒤에 고른다
 await c.clickSel('.menubar-menu-button', 'Terminal'); await shown('New Terminal');
 await c.menuItem('New Terminal');
 await up();
}
// ── Codex 패널(웹뷰) ── 녹화 브라우저는 웹뷰 프레임 안의 요소까지 잰다. 이름이나 글이 있는 단추와 입력칸은 비율 좌표로 어림하지 않고 codexEl로 잰다.
// want = {label: 'aria-label의 앞 글'}(예: 'New chat' · 'Archive chat') | {text: '정확히 같은 글'} | {input: true}(요청 입력칸). 보이는 요소가 하나가 아니면 멈춘다.
// 돌려주는 값 = 그 요소의 가운데(바깥 문서의 CSS px)와 크기 {x, y, w, h}.
export async function codexEl(c, ctx, want) {
 const name = want.input ? '입력칸' : want.label ?? want.text;
 const q = await c.serial(async () => {
  const hits = [];
  for (const f of ctx.p.frames()) {
   if (f === ctx.p.mainFrame()) continue;
   const l = want.input ? f.locator('[contenteditable=true]') : want.label != null ? f.locator('[aria-label^=' + JSON.stringify(want.label) + ']') : f.getByText(want.text, {exact: true});
   try { const n = await l.count(); for (let i = 0; i < n; i++) if (await l.nth(i).isVisible()) { const b = await l.nth(i).boundingBox(); if (b) hits.push(b); } }
   catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; }   // 웹뷰가 다시 그려지는 순간의 프레임만 건너뛴다
  }
  if (hits.length !== 1) throw Error((ctx.cueId ?? '(큐 밖)') + ': Codex 패널의 「' + name + '」이 ' + hits.length + '개 (segs/lab-common.mjs codexEl)');
  return {x: hits[0].x + hits[0].width / 2, y: hits[0].y + hits[0].height / 2, w: hits[0].width, h: hits[0].height};
 });
 const a = await c.codexArea();
 return {...aimed(ctx, 'Codex ' + name, {x: q.x, y: q.y, box: {left: a.x, top: a.y, right: a.x + a.w, bottom: a.y + a.h}}), w: q.w, h: q.h};
}
// Codex 답 안의 요소 상자들(바깥 문서 CSS px, 위에서 아래 차례). css = 웹뷰 안 CSS 선택자, has = 그 글이 든 것만. 웹뷰라 em.line처럼 바깥 문서에서 잴 수 없어 프레임을 따라 들어가 잰다.
// 강조는 em.box(상자)로 준다. 상자는 패널 밖으로 굴러간 자리일 수 있으니, 짚기 전에 codexScrollInto로 보이는 칸에 들인다.
// 가로로는 패널 안에 보이는 만큼만 돌려준다 — 패널보다 넓은 표는 오른쪽이 잘려 보이고, 잘린 데까지 그리면 강조가 화면 밖으로 나간다(wv06b-dry2, 2026-11-27). 강조 둘레 여백(8px)만큼 띄운다.
export async function codexBoxes(c, ctx, css, has = null, o = {}) {   // o.glyph: 요소 상자 대신 그 안 글자의 폭으로(표 칸의 값 하나에 밑줄 — 칸 전체 폭이면 옆 칸 밑줄과 이어져 한 줄로 보였다: 07 wg04b-r2)
 const a = await c.codexArea(), right = a.x + a.w - 10;
 return c.serial(async () => {
  const out = [];
  for (const f of ctx.p.frames()) {
   if (f === ctx.p.mainFrame()) continue;
   try {
    const l = f.locator(css), n = await l.count();
    for (let i = 0; i < n; i++) {
     const e = l.nth(i); if (!(await e.isVisible())) continue;
     const text = ((await e.textContent()) ?? '').trim(); if (has != null && !text.includes(has)) continue;
     let b = await e.boundingBox();
     if (b && o.glyph) { const d = await e.evaluate(el => { const r = document.createRange(); r.selectNodeContents(el); const g = r.getBoundingClientRect(), k = el.getBoundingClientRect(); return {dx: g.x - k.x, dy: g.y - k.y, w: g.width, h: g.height}; }); b = {x: b.x + d.dx, y: b.y + d.dy, width: d.w, height: d.h}; }
     if (b) { const x0 = Math.max(b.x, a.x + 10); out.push({x: x0, y: b.y, w: Math.max(0, Math.min(b.x + b.width, right) - x0), h: b.height, text, cut: b.x + b.width > right + 2}); }   // cut = 넓은 표라 오른쪽이 칸 밖으로 잘림(w는 보이는 폭까지). 옆으로 굴린 표는 왼쪽도 답 칸에서 자른다 — 자르지 않으면 줄의 띠가 편집기 위까지 그려졌다(리허설 rh30-wo02cb)
    }
   } catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; }
  }
  return out.sort((a, b) => a.y - b.y);
 });
}
// Codex 답의 보이는 칸: 패널 위 대화 제목 줄 아래부터 요청 입력칸 위까지(CSS px).
export async function codexView(c, ctx) {
 const a = await c.codexArea(), i = await codexEl(c, ctx, {input: true});
 return {top: a.y + 70, bottom: i.y - i.h / 2 - 30, x: a.x + a.w / 2};
}
// get()이 돌려주는 상자가 보이는 칸 안(위에서 frac 높이쯤)에 올 때까지 패널 위에서 휠을 굴린다. 휠은 화살표가 있는 자리의 칸을 굴리므로 화살표를 패널 가운데로 먼저 옮긴다.
// 답의 맨 위 · 맨 아래라 더 굴러가지 않으면 그 자리에서 멈추되, 대상이 보이는 칸 밖이면 멈춘다.
// 「더 굴러가지 않음」은 휠을 두 번 연달아 보내도 대상이 움직이지 않을 때다 — 웹뷰가 휠 한 번을 받지 않은 순간이 있어, 한 번만 보고 멈추면 멀쩡한 답 보기가 실패했다(2026-11-29 wo02b-dry6).
export async function codexScrollInto(c, ctx, get, frac = 0.25) {
 const v = await codexView(c, ctx), want = v.top + (v.bottom - v.top) * frac;
 await c.move(v.x, (v.top + v.bottom) / 2);
 let last = null, still = 0;
 for (let n = 0; n < 40; n++) {
  const b = await get(), seen = b.y >= v.top && b.y + b.h <= v.bottom;
  still = last !== null && Math.abs(b.y - last) < 1 ? still + 1 : 0;
  const stuck = still >= 2;
  if (seen && (Math.abs(b.y - want) < 160 || stuck)) return b;
  if (stuck) break;
  last = b.y;
  await c.serial(() => ctx.p.mouse.wheel(0, Math.max(-480, Math.min(480, b.y - want)))); await ctx.sleep(450);
 }
 throw Error((ctx.cueId ?? '(큐 밖)') + ': Codex 답을 굴려도 대상이 보이는 칸에 오지 않음 (segs/lab-common.mjs codexScrollInto)');
}
// 요청 입력칸을 눌러 초점을 준다. 한 번 눌러 초점이 오지 않으면 세 번까지 누르고, 그래도 초점이 Codex에 없으면 멈춘다.
export async function codexFocus(c, ctx) {
 const q = await codexEl(c, ctx, {input: true});
 for (let k = 0; k < 3; k++) { await c.clickAt(q.x, q.y); await ctx.sleep(300); if (await c.serial(() => ctx.p.evaluate(zoneInPage)) === 'codex') return q; }
 throw Error((ctx.cueId ?? '(큐 밖)') + ': Codex 입력칸이 초점을 받지 않음 — 보내지 않고 멈춤 (segs/lab-common.mjs codexFocus)');
}
// 초점이 있는 입력칸에 부탁 글을 넣는다(긴 글이라 붙여넣듯 빠르게 — 영상 V-14). 초점이 Codex에 없으면 넣지 않고 멈춘다.
export async function codexType(c, ctx, text) {
 if (await c.serial(() => ctx.p.evaluate(zoneInPage)) !== 'codex') throw Error((ctx.cueId ?? '(큐 밖)') + ': 입력 초점이 Codex가 아님 — 글을 보내지 않고 멈춤 (segs/lab-common.mjs codexType)');
 const t0 = Date.now(); await c.typeFast(text); ctx.report?.push({cue: ctx.cueId, op: 'type', target: 'Codex 입력칸', text, ms: Date.now() - t0, fail: false});
}
// 부탁을 쓰면서 말한다(영상 V-13 「부탁 글을 말없이 써 넣지 않는다」): 말의 구절마다 글 한 조각씩 입력칸에 써 넣고, 말 끝에서 보낸다. ctx.say의 조작 안에서 쓰고 at은 첫 구절이다.
//   await ctx.say('wo0261', async () => { since = await askAlong(c, ctx, 부탁글, 짝, () => send(c, ctx)); }, {at: 짝[0][0]});
// 짝 = [[말 속 구절, 써 넣을 글 조각], …] — 구절은 말의 차례, 조각은 글의 차례이고 조각을 이은 글이 부탁 글과 글자까지 같아야 한다. 조각은 그 구절을 말하기 시작할 때(말 시각 + 0.25초)부터 들어가 글이 말보다 앞서지 않고, 앞 조각이 길면 뒤 조각은 그만큼 밀린다.
//   [말 속 구절, '', 조작(c, ctx)] = 쓰는 사이에 그 구절에서 하는 조작(글 조각 없음 — 다른 곳의 줄을 짚기 등). 입력 초점은 Codex에 남아야 한다(짚기는 화살표만 옮긴다). 짚은 강조는 다음 조각을 쓰기 시작할 때 지워진다(입력이 강조를 지운다 — ../ui.mjs).
// send = 그 편의 보내기(wo-common · wg-common의 send — WO_NOSEND · WG_NOSEND는 거기서 걸린다). 돌려주는 값 = send가 돌려준 값(보낸 시각).
// 보내기 전에 큐 id를 대며 멈추는 것: 글에 줄바꿈이 있음(입력칸이 insertText의 줄바꿈을 Enter로 읽어 보내기를 시작한다 — 촬영준비 「함정」) · 짝을 이은 글이 부탁 글과 다름 · 구절이 말에 차례대로 없음 ·
// 입력칸에 남은 글 · 초점이 Codex가 아님(글자마다 봄) · 넣은 글이 입력칸 글과 다름. 리허설은 글이 말 끝까지 다 들어갈 수 있는지도 본다(글자당 TYPE_MS, 말 길이는 말 시각 또는 글자 수 어림 —
// 녹화는 음성이 없어 보지 않는다: 합칠 때 음성 길이 · 말 시각으로 맞추기가 판정한다).
// 녹화는 말을 기다리지 않는다: 조각마다 그 구절 자리(atPhrase — 닻 phrase)에서 바로 쓰고, 쓰기 시작 · 끝을 닻 piece {phrase, n, text, rec, rec_end}로 남긴다. 다 쓰면 「말 끝 250ms 전에 보냄」을 실행 닻 commit으로 남기고 보낸다.
export const SAY_MS = 133;   // 말 길이 어림: 큐 글 한 글자에 걸리는 때(음성 406큐의 평균)
export async function askAlong(c, ctx, ask, pairs, send) {
 const q = ctx.__cue, no = why => { ctx.report?.push({cue: ctx.cueId, op: 'askAlong', target: 'Codex 입력칸', fail: true, why}); throw Error((ctx.cueId ?? '(큐 밖)') + ': ' + why + ' (segs/lab-common.mjs askAlong)'); };
 if (!q || q.id !== ctx.cueId) no('ctx.say의 조작 안에서, at을 첫 구절로 주고 쓴다');
 if (!Array.isArray(pairs) || !pairs.length || pairs.some(x => !Array.isArray(x) || typeof x[0] !== 'string' || !x[0] || typeof x[1] !== 'string' || (x.length === 2 ? !x[1] : x.length !== 3 || x[1] !== '' || typeof x[2] !== 'function')) || !pairs.at(-1)[1]) no('짝이 [[말 속 구절, 글 조각] | [말 속 구절, \'\', 조작], …] 꼴이 아님(마지막은 글 조각)');
 if (/[\r\n]/.test(ask)) no('부탁 글에 줄바꿈이 있음 — Codex 입력칸이 줄바꿈을 Enter로 읽어 보내기를 시작한다. 한 문단으로 쓴다');
 const joined = pairs.map(x => x[1]).join('');
 if (joined !== ask) { let i = 0; while (joined[i] === ask[i]) i++; no('짝을 이은 글이 부탁 글과 ' + (i + 1) + '번째 글자부터 다름 — 짝 「…' + joined.slice(Math.max(0, i - 12), i + 12) + '…」, 부탁 글 「…' + ask.slice(Math.max(0, i - 12), i + 12) + '…」'); }
 // 시간 셈(리허설): 조각마다 (구절을 말하기 시작하는 때 + 0.25초, 앞 조각이 끝나는 때) 가운데 늦은 때부터 글자당 TYPE_MS(첫 조각은 입력칸을 누르는 0.7초 뒤). 말 길이는 말 시각, 없으면 글자 수로 어림한다(SAY_MS).
 let fit = null, dur = null;
 if (!ctx.silent) {
  dur = q.said || q.text.length * SAY_MS; fit = alongFit({text: q.text, dur, marks: q.marks, from: q.from}, pairs);
  if (fit.error) no(fit.error);
  if (fit.end > dur - 250) no('글이 말 끝까지 다 들어가지 못함 — 말 ' + (dur / 1000).toFixed(1) + '초, 글이 끝나는 때 ' + (fit.end / 1000).toFixed(1) + '초(글자당 ' + TYPE_MS + 'ms). 구절을 앞으로 옮기거나 글을 줄인다');
 } else { let from = q.from ?? 0; for (const [phrase] of pairs) { const i = q.text.indexOf(phrase, from); if (i < 0) no((q.text.includes(phrase) ? '앞 구절보다 앞에 있는 구절' : '큐 글에 없는 구절') + ' — ' + phrase); from = i + phrase.length; } }   // 녹화: 한 글자도 넣기 전에 구절 차례만 본다(시간은 합칠 때)
 ctx.commitAt = 0; ctx.commitMark = null; await codexFocus(c, ctx);   // 구절이 시작할 때 누르고 쓴다(ctx.say · atPhrase가 정한 「구절 끝 250ms 전」을 쓰지 않는다)
 const left = await composerText(ctx); if (left) no('입력칸에 남은 글이 있음 — 「' + left.slice(0, 40) + '」');
 const guard = async () => { const z = await c.serial(() => ctx.p.evaluate(zoneInPage)); if (z !== 'codex') no('입력 초점이 Codex가 아니라 ' + z + ' — 더 넣지 않고, 보내지 않고 멈춤'); };
 let done = '', n = 0; const t0 = Date.now();
 for (const [phrase, piece, act] of pairs) {
  await atPhrase(ctx, phrase);
  if (act) { await act(c, ctx); continue; }   // 쓰는 사이의 조작(위 짝 설명) — 글은 넣지 않는다. 초점은 다음 조각을 넣기 직전에 본다(파일을 여는 조작 뒤에는 초점이 편집기다 — 그 뒤 「Codex 입력칸 누르기」 조작이 돌려놓는다)
  ctx.commitAt = 0; ctx.commitMark = null; await guard();
  const r0 = ctx.silent ? ctx.rec() : null;
  await c.typeFast(piece, guard); done += piece;
  if (ctx.silent) ctx.anchor('piece', {rec: r0, rec_end: ctx.rec(), phrase, n: ++n, text: piece});
  const got = await composerText(ctx); if (done === ask ? got !== ask : got.trimEnd() !== done.trimEnd()) no('입력칸의 글이 넣은 글과 다름 — 입력칸 「…' + got.slice(-30) + '」, 넣은 글 「…' + done.slice(-30) + '」');
 }
 ctx.report?.push({cue: ctx.cueId, op: 'type', target: 'Codex 입력칸(쓰면서)', text: ask, ms: Date.now() - t0, pieces: pairs.length, ...(fit ? {lateMs: Math.round(fit.late), spareMs: Math.round(dur - 250 - fit.end)} : {}), fail: false});   // lateMs = 글이 말보다 가장 늦은 조각의 늦음(셈), spareMs = 글이 다 들어간 뒤 말 끝까지 남는 때(셈)
 if (ctx.silent) { ctx.commitAt = 0; ctx.commitMark = {commit_char: q.text.length, lead: 250, why: '쓰면서 말하기 — 말 끝 250ms 전에 보냄'}; }   // send의 gate가 실행 닻 commit으로 남긴다
 return send();
}
// 대본 파일 → {번호: 부탁 글}. 정본 대본 「제작 확인용」의 「### 부탁 글」 절에서 번호(① ② …)로 시작하는 줄을 그대로 읽는다 — 부탁 글의 주인은 대본 한 곳이다.
export function asksIn(file) {
 const t = readFileSync(file, 'utf8').replace(/\r/g, ''), i = t.indexOf('\n### 부탁 글');
 if (i < 0) throw Error(file + ': 「### 부탁 글」 절이 없음 (segs/lab-common.mjs asksIn)');
 const out = {};
 for (const l of t.slice(i + 5).split('\n### ')[0].split('\n')) { const m = /^([①-⑳]) (.+)$/.exec(l); if (m) { if (out[m[1]]) throw Error(file + ': 부탁 ' + m[1] + '이 둘 (segs/lab-common.mjs asksIn)'); out[m[1]] = m[2].trim(); } }
 if (!Object.keys(out).length) throw Error(file + ': 「### 부탁 글」 절에 번호 줄(① …)이 없음 (segs/lab-common.mjs asksIn)');
 return out;
}
// 짝을 짧게 적는 법: [[말 속 구절, 그 조각의 끝 글], …] — 부탁 글을 앞에서부터 「끝 글」이 끝나는 자리(뒤따르는 빈칸 포함)에서 잘라 조각을 만든다. 마지막 짝은 끝 글 없이 [구절]만 적고 남은 글 전부를 받는다.
// 부탁 글은 대본 「제작 확인용 — 부탁 글」 한 곳에만 두고(모듈에 사본을 두지 않는다), 모듈은 어디서 끊어 어느 구절에 쓸지만 적는다. 끝 글이 남은 글에 없거나, 마지막 짝에 끝 글이 있거나, 남는 글이 없으면 큐 id를 대며 멈춘다.
// 짝 사이에 {at: '말 속 구절', do: 조작}을 두면 쓰는 사이 그 구절에서 그 조작을 한다(글을 자르지 않는다 — askAlong의 [구절, '', 조작]). 마지막 짝으로는 두지 않는다.
export function cutPairs(id, ask, cuts) {
 const no = why => { throw Error(id + ': ' + why + ' (segs/lab-common.mjs cutPairs)'); };
 if (!Array.isArray(cuts) || !cuts.length) no('짝이 없음');
 let from = 0; const out = [];
 cuts.forEach((x, k) => {
  if (!Array.isArray(x)) { if (typeof x?.at !== 'string' || !x.at || typeof x.do !== 'function') no((k + 1) + '번째 짝이 [구절, 끝 글]도 {at: 구절, do: 조작}도 아님'); if (k === cuts.length - 1) no('마지막 짝은 쓰는 조각이어야 함(조작 짝 {at, do}로 끝나지 않는다)'); out.push([x.at, '', x.do]); return; }
  const last = k === cuts.length - 1, [phrase, upto] = x;
  if (typeof phrase !== 'string' || !phrase) no((k + 1) + '번째 짝에 말 속 구절이 없음');
  if (last) { if (upto != null) no('마지막 짝에는 끝 글을 적지 않는다(남은 글 전부를 받는다) — 「' + upto + '」'); if (from >= ask.length) no('마지막 짝이 받을 글이 남지 않음'); out.push([phrase, ask.slice(from)]); return; }
  if (typeof upto !== 'string' || !upto) no((k + 1) + '번째 짝에 끝 글이 없음');
  const i = ask.indexOf(upto, from); if (i < 0) no((k + 1) + '번째 짝의 끝 글 「' + upto + '」이 부탁 글의 남은 자리(' + (from + 1) + '번째 글자부터)에 없음 — 대본의 부탁 글이 바뀌었는지 본다');
  let to = i + upto.length; while (ask[to] === ' ') to++;
  out.push([phrase, ask.slice(from, to)]); from = to;
 });
 return out;
}
// 글이 말 안에 다 들어가는지 미리 셈한다(askAlong과 같은 셈 — 녹화 없이 도는 검사 ../구간검사.mjs도 쓴다). q = {text, dur(ms), marks?, from?, typeMs?(글자당 ms — 빨리 돌린 녹화를 묶을 때, 단계표 구간 머리 「쓰는 빠르기」)}. 돌려주는 값 = {end(글이 끝나는 때), late(글이 말보다 가장 늦는 조각), spare(말 끝 250ms 전까지 남는 때)} 또는 {error}
export function alongFit(q, pairs) {
 let from = q.from ?? 0, end = 0, late = 0;
 for (const [phrase, piece] of pairs) {
  const i = q.text.indexOf(phrase, from);
  if (i < 0) return {error: (q.text.includes(phrase) ? '앞 구절보다 앞에 있는 구절' : '큐 글에 없는 구절') + ' — ' + phrase};
  from = i + phrase.length;
  if (!piece) continue;   // 쓰는 사이의 조작 짝 — 글을 넣지 않으므로 시간 셈에 들지 않는다(구절 차례만 본다)
  const at = msAt(q, i, q.dur) + 250 + (end ? 0 : 700); late = Math.max(late, end - at); end = Math.max(end, at) + [...piece].length * (q.typeMs ?? TYPE_MS);
 }
 return {end, late, spare: q.dur - 250 - end};
}
// Codex 입력칸(ProseMirror)의 글 — 문단 사이와 줄바꿈은 줄바꿈 글자, 안내 글만 있는 빈 칸은 빈 글.
export const composerText = ctx => ctx.serial(async () => {
 const hits = [];
 for (const f of ctx.p.frames()) {
  if (f === ctx.p.mainFrame()) continue;
  try { const l = f.locator('[contenteditable=true]'), n = await l.count(); for (let i = 0; i < n; i++) if (await l.nth(i).isVisible()) hits.push(await l.nth(i).evaluate(e => [...e.children].map(p => [...p.childNodes].map(n => n.nodeName === 'BR' ? (n.classList.contains('ProseMirror-trailingBreak') ? '' : '\n') : n.textContent).join('')).join('\n').replace(/\u00a0/g, ' '))); }
  catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; }
 }
 if (hits.length !== 1) throw Error((ctx.cueId ?? '(큐 밖)') + ': Codex 입력칸이 ' + hits.length + '개 (segs/lab-common.mjs composerText)');
 return hits[0];
});
// Enter로 보낸다(실제 요청이 나간다 — 리허설도 같다). 돌려주는 값 = 보낸 시각(codexWait의 since).
export async function codexSubmit(c, ctx) {
 await c.gate();
 if (await c.serial(() => ctx.p.evaluate(zoneInPage)) !== 'codex') throw Error((ctx.cueId ?? '(큐 밖)') + ': 입력 초점이 Codex가 아님 — Enter를 보내지 않고 멈춤 (segs/lab-common.mjs codexSubmit)');
 const text = await composerText(ctx);
 const since = Date.now(); await c.serial(() => ctx.p.keyboard.press('Enter')); ctx.report?.push({cue: ctx.cueId, op: 'key', target: 'Enter', zone: 'codex', fail: false});
 noteSent(since, text);
 if (ctx.silent) ctx.anchor('submit', {rec: ctx.rec(since), text});   // 보낼 때마다 닻(맞추기가 답 기다림을 이 자리부터 센다)
 return since;
}
// 보낸 부탁의 머리 글 — codexDone이 그 부탁이 든 대화 기록만 읽게 한다. 같은 계정(CODEX_HOME)으로 다른 대화가 같은 때 돌면 그 대화의 task_complete를
// 우리 답으로 잘못 읽었다(07 r1201f-wg07a: 같은 때 돈 다른 시험 대화의 끝남을 읽어, 보낸 지 1초 만에 답이 왔다고 보고 구간을 끝냈다 — 2026-12-01).
// 보낸 뒤 멈춘 take를 잇는 길(WG_SINCE)은 남겨 둔 보낸 시각과 머리 글로 noteSent를 다시 부른다.
let SENT = null;
export const sentHead = text => String(text ?? '').replace(/\s+/g, ' ').trim().slice(0, 40);
export const noteSent = (since, text) => { SENT = {since, head: sentHead(text)}; };
export const lastSent = () => SENT;
// 응답이 끝나기를 기다린다(촬영준비 길 9): 화면이 아니라 <CODEX_HOME>/sessions의 rollout 기록에서 since 뒤의 task_complete를 찾는다.
// CODEX_HOME은 웹 VS Code 서버를 켠 값(촬영준비 길 1)을 실행할 때 환경변수로 준다(CODEX_HOME=… ./run.sh rec …).
// 돌려주는 값 = {message: 끝난 답, used: 계정 한도 사용률 %, ms: 보낸 뒤 걸린 시간, file}. 기록에 오류 사건이 있으면 그 글로 멈춘다(한도 · 로그인).
// codexDone = 기록을 한 번만 읽어, 끝났으면 codexWait과 같은 값을, 아직이면 {done: false, seen}을 돌려준다(기다리지 않는다 — 답이 늦을 때만 하는 기다림 말을 고를 때 쓴다).
export async function codexDone(since) {
 const home = process.env.CODEX_HOME;
 if (!home) throw Error('CODEX_HOME 없음 — 웹 VS Code 서버를 켠 값(촬영준비 길 1)을 CODEX_HOME=… ./run.sh 앞에 준다 (segs/lab-common.mjs codexDone)');
 const root = home.replace(/\\/g, '/') + '/sessions';
 const head = SENT && SENT.since === since ? SENT.head : null;
 let seen = null;   // 우리 대화(head가 없으면 마지막으로 읽은 대화)의 보낸 뒤 사건들
 for (const rel of await fs.readdir(root, {recursive: true})) {
  const file = root + '/' + rel.replace(/\\/g, '/');
  // 같은 대화에 이어 보낸 부탁은 그 대화의 기록 파일 끝에 덧붙는데, Windows는 Codex가 열어 둔 채 쓰는 파일의 수정 시각을 바로 갱신하지 않는다
  // (ws01e-r1: 마지막 기록 15:58:37인데 파일 시각은 15:54:12 — 「보낸 뒤 바뀐 파일」만 읽어 답이 끝난 것을 3분 동안 못 찾고 멈췄다, 2026-11-27).
  // 그래서 파일은 여섯 시간 안에 바뀐 것을 넓게 읽고, 보낸 뒤의 기록인지는 아래 줄마다의 시각으로만 가린다.
  if (!/rollout-[^/]*\.jsonl$/.test(file) || (await fs.stat(file)).mtimeMs < since - 6 * 3600e3) continue;
  let used = null, mine = !head, events = [];
  for (const line of (await fs.readFile(file, 'utf8')).split('\n')) {
   if (!line.trim()) continue;
   let o; try { o = JSON.parse(line); } catch { continue; }   // 쓰는 중인 마지막 줄
   const t = Date.parse(o.timestamp);
   if (t < since - 2000) continue;
   const p = o.payload ?? {};
   // 우리가 보낸 부탁이 든 대화만 읽는다(위 SENT). 다른 시험이 같은 부탁 글을 보낼 수 있으므로, 보낸 뒤 3분 안에 기록된 부탁 줄만 우리 것으로 본다.
   // 한 대화가 길어지면 Codex가 앞 대화를 먼저 줄이고(compacted) 나서야 부탁을 적는다 — 8회차 4편 nd-03a는 37초 뒤에 적혀, 한도가 15초이던 때 답이 끝난 것을 모른 채 섰다(2026-12-25).
   if (!mine) { if (t <= since + 180000 && o.type === 'response_item' && p.type === 'message' && p.role === 'user' && sentHead((p.content ?? []).map(x => x?.text ?? '').join(' ')).includes(head)) { mine = true; seen = events; } continue; }
   events.push(p.type ?? o.type); if (!head) seen = events;
   if (p.rate_limits?.primary) used = p.rate_limits.primary.used_percent;
   if (o.type === 'event_msg' && /error/.test(p.type ?? '')) throw Error('Codex 오류 사건 ' + p.type + ': ' + String(p.message ?? JSON.stringify(p)).slice(0, 400) + ' (' + file + ')');
   if (o.type === 'event_msg' && p.type === 'task_complete') return {done: true, message: p.last_agent_message, used, ms: Date.parse(o.timestamp) - since, file};
  }
 }
 return {done: false, seen: seen ?? (head ? ['(보낸 부탁 「' + head + '」이 든 대화 기록을 아직 못 찾음)'] : [])};
}
// 녹화는 답이 끝나면 닻 answer_done(rec = 기록의 task_complete 때, seen = 녹화가 알아챈 때, ms = 보낸 뒤 걸린 때)을 남기고 답을 위에서 아래로 한 번 굴려 글 지도를 남긴다(answerPass).
export async function codexWait(ctx, since, timeout = 900000) {   // 답은 대개 1~4분이고, 한 대화로 길게 이은 랩의 큰 부탁(5회차 06 ⑨)은 7분 28초 걸렸다(2026-12-23) — 420초에서 멈춰 답을 이어 받아야 했다
 for (;;) {
  const r = await codexDone(since);
  if (r.done) { if (ctx.silent) { answerDone(ctx, since, r); await answerPass(ctx); } return r; }
  if (Date.now() - since > timeout) throw Error('Codex 응답이 ' + Math.round(timeout / 1000) + '초 안에 끝나지 않음 — 마지막 사건: ' + r.seen.slice(-5).join(' · ') + ' (segs/lab-common.mjs codexWait)');
  await ctx.sleep(1000);
 }
}
// 답 끝 닻(녹화). r = codexDone이 돌려준 끝난 답. 같은 부탁의 끝을 두 번 적지 않는다.
export function answerDone(ctx, since, r) {
 if (ctx.__answered === since) return;
 ctx.__answered = since;
 ctx.anchor('answer_done', {rec: ctx.rec(since + r.ms), seen: ctx.rec(), ms: r.ms, since: ctx.rec(since)});
}
// 답 굴리기(녹화): 답이 다 선 뒤 Codex 대화 칸을 맨 위로 올리고, 보이는 칸의 70%씩 맨 아래까지 내리며 멈출 때마다 화면이 서기를 기다려 닻 settled(pass = 몇째 멈춤)와 글 지도를 남긴 뒤,
// 처음 굴린 자리로 되돌린다(구간 모듈의 다음 조작은 굴리기 전과 같은 화면에서 한다). 닻 answer_pass {rec(시작), rec_end, steps}. 합칠 때 말이 짚는 차례에 맞춰 그 굴림을 멈춰 늘리거나 뺀다.
// 굴릴 칸 = Codex 웹뷰 안에서 가장 넓은 굴리는 칸(아래부터 쌓는 column-reverse 칸은 맨 아래가 0이고 위로 갈수록 음수). 답이 한 화면에 다 들어와 굴릴 칸이 없으면 글 지도 하나만 남긴다.
export async function answerPass(ctx) {
 const SC = `(() => { let best = null, area = 0; for (const e of document.querySelectorAll('*')) { const st = getComputedStyle(e); if (!/(auto|scroll)/.test(st.overflowY) || e.scrollHeight <= e.clientHeight + 20 || !e.getClientRects().length) continue; const a = e.clientWidth * e.clientHeight; if (a > area) { area = a; best = e; } } return best; })()`;
 const look = async () => {   // [frame, {top, min, max, page, area}] — 가장 넓은 굴리는 칸
  const hits = [];
  for (const f of ctx.p.frames()) {
   if (f === ctx.p.mainFrame()) continue;
   try { const r = await f.evaluate('(() => { const e = ' + SC + '; if (!e) return null; const rev = getComputedStyle(e).flexDirection === "column-reverse", span = e.scrollHeight - e.clientHeight; return {top: e.scrollTop, min: rev ? -span : 0, max: rev ? 0 : span, page: e.clientHeight, area: e.clientWidth * e.clientHeight}; })()'); if (r) hits.push([f, r]); }
   catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; }
  }
  return hits.sort((a, b) => b[1].area - a[1].area)[0] ?? null;
 };
 const go = async (f, top) => {   // 부드럽게 굴리고 멈출 때까지 기다린다(100ms 간격 두 번 같은 값)
  await ctx.serial(() => f.evaluate('(t => { const e = ' + SC + '; e.scrollTo({top: t, behavior: "smooth"}); })(' + top + ')'));
  let last = null, same = 0;
  for (let k = 0; k < 60 && same < 2; k++) { await ctx.sleep(100); const v = await ctx.serial(() => f.evaluate('(() => ' + SC + '?.scrollTop ?? null)()')); same = last !== null && Math.abs(v - last) < 0.5 ? same + 1 : 0; last = v; }
  if (same < 2) throw Error((ctx.cueId ?? '(큐 밖)') + ': 답 굴리기 — Codex 대화 칸이 6초 안에 멈추지 않음 (segs/lab-common.mjs answerPass)');
  return last;
 };
 const r0 = ctx.rec(), s0 = await ctx.serial(look);
 if (!s0) { await ctx.settle({pass: 0}); ctx.anchor('answer_pass', {rec: r0, rec_end: ctx.rec(), steps: 0}); return 0; }
 const [f, s] = s0, step = Math.max(80, s.page * 0.7);
 let n = 0, at = await go(f, s.min); await ctx.settle({pass: ++n});
 while (at < s.max - 1) { at = await go(f, Math.min(s.max, at + step)); await ctx.settle({pass: ++n}); }
 if (Math.abs(at - s.top) >= 1) { await go(f, s.top); }
 ctx.anchor('answer_pass', {rec: r0, rec_end: ctx.rec(), steps: n});
 return n;
}
// 기다림 말(영상 V-14): 답이 늦을 때만 하는 말 ids. 녹화는 말하지 않고 닻 wait_start {lines: ids}를 남긴다 — 합칠 때 답이 걸린 때와 말 길이로 넣을 말을 정한다. 돌려주는 값 = 말한 큐 id 목록(녹화는 늘 빈 목록).
// 리허설은 기다림 말 큐도 조작 검사에 세려고 늘 말하는 것으로 센다.
export async function waitLines(ctx, since, ids) {
 if (ctx.silent) { ctx.anchor('wait_start', {lines: [...ids], since: ctx.rec(since)}); return []; }
 const said = [];
 for (const id of ids) { await ctx.say(id, null, {gap: 0}); said.push(id); ctx.__cue = {id, text: '', from: 0, t0: Date.now(), dur: 0}; }
 return said;
}
// 그림 한 장을 화면 가득 띄운다(녹화 전) — 웹 VS Code 밖의 화면(06-1 여는 장 — 데스크톱 장면 사진, 촬영준비 길 10) 위에 펜 그림 · 글상자를 그릴 때 쓴다. file = 그림의 절대 경로.
// 16:9가 아니면 찌그러지므로 멈춘다. 둘째 페이지에서 쓴다(PAGE=1 — 첫 페이지의 웹 VS Code를 떠나지 않게).
export async function imageView(c, ctx, file) {
 if (ctx.p.url().startsWith('http')) throw Error('그림은 웹 VS Code 페이지가 아닌 둘째 페이지에 띄운다 — PAGE=1 ./run.sh … (segs/lab-common.mjs imageView)');
 await c.serial(() => ctx.p.goto('file:///' + file.replace(/\\/g, '/')));
 const v = await c.serial(() => ctx.p.evaluate(() => {
  const img = document.images[0]; if (!img || !img.naturalWidth) return null;
  document.documentElement.style.cssText = 'margin:0;background:#000;overflow:hidden'; document.body.style.cssText = 'margin:0;overflow:hidden';
  img.style.cssText = 'display:block;width:100vw;height:100vh;margin:0;cursor:default';
  return {nw: img.naturalWidth, nh: img.naturalHeight, w: innerWidth, h: innerHeight, dpr: devicePixelRatio};
 }));
 if (!v) throw Error('그림을 열지 못함: ' + file + ' (segs/lab-common.mjs imageView)');
 if (v.nw * 9 !== v.nh * 16) throw Error('그림이 16:9가 아님(' + v.nw + '×' + v.nh + ') — 화면 가득 띄우면 찌그러진다: ' + file);
 if (v.w !== VIEW_W) throw Error('그림 화면 조건 불일치(화면 폭 기대 ' + VIEW_W + '): ' + JSON.stringify(v));
 return v;
}
// 명령 뒤 결과 파일과 터미널 끝 줄을 기다린다
export async function waitRun(ctx, lab, endText = '결과: output/result.html', timeout = 20000) {
 const t0 = Date.now();
 while (!(await exists(ctx, lab + '/output/result.json'))) { if (Date.now() - t0 > timeout) throw Error('실행 결과(output/result.json)가 생기지 않음'); await ctx.sleep(200); }
 await termWait(ctx, endText, timeout); await afterResult(ctx);
}
// 편집기에서 글이 text로 시작하는 줄이 편집기 위쪽 limit px 안에 올 때까지 휠로 내린다(화살표는 편집기 빈 곳으로 먼저 옮긴다 — 그 자리는 보이는 칸에서 잡는다.
//   글 전체 층 .view-lines는 굴린 만큼 위로 올라가 화면 밖일 수 있다)
export async function scrollEditorTo(c, ctx, text, limit = 420) {
 const e = await c.serial(() => ctx.p.evaluate(() => { const b = [...document.querySelectorAll('.editor-instance .editor-scrollable')].find(x => x.getBoundingClientRect().height > 0).getBoundingClientRect(); return {x: b.x + 700, y: b.y + 420}; }));
 await c.move(e.x, e.y); await c.gate();
 for (let n = 0; n < 12; n++) {
  const h = await c.serial(() => ctx.p.evaluate(text => { const l = [...document.querySelectorAll('.editor-instance .view-lines .view-line')].find(x => x.textContent.replace(/\u00a0/g, ' ').startsWith(text)); return l ? l.getBoundingClientRect().y : null; }, text));
  if (h !== null && h < limit) return;
  await c.serial(() => ctx.p.mouse.wheel(0, 240)); await ctx.sleep(450);
 }
 throw Error('편집기에서 줄을 찾지 못함: ' + text);
}
// 결과 화면에서 대상이 화면 아래쪽 안에 올 때까지 휠로 내린다(get은 좌표를 돌려주는 함수)
export async function scrollPageTo(c, ctx, get, h = 1037, margin = 160) {
 await c.gate();
 for (let n = 0; n < 30; n++) { const q = await get(); if (q.y < h - margin && q.y > 60) return q; await c.serial(() => ctx.p.mouse.wheel(0, 240)); await ctx.sleep(450); }
 throw Error('결과 화면에서 대상이 화면 안에 오지 않음');
}
// 결과 화면 표: cols칸 표에서 첫 칸이 key인 보이는 줄의 n번째 칸
export const tableCell = (c, ctx, key, n = 0, cols = null) => c.serial(() => ctx.p.evaluate(({key, n, cols}) => {
 const tr = [...document.querySelectorAll('tbody tr')].filter(r => (cols === null || r.cells.length === cols) && r.cells[0].textContent.trim() === key && !r.classList.contains('hide'));
 if (tr.length !== 1) throw Error('표 줄이 ' + tr.length + '개: ' + key);
 const b = tr[0].cells[n].getBoundingClientRect(); return {x: b.x + Math.min(30, b.width / 2), y: b.y + b.height / 2};
}, {key, n, cols})).then(q => aimed(ctx, '표 ' + key + ' 칸 ' + n, q));
export const tableHead = (c, ctx, name) => c.serial(() => ctx.p.evaluate(name => { const th = [...document.querySelectorAll('th')].filter(e => e.textContent.trim() === name && e.getBoundingClientRect().width > 0); if (th.length !== 1) throw Error('표 머리 ' + th.length + '개: ' + name); const b = th[0].getBoundingClientRect(); return {x: b.x + 20, y: b.y + b.height / 2}; }, name)).then(q => aimed(ctx, '표 머리 ' + name, q));

// 강조 대상(c.emph의 첫 인자): 편집기에서 글이 text로 시작하는 줄 · 터미널에서 text가 든 마지막 줄(둘 다 그 줄의 글자가 차지한 폭만큼) · 결과 화면 표에서 첫 칸이 key인 줄(n을 주면 그 줄의 n번째 칸) · Codex 패널 안의 비율 상자(웹뷰라 글을 잴 수 없다 — 녹화 답 화면을 보고 정한다)
export const em = {
 line: text => ({sel: '.editor-instance .view-lines .view-line', starts: text, tight: true}),
 term: text => ({sel: '.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *) > div', has: text, pick: 'last', tight: true}),
 row: (key, n = null) => ({sel: 'tbody tr', cell: [0, key], ...(n == null ? {} : {child: n})}),
 codex: (x0, y0, x1, y1) => ({codex: [x0, y0, x1, y1]}),
 box: b => ({box: [b.x, b.y, b.w, b.h]}),   // codexBoxes가 잰 Codex 답 안 요소 상자
};

// ── 시작 확인 · 흐린 강조 · Codex 새 대화와 입력칸 · 탐색기 · 탭 · 편집기 · 칸 상자: 구간 모듈과 단계 실행기(../단계실행.mjs)가 함께 쓴다 ──
// 대상이 없거나 여럿이면 큐 id를 대며 멈춘다. 편 전용 값(랩 폴더 · 부탁 글 · 그림 정의)은 편 공용 모듈(<접두>-common.mjs)에 둔다.
// 녹화 전 시작 상태 확인 · 맞춤(큐 밖). 정적 검사(../구간검사.mjs)는 이 안을 돌리지 않는다(화면이 없다)
export const pre = (ctx, fn) => fn();
// 대본의 「흐린 띠 · 흐린 테두리」(지금 말의 중심이 아니라 둘레를 보일 때) — 그림 층의 흐린 강조(../draw.mjs faint). 기록(timing.json highlights)에 faint: true로 남아 합칠 때도 흐리게 얹힌다.
export async function faint(c, ctx, target, o = {}) {
 await c.emph(target, {...o, faint: true});
 ctx.report?.push({cue: ctx.cueId, op: 'emph', target: '흐리게', fail: false});
}
// 새 대화 단추를 누른 뒤 빈 새 대화가 뜰 때까지 기다린다: 입력칸 안내 글이 있고 앞 답의 「Worked for Ns」 줄이 없다(10초 안에 안 뜨면 그 큐에서 멈춘다)
export async function blankChat(c, ctx) {
 for (let k = 0; !isNewChat(await c.serial(() => ctx.p.text())); k++) { if (k >= 20) throw Error((ctx.cueId ?? '(큐 밖)') + ': 새 대화를 눌러도 빈 대화가 뜨지 않음 (segs/lab-common.mjs blankChat)'); await ctx.sleep(500); }
}
// Codex 요청 입력칸의 상자(테두리로 짚는다)
export const codexInput = async (c, ctx) => { const q = await codexEl(c, ctx, {input: true}); return em.box({x: q.x - q.w / 2, y: q.y - q.h / 2, w: q.w, h: q.h}); };
// 탐색기
export const label = name => ({sel: '.explorer-folders-view .monaco-list-row .label-name', text: name});   // 강조 대상: 탐색기 행의 이름 글자
// 펼친 폴더 둘에 같은 이름의 파일이 있을 때(6회차 skills/<스킬>/SKILL.md) 경로로 그 행 하나의 이름 상자를 잰다. 이름이 하나뿐이면 null(label로 충분하다)
export const labelBox = (c, ctx, name, path, level) => c.serial(() => ctx.p.evaluate(({name, path, level, js}) => { const same = [...document.querySelectorAll('.explorer-folders-view .monaco-list-row .label-name')].filter(e => e.textContent.trim() === name && e.getBoundingClientRect().height > 0); if (same.length < 2) return null; const r = (0, eval)(js)(path, level); if (r.length !== 1) throw Error('탐색기 행 ' + path + '(깊이 ' + level + ')이 ' + r.length + '개'); const b = r[0].querySelector('.label-name').getBoundingClientRect(); return {x: b.x, y: b.y, w: b.width, h: b.height}; }, {name, path, level, js: ROWS_IN_PAGE}));
// 탐색기 행을 짚는 화살표 자리: 이름 왼쪽의 접기 화살표 칸(파일 아이콘보다 왼쪽). 이름이나 아이콘 위에 서면 전체 경로 풍선이 떠 아래 행을 가린다(촬영준비 함정 — wv03-dry2의 components.csv).
// 위 row(이름 가운데에서 34px 왼쪽)는 긴 이름에서 아직 글자 위라 쓰지 않는다.
export const twistie = (c, ctx, name, level) => c.serial(() => ctx.p.evaluate(({name, level, js}) => { const r = (0, eval)(js)(name, level); if (r.length !== 1) throw Error('탐색기 행 ' + name + '(깊이 ' + level + ')이 ' + r.length + '개'); const b = r[0].querySelector('.label-name').getBoundingClientRect(); return {x: b.left - 30, y: b.top + b.height / 2}; }, {name, level, js: ROWS_IN_PAGE}));
// 탐색기 폴더 행(이름 · 깊이)이 펴져 있는가 — 'true' | 'false', 그 행이 없으면 null(fold · wo-common unfold가 쓴다)
export const expanded = (c, ctx, name, level) => c.serial(() => ctx.p.evaluate(({name, level, js}) => (0, eval)(js)(name, level)[0]?.getAttribute('aria-expanded') ?? null, {name, level, js: ROWS_IN_PAGE}));
// 폴더를 눌러 펴거나(open = true) 접는다 — 접기 화살표 칸을 누른다(twistie). 이미 그 상태면 앞 구간의 끝 상태가 어긋난 것이므로 큐 id를 대며 멈춘다(누르면 거꾸로 된다).
export async function fold(c, ctx, name, level, open) {
 let now = await expanded(c, ctx, name, level);
 for (let k = 0; now === null && k < 20; k++) { await ctx.sleep(250); now = await expanded(c, ctx, name, level); }   // 방금 친 명령이 만든 폴더는 탐색기에 1 ~ 2초 뒤에 뜬다(8회차 4편 measure의 data/past) — 5초까지 기다린다
 if (now === null) throw Error(ctx.cueId + ': 탐색기에 폴더 ' + name + '(깊이 ' + level + ')가 없음 (segs/lab-common.mjs fold)');
 if ((now === 'true') === open) throw Error(ctx.cueId + ': 탐색기 폴더 ' + name + '가 이미 ' + (open ? '펴져' : '접혀') + ' 있음 — 앞 구간의 끝 상태가 아니다 (segs/lab-common.mjs fold)');
 const q = await twistie(c, ctx, name, level); await c.clickAt(q.x, q.y);
 await ctx.waitFor(rowsJs(name, level) + '[0]?.getAttribute("aria-expanded") === "' + open + '"', 8000);
}
// 탐색기의 파일을 연다(행을 누른 뒤 Enter — 촬영준비 길 4, 누르는 자리는 이름 왼쪽 twistie). 이미 열린 탭이면 그 탭이 앞에 온다.
export async function openFile(c, ctx, name, level) {
 await rowSeen(ctx, name, level);
 const f = await twistie(c, ctx, name, level); await c.clickAt(f.x, f.y); await c.key('Enter');
 await ctx.waitFor('document.querySelector(".tabs-container .tab.active .label-name")?.textContent === ' + JSON.stringify(String(name).split('/').at(-1)));
 await ctx.sleep(400);
}
// 탐색기에서 파일을 복사해 같은 자리에 붙여 넣는다 — 학생 가이드가 시키는 길 그대로(4회차 키 넣기 「.env.example을 복사해 같은 자리에 붙여 넣고」), 그 행을 오른쪽 클릭해
// 메뉴의 Copy, 탐색기 빈 자리(맨 위 폴더)를 오른쪽 클릭해 Paste(학생이 화면에서 따라 할 수 있게 메뉴로 — 행을 눌러 Ctrl+C · Ctrl+V를 보내니 미리 보기로 열린 편집기가 초점을
// 가져가 키가 편집기로 갔다, 4회차 리허설 ie-07a). 웹 VS Code는 Paste를 폴더 메뉴에만 두고, 복사를 브라우저 클립보드에도 적으므로 녹화 브라우저 맥락에 클립보드 권한을 먼저 준다.
// VS Code는 붙인 파일에 새 이름(「<이름> copy<확장자>」 꼴)을 붙이므로, 같은 깊이에 새로 선 행 하나를 찾아 그 이름을 돌려준다. 새 행이 하나가 아니면 멈춘다.
const rowNames = (c, ctx, level) => c.serial(() => ctx.p.evaluate(level => [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].filter(e => e.getAttribute('aria-level') === String(level)).map(e => e.querySelector('.label-name')?.textContent.trim()), level));
const ROW = '.explorer-folders-view .monaco-list-row .label-name';
const 메뉴 = async (c, ctx, name, item) => { await c.rightClickSel(ROW, name); await c.menuItem(item); rep0(ctx, {op: 'click', target: '탐색기 ' + name + ' 오른쪽 클릭 → ' + item}); };
const rep0 = (ctx, o) => ctx.report?.push({cue: ctx.cueId, fail: false, ...o});
export async function copyPaste(c, ctx, name, level) {
 await rowSeen(ctx, name, level);
 const before = new Set(await rowNames(c, ctx, level));
 await ctx.p.context().grantPermissions(['clipboard-read', 'clipboard-write'], {origin: new URL(ctx.p.url()).origin});
 await 메뉴(c, ctx, name, 'Copy');
 const q = await c.serial(() => ctx.p.evaluate(() => { const v = document.querySelector('.explorer-folders-view'), b = v.getBoundingClientRect(), last = [...v.querySelectorAll('.monaco-list-row')].at(-1).getBoundingClientRect(); return b.bottom - last.bottom >= 24 ? {x: b.x + b.width * 0.4, y: Math.min(b.bottom - 8, last.bottom + 24)} : null; }));
 if (!q) throw Error(ctx.cueId + ': 탐색기에 빈 자리가 없어 맨 위 폴더 메뉴(Paste)를 열 수 없음 — 앞 구간에서 펼친 폴더를 접는다 (segs/lab-common.mjs copyPaste)');
 await c.move(q.x, q.y); await c.serial(() => ctx.p.mouse.click(q.x, q.y, {button: 'right'})); await ctx.sleep(400);
 await c.menuItem('Paste'); rep0(ctx, {op: 'click', target: '탐색기 빈 자리 오른쪽 클릭 → Paste'});
 let fresh = [];
 for (let k = 0; k < 40 && fresh.length !== 1; k++) { await ctx.sleep(200); fresh = (await rowNames(c, ctx, level)).filter(n => !before.has(n)); }
 const toast = await c.serial(() => ctx.p.evaluate(() => [...document.querySelectorAll('.notification-toast')].map(e => e.textContent).find(s => /clipboard/i.test(s)) ?? null));
 if (toast) throw Error(ctx.cueId + ': 붙여 넣은 뒤 클립보드 알림이 뜸 — 「' + toast.slice(0, 80) + '」 — 알림이 Codex 입력칸을 가린다(F1 Notifications: Clear All Notifications 뒤 그 구간부터) (segs/lab-common.mjs copyPaste)');
 if (fresh.length !== 1) throw Error(ctx.cueId + ': ' + name + '을 붙여 넣은 뒤 탐색기에 새 행이 ' + fresh.length + '개 — ' + (fresh.join(' · ') || '없음') + ' (segs/lab-common.mjs copyPaste)');
 return fresh[0];
}
// 탐색기 행의 이름을 바꾼다 — 그 행을 오른쪽 클릭해 메뉴의 Rename…(웹 VS Code 영어 화면의 글), 이름 칸 글을 모두 골라 새 이름을 치고 Enter. 바뀐 이름의 행이 설 때까지 기다리고, 옛 이름이 남으면 멈춘다.
export async function renameRow(c, ctx, from, to, level) {
 await rowSeen(ctx, from, level);
 await c.rightClickSel(ROW, from);
 try { await c.menuItem('Rename...'); } catch { await c.menuItem('Rename'); }
 rep0(ctx, {op: 'click', target: '탐색기 ' + from + ' 오른쪽 클릭 → Rename'});
 await ctx.waitFor('document.activeElement?.matches(".explorer-folders-view .monaco-inputbox input")', 5000);   // 이름 칸이 초점을 받았나(c.key가 본 초점 자리 「explorer」 안)
 await c.key('Control+a');
 if (!await c.serial(() => ctx.p.evaluate(() => document.activeElement?.matches('.explorer-folders-view .monaco-inputbox input')))) throw Error(ctx.cueId + ': 이름 칸이 초점을 잃음 — 치지 않고 멈춤 (segs/lab-common.mjs renameRow)');
 await c.serial(() => ctx.p.keyboard.type(to, {delay: TYPE_MS})); rep0(ctx, {op: 'type', target: '탐색기 이름 칸', text: to});
 await c.key('Enter');
 await rowSeen(ctx, to, level);
 if ((await rowNames(c, ctx, level)).includes(from)) throw Error(ctx.cueId + ': 이름을 ' + to + '로 바꾼 뒤에도 ' + from + ' 행이 남아 있음 (segs/lab-common.mjs renameRow)');
}
// 앞에 있는 편집기 탭을 닫는다(탭의 닫기 단추)
// 열려 있는 탭을 눌러 앞으로 가져온다. 이미 연 파일로 돌아가는 자리에 쓴다 — 탐색기에서 다시 누르면, 그사이 생긴 파일에 밀려 그 줄이 화면 밖일 수 있다(8회차 4편 report.json)
export async function pressTab(c, ctx, name) {
 const q = await c.serial(() => ctx.p.evaluate(name => {
  const w = document.querySelector('.part.editor .tabs-container').getBoundingClientRect(), t = [...document.querySelectorAll('.part.editor .tabs-container .tab')].filter(e => e.querySelector('.label-name')?.textContent === name), b = t[0]?.getBoundingClientRect();
  return {n: t.length, seen: !!b && b.left >= w.left - 1 && b.right <= w.right + 1, x: b ? b.x + Math.min(b.width / 2, 60) : 0, y: b ? b.y + b.height / 2 : 0};
 }, name));
 if (q.n !== 1 || !q.seen) throw Error(ctx.cueId + ': 누를 탭 ' + name + (q.n === 1 ? '이 탭 줄 밖에 있음' : '이 ' + q.n + '개') + ' (segs/lab-common.mjs pressTab)');
 await c.clickAt(q.x, q.y);
 await ctx.waitFor('document.querySelector(".tabs-container .tab.active .label-name")?.textContent === ' + JSON.stringify(name) + ' && !!document.activeElement?.closest(".part.editor")', 8000);
 await ctx.sleep(300);
}
export async function closeTab(c, ctx, name) {
 const on = await c.serial(() => ctx.p.evaluate(() => document.querySelector('.tabs-container .tab.active .label-name')?.textContent ?? null));
 if (on !== name) throw Error(ctx.cueId + ': 앞에 있는 탭이 ' + name + '이 아니라 ' + on + ' (segs/lab-common.mjs closeTab)');
 await c.clickSel('.tabs-container .tab.active .tab-actions .action-label');
 await ctx.waitFor('![...document.querySelectorAll(".tabs-container .tab .label-name")].some(e => e.textContent === ' + JSON.stringify(name) + ')', 8000);
}
// 편집기
export const tabName = (name = null) => name ? {sel: '.tabs-container .tab .label-name', text: name} : {sel: '.tabs-container .tab.active .label-name'};   // 편집기 탭의 파일 이름
// 앞 편집기에서 그 글로 시작하는 화면 줄(한 줄 짚기처럼 앞 빈칸을 걷고 견준다) 뒤에 꺾여 이어진 화면 줄이 몇 개인가(줄 꺾기 뒤에만 0보다 크다 — lines의 셈과 같다).
//   그 글의 줄이 꼭 하나가 아니면 0 — 한 줄 짚기가 그 까닭으로 멈춘다
export const wrappedAfter = (c, ctx, text) => c.serial(() => ctx.p.evaluate(text => {
 const norm = s => s.replace(/\u00a0/g, ' ').trimStart(); text = text.trimStart();
 const ls = [...document.querySelectorAll('.editor-instance .view-lines .view-line')].filter(e => e.getBoundingClientRect().height > 0).sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
 const nums = [...document.querySelectorAll('.editor-instance .margin-view-overlays .line-numbers')].filter(e => e.textContent.trim()).map(e => e.getBoundingClientRect().top);
 if (ls.filter(e => norm(e.textContent).startsWith(text)).length !== 1) return 0;
 let i = ls.findIndex(e => norm(e.textContent).startsWith(text)), n = 0;
 while (i + 1 < ls.length && !nums.some(t => Math.abs(t - ls[i + 1].getBoundingClientRect().top) < 3)) { i++; n++; }
 return n;
}, text));
// 앞 편집기의 꺾여 이어진 화면 줄 수(줄 꺾기 단계가 꺾기 전후를 잰다). 열린 편집기가 없으면 null
export const wrappedRows = (c, ctx) => c.serial(() => ctx.p.evaluate(() => {
 const ed = document.querySelector('.editor-group-container .editor-instance'); if (!ed) return null;
 const nums = [...ed.querySelectorAll('.margin-view-overlays .line-numbers')].filter(e => e.textContent.trim()).map(e => e.getBoundingClientRect().top);
 return [...ed.querySelectorAll('.view-lines .view-line')].filter(e => { const r = e.getBoundingClientRect(); return r.height > 0 && !nums.some(t => Math.abs(t - r.top) < 3); }).length;
}));
export const lineNo = n => ({sel: '.editor-instance .margin-view-overlays .line-numbers', text: String(n)});   // 줄 번호 칸의 숫자
// 편집기 줄들의 글자 자리(줄마다 하나) — from으로 시작하는 줄부터 to로 시작하는 줄까지. more = true면 to 줄이 꺾여 이어진 화면 줄(빈 줄 앞까지)도 넣는다.
// 돌려주는 값은 강조 대상 {rects}다. 띠는 줄마다, 테두리는 모두를 두르는 상자 하나로 그려진다(draw.mjs). 글자가 편집기 오른쪽 밖으로 나간 줄은 보이는 데까지만 잰다.
// 줄 꺾기(Alt+Z)로 꺾인 파일 줄은 이어진 화면 줄까지 한 줄이다 — 꺾여 이어진 화면 줄에는 줄 번호가 붙지 않으므로(줄 번호 칸이 그 높이에 없다) 그것으로 가른다.
//   꺾지 않은 편집기에는 그런 화면 줄이 없어 그전과 같다(2026-12-18 — 5회차 답안지 CSV 한 줄이 1,900자라 꺾어 보인다).
// trim = true면 한 줄 짚기(em.line — draw.mjs)처럼 앞 빈칸을 걷고 견준다(꺾인 한 줄을 이 셈으로 잡을 때 — 단계실행 「편집기 줄」).
// 그 글로 시작하는 줄이 편집기 칸 오른쪽을 넘는가 — 넘는 줄 하나를 짚으면 띠가 Codex 칸까지 그려졌다(8회차 1편 감지 기준 표). 넘으면 lines로 재어 칸 안에서 끝낸다
export const overflows = (c, ctx, text) => c.serial(() => ctx.p.evaluate(text => {
 const e = [...document.querySelectorAll('.editor-instance .view-lines .view-line')].filter(e => e.getBoundingClientRect().height > 0).find(e => e.textContent.replace(/\u00a0/g, ' ').trimStart().startsWith(text.trimStart())); if (!e) return false;
 const g = document.createRange(); g.selectNodeContents(e);
 return Math.max(...[...g.getClientRects()].map(q => q.right)) > (e.closest('.editor-scrollable') || e.closest('.monaco-editor')).getBoundingClientRect().right - 24;
}, text));
export const lines = (c, ctx, from, to = from, more = false, same = false, trim = false) => c.serial(() => ctx.p.evaluate(({from, to, more, same, trim}) => {
 const norm = s => { s = s.replace(/\u00a0/g, ' '); return trim ? s.trimStart() : s; };
 if (trim) { from = from.trimStart(); to = to.trimStart(); }
 const ls = [...document.querySelectorAll('.editor-instance .view-lines .view-line')].filter(e => e.getBoundingClientRect().height > 0).sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
 const nums = [...document.querySelectorAll('.editor-instance .margin-view-overlays .line-numbers')].filter(e => e.textContent.trim()).map(e => e.getBoundingClientRect().top);
 const wrapped = i => i < ls.length && !nums.some(t => Math.abs(t - ls[i].getBoundingClientRect().top) < 3);   // 꺾여 이어진 화면 줄
 const whole = i => { while (wrapped(i + 1)) i++; return i; };
 const i0 = ls.findIndex(e => norm(e.textContent).startsWith(from)); let i1 = ls.findIndex(e => norm(e.textContent).startsWith(to));
 if (i0 < 0 || i1 < i0) throw Error('편집기에 줄 없음: ' + (i0 < 0 ? from : to));
 i1 = whole(i1);
 if (more) while (i1 + 1 < ls.length && norm(ls[i1 + 1].textContent).trim() !== '') i1++;
 if (same) while (i1 + 1 < ls.length && norm(ls[i1 + 1].textContent).startsWith(from)) i1 = whole(i1 + 1);   // 그 글로 시작하는 이어진 줄 모두(편집기 줄 「…」 모두)
 const A = (ls[i0].closest('.editor-scrollable') || ls[i0].closest('.monaco-editor')).getBoundingClientRect(), out = [];
 for (let k = i0; k <= i1; k++) {
  const e = ls[k];
  const g = document.createRange(); g.selectNodeContents(e); let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity;
  for (const q of g.getClientRects()) { if (q.width <= 0 || q.height <= 0) continue; l = Math.min(l, q.left); t = Math.min(t, q.top); r = Math.max(r, q.right); b = Math.max(b, q.bottom); }
  if (r === -Infinity) continue;
  // 꺾여 이어진 화면 줄은 한 줄이 편집기 높이보다 길면(답안지 한 줄 1,900자) 칸 밖에 남는다 — 보이는 데까지만 짚는다. 줄의 첫 화면 줄이 칸 밖이면 굴러간 것이라 멈춘다
  if ((t < A.top - 1 || b > A.bottom + 1) && k > i0 && wrapped(k)) continue;
  if (t < A.top - 1 || b > A.bottom + 1) throw Error('편집기 줄이 보이는 칸 밖으로 굴러가 있음: ' + norm(e.textContent).slice(0, 30));
  r = Math.min(r, A.right - 24); if (r > l) out.push([l, t, r - l, b - t]);
 }
 if (!out.length) throw Error('편집기 줄에 글자가 없음: ' + from);
 return {rects: out};
}, {from, to, more, same, trim}));
// 앞 편집기가 칸 안에 다 보이는 줄 번호의 처음 · 끝, 줄 높이(px), 화살표를 둘 빈 곳. 편집기가 없으면 null.
//   칸 위쪽에 붙어 있는 줄(Sticky Scroll — 마크다운은 지금 절의 제목이 붙는다)에 가려진 줄은 보이지 않는 줄로 센다 — 4회차 iu-10a에서 「## 본보기」가 붙어 그 밑 줄을 가렸다
const editorView = (c, ctx) => c.serial(() => ctx.p.evaluate(() => {
 const vis = e => { const b = e.getBoundingClientRect(); return b.height > 0 && b.width > 0; };
 const sc = [...document.querySelectorAll('.editor-instance .editor-scrollable')].find(vis); if (!sc) return null;
 const A = sc.getBoundingClientRect(), sw = [...document.querySelectorAll('.editor-instance .sticky-widget')].find(vis), top = sw ? Math.max(A.top, sw.getBoundingClientRect().bottom) : A.top;
 const nums = [...document.querySelectorAll('.editor-instance .margin-view-overlays .line-numbers')].filter(vis).map(e => ({k: Number(e.textContent.trim()), b: e.getBoundingClientRect()})).filter(x => x.k > 0 && x.b.top >= top - 1 && x.b.bottom <= A.bottom + 1).sort((a, b) => a.k - b.k);
 if (!nums.length) return null;
 const lh = nums.length > 1 ? (nums.at(-1).b.top - nums[0].b.top) / (nums.at(-1).k - nums[0].k) : 19;
 return {first: nums[0].k, last: nums.at(-1).k, lh, x: A.x + A.width * 0.7, y: A.y + A.height * 0.5};
}));
// 편집기를 휠로 굴린다 — left(v) = 더 굴려야 할 줄 수(아래로 +, 위로 −, 다 됐으면 0), at = 화살표를 둘 자리(없으면 편집기 빈 곳). 굴리기는 말하지 않는다(영상 V-14).
// 휠 한 번이 굴리는 양은 일정하지 않다. 웹 VS Code 편집기는 휠 한 번을 요청한 px만큼 굴리기도 하고, 요청과 상관없이 3줄쯤(약 50px)만 굴리기도 한다 — 앞선 휠의 내력에 따라 바뀐다(2026-12-19 실측: 60 · 120 · 600 · 2,400px 모두 3줄 안팎).
//   그래서 굴린 뒤 실제로 움직인 줄 수를 재고, 남은 거리를 그 걸음으로 나눈 횟수만큼 잇달아 굴린다(학생이 휠을 여러 칸 돌리는 것과 같다). 요청한 만큼 굴렀다고 보고 방향이 바뀔 때마다 반씩 줄이던 셈은
//   먼 줄에 스무 번 안에 닿지 못해 멈췄다(4회차 iu-10a 「줄로 가기 90~102」 — 40째 줄에서 스무 번 굴려 90째 줄, 리허설 세 번 중 두 번).
async function editorWheel(c, ctx, left, at, what) {
 const where = ' (segs/lab-common.mjs ' + what + ')';
 let v = await editorView(c, ctx); if (!v) throw Error(ctx.cueId + ': 보이는 편집기가 없음' + where);
 if (!left(v)) return;
 await c.move(at ? at.x : v.x, at ? at.y : v.y); await c.gate();
 // 휠 뒤 화면이 멎을 때까지 잰다 — 움직이기까지 0.3~0.6초(바쁘면 더) 걸려 2초까지 보고, 움직였으면 같은 자리가 세 번 이어 읽힐 때
 const settle = async from => {
  let prev = from, same = 0;
  for (let t = 0; t < 40; t++) { await ctx.sleep(50); const w = await editorView(c, ctx); if (!w) continue; if (w.first !== prev) { prev = w.first; same = 0; } else if (w.first !== from && ++same >= 3) return w; }
  return editorView(c, ctx);
 };
 let per = null;   // 휠 한 번에 실제로 움직인 줄 수(굴릴 때마다 다시 잰다)
 for (let k = 0; k < 10; k++) {
  const d = left(v), times = per ? Math.min(40, Math.max(1, Math.round(Math.abs(d) / per))) : 1, dy = Math.round(Math.sign(d) * Math.min(Math.abs(d), per ?? Infinity) * v.lh), from = v.first;
  for (let i = 0; i < times; i++) { if (i) await ctx.sleep(40); await c.serial(() => ctx.p.mouse.wheel(0, dy)); }
  v = await settle(from); if (!v) throw Error(ctx.cueId + ': 굴리는 동안 편집기가 사라짐' + where);
  if (!left(v)) return;
  const moved = Math.abs(v.first - from);
  if (!moved) throw Error(ctx.cueId + ': 편집기에 휠을 굴려도 움직이지 않음 — 파일 끝이거나 화살표 아래 다른 칸이 휠을 받음' + where);
  per = moved / times;
 }
 throw Error(ctx.cueId + ': 편집기를 열 번 굴려도 닿지 않음(보일 줄이 편집기 높이보다 많은가)' + where);
}
// 편집기를 굴려 줄 번호 n~m이 모두 보이는 칸 안에 오게 한다(화살표를 편집기 빈 곳으로 옮긴 뒤 휠)
export const editorShow = (c, ctx, n, m = n) => editorWheel(c, ctx, v => v.first > n ? -(v.first - n + 1) : v.last < m ? m - v.last + 1 : 0, null, 'editorShow 줄 ' + n + '~' + m);
// 편집기를 맨 위로 굴린다(화살표를 편집기 빈 곳으로 옮긴 뒤 휠) — first = 그 파일 첫 줄의 앞 글
export async function editorTop(c, ctx, first) {
 const e = await c.serial(() => ctx.p.evaluate(() => { const b = document.querySelector('.editor-instance .editor-scrollable').getBoundingClientRect(); return {x: b.x + b.width * 0.75, y: b.y + b.height * 0.6}; }));
 await c.move(e.x, e.y); await c.gate();
 await editorWheel(c, ctx, v => v.first > 1 ? -v.first : 0, e, 'editorTop');
 const seen = await c.serial(() => ctx.p.evaluate(first => { const A = document.querySelector('.editor-instance .editor-scrollable').getBoundingClientRect(); const l = [...document.querySelectorAll('.editor-instance .view-lines .view-line')].find(x => x.textContent.replace(/\u00a0/g, ' ').startsWith(first)); return !!l && l.getBoundingClientRect().top >= A.top - 1; }, first));
 if (!seen) throw Error(ctx.cueId + ': 편집기를 올려도 첫 줄이 보이지 않음 — ' + first + ' (segs/lab-common.mjs editorTop)');
}
// 편집기 줄을 짚는 화살표 자리: 그 줄 왼쪽 줄 번호 칸 옆(글을 덮지 않는다). t = 강조 대상({rects} · {box})
export const gutter = (c, ctx, t) => c.serial(() => ctx.p.evaluate(r => { const v = [...document.querySelectorAll('.editor-instance .view-lines')].find(e => e.getBoundingClientRect().height > 0); if (!v) throw Error('보이는 편집기가 없음'); const b = v.getBoundingClientRect(); return {x: b.x - 22, y: r[1] + r[3] / 2 - 6}; }, (t.rects ?? [t.box])[0]));
// 화면의 칸
// 바깥 문서의 요소 하나를 안쪽으로 inset만큼 줄인 상자(테두리가 화면 밖으로 나가지 않게) — 탐색기 칸 · 편집기 칸
export const area = (c, ctx, sel, inset = 10) => c.serial(() => ctx.p.evaluate(({sel, inset}) => {
 const es = [...document.querySelectorAll(sel)].filter(e => e.getBoundingClientRect().width > 0);
 if (es.length !== 1) throw Error('보이는 칸이 ' + es.length + '개: ' + sel);
 const b = es[0].getBoundingClientRect(); return {box: [b.x + inset, b.y + inset, b.width - 2 * inset, b.height - 2 * inset]};
}, {sel, inset}));

// ── 조작 층: ../ui.mjs의 vscode(ctx) + 조작 기록 · 화면 안 검사 · 입력 초점 검사 · 말 자리(맨 위 머리말 ①②③) ──
// 말 시각(../말시각.py): [[글자 자리, ms], …]. 기록 자리 이름 짓기의 정본은 ../닻셈.py 말시각_파일(<work>/말시각/<큐>@<음성 mp3 sha256 앞 16자>.json — 음성 바이트로 짓는다).
// 말시각읽기(work, 음성 폴더, 큐, 지금 큐 글) → {dur: 음성 길이 ms, marks} — 음성 기록 · 음성이 없거나 음성 글이 지금 글과 다르면 null, 말시각 기록이 없거나 그 음성과 다른 판이면 marks: null.
// 리허설(쓰면서 말하기의 글이 말 안에 다 드는지)과 녹화 전 검사(단계실행.mjs · 구간검사.mjs)만 읽는다 — marks가 없으면 글자 수로 어림한다. 녹화는 읽지 않는다.
export const 말시각읽기 = (work, audio, id, text) => {
 let a, mp3; try { a = JSON.parse(readFileSync(path.join(audio, id + '.json'), 'utf8')); mp3 = readFileSync(path.join(audio, id + '.mp3')); } catch { return null; }
 if (a.text !== text) return null;
 let m = null; try { m = JSON.parse(readFileSync(path.join(work, '말시각', `${id}@${createHash('sha256').update(mp3).digest('hex').slice(0, 16)}.json`), 'utf8')); } catch {}
 return {dur: a.duration_ms, marks: m && m.text === text && m.duration_ms === a.duration_ms ? m.marks : null};
};
const speechMarks = (ctx, id, text) => { const r = 말시각읽기(ctx.out.replace(/\\/g, '/').replace(/\/[^/]+$/, ''), ctx.audio, id, text); return r?.marks ? {marks: r.marks, duration_ms: r.dur} : null; };
// 큐 q의 글자 자리 i를 말하는 때(ms, 큐 머리부터) — 말 시각이 있으면 그 사이를 잇고, 없으면 글자 비율
const msAt = (q, i, dur = q.dur) => {
 if (!q.marks) return dur * i / q.text.length;
 const k = q.marks.findIndex(m => m[0] >= i), [i1, t1] = q.marks[k], [i0, t0] = q.marks[Math.max(0, k - 1)];
 return i1 === i0 ? t1 : t0 + (t1 - t0) * (i - i0) / (i1 - i0);
};
// 큐 글: 녹화 · 리허설 모두 녹화 제어가 읽는 큐 파일(ctx.cueText — ../ctrl.mjs)에서. 리허설만 말 시각이 있으면 그 말 길이(said)를 들고 있다 — askAlong의 시간 셈에만 쓴다.
const cueText = async (ctx, id) => {
 const q = await ctx.cueText(id);
 if (ctx.silent) return {text: q.text, dur: null, marks: null};
 const m = await speechMarks(ctx, id, q.text); return {text: q.text, dur: 0, marks: m?.marks ?? null, said: m?.duration_ms ?? 0};
};
export async function labUi(ctx) {
 const c = await vscode(ctx);
 c.ctx = ctx;
 const base = {move: c.move, clickAt: c.clickAt, clickSel: c.clickSel, menuItem: c.menuItem, explorerRow: c.explorerRow, codexPoint: c.codexPoint, typeKeys: c.typeKeys, type: c.type, key: c.key, emph: c.emph, clearEmph: c.clearEmph, pen: c.pen, note: c.note};
 const rep = o => { ctx.report?.push({cue: ctx.cueId, ...o}); };
 const bad = (o, why) => { rep({...o, fail: true, why}); throw Error((ctx.cueId ?? '(큐 밖)') + ' ' + o.op + ' ' + (o.target ?? '') + ': ' + why); };
 let inner = 0;   // 클릭 안에서 화살표를 옮기는 것은 짚기로 따로 세지 않는다(화면 안 검사는 한다)
 // 대상이 보여야 할 영역(찾는 함수가 붙인 box, 없으면 화면) 안에 점이 있는가. 화살표 몸통이 오른쪽 아래로 그려지므로 아래 · 오른쪽에 여백을 둔다.
 const check = async (op, x, y, name) => {
  const aim = (ctx.__aims ?? []).findLast(a => Math.abs(a.x - x) < 1 && Math.abs(a.y - y) < 1);
  const v = await c.serial(() => ctx.p.evaluate(() => ({w: innerWidth, h: innerHeight})));
  const box = aim?.box ?? {left: 0, top: 0, right: v.w, bottom: v.h};
  const o = {op, target: name ?? aim?.name ?? `좌표 (${Math.round(x)}, ${Math.round(y)})`, x: Math.round(x), y: Math.round(y)};
  if (!(x >= Math.max(0, box.left) && x <= Math.min(v.w, box.right) - 4 && y >= Math.max(0, box.top) + 2 && y <= Math.min(v.h - 10, box.bottom - 4)))
   bad(o, '화면 밖 대상 — 영역 ' + JSON.stringify(Object.fromEntries(Object.entries(box).map(([k, n]) => [k, Math.round(n)]))));
  return o;
 };
 const zone = () => c.serial(() => ctx.p.evaluate(zoneInPage));
 const needZone = async (o, kind) => { const z = await zone(); if (!zoneOK[kind].includes(z)) bad(o, '입력 초점이 ' + zoneOK[kind].join(' · ') + '이 아니라 ' + z + ' — 보내지 않고 멈춤'); return z; };
 c.explorerRow = async (name, level) => { const q = await base.explorerRow(name, level); const b = await c.serial(() => ctx.p.evaluate(() => document.querySelector('.explorer-folders-view')?.getBoundingClientRect().toJSON())); return aimed(ctx, '탐색기 ' + name, {...q, box: b}); };
 c.codexPoint = async (fx, fy) => { const q = await base.codexPoint(fx, fy); const a = await c.codexArea(); return aimed(ctx, 'Codex 패널', {...q, box: {left: a.x, top: a.y, right: a.x + a.w, bottom: a.y + a.h}}); };
 c.move = async (x, y) => { const o = await check('point', x, y); await base.move(x, y); if (!inner) rep({...o, fail: false}); };
 c.clickAt = async (x, y) => { const o = await check('click', x, y); inner++; try { await base.clickAt(x, y); } finally { inner--; } rep({...o, fail: false}); };
 c.clickSel = async (selector, text) => { inner++; try { await base.clickSel(selector, text); } finally { inner--; } rep({op: 'click', target: text ?? selector, fail: false}); };
 c.menuItem = async text => { inner++; try { await base.menuItem(text); } finally { inner--; } rep({op: 'click', target: '메뉴 ' + text, fail: false}); };
 c.typeKeys = async text => { const o = {op: 'type', target: '터미널', text}; await c.gate(); const t0 = Date.now(); await base.typeKeys(text, () => needZone(o, 'typeKeys')); rep({...o, ms: Date.now() - t0, fail: false}); };
 c.type = async (text, aside) => { const o = {op: 'type', target: '편집기', text}; if (aside) await c.move(aside.x, aside.y); await c.gate(); await needZone(o, 'type'); const t0 = Date.now(); await base.type(text); rep({...o, ms: Date.now() - t0, fail: false}); };
 c.key = async k => { const o = {op: 'key', target: k}; await c.gate(); const z = await needZone(o, k === 'Enter' ? 'Enter' : 'key'); await base.key(k); rep({...o, zone: z, fail: false}); };
 // 강조 · 펜 그림 · 글상자: 대상이 없거나 화면 밖이면 ../draw.mjs가 큐 id를 대며 멈추고, 아래 ctx.say가 그 실패를 한 줄로 남긴다.
 const tag = t => typeof t === 'string' ? t : JSON.stringify(t).slice(0, 120);
 c.emph = async (target, o = {}) => { await base.emph(target, o); rep({op: 'emph', target: tag(target), shape: o.shape ?? 'band', ...(o.phrase ? {phrase: o.phrase} : {}), fail: false}); };
 c.clearEmph = async () => { await base.clearEmph(); rep({op: 'emph', target: '지움', fail: false}); };
 c.pen = def => { const f = base.pen(def); for (const k of Object.keys(f)) { const fn = f[k]; f[k] = async (...a) => { await fn(...a); rep({op: 'pen', target: def.id + ' ' + k + (a.length ? ' ' + a.map(tag).join(' ') : ''), fail: false}); }; } return f; };
 c.note = async (lines, o) => { await base.note(lines, o); rep({op: 'note', target: lines ? '띄움 ' + lines.length + '줄' : '걷음', fail: false}); };
 // ctx.say: 지금 큐의 글을 들고, at 구절이 큐 글에 있는지 보며, 조작이 있는 큐가 조작을 하나도 남기지 않으면 멈춘다.
 // 구간 첫 큐(01이 아닌 구간)는 경계 쉼 segment − tail을 lead로 준다(녹화는 자지 않고 큐 시작 닻에 남긴다).
 const say = ctx.say;
 ctx.say = async (id, fn, opt = {}) => {
  opt = {gap: PAUSE.cue, ...opt};
  if (!ctx.__said) { ctx.__said = true; if (cueKey(id).seg !== '01') opt = {lead: PAUSE.segment - PAUSE.tail, ...opt}; }
  ctx.cueId = id;
  const q = await cueText(ctx, id);
  const i = opt.at != null ? q.text.indexOf(opt.at) : -1;
  if (opt.at != null && i < 0) bad({op: 'at', target: opt.at}, '큐 글에 없는 at 구절');
  if (!fn) { rep({op: 'say', target: '말만', fail: false}); return say(id, fn, opt); }
  return say(id, async () => {
   ctx.__cue = {id, text: q.text, dur: q.dur, marks: q.marks, said: q.said, from: Math.max(i, 0), t0: Date.now()};
   const n0 = ctx.report?.length;
   // 대상을 못 찾는 등 조작 중의 오류는 fail 한 줄로 남기고 멈춘다(앞에서 이미 fail을 남긴 오류는 그대로 멈춘다).
   try { await fn(); } catch (e) { if (ctx.report && !ctx.report.slice(n0).some(r => r.fail)) rep({op: 'find', target: '대상', fail: true, why: String(e?.message ?? e).replace(/^page\.evaluate: (Error: )?/, '').split(String.fromCharCode(10))[0].slice(0, 300)}); throw e; }
   if (ctx.report && ctx.report.length === n0) bad({op: 'say', target: id}, '조작이 있는 큐인데 조작 기록이 없음 — labUi(ctx)의 c로 조작했는지 본다');
  }, opt);
 };
 return c;
}
// 한 큐 안의 다음 조작을 그 구절 자리에서 한다(고정 sleep 대신). 합칠 때 그 구절을 말하기 시작할 때(구절 앞 글자의 말 시각 + 250ms) 가리키고, 클릭 · 입력은 그 구절이 끝나기 약 250ms 전에 실행되게 맞춘다.
// 녹화: 앞 조작 뒤 화면이 서기를 기다려(ctx.settle) 닻 phrase {phrase, point_char, commit_char}를 남기고 바로 조작한다 — 그 구절의 실행은 다음 gate가 닻 commit으로 남긴다(../ui.mjs).
// 구절은 앞 구절보다 뒤에 있어야 한다. dry는 기다리지 않고 구절만 확인한다.
export async function atPhrase(ctx, phrase) {
 const q = ctx.__cue;
 if (!q || q.id !== ctx.cueId) throw Error('atPhrase는 labUi(ctx)가 감싼 ctx.say의 조작 안에서만 쓴다: ' + phrase);
 const i = q.text.indexOf(phrase, q.from);
 if (i < 0) { const why = q.text.includes(phrase) ? '앞 구절보다 앞에 있는 구절' : '큐 글에 없는 구절'; ctx.report?.push({cue: q.id, op: 'at', target: phrase, fail: true, why}); throw Error(q.id + ': ' + why + ' — ' + phrase); }
 q.from = i + phrase.length;
 if (!ctx.silent) return;
 await ctx.settle();
 ctx.anchor('phrase', {phrase, point_char: Math.max(0, i - 1), commit_char: i + phrase.length});
 ctx.commitAt = 0; ctx.commitMark = {phrase, commit_char: i + phrase.length, lead: 250};
}
