// 업무 사건(정기 정비 · 예비품 구매)을 포털에서 따라가는 편이 쓰는 묶음. 포털화면.mjs의 묶음(g.포털.흐름 · 창 · 그림 · 건 · 설비)에 없는 화면만 여기 있다. 본보기는 ../통합_10_05_정기정비처리하기.mjs와 ../통합_10_07_온건과늦은건.mjs다.
//   import { 업무 } from './촬영도구/업무화면.mjs';      큐 안에서 const U = 업무(g);
//   가리키는 것(알약 · 사실 · 안이름 …)은 자리만 말하니 보며 · g.강조 · g.포털.누르기에 준다. await가 붙는 것은 누르거나 자리를 재는 것이다. 이름은 모두 화면에 보이는 글 그대로 준다.
//
//   단계 창      await U.기한(6, '시간') · U.넣을값(이름) → await U.값넣기(이름) · await U.이어쓰기(글) · await U.메일펴기() · U.길비교(닿을) · U.길수(닿을) · U.길단위(닿을)
//   결함 시뮬레이션 U.알약('HYD-02') · U.사실('HYD-02', '운전 1,950시간') · U.누른말(구절) · U.도움말(설비) · await U.되돌리기열기(설비) → await U.되돌리기(설비) · await U.시작(설비) → await U.건열기()
//   승인 카드    U.제목(구절) · U.역할글() · U.앞승인(구절) · await U.다른안() · U.안이름(안) · U.안구절(안, 구절) · U.안점수(안) · await U.안접펴기(안, true) · await U.안칸(안, '발주 금액') · await U.안고르기(안)
//               await U.넘김() = [승인]을 누르고 그 단계가 끝날 때까지(다음 승인도 내 일이면 새 승인 카드가 바로 나온다 — 포털화면의 승인()은 카드가 사라지기를 기다려 거기서 멈춘다) · await U.반려열기() → await U.넘김('반려')
//   끝난 건      await U.결과칸('입고 수량') = 결과 카드의 이름과 값 한 줄 · U.줄표(단계) = 진행 상황 그 줄의 알약(「기한 지남」)
//   단계 옆 판   await U.단계판('발주 넣기') · await U.판내리기() · U.판제목('보낸 메일') · U.판말(구절, 그 구절이 든 칸의 글) · await U.판닫기()
//   데이터 원천  await U.표열기('예비품 재고', 'P-PMP-SEAL') · U.표줄(행) · U.표칸(행, 열) · U.표머리(열 뜻)
//   업무 시스템 기록  await U.지금기록() · U.기록판('정비 관리') · U.기록줄(글) · U.기록칸(글, 열)
//   글 읽기      await U.글(대상, /정규식/) = 화면에 지금 적힌 글에서 그때마다 달라지는 것(정비 시각 · 발주 번호)을 읽는다
//
// 알아 둘 것
//   - 시계 칸은 수를 먼저 적고 단위를 고른다. 단위만 먼저 고르면 기한이 아직 없어, 저장한 답이 돌아와 창을 다시 그릴 때 단위가 「분」으로 돌아간다(flows.js timer.u → refreshStep · spanOf).
//   - [다른 안 고르기]를 펴면 고른 안의 「이 안의 값」이 펴진 채라 표가 화면보다 길다. 안을 견줄 때는 안접펴기(안, false)로 접는다.
//   - 카드 도움말(U.도움말)은 마우스가 단추 위에 있을 때만 보인다. 짚을 때는 { 짚지않음: true }를 준다.
import { 보며 } from './포털화면.mjs';
const 표행 = '#todoPanel table.ap-choices tbody tr', 옆판 = 'dialog[data-cr-sheet-box][open]', 고른표 = '#view-fabric [aria-label="고른 표"]', 유닛 = 설비 => `#units .unit[data-asset="${설비}"]`;
export function 업무(g) {
  const 포 = g.포털, p = g.손.진짜, 안 = 이름 => ({ 안: 표행, 안제목: ['.opts-name label > b', 이름] });
  // 이름–값 줄(dt · dd)에서 그 이름의 줄 하나를 두르는 상자. 대상 = 그 이름(dt)
  const 짝 = async (대상, 이름) => { await 포.보이기(대상); return p.evaluate(이름 => { const t = window.__hydTarget, d = t.nextElementSibling; if (t.tagName !== 'DT' || d?.tagName !== 'DD') throw Error(`「${이름}」 옆에 값이 없다`); const a = t.getBoundingClientRect(), r = document.createRange(); r.selectNodeContents(d); const b = r.getBoundingClientRect(), x = a.x, y = Math.min(a.y, b.y); return { x, y, w: Math.max(a.right, b.right) - x, h: Math.max(a.bottom, b.bottom) - y }; }, 이름); };
  const U = {
    글: async (대상, 꼴) => { await 포.자리({ 째: 0, ...대상 }); const t = await p.evaluate(() => window.__hydTarget.textContent.replace(/\s+/g, ' ').trim()); if (!꼴) return t; const m = 꼴.exec(t); if (!m) throw Error(`「${t.slice(0, 120)}」에 ${꼴}이 없다`); return m[1] ?? m[0]; },

    // ── 단계 창
    기한칸: () => ({ 묶음: [포.창.칸('timer.n'), 포.창.칸('timer.u')] }),      // 수와 단위만(줄 전체는 창 너비라 빈 데까지 두른다)
    기한: async (수, 단위) => {
      const n = 포.창.칸('timer.n'), u = 포.창.칸('timer.u'); await 포.쓰기(n, String(수), { 지움: true });
      await 포.될때까지(수 => document.querySelector('#flowStepBody [data-f="timer.n"]')?.value === 수 && /^저장됨/.test(document.querySelector('#flowStepFoot [data-flow-saved]')?.textContent || ''), String(수), 10, `적은 수 ${수}가 저장되기`); await 포.고르기(u, 단위);      // 수를 저장한 답이 돌아와 창이 다시 그려진 뒤에 단위를 고른다
      await 포.될때까지(([수, 단위]) => { const b = document.querySelector('#flowStepBody'), n = b?.querySelector('[data-f="timer.n"]'), u = b?.querySelector('[data-f="timer.u"]'); return n?.value === 수 && u?.selectedOptions[0]?.textContent.trim() === 단위 && /^저장됨/.test(document.querySelector('#flowStepFoot [data-flow-saved]')?.textContent || ''); }, [String(수), 단위], 10, `기한이 ${수}${단위}로 저장되기`); await 포.쉼(200);
    },
    넣을값줄: () => ({ css: '#flowStepBody .flow-insert' }),
    넣을값: 이름 => ({ css: '#flowStepBody .flow-insert [data-insert]', 꼭: 이름 }),
    // 누르면 글 칸의 커서 자리에 {값 이름}이 들어가고 커서가 그 뒤에 선다
    값넣기: async 이름 => { const 길이 = () => p.evaluate(() => [document.activeElement?.tagName, [...document.querySelectorAll('#flowStepBody textarea')].reduce((n, e) => n + e.value.length, 0)]), 앞 = await 길이(); await 포.누르기(U.넣을값(이름)); const 뒤 = await 길이(); if (뒤[0] !== 'TEXTAREA' || 뒤[1] <= 앞[1]) throw Error(`[${이름}]을 눌렀는데 글 칸에 들어가지 않았다`); },
    // 지금 커서가 있는 글 칸에 이어 적는다(칸을 다시 누르면 커서가 앞으로 간다)
    이어쓰기: async 글 => { const 든 = () => p.evaluate(() => { const e = document.activeElement; return e && /^(INPUT|TEXTAREA)$/.test(e.tagName) ? [e.value, e.selectionStart] : null; }), 앞 = await 든(); if (!앞) throw Error('이어 적을 글 칸에 커서가 없다'); await g.손.p.keyboard.type(글); const 뒤 = await 든(); if (!뒤 || 뒤[0] !== 앞[0].slice(0, 앞[1]) + 글 + 앞[0].slice(앞[1])) throw Error(`「${글}」이 이어 적히지 않았다(지금 「${뒤?.[0]}」)`); },
    칸글: 이름 => p.evaluate(f => document.querySelector(`#flowStepBody [data-f="${f}"]`)?.value ?? null, 이름),
    메일접기: () => ({ css: '#flowStepBody details.flow-mail > summary' }),
    메일펴기: async () => { await 포.누르기(U.메일접기()); await 포.기다림(포.창.칸('cfg.mail.to'), 5); await 포.쉼(200); },
    칸이름: 글 => ({ css: '#flowStepBody .flow-config .field > label', 꼭: 글 }),
    경보: 글 => ({ css: '#flowStepBody .pane-opt', 글 }),
    길비교: 닿을 => ({ css: 'select[data-f$=".op"]', 안: '#flowStepBody .flow-road', 안제목: ['.flow-road-to b', 닿을] }),      // 수로 갈리는 길: 「이하일 때」
    길수: 닿을 => ({ css: 'input[data-f$=".val"]', 안: '#flowStepBody .flow-road', 안제목: ['.flow-road-to b', 닿을] }),
    길단위: 닿을 => ({ css: '.flow-cond > span', 안: '#flowStepBody .flow-road', 안제목: ['.flow-road-to b', 닿을] }),
    길조건: 닿을 => ({ css: '.flow-cond', 안: '#flowStepBody .flow-road', 안제목: ['.flow-road-to b', 닿을] }),

    // ── 흐름 가져오기에서 묻는 창(「새 흐름인가요, 고친 그림인가요?」)
    물음창: 구절 => ({ css: '#flowImportMsg .alert', ...(구절 ? { 구절 } : {}) }),
    가져와묻기: async () => { await 포.누르기({ css: '#flowImport' }); await 포.될때까지(() => { if (document.querySelector('#flowAsNew')) return true; if (!document.querySelector('#flowImport')) throw Error('묻지 않고 바로 가져왔다 — 앞 편의 「내 정기 정비」가 없거나 그림의 흐름 구분 이름이 다르다'); const m = document.querySelector('#flowImportMsg .alert'); if (m) throw Error(m.textContent.trim()); return false; }, null, 30, '새 흐름인지 묻는 창이 나오기'); },
    새흐름으로: async () => { await 포.누르기({ css: '#flowAsNew' }); await 포.될때까지(() => !document.querySelector('#flowImport') && !!document.querySelector('#flowNote .alert') && !!document.querySelector('#flowPlan .row'), null, 30, '새 흐름으로 들어오기'); await 포.그림.그려짐(); },

    // ── 결함 시뮬레이션의 업무 사건 카드(2호기 정기 정비 · 3호기 예비품 구매)
    알약: 설비 => ({ css: `${유닛(설비)} .biz-alert > *`, 좌우: 1 }),      // 「정기 점검 도래」 · 「재고 보충 필요」
    사실: (설비, 구절) => ({ css: `${유닛(설비)} .lab-fact`, ...(구절 ? { 구절 } : {}) }),
    도움말: 설비 => ({ css: `${유닛(설비)} .lab-hint` }),
    누른말: 구절 => ({ css: '#scenarioMsg', ...(구절 ? { 구절 } : {}) }),
    켜짐: (일, 설비, 초 = 15) => 포.될때까지(s => { const b = document.querySelector(s); return !!b && !b.disabled && b.getAttribute('aria-disabled') !== 'true'; }, 포.설비.단추(일, 설비).css, 초, `${설비}의 단추가 켜지기`),
    확인창: 구절 => ({ css: 'dialog.confirm-dialog[open] h2', ...(구절 ? { 구절 } : {}) }), 확인단추: () => ({ css: 'dialog.confirm-dialog[open] button[value="ok"]' }),
    되돌리기열기: async 설비 => { await 포.누르기(포.설비.단추('초기화', 설비)); await 포.기다림(U.확인단추(), 5); await 포.쉼(200); },
    되돌리기: async 설비 => { await 포.누르기(U.확인단추()); await 포.될때까지(설비 => { const m = document.querySelector('#scenarioMsg'), t = m?.textContent || ''; if (m?.dataset.tone === 'danger' && t.trim()) throw Error(t.trim()); return t.includes(설비) && t.includes('처음 값으로 되돌렸습니다'); }, 설비, 20, `${설비}의 업무 데이터가 처음으로 돌아가기`); await 포.쉼(300); },
    // [정기 정비 시작] · [예비품 구매 시작]: 앞에 연 과정이 화면에 남아 있어도 이번에 연 것만 본다
    시작: async 설비 => { await U.켜짐('시작', 설비); await p.evaluate(() => document.querySelectorAll('#labFollow .lv-step').forEach(e => { e.dataset.hydOld = ''; })); await 포.누르기(포.설비.단추('시작', 설비)); await 포.될때까지(() => { const m = document.querySelector('#scenarioMsg[data-tone="danger"]'); if (m && m.textContent.trim()) throw Error(m.textContent.trim()); return !!document.querySelector('#labFollow .lv-step.ok[data-step="case"]:not([data-hyd-old]) .lv-go'); }, null, 30, `${설비}의 처리 건이 열리기`); },
    // [처리 건에서 보기]를 누르고 새로 연 그 건이 화면에 다 나올 때까지 → 그 건의 번호. 앞에 보던 건이 잠깐 남아 있는 동안에는 기다린다
    건열기: async () => { const 앞 = await p.evaluate(() => window.hydInstances?.I.sel || ''); await 포.누르기(포.설비.건으로()); const 번호 = await 포.될때까지(앞 => { const I = window.hydInstances?.I; return !!document.querySelector('#view-instances.active #instDetail #casePath') && !!I && !!I.sel && I.sel !== 앞 && !I.loading && I.view?.instance.proc_inst_id === I.sel ? I.sel : ''; }, 앞, 20, '새 처리 건이 열리기'); await 포.쉼(400); return 번호; },
    지연알리기: async () => { await U.켜짐('사건', 'HYD-03'); await 포.누르기(포.설비.단추('사건', 'HYD-03')); await 포.될때까지(() => { const m = document.querySelector('#scenarioMsg'), t = m?.textContent || ''; if (m?.dataset.tone === 'danger' && t.trim()) throw Error(t.trim()); return t.includes('늦췄습니다'); }, null, 15, '공급사가 납기 지연을 알리기'); },

    // ── 승인 카드
    제목: 구절 => ({ css: '#todoPanel .turn-head h3', ...(구절 ? { 구절 } : {}) }),
    역할글: () => ({ css: '#todoPanel .turn-foot .who' }),
    앞승인: 구절 => ({ css: '#todoPanel .turn-prev[aria-label="앞 단계의 승인"]', ...(구절 ? { 구절 } : {}) }),
    다른안단추: () => ({ css: '#tdMore' }), 사유칸: () => ({ css: '#tdReason' }), 반려단추: () => ({ css: '#tdRejectOpen' }), 반려확정: () => ({ css: '#tdRejectCard' }),
    다른안: async () => { await 포.누르기(U.다른안단추()); await 포.될때까지(s => document.querySelectorAll(s).length > 1, 표행, 5, '다른 안들이 펴지기'); await 포.쉼(200); },
    안이름: 이름 => ({ css: '.opts-name label', ...안(이름) }),
    안까닭: 이름 => ({ css: '.opts-why', ...안(이름) }),      // 안 이름 밑의 설명 — 점수가 낮은 까닭 · 「제외 — …」
    안구절: (이름, 구절) => ({ css: '.opts-name :not(details)', 구절, ...안(이름) }),      // 접힌 원문(JSON)에도 같은 글이 들어 있어, 접힌 칸(details)은 세지 않는다
    안점수: (이름, 구절) => ({ css: 'td.num', 째: 0, ...안(이름), ...(구절 ? { 구절 } : {}) }),      // 오른쪽 칸: 점수 · 「제외」 · 비교 총비용. 칸이 줄 높이만큼 길어, 짚을 때는 그 글을 구절로 준다
    안머리: 글 => ({ css: '#todoPanel table.ap-choices thead th', 꼭: 글 }),
    안고름: 이름 => ({ css: 'input[name=hopt]', ...안(이름) }),
    안접기: 이름 => ({ css: 'details.ap-detail > summary', ...안(이름) }),
    안접펴기: async (이름, 펼침) => { const 폈나 = async () => { await 포.자리(U.안접기(이름)); return p.evaluate(() => window.__hydTarget.parentElement.open); }; if (await 폈나() === 펼침) return; await 포.누르기(U.안접기(이름)); if (await 폈나() !== 펼침) throw Error(`「${이름}」의 「이 안의 값」이 ${펼침 ? '펴지지' : '접히지'} 않았다`); await 포.쉼(200); },
    안칸: (이름, 값이름) => 짝({ css: 'details.ap-detail[open] dt', 꼭: 값이름, ...안(이름) }, 값이름),
    안고르기: async 이름 => { await 포.누르기(U.안고름(이름)); await 포.될때까지(이름 => { const r = document.querySelector('#todoPanel input[name=hopt]:checked')?.closest('tr'); return r?.querySelector('.opts-name label > b')?.textContent.trim() === 이름 && !document.querySelector('#tdGo')?.disabled; }, 이름, 10, `「${이름}」이 골라지기`); await 포.쉼(200); },
    // 여러 곳이 한 화면에 다 들어오면 한꺼번에, 넘치면 위에서부터 하나씩 두른다
    여럿: async 대상들 => { await 포.보이기(대상들.at(-1)); await 포.보이기(대상들[0]); const L = await Promise.all(대상들.map(x => 포.자리(x))), 위 = Math.min(...L.map(r => r.y)), 밑 = Math.max(...L.map(r => r.y + r.h)), 높이 = await p.evaluate(() => innerHeight); if (위 > 60 && 밑 < 높이 - 8) { await 보며(g, { 줄들: 대상들 }); return; } for (const x of 대상들) { await 보며(g, x); await g.쉼(700); } },
    반려열기: async () => { await 포.누르기(U.반려단추()); await 포.기다림(U.반려확정(), 5); await 포.쉼(200); },
    넘김: async (무엇 = '승인') => {
      const 단계 = await p.evaluate(() => window.hydInstances.I.taskView?.id || ''); if (!단계) throw Error('지금 내가 할 일이 없다'); await 포.누르기(무엇 === '승인' ? 포.건.승인단추() : U.반려확정());
      await 포.될때까지(단계 => { const I = window.hydInstances.I, m = document.querySelector('#todoPanel .turn-msg[data-tone="danger"]'); if (!I.busy && m && I.taskView?.id === 단계) throw Error(m.textContent.trim()); return !I.busy && !I.loading && ['SUBMITTED', 'DONE'].includes(I.view?.workitems.find(w => w.id === 단계)?.status) && scrollY < 2; }, 단계, 40, `${무엇}이 넘어가기`); await 포.쉼(200);
    },

    // ── 끝난 건 · 진행 상황 · 단계 옆 판
    결과칸: 이름 => 짝({ css: '#caseTop .case-result dl.kv dt', 꼭: 이름 }, 이름),
    결과구절: 구절 => ({ css: '#caseTop .case-result dl.kv dd', 구절 }),
    기록으로: () => ({ css: '#caseTop .case-result a[data-go-tab="process"]' }),      // [업무 시스템 기록에서 보기]
    전체단추: () => ({ css: '#casePath [data-flow-all]' }), 그림닫기: () => ({ css: 'dialog.flow-dialog [data-fd-close]' }),
    줄표: 단계 => ({ css: '.step-head .tag', 안: '#instRecord .step', 안제목: ['.step-title', 단계] }),
    단계판: async 단계 => { await 포.누르기({ css: '.step-row', 안: '#instRecord .step', 안제목: ['.step-title', 단계] }); await 포.될때까지(단계 => document.querySelector('dialog[data-cr-sheet-box][open] .sheet-head h2')?.textContent.trim() === 단계, 단계, 5, `「${단계}」의 옆 판이 열리기`); await 포.쉼(300); },
    판내리기: async () => { const 남은 = await p.evaluate(s => { const b = document.querySelector(s + ' .sheet-body'); return b.scrollHeight - b.clientHeight - b.scrollTop; }, 옆판); if (남은 > 3) await 포.굴리기(남은, 옆판 + ' .sheet-body'); },
    판제목: 글 => ({ css: `${옆판} .cr-h`, 꼭: 글, 구절: 글 }),
    판말: (구절, 든글) => ({ css: `${옆판} [data-cr-sheet-body] dd`, 구절, ...(든글 ? { 글: 든글 } : {}) }),
    판닫기: async () => { await 포.누르기({ css: `${옆판} [data-cr-sheet-close]` }); await 포.될때까지(s => !document.querySelector(s), 옆판, 5, '옆 판이 닫히기'); await 포.쉼(200); },
    묶음머리: 글 => ({ css: '#instList .rows-group', 글 }),      // 처리 건 목록의 「내가 할 일」 · 「처리 완료」

    // ── 데이터 원천
    원천줄: 이름 => ({ css: '#view-fabric .fab-tables .row', 글: 이름, 제목: ['.row-title', 이름] }),
    표열기: async (이름, 행) => { await 포.기다림(U.원천줄(이름), 20); await 포.누르기(U.원천줄(이름)); await 포.될때까지(([s, 이름, 행]) => document.querySelector(s + ' h2')?.textContent.includes(이름) && [...document.querySelectorAll(s + ' tbody tr')].some(r => r.cells[0]?.textContent.trim() === 행), [고른표, 이름, 행], 40, `표 「${이름}」에 ${행} 줄이 나오기`); await 포.쉼(200); },
    표줄: 행 => ({ css: `${고른표} tbody tr`, 글: 행 }), 표칸: (행, 열) => ({ css: `td:nth-child(${열})`, 안: `${고른표} tbody tr`, 안글: 행 }), 표머리: 뜻 => ({ css: `${고른표} thead th small`, 꼭: 뜻 }),

    // ── 업무 시스템 기록
    지금기록: async () => { await 포.기다림({ css: '#bzTabs [data-bz-view="now"]' }, 20); await 포.누르기({ css: '#bzTabs [data-bz-view="now"]' }); await 포.기다림({ css: '#sysBoards tbody tr' }, 10); await 포.쉼(300); },
    기록판: 이름 => ({ css: '#sysBoards .bz-board h2', 꼭: 이름 }), 기록줄: 글 => ({ css: '#sysBoards tbody tr', 글, 째: 0 }), 기록칸: (글, 열) => ({ css: `td:nth-child(${열})`, 안: '#sysBoards tbody tr', 안글: 글, 안째: 0 }),

    // 서버에 지금 상태를 묻는다(화면을 바꾸지 않는다 — 준비에서 시작 상태를 확인할 때)
    묻기: 길 => p.evaluate(async 길 => { const r = await fetch(API.process + 길); if (!r.ok) throw Error(길 + ' ' + r.status); return r.json(); }, 길),
    // 업무 사건의 지금 상태: { asset, alert(표시가 켜졌나), facts, running(열린 처리 건) }
    사건상태: async 설비 => { const s = (await U.묻기('/api/scenario/status')).scenarios, x = Object.values(s).find(b => b.asset === 설비); if (!x) throw Error(`${설비}의 업무 사건이 없다`); return x; },
  };
  return U;
}
