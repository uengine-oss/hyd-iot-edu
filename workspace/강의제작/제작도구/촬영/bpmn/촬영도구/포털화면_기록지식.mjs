// 포털화면.mjs가 아직 다루지 않는 화면의 도우미: 업무 시스템 기록 · 데이터 원천 · 문서 등록 · 조치 방법 · 에이전트와 스킬 · 처리 건 시작 창 · 인계안 카드(교대) · 단계 옆 판. 본보기는 ../통합_11_03_1 · 통합_11_03_2.
// 쓰는 꼴은 포털화면.mjs와 같다 — 이름은 화면에 보이는 글 그대로 주고, 하는 것(열기 · 고르기 · 저장 · 적재 …)은 결과가 화면에 나올 때까지 기다리며, 가리키는 것(줄 · 칸 · 단계 …)은 자리만 말해 봄(메모창.mjs) · g.강조 · 누름에 준다.
//   const { 기록, 원천, 문서, 조치, 에이, 시작창, 카드, 옆판 } = 화면들(g);
import { 누름, 봄 } from './메모창.mjs';
const 창 = '#flowsStart', 판 = 'dialog[data-cr-sheet-box][open]', 상세 = '#fabricView section[aria-label="고른 표"]';
export const 화면들 = g => { const 포 = g.포털, 됨 = (f, a, 초, 말) => 포.될때까지(f, a, 초, 말); return {
  // ── 유압 설비 › 업무 시스템 기록. 번호 = 그 줄의 맨 앞 칸(정비 요청 · 발주 · 입고 번호), 칸은 0부터
  기록: {
    탭: 무엇 => ({ css: '#bzTabs [role="tab"]', 글: 무엇 }), 제목: 이름 => ({ css: '#sysBoards .bz-board h2', 꼭: 이름 }), 줄: 번호 => ({ css: '#sysBoards tbody tr', 글: 번호 }), 칸: (번호, k, 구절) => ({ css: `td:nth-child(${k + 1})`, 안: '#sysBoards tbody tr', 안글: 번호, 글만: true, ...(구절 ? { 구절 } : {}) }),
    열림: () => 됨(() => !!document.querySelector('#view-process.active #bzTabs [role="tab"]'), null, 20, '업무 시스템 기록이 읽히기'),
    보기: async 무엇 => { await 누름(g, { css: '#bzTabs [role="tab"]', 글: 무엇 }); await 됨(t => [...document.querySelectorAll('#bzTabs [aria-selected="true"]')].some(b => b.textContent.includes(t)), 무엇, 5, `「${무엇}」이 열리기`); await 포.쉼(200); },
    // 그 표의 줄들을 글로: [[번호, …], …]
    표: 이름 => g.손.진짜.evaluate(t => { const s = [...document.querySelectorAll('#sysBoards .bz-board')].find(x => x.querySelector('h2').textContent.trim() === t); return s ? [...s.querySelectorAll('tbody tr')].map(r => [...r.children].map(c => c.textContent.trim())) : []; }, 이름),
    거래: (글, 구절) => ({ css: '#txList details.tx > summary', 글, ...(구절 ? { 구절 } : {}) }), 펼친글: 구절 => ({ css: '#txList details.tx[open] .tx-body > p', 구절 }), 더보기: () => ({ css: '#txList [data-tx-more]', 글만: true }), 거래모두: () => ({ css: '#txList' }),
    거래누르기: async (글, 펴 = true) => { await 누름(g, { css: '#txList details.tx > summary', 글 }); await 됨(([t, 펴]) => { const s = [...document.querySelectorAll('#txList details.tx > summary')].find(x => x.textContent.replace(/\s+/g, ' ').includes(t)); return !!s && s.parentElement.open === 펴; }, [글, 펴], 5, `거래 「${글}」이 ${펴 ? '펼쳐지기' : '접히기'}`); },
  },
  // ── 지식 › 데이터 원천(원천과 표). 행글 = 그 행에 이어진 글(칸 사이는 띄지 않는다: 'WO-…P-PMP-SEAL')
  원천: {
    표줄: 이름 => ({ css: '#fabricView [data-fab-table]', 제목: ['.row-title', 이름] }), 행: 행글 => ({ css: 상세 + ' tbody tr', 글: 행글 }), 칸: (행글, k) => ({ css: `td:nth-child(${k + 1})`, 안: 상세 + ' tbody tr', 안글: 행글, 글만: true }), 머리: 뜻 => ({ css: 상세 + ' th', 제목: ['small', 뜻], 글만: true }),
    열림: () => 됨(() => !!document.querySelector('#view-fabric.active [data-fab-table]') && !!window.hydFabric, null, 30, '데이터 원천의 표 목록이 읽히기').then(() => 포.쉼(900)),      // 화면을 다시 열면 목록을 두 번 그린다(있던 것 → 새로 읽은 것)
    표열기: async 이름 => { await 누름(g, { css: '#fabricView [data-fab-table]', 제목: ['.row-title', 이름] }); await 됨(([s, t]) => { const p = document.querySelector(s); return !!p && p.querySelector('h2').textContent.includes(t) && [...p.querySelectorAll('h3')].some(h => /^최신 \d+행/.test(h.textContent.trim())) && !!p.querySelector('th small'); }, [상세, 이름], 30, `표 「${이름}」의 최신 행이 나오기`); await 포.쉼(300); },
  },
  // ── 지식 › 문서 등록(매뉴얼)
  문서: {
    줄: 글 => ({ css: '#providedDocs .row[data-provided]', 글 }), 첫글: 구절 => ({ css: '#manualResult .doc-opening blockquote', 구절 }), 추출단추: () => ({ css: '#manualAgentExtract' }), 결과: 구절 => ({ css: '#manualReview .result-main', 구절 }), 후보: 번호 => ({ css: '#manualItems .row', 글: 번호 }), 인용: () => ({ css: '#manualPanes [data-pane]:not([hidden]) .doc-quote', 째: 0 }), 단계들: () => ({ css: '#manualPanes [data-pane]:not([hidden]) .doc-steps' }), 확인줄: () => ({ css: '#manualReview .doc-confirm .doc-check', 글만: true }),
    열림: () => 됨(() => !!document.querySelector('#view-knowledge.active #providedDocs .row[data-provided] .row-meta') && ![...document.querySelectorAll('#providedDocs .row-meta')].every(x => !x.textContent.trim()), null, 20, '제공 문서의 제목이 읽히기'),
    고르기: async 글 => { await 누름(g, { css: '#providedDocs .row[data-provided]', 글 }); await 됨(() => { const b = document.querySelector('#manualResult [data-doc-stage="2"] #manualAgentExtract'); return !!b && !b.disabled && !!document.querySelector('#manualResult .doc-opening'); }, null, 30, '고른 문서가 올라가기'); },
    추출: async () => { await 누름(g, { css: '#manualAgentExtract' }); await 됨(() => !!document.querySelector('#manualReview:not([hidden]) #manualItems .row:not([hidden])'), null, 60, 'AI 추출 결과가 나오기'); await 포.쉼(400); },
    후보열기: async 번호 => { await 누름(g, { css: '#manualItems .row', 글: 번호 }); await 됨(t => document.querySelector('#manualItems .row[aria-current="true"]')?.textContent.includes(t), 번호, 5, `「${번호}」가 열리기`); },
    확인: async () => { await 누름(g, { css: '#manualReview .doc-confirm .doc-check' }); await 됨(() => document.querySelector('#manualReviewed')?.checked, null, 5, '검토 표시가 되기'); },
    적재: async () => { await 누름(g, { css: '#manualCommit' }); await 됨(() => { const w = document.querySelector('#manualCommitWhy')?.textContent.trim(), t = document.querySelector('#manualCommitTitle')?.textContent || ''; if (w) throw Error('적재 단추가 멈춤 — ' + w); if (t.includes('못했습니다')) throw Error(document.querySelector('#manualMsg').textContent.trim()); return t === '지식 지도에 적재했습니다'; }, null, 120, '적재가 끝나기'); },
  },
  // ── 지식 › 조치 방법
  조치: {
    종류: 글 => ({ css: '#skillKinds [data-skill-kind]', 글 }), 줄: 이름 => ({ css: '#skillList .row', 제목: ['.row-title', 이름] }), 제목: () => ({ css: '#skillDetail [data-skill-body] h2', 글만: true }), 단계: 구절 => ({ css: '#skillDetail .sk-steps > li', 구절 }),
    열림: () => 됨(() => !!document.querySelector('#view-skills.active #skillList .row'), null, 20, '조치 방법 목록이 읽히기').then(() => 포.쉼(700)),
    종류로: async 글 => { await 누름(g, { css: '#skillKinds [data-skill-kind]', 글 }); await 됨(t => document.querySelector('#skillKinds [aria-pressed="true"]')?.textContent.includes(t), 글, 5, `「${글}」만 남기`); },
    고르기: async 이름 => { await 누름(g, { css: '#skillList .row', 제목: ['.row-title', 이름] }); await 됨(t => document.querySelector('#skillDetail h2')?.textContent.includes(t), 이름, 8, `조치 방법 「${이름}」이 열리기`); },
  },
  // ── AI 에이전트 › 에이전트 · 스킬. 칸 이름: skill_name · description · content(스킬), name · goal · work_rules(에이전트)
  에이: {
    탭: 무엇 => ({ css: `#agentsView [data-ag-tab="${{ 에이전트: 'agents', 스킬: 'skills' }[무엇]}"]` }), 줄: 이름 => ({ css: '#agentsView .pane-side .rows .row', 제목: ['.row-title', 이름] }), 칸: 이름 => ({ css: `#agentsView [data-ag-form] [data-f="${이름}"]` }), 쓸도구: 값 => ({ css: `#agentsView .ag-tools label.flow-opt:has(input[value="${값}"])` }), 도구: 값 => ({ css: `#agentsView [data-ag-servers] label.pane-opt:has(input[value="${값}"])`, 글만: true, 위아래: -2 }), 스킬칸: 값 => ({ css: `#agentsView [data-ag-form] label.pane-opt:has(input[data-f-skill][value="${값}"])` }), 저장단추: () => ({ css: '#agentsView [data-ag-form] .form-foot button[type="submit"]' }), 문서: 구절 => ({ css: '#agentsView [data-ag-detail] .doc .prose', 구절 }), 이름표: () => ({ css: '#agentsView [data-ag-detail] .pane-title h2', 글만: true }),
    열림: () => 됨(() => !!document.querySelector('#view-agents.active #agentsView .pane-side .rows .row[data-pick-agent], #view-agents.active #agentsView .pane-side .rows .row[data-pick-skill]'), null, 20, '에이전트 목록이 읽히기').then(() => 포.쉼(500)),
    탭으로: async 무엇 => { const v = { 에이전트: 'agents', 스킬: 'skills' }[무엇]; await 누름(g, { css: `#agentsView [data-ag-tab="${v}"]` }); await 됨(v => document.querySelector(`#agentsView [data-ag-tab="${v}"]`)?.getAttribute('aria-pressed') === 'true', v, 5, `「${무엇}」 목록이 열리기`); await 포.쉼(400); },
    새로: async 무엇 => { await 누름(g, { css: `#agentsView [data-new-${{ 에이전트: 'agent', 스킬: 'skill' }[무엇]}]` }); await 됨(() => !!document.querySelector('#agentsView [data-ag-form] [data-f]'), null, 10, `${무엇} 폼이 열리기`); await 포.쉼(300); },
    고르기: async 이름 => { await 누름(g, { css: '#agentsView .pane-side .rows .row', 제목: ['.row-title', 이름] }); await 됨(t => document.querySelector('#agentsView [data-ag-detail] .pane-title h2')?.textContent.includes(t), 이름, 10, `「${이름}」이 열리기`); await 포.쉼(500); },
    // 긴 스킬 문서는 앞부분만 보인다 — 가운데의 둥근 꺾쇠로 다 편다(짧아서 이미 다 보이면 그대로)
    문서펴기: async () => { const c = { css: '#agentsView [data-ag-detail] .doc [data-longtext-toggle][aria-expanded="false"]' }; await 됨(() => !!document.querySelector('#agentsView [data-ag-detail] .doc .prose:not([data-md])'), null, 10, '스킬 문서가 그려지기'); if (await 포.보이나(c)) await 누름(g, c); await 포.쉼(300); },
    고치기: async () => { await 누름(g, { css: '#agentsView [data-edit-skill]' }); await 됨(() => !!document.querySelector('#agentsView [data-ag-form] [data-f="content"]'), null, 10, '스킬 고치기 폼이 열리기'); await 포.쉼(300); },
    표시: async 대상 => { await 누름(g, 대상, { dx: 0 }); await 됨(c => document.querySelector(c + ' input')?.checked, 대상.css, 5, '표시가 되기'); },
    저장: async () => { await 누름(g, { css: '#agentsView [data-ag-form] .form-foot button[type="submit"]' }); await 됨(() => { const a = document.querySelector('#agentsView [data-ag-form] .alert[data-variant="destructive"]'); if (a) throw Error('저장하지 못했다 — ' + a.textContent.replace(/\s+/g, ' ').trim()); return !document.querySelector('#agentsView [data-ag-form]') && !!document.querySelector('#agentsView [data-ag-detail] .pane-title h2'); }, null, 20, '저장이 끝나기'); await 포.쉼(500); },
  },
  // ── 흐름 › [처리 건 시작] 창. 칸 이름: asset · shift_label · as_of · work_notes
  시작창: {
    단추: () => ({ css: '#flowHead #flowStartOpen' }), 칸: 이름 => ({ css: `${창} [data-sv="${이름}"]` }), 칸묶음: () => ({ css: `${창} .flow-start-fields` }), 건으로: () => ({ css: '#flowNote [data-flow-started] a.go' }),
    열기: async () => { await 누름(g, { css: '#flowHead #flowStartOpen' }); await 됨(c => { const d = document.querySelector(c + '[open]'); return !!d && !!d.querySelector('[data-sv="asset"]') && !d.querySelector('[data-go]').disabled; }, 창, 20, '처리 건 시작 창이 열리기'); await 포.쉼(300); },
    시작: async () => { await 누름(g, { css: `${창} [data-go]` }); await 됨(c => { const m = document.querySelector(c + ' [data-start-msg] .alert'); if (m) throw Error('시작하지 못했다 — ' + m.textContent.replace(/\s+/g, ' ').trim()); const e = [...document.querySelectorAll(c + ' [data-err]:not([hidden])')].find(x => x.textContent.trim()); if (e) throw Error('빈칸이 있다 — ' + e.closest('.field').textContent.trim()); return !document.querySelector(c + '[open]') && !!document.querySelector('#flowNote [data-flow-started] a.go'); }, 창, 60, '처리 건이 열리기'); },
    건보기: async () => { await 누름(g, { css: '#flowNote [data-flow-started] a.go' }); await 됨(() => { const I = window.hydInstances?.I; return !!document.querySelector('#view-instances.active #instDetail #casePath') && !!I && !I.loading && !!I.view && I.view.instance.proc_inst_id === I.sel; }, null, 20, '처리 건 화면이 열리기'); await 포.쉼(500); },
    // 사람이 직접 시작하는 흐름의 [판본 n 등록] — 배포 단추가 아니라 [처리 건 시작]이 나온다
    등록: async () => { await 누름(g, { css: '#flowHead #flowRegister:not([disabled])' }); await 됨(() => { const t = document.querySelector('#flowNote')?.textContent || ''; if (t.includes('등록하지 못했습니다')) throw Error(t.trim()); return t.includes('등록했습니다') && !!document.querySelector('#flowHead #flowStartOpen'); }, null, 30, '판본이 등록되기'); },
  },
  // ── 처리 건의 「내가 할 일 · 입력」 카드(인계안 검토 · 인수 확인). 고르는 칸 → 글 칸 → (받는 사람만) 표시하는 칸 → [제출]
  카드: {
    제목: () => ({ css: '#todoPanel section.turn h3' }), 안내: 구절 => ({ css: '#todoPanel .turn-notice', 구절 }), 묶음: 제목 => ({ css: '#todoPanel .rd-sec', 제목: ['h4', 제목] }), 고를칸: () => ({ css: '#tdField0' }), 글칸: () => ({ css: '#tdField1' }), 표시칸: () => ({ css: '#todoPanel .turn-check' }), 제출단추: () => ({ css: '#tdDone' }), 결과표: 글 => ({ css: '#todoPanel .rd-checks h5 .tag', 꼭: 글, 째: 0 }), 조회기록: () => ({ css: '#todoPanel .turn-read details.fold > summary', 글: 'AI 에이전트가 조회한 기록' }), 조회줄: 글 => ({ css: '#todoPanel .turn-read details.fold .cr-list > li', 글, 째: 0 }),
    기다림: (단계, 초 = 60) => 됨(t => { const p = document.querySelector('#todoPanel section.turn'), b = document.querySelector('#tdDone'); return !!p && !!b && !b.disabled && p.querySelector('h3').textContent.replace(/\s/g, '') === t.replace(/\s/g, ''); }, 단계, 초, `「${단계}」 카드가 뜨기`).then(() => 포.쉼(400)),
    // 「항목별 확인」의 그 칸(설비 상태 · 정비 요청 · 부품 · 재고 · 작업 메모)과, 그 칸에서 구절이 든 줄
    칸: async 이름 => { const n = await g.손.진짜.evaluate(t => [...document.querySelectorAll('#todoPanel .rd-checks > li')].findIndex(e => e.querySelector('h5').textContent.replace(/\s/g, '').startsWith(t.replace(/\s/g, ''))), 이름); if (n < 0) throw Error(`인계안에 「${이름}」 칸이 없다`); return { css: `#todoPanel .rd-checks > li:nth-child(${n + 1})` }; },
    글: async function (이름, 구절) { return { css: (await this.칸(이름)).css + ' :is(.rd-lines > li, .rd-text, p)', 구절, 째: 0 }; },
    줄: async function (이름, 글) { return { css: (await this.칸(이름)).css + ' :is(.rd-lines > li, .rd-text, p)', 글, 째: 0 }; },
    요약: (글, 꼴) => ({ css: ':is(.rd-lines > li, .rd-text)', 안: '#todoPanel .rd-sec', 안제목: ['h4', '인계안 요약'], 째: 0, ...(꼴 === '줄' ? { 글 } : { 구절: 글 }) }),      // 맨 위 「인계안 요약」에서 구절이 든 줄 · 구절
    제출: async () => { const 앞 = await g.손.진짜.evaluate(() => document.querySelector('#todoPanel section.turn h3')?.textContent || ''); await 누름(g, { css: '#tdDone' }); await 됨(앞 => { const m = document.querySelector('#todoPanel .turn-msg[data-tone="danger"]'); if (m) throw Error('제출하지 못했다 — ' + m.textContent.trim()); const h = document.querySelector('#todoPanel section.turn h3'); return !document.querySelector('#todoPanel [data-turn-busy]') && (!h || h.textContent !== 앞) && scrollY < 2; }, 앞, 45, '제출이 넘어가기'); await 포.쉼(400); },
  },
  // ── 진행 상황의 한 줄을 누르면 열리는 옆 판
  옆판: {
    줄: 글 => ({ css: `${판} .cr-lines .line`, 글, 째: 0 }), 줄모두: () => ({ css: `${판} .cr-lines` }),
    열기: async (단계, 째 = 0) => { await 누름(g, { css: '#instRecord button.step-row', 제목: ['.step-title', 단계], 째 }); await 됨(c => !!document.querySelector(c), 판, 8, '단계 옆 판이 열리기'); await 포.쉼(400); },
    탭으로: async 글 => { await 포.누르기({ css: `${판} [data-cr-tab]`, 글 }); await 됨(([c, t]) => document.querySelector(c + ' [data-cr-tab][aria-selected="true"]')?.textContent.includes(t), [판, 글], 5, `「${글}」이 열리기`); await 포.쉼(300); },
    닫기: async () => { await 포.누르기({ css: `${판} [data-cr-sheet-close]` }); await 됨(c => !document.querySelector(c), 판, 5, '옆 판이 닫히기'); },
  },
}; };
// 메뉴 묶음이 접혀 있을 때만 펴고, 그 화면 줄을 짚는다(이미 펴져 있는 묶음을 또 누르면 접힌다)
export async function 메뉴펴기(g, 묶음, 탭) { if (!await g.포털.보이나(g.포털.메뉴줄(탭))) { await g.포털.누르기(g.포털.메뉴묶음(묶음)); await g.포털.기다림(g.포털.메뉴줄(탭), 5); await g.포털.쉼(250); } }
// 글 칸의 맨 끝에 이어 쓴다. 짧은 줄은 한 글자씩
export async function 끝에쓰기(g, 대상, 글) { await 누름(g, 대상); await g.손.p.keyboard.press('Control+End'); for (const 줄 of 글.match(/[^\n]*\n?/g).filter(Boolean)) await g.손.p.keyboard.type(줄); await g.포털.쉼(200); const 든 = await g.손.진짜.evaluate(() => document.activeElement?.value ?? ''); if (!든.endsWith(글)) throw Error(`글 칸의 끝에 「${글.slice(0, 24)}」이 들어가지 않았다(끝 「${든.slice(-24)}」)`); }
// 글 칸(textarea) 안에 든 구절의 자리 — 칸 안의 글은 요소로 짚을 수 없어, 같은 모양의 글을 겹쳐 놓고 잰다 → { 줄들 }
export async function 글칸줄(g, 대상, 구절) { await g.포털.보이기(대상); await g.포털.자리(대상); const L = await g.손.진짜.evaluate(t => { const a = window.__hydTarget, s = getComputedStyle(a), q = a.getBoundingClientRect(), d = document.createElement('div'); for (const n of ['fontFamily', 'fontSize', 'fontWeight', 'letterSpacing', 'lineHeight', 'paddingTop', 'paddingLeft', 'paddingRight', 'borderTopWidth', 'borderLeftWidth', 'borderRightWidth', 'tabSize']) d.style[n] = s[n]; Object.assign(d.style, { position: 'fixed', left: q.left + 'px', top: q.top - a.scrollTop + 'px', width: a.clientWidth + parseFloat(s.borderLeftWidth) + parseFloat(s.borderRightWidth) + 'px', boxSizing: 'border-box', borderStyle: 'solid', whiteSpace: 'pre-wrap', overflowWrap: 'break-word', visibility: 'hidden' }); d.textContent = a.value; document.body.append(d); const i = a.value.indexOf(t), r = document.createRange(); let R = null; if (i >= 0) { r.setStart(d.firstChild, i); r.setEnd(d.firstChild, i + t.length); R = [...r.getClientRects()].map(b => ({ x: b.x, y: b.y, w: b.width, h: b.height })); } d.remove(); return R; }, 구절); if (!L?.length) throw Error(`글 칸에 「${구절}」이 없다`); return { 줄들: L }; }

// 처음부터 찍는 편이 준비에서 부른다: 앞서 돌린 것이 남아 있으면 무엇을 되돌려야 하는지 말하고 멈춘다(도구가 지우지 않는다)
const 묻기 = (g, 길) => g.손.진짜.evaluate(async 길 => { const r = await fetch(API.process + 길); if (!r.ok) throw Error(길 + ' ' + r.status); return r.json(); }, 길);
export async function 앞편비었나(g) { const [스킬, 에이, 조치] = await Promise.all(['/api/skills', '/api/agents', '/api/kg/skills'].map(x => 묻기(g, x))), 남 = []; if (조치.some(x => /^SOP-HI-0/.test(x.sopId || ''))) 남.push('HI-01이 이미 적재돼 있다 — 지식 › 문서 등록의 「적재한 문서」에서 그 줄 「…」 › [이 판본 되돌리기]'); if (에이.some(x => x.name === '내 인계안 에이전트')) 남.push('「내 인계안 에이전트」가 있다 — 그 에이전트의 「…」 › [지우기]'); if (스킬.some(x => x.skill_name === 'my-shift-handover-review')) 남.push('스킬 「교대 인계안 쓰기」가 있다 — 에이전트를 먼저 지운 뒤 그 스킬의 「…」 › [지우기]'); if (남.length) throw Error('시작 상태가 아니다: ' + 남.join(' / ')); }
export async function 뒤편비었나(g) { const [에이, 흐름, 건] = await Promise.all(['/api/agents', '/api/flows', '/api/instances?limit=100'].map(x => 묻기(g, x))), 남 = [], 이름 = '내 교대 인수인계'; if (!에이.some(x => x.name === '내 인계안 에이전트')) 남.push('「내 인계안 에이전트」가 없다 — 앞 편(통합_11_03_1)을 끝까지 먼저 돌린다'); if ([...(흐름.drafts || []), ...(흐름.versions || [])].some(x => (x.mapping?.name || x.name) === 이름)) 남.push(`흐름 「${이름}」이 있다 — 흐름 화면의 그 줄 「…」 › [이 흐름 지우기]`); if (건.some(x => x.status === 'RUNNING' && String(x.proc_inst_name).startsWith(이름))) 남.push(`열려 있는 「${이름}」 건이 있다 — 인계 반려나 확인 완료로 끝낸다`); if (남.length) throw Error('시작 상태가 아니다: ' + 남.join(' / ')); }
export { 누름, 봄 };
