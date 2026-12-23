/* 결과 카드 — 끝난 처리 건이 어떻게 끝났는지 한 장. 모양과 차례는 html() 머리말에 있다.
   데이터(앞쪽부터 먼저 쓴다 — 시나리오 이름을 코드에 두지 않는다):
   1) 처리 건 값 result_report = { outcome, level: 'ok'|'fail'|'rejected'|'info', title, summary, values[{ name, value, unit, limit, ok, note }], price[{ name, value }], refs, notes[], incident_note, template_outcome, cause }
      — 결과 보고 단계(procsvc service_parts._run_report)나, 흐름이 끝까지 가지 못했을 때 엔진(instances._end_before_action · _closed_report)이 내는 값. notes 는 summary 끝에 이미 들어 있다.
      notice 가 있으면 처리 건이 이어지는 도중에 나간 알림(승인 지연 …)이라 결과가 아니다.
   2) 결과 보고 단계가 없는 흐름은 확인 단계가 낸 값: test_run(시운전) · recovered(효과 확인) · received · goods_receipt(입고), 그것도 없으면 사람이 고르고 적은 것(personHtml)이나 마지막으로 시스템이 한 일(html) */
(function () {
  const e = s => (typeof esc === 'function' ? esc(s) : String(s ?? ''));
  const OK = new Set(['ok', 'pass', 'passed', 'normal', 'recovered', 'true', '정상', '회복', '통과', '완료']);
  const FAIL = new Set(['fail', 'failed', 'not_ok', 'abnormal', 'not_recovered', 'false', '미달', '미회복', '지연', '실패', 'late', 'overdue']);
  function verdictOf(raw) {
    if (raw === true) return 'ok'; if (raw === false) return 'fail';
    const s = String(raw ?? '').trim().toLowerCase();
    return ['rejected', '반려'].includes(s) ? 'rejected' : OK.has(s) ? 'ok' : FAIL.has(s) ? 'fail' : s ? 'other' : '';
  }
  const num = x => (typeof x === 'number' && Number.isFinite(x) ? x.toLocaleString('ko-KR', { maximumFractionDigits: 2 }) : x == null || x === '' ? '–' : x === true ? '예' : x === false ? '아니요' : x);
  const LABEL = { ok: '정상', fail: '미달', rejected: '반려', other: '확인 결과' };

  // Stored receipt and report remain immutable; derive only this known system receipt's display.
  function receiptDetail(receipt) {
    const original = receipt?.detail;
    const plan = receipt?.after?.plan, orders = receipt?.after?.orders;
    if (original !== 'Source-scoped maintenance orders registered' || receipt?.ok !== true || receipt?.code !== 'WO_CREATE' ||
        plan?.code !== 'WO_CREATE' || !Array.isArray(plan.assets) || !plan.assets.length || !Array.isArray(orders) || orders.length !== plan.assets.length ||
        !orders.some(o => o.id === receipt.ref) || orders.some(o => !o.id || !o.asset || !plan.assets.some(a => a.asset === o.asset)) ||
        new Set(orders.map(o => o.asset)).size !== orders.length) return original;
    // 「정비 요청 … 등록 — 원문 정비 범위 HYD-02 정비 요청 등록」처럼 같은 말(정비 요청 등록)이 한 줄에 두 번 읽혔다 — 뒤쪽은 범위만 말한다(문서 원문이 정한 설비)
    return '정비 범위 ' + orders.map(o => o.asset).join(', ') + '(문서 원문 기준)';
  }
  function reportSummary(report, values) {
    const original = report?.summary || report?.text;
    const receipt = values?.work_order, detail = receiptDetail(receipt);
    const expected = receipt?.ref && `정비 요청 ${receipt.ref} 등록 · 생산팀 공지 — ${receipt.detail}`;
    const text = detail !== receipt?.detail && report?.refs?.work_order === receipt?.ref && original === expected
      ? `정비 요청 ${receipt.ref} 등록 · 생산팀 공지 — ${detail}` : original;
    // 「정비 요청 WO-… 등록 · 생산팀 공지 — 원문 정비 범위 HYD-02 정비 요청 등록」: 앞머리가 이미 말한 「정비 요청 등록」을 꼬리에서 되풀이하지 않는다(범위만 남긴다). 저장된 보고는 그대로다
    return typeof text === 'string' ? text.replace(/^(정비 요청 \S+ 등록 .*— .+?) 정비 요청 등록$/, '$1') : text;
  }
  // 사건과 이 보고의 관계 한 줄: 보고가 사건을 닫았는가, 아니면 사건은 이미(앞 단계 — 정비 요청 등록 · 입고 등에서) 끝났는가
  function incidentMeaning(report, incident, read) {
    if (read?.state === 'loading') return '사건 상태를 읽는 중입니다';
    if (read?.state === 'error') return '사건 상태를 읽지 못했습니다';
    const now = incident?.state ? (UI.status ? UI.status(incident.state) : incident.state) : null;
    // 정상 보고였지만 원천 경보가 켜져 있어 사건은 닫지 않고 해제를 기다렸다(machine.on_result_report — AWAITING_CLEAR). 그 뒤는 지금 사건이 말한다
    if (report?.incident_state === 'AWAITING_CLEAR') {
      if (incident?.state === 'AWAITING_CLEAR') return '경보가 아직 켜져 있어 사건을 닫지 않고 해제를 기다립니다' +
        (incident.clearDueAt ? ` (${UI.dateTime(incident.clearDueAt)}까지)` : '') + '. 해제되면 종결하고, 그때까지 풀리지 않으면 책임자 확인으로 넘어갑니다';
      if (incident?.state === 'CLOSED') return '보고할 때 경보가 켜져 있어 해제를 기다렸고, 그 뒤 경보가 풀려 사건을 종결했습니다';
      return '보고할 때 경보가 켜져 있어 해제를 기다렸습니다' + (now ? ` — 지금 사건: ${now}` : '');
    }
    // 정상 보고로 닫았어도 원천 경보가 아직 해제되지 않았으면 그 사실을 함께 말한다(machine.on_result_report — 「종결」만 보이면 고쳐졌다고 믿는다)
    if (report?.incident_closed === true) return '이 보고로 사건을 종결했습니다' + (now && incident.state !== 'CLOSED' ? ` (지금 사건: ${now})` : '') + (incident?.cleared === false ? '. 경보는 아직 해제되지 않았습니다' : '');
    if (report?.incident_closed === false) return incident?.state === 'CLOSED' ? '사건은 앞 단계에서 이미 종결됐습니다' : `이 보고로 사건을 종결하지는 않았습니다${now ? ` — 지금 사건: ${now}` : ''}`;
    return '이 보고가 사건을 종결했는지는 기록에 없습니다' + (now ? ` (지금 사건: ${now})` : '');
  }

  function fromValues(v) {
    const r = v.result_report;
    if (r && typeof r === 'object' && !r.notice) {
      // C2/C3 계약: outcome(화면 배지 문구: 정상 · 미달 · 지연 · 입고 완료 · 승인 지연 · 알림) + level/verdict(ok · fail · info → 색)
      const level = String(r.level ?? r.verdict ?? '').toLowerCase();
      const verdict = level === 'info' ? 'other' : verdictOf(r.level ?? r.verdict ?? r.ok ?? r.status ?? r.outcome);
      const free = r.verdict && !OK.has(String(r.verdict).toLowerCase()) && !FAIL.has(String(r.verdict).toLowerCase()) && !['info', 'rejected'].includes(String(r.verdict).toLowerCase()) ? String(r.verdict) : '';
      const alertId = v.alert_id || v.alert?.alertId;
      const summary = reportSummary(r, v);
      const shownSummary = alertId && typeof summary === 'string' ? summary.split(`경보 ${alertId}. `).join('') : summary;
      return { verdict: verdict || verdictOf(r.outcome), label: r.outcome ? String(r.outcome) : free, title: r.title, summary: shownSummary, values: Array.isArray(r.values) ? r.values : [] };
    }
    if (v.test_run && typeof v.test_run === 'object') return { verdict: verdictOf(v.test_run.ok ?? v.test_run.verdict), title: '시운전 확인', summary: v.test_run.summary || '', values: Array.isArray(v.test_run.values) ? v.test_run.values : [] };
    if (typeof v.recovered === 'boolean') return { verdict: v.recovered ? 'ok' : 'fail', title: '효과 확인', summary: v.recovered ? '경보가 풀리고 기준 안으로 돌아왔습니다' : '기준 안으로 돌아오지 않았습니다', values: [] };
    if (typeof v.received === 'boolean' || (v.goods_receipt && typeof v.goods_receipt === 'object')) {
      const g = v.goods_receipt || {}, ok = v.received === true || g.ok === true;
      return { verdict: ok ? 'ok' : 'fail', title: '입고 확인', summary: g.detail || (ok ? '입고와 검수가 끝났습니다' : '기한 안에 입고되지 않았습니다'), values: [] };
    }
    return null;
  }

  /* 처리 건은 끝났는데 그 경보가 아직 켜져 있는가 → { asset, tag, pattern }(회복 기준이 재는 값), 아니면 null. 결과가 미달 · 반려로 끝나도 설비는 그대로라 지금 어떤지와 다음에 할 수 있는
     일을 말해야 한다. 사건은 화면이 2초마다 읽는 목록(app.js state.incidents)에서 본다. 회복 기준(시계열 태그)이 없는 일(재고 · 정기 정비 · 오일 분석)의 경보는 설비 상태가 아니다 */
  function stillOn(view) {
    const inst = view.instance || {}, id = UI.valuesOf(inst).incident;
    if (!id || inst.status === 'RUNNING' || typeof state !== 'object' || !state) return null;
    const inc = (state.incidents || []).find(x => x.id === id), tag = ((inc && inc.recoveryPolicy || {}).criterion || [])[0];
    return inc && inc.cleared === false && tag ? { asset: inc.asset, tag: String(tag), pattern: inc.pattern } : null;
  }
  const nowKey = view => { const x = stillOn(view); return x ? x.asset + ':' + x.tag : ''; };      // 바뀌면 결과 카드를 다시 그린다(instances.js 의 서명)
  // 끝난 처리 건은 다시 이어 하지 못한다 — 결함 시뮬레이션에서 실제로 누를 수 있는 다음 한 걸음(HTML). 가상 설비의 처리 건이 아니거나, 새 처리 건이 이미 이어받았거나, 할 것이 없으면 빈 글
  function nextStep(view) {
    if (view.plant_case === false || view.taken_over) return '';
    const x = stillOn(view), v = UI.valuesOf(view.instance || {}), stock = (v.goods_receipt || {}).stock_after || {}, press = (label, josa) => `<span class="nowrap">[${label}]${josa}</span>`;
    // 켜져 있는 경보로는 새 처리 건이 열리지 않는다
    if (x) return `다시 해 보려면 결함 시뮬레이션에서 ${x.pattern === 'COOLER_DEGRADATION' && x.asset === 'HYD-01' ? press('쿨러 복구', '를') : press('설비 초기화', '를')} 누르고, 경보가 꺼진 뒤 결함을 다시 넣으세요. 새 처리 건이 열립니다.`;
    // 재주문점을 넘었으면 [예비품 구매 시작]이 꺼져 있다 — 그 아래로 남았을 때만(보고는 「다시 발주해야 합니다」라고 한다)
    return stock.below_reorder_point === true ? `다시 발주하려면 결함 시뮬레이션에서 ${e(v.asset || '')}의 ${press('예비품 구매 시작', '을')} 누르세요. 새 처리 건이 열립니다.` : '';
  }
  // 지금 값은 app.js 가 1초마다 받는 설비 상태 — 그 글자는 caseRecord.js tickWatch 가 [data-cr-tag] 자리에 고쳐 적는다. 못 받았으면 값을 빼고 말한다
  function nowHtml(view) {
    const x = stillOn(view), next = nextStep(view), box = said => `<p class="result-now" data-result-now>${UI.icon('triangle-alert')}<span>${said}</span></p>`;
    if (!x) return next ? box(next) : '';
    const W = window.hydWords, key = x.tag.toLowerCase(), unit = state.plant && state.plant.units && state.plant.units[x.asset], val = unit && unit.tags ? Number(unit.tags[x.tag]) : NaN, name = W.fieldName(key);
    const at = Number.isFinite(val) ? ` ${e(name)}${W.josa(name, '은/는')} <b class="num"><span data-cr-tag="${e(x.asset)}:${e(x.tag)}">${e(W.num(val))}</span> ${e(W.unit(key))}</b>이고,` : '에서는';
    return box(`지금 ${e(x.asset)}${Number.isFinite(val) ? '의' : ''}${at} 경보가 이어지고 있습니다.${next ? ' ' + next : ''}`);
  }

  const stepsOf = view => (window.hydRecord ? hydRecord.build(view).steps : []);
  // 사람 한 명의 줄: 고른 것(굵게) · 누가 · 언제, 그 아래에 적은 말(HTML). 승인한 사람과 칸을 채운 사람이 같은 꼴이다
  const personRow = (step, picked, by, t, lines) => `<dt>${e(step)}</dt><dd>${picked ? `<b>${e(picked)}</b> ` : ''}<span class="muted">${picked ? '· ' : ''}${e(by)} · <span class="nowrap">${e(UI.dateTime(t))}</span></span>${lines.map(x => `<br>${x}`).join('')}</dd>`;
  /* 결과 보고도 승인도 없이 사람이 고르고 적어 끝낸 건(교대 인수인계 · 경보 검토): 누가 무엇을 골랐고 뭐라고 적었는지가 결과다 — 차례대로 한 사람에 한 줄. 되돌려 보낸 말과 다시 넘긴 말이 위아래로 이어져,
     무엇을 되물어서 무엇이 바뀌었는지 한눈에 읽힌다. 전에는 단계마다 제목과 칸 이름을 다시 적어 네 번 되풀이됐다. 그 사람들이 읽은 AI의 글은 마지막 판을 접어 함께 둔다.
     「결과 보고가 남지 않은 처리 건」이라고 하면 무언가 빠진 것처럼 들린다. 그런 단계도 없으면 빈 글 */
  function personHtml(view) {
    const steps = stepsOf(view), wrote = steps.filter(s => s.type === 'human' && s.w && s.w.status === 'DONE' && s.wrote);
    if (!wrote.length) return '';
    const inst = view.instance || {}, v = UI.valuesOf(inst), end = String(inst.end_label || '').trim(), ai = new Set(steps.filter(s => s.type === 'agent' && s.w).map(s => s.w.activity_id));
    const read = ((wrote[wrote.length - 1].act || {}).inputData || []).filter(k => ai.has(((inst.variable_sources || {})[k] || {}).activity) && v[k] != null);      // 마지막 사람이 받아 읽은 값 가운데 AI가 쓴 것
    const text = read.length && window.hydTaskDetail ? hydTaskDetail.reading(Object.fromEntries(read.map(k => [k, v[k]])), view) : '';
    return UI.card({ cls: 'case-result', attrs: 'data-tone="other" aria-label="결과"', title: '결과', body: `<div class="result-main">${e(UI.plainEnd(end) ? '모든 단계를 마쳤습니다' : UI.flowName(end))}</div>
      <dl class="kv">${wrote.map(({ title, actor, t1, wrote: w }) => personRow(title, w.picked, actor, t1, [...w.lines.map(e), ...w.ticks.map(x => `<span class="muted result-tick">${UI.icon('check')}${e(x)}</span>`)])).join('')}</dl>
      ${text ? UI.fold('AI가 마지막으로 쓴 글 보기', `<div class="turn-read">${text}</div>`) : ''}` });
  }

  /* 끝난 처리 건의 결과 카드: 머리(보고 제목 · 판정 알약) → 결론 한 문장(첫 마디만 크게) → 이어지는 설명 → 지금 설비가 어떤지(경보가 아직 켜져 있을 때만) → 값과 기준 → 승인한 사람마다 한 줄
     (누가 어느 역할로 · 언제 · 왜) → 그 안이 치른 것(생산 · 납기 · 추천안과의 차이).
     시스템이 한 일의 목록은 바로 아래 진행 상황이 보이므로 여기에 다시 그리지 않는다. 결과 보고 단계가 없는 흐름은 마지막에 무엇이 됐는지(시스템이 한 마지막 일, 반려했으면 반려)가 결론이다 —
     「모든 단계를 마쳤습니다」만으로는 그래서 무엇이 됐는지 모른다. 보고도 승인 기록도 사람이 적은 것도 없으면 빈 글(부르는 쪽이 상태 이름만 보인다) */
  function html(view) {
    const inst = view.instance || {}, v = UI.valuesOf(inst), rep = fromValues(v), raw = (rep && v.result_report && typeof v.result_report === 'object' && !v.result_report.notice && v.result_report) || {}, cancelled = inst.status === 'CANCELLED';
    const signed = window.hydApprove ? hydApprove.records(view) : [];
    if (!rep && !signed.length) return personHtml(view);
    const verdict = rep ? rep.verdict || 'other' : 'other', tone = { ok: 'ok', fail: 'fail' }[verdict] || 'other';      // 반려는 실패가 아니라 사람이 내린 결정이다 — 무채색
    const end = String(inst.end_label || '').trim(), label = (rep && rep.label) || (rep ? LABEL[verdict] : cancelled || UI.plainEnd(end) ? UI.status(inst.status) : UI.flowName(end));      // 보고가 없으면 끝 이벤트의 이름 — 목록 · 머리의 알약(instances.js outcomeOf)과 같은 말
    const final = rep || cancelled ? null : [...stepsOf(view)].reverse().find(s => (s.type === 'system' || s.type === 'approve') && s.w && s.w.status === 'DONE');
    const did = !final ? '' : final.type === 'system' ? final.sentence : signed[signed.length - 1].no ? `「${final.title}」에서 반려해 아무것도 실행하지 않고 끝났습니다` : '';
    const summary = rep && rep.summary ? UI.idText(rep.summary) : '';
    // 긴 결과 문장은 첫 마디(결론)만 크게 두고 나머지 근거(번호 · 계산 · 기다린 시간)는 그 아래 보통 글씨로 잇는다 — 글은 빼지 않는다
    const written = raw.incident_note ? UI.idText(raw.incident_note) : '';      // 글을 비운 보고는 사건을 어떻게 닫았는지가 결론이다(「정상 / 정상」이라고 되풀이하지 않는다)
    const [lead, rest] = UI.leadRest(summary && summary !== label ? summary : written || (cancelled ? '처리 건을 취소했습니다' : rep ? label : did || '모든 단계를 마쳤습니다'), 50), repeats = lead === label && !rest;      // 결론이 머리의 알약과 같은 말뿐이다
    // 사건을 왜 그렇게 닫았는지 한 문장 — 잰 값과 경보 해제가 같은 쪽을 말하면 아래 두 줄이 이미 그 말이라 되풀이하지 않는다(값은 기준 안인데 경보가 안 꺼졌을 때처럼 갈릴 때만)
    const rows = (rep && rep.values) || [], measured = rows.find(x => x.limit != null), alarm = rows.find(x => x.name === '경보 해제'), told = measured && alarm && measured.ok === alarm.ok;
    const note = raw.incident_note && !told && lead !== written && !`${lead} ${rest || ''}`.includes(written.replace(/\.$/, '')) ? written : '';
    const subs = [rest, note && !summary.includes(note.replace(/\.$/, '')) ? note : '', raw.template_outcome && raw.template_outcome !== raw.outcome ? `흐름에는 「${raw.template_outcome}」${hydWords.josa(raw.template_outcome, '으로/로')} 보고하도록 적혀 있지만, 실제 결과는 「${raw.outcome}」입니다.${raw.cause?.text ? ` ${UI.idText(raw.cause.text)}` : ''}` : ''].filter(Boolean);
    // 값은 기준 안인데 경보가 안 꺼져 미달이 된 건은 경보가 어디서 꺼지는지까지 말해야 까닭이 이어진다(유온 53.8 ℃ · 기준 55 ℃ 아래인데 경보는 52 ℃ 아래에서 꺼진다)
    const clear = alarm && alarm.ok === false ? hydWords.clearNeed(v.alert, view.definition?.alertPolicy?.patterns?.[v.pattern]?.tag) : null;
    const values = (rep && rep.values || []).map(x => `<dt>${e(UI.idText(x.name))}</dt><dd class="num"${x.ok === false ? ' data-bad' : ''}>${e(num(x.value))}${e(UI.unitText(x.unit))}${x.note ? ` <span class="muted">(${e(x.note)})</span>` : ''}${x.limit != null ? ` <span class="muted">· 기준 ${e(x.limit)}</span>` : ''}${x.ok === false && x.limit != null ? ' · 기준 밖' : ''}${x === alarm && clear ? ` <span class="muted">· ${e(clear.text)}</span>` : ''}</dd>`).join('');
    const price = (raw.price || []).map(x => `<dt>${e(x.name)}</dt><dd>${e(UI.idText(x.value))}</dd>`).join('');
    const who = signed.map(r => {
      const key = (view.definition?.activities || []).find(a => a.id === r.step.activity_id)?.approval?.key || 'slot', name = r.option ? r.option.name || r.option[key] || (r.option.id ? hydWords.idName(r.option.id) : '') : '';
      const by = r.by ? UI.who(r.by) : '담당자', role = r.role ? UI.roleName(r.role, view.definition) : '';
      return personRow(UI.flowName(r.step.activity_name), r.no ? '반려' : name ? UI.idText(String(name)) : '승인', role && role !== by ? `${by}(${role})` : by, r.t, r.reason && !summary.includes(r.reason) ? [`사유: ${e(r.reason)}`] : []);
    }).join('');
    // 다음 할 일(4-3): 실행이 업무 시스템에 남긴 거래(정비 요청 · 발주 · 입고 번호)가 있을 때만 그 기록으로 가는 길을 둔다
    const receipts = ['work_order', 'purchase_order', 'goods_receipt'].some(k => v[k] && typeof v[k] === 'object' && (v[k].ref || v[k].id)) || Object.keys(raw.refs || {}).length > 0;
    return UI.card({ cls: 'case-result', attrs: `data-tone="${tone}" aria-label="결과"`, title: e((rep && rep.title) || '결과'), chips: UI.chipText(label, { ok: 'success', fail: 'danger', other: 'neutral' }[tone]),
      body: `${repeats && (values || who) ? '' : `<div class="result-main">${e(lead)}</div>`}${subs.map((t, i) => `<div class="result-sub"${i === 0 && rest ? ' data-rest' : ''}>${e(t)}</div>`).join('')}${nowHtml(view)}
        ${values || who || price ? `<dl class="kv">${values}${who}${price}</dl>` : ''}`,
      foot: [view.taken_over ? `<a class="go" href="#/instances/${e(encodeURIComponent(view.taken_over.instance))}">새 처리 건 보기</a>` : '', nextStep(view) ? UI.goLink('scenario', '결함 시뮬레이션 열기') : '', receipts ? UI.goLink('process', '업무 시스템 기록에서 보기') : ''].join('') });
  }
  window.hydResultReport = { html, fromValues, receiptDetail, incidentMeaning, nowKey };
})();
