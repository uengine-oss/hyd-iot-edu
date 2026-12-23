/* 단계가 주고받은 값 — 처리 건 단계의 옆 판 「받은 값 · 넘긴 값」 보기(ioHtml), 아직 시작하지 않은 단계의 옆 판(planned), 사람이 입력하기 전에 읽을 글(reading).
   모두 화면이 이미 읽은 처리 건(GET /api/instances/{id})과 판단 기록만으로 그린다 — 따로 부르는 것이 없다.
   값은 한 칸에 한 줄로 요약하고(묶음 값은 무엇이 몇 개인지), 받은 그대로의 값은 맨 아래 원문 접기 하나에 있다. 판단 · 실행 기록 · 승인 내용은 옆 판의 다른 보기가 갖는다. */
(function () {
  Object.assign(UI.terms, { 'var.command': '설비 명령 결과' });
  const HIDDEN = new Set(['text', 'cliagents_session_id']);      // 끝맺는 글 · 실행 번호는 업무 값이 아니다
  const W = () => window.hydWords;
  const muted = t => `<span class="muted">${esc(t)}</span>`;
  const activityOf = (v, id) => ((v.definition || {}).activities || []).find(a => a.id === id) || null;
  // 값의 이름: 화면 이름 사전 → 이 흐름의 양식에 적힌 칸 이름 → 정의의 설명 → 값 이름 사전(plainWords)
  function varName(key, v) {
    const bare = t => UI.idText(String(t).replace(/\s*\([^)]*\)\s*$/, ''));      // 양식의 이름 뒤 괄호는 적을 때의 도움말(「예: 2026-…」)이라 이름이 아니다
    if (UI.terms['var.' + key]) return UI.terms['var.' + key];
    const forms = Object.values((v.definition || {}).forms || {}).concat(((v.definition || {}).activities || []).map(a => a.form), v.definition?.startForm);
    for (const f of forms) { const x = ((f && f.fields_json) || []).find(y => y && y.key === key && y.text && y.text !== key); if (x) return bare(x.text); }
    const row = ((v.definition || {}).data || []).find(d => d.name === key);
    return row && row.description && row.description !== key ? UI.idText(row.description.replace(/\s*[\(—(].*$/, '')) : W().fieldName(key);
  }
  // 고르는 칸의 값은 그 흐름의 양식에 적힌 말로 — 인계자가 「인수자에게 전달」을 골랐는데 인수자에게는 approve 가 보였다. 그런 칸이 없으면 빈 글
  function choiceText(key, value, v) {
    if (!v || value === null || typeof value === 'object') return '';
    const def = v.definition || {}, forms = Object.values(def.forms || {}).concat((def.activities || []).map(a => a.form), def.startForm);
    for (const f of forms) for (const x of (f && f.fields_json) || []) if (x && x.key === key && Array.isArray(x.items)) {
      const hit = x.items.flatMap(i => i && typeof i === 'object' ? Object.entries(i) : [[i, i]]).find(([k]) => String(k) === String(value)); if (hit) return String(hit[1]);
    }
    return '';
  }
  const optionName = o => (o && UI.idText(o.name || W().idName(o.id))) || '';
  const refLine = (x, more) => [x.ref || x.id, more].filter(Boolean).join(' · ');
  /* 묶음 값의 한 줄 요약(이름 → 글). d = 이 처리 건의 판단 기록 */
  const SUMMARY = {
    alert: a => a.alertId || a.pattern ? [`${W().pattern(a.pattern)} 경보`, ...Object.entries(a.evidence?.values || {}).slice(0, 3).map(([k, x]) => `${W().fieldName(k.toLowerCase())} ${UI.valueText(k.toLowerCase(), x)}`)].join(' · ') : '',
    decision: x => { const n = (x.options || x.order || []).length, name = optionName((x.options || x.order || []).find(o => o && o.id === x.recommended) || (x.recommended ? { id: x.recommended } : null)); return [name ? `「${name}」 추천` : '', n ? `조치 후보 ${n}개` : ''].filter(Boolean).join(' · '); },
    // 원인 진단 결과 칸은 AI 에이전트가 진단 도구의 결과를 옮겨 적은 글이다(서버가 대조하지 않는다) — 원인은 판단 서비스가 판단을 등록할 때 다시 한 진단으로만 말한다
    guide_card: (g, d) => { const dx = d?.origin?.diagnosis, top = (dx?.causes || []).find(c => c.id === dx.top_cause); return top ? `원인 ${UI.idText(top.name)}` : 'AI 에이전트가 적은 진단 결과입니다. 내용은 아래 원문에 있습니다'; },
    compliance: c => { const xs = Object.entries(c).filter(([id, x]) => !id.startsWith('_') && x && typeof x === 'object'), out = xs.filter(([, x]) => x.feasible === false); return xs.length ? `실행할 수 있는 안 ${xs.length - out.length}개${out.length ? ` · 제외 ${out.length}개(${out.map(([id]) => W().idName(id)).join(', ')})` : ''}` : ''; },
    candidates: xs => Array.isArray(xs) ? xs.map(c => typeof c === 'string' ? W().idName(c) : optionName(c)).join(' · ') : '',
    chosen_option: o => o.name ? `${UI.idText(o.name)}${window.hydApprove.kindText(o) ? ` (${window.hydApprove.kindText(o)})` : ''}` : '',
    command: x => `${hydSteps.commandText(x.result)}${x.cmdId ? ` (${x.cmdId})` : ''}${x.text ? ` — ${W().text(x.text)}` : ''}`,
    commands: xs => Array.isArray(xs) ? xs.map(c => W().action(c)).join(' · ') : '',
    work_order: x => refLine(x, UI.words(x.after?.window_label || x.after?.window || '')), purchase_order: x => refLine(x), goods_receipt: x => refLine(x, x.detail ? W().text(x.detail) : ''),
    maintenance: x => W().text(x.notice || ''), result_report: x => [x.outcome, W().text(x.summary || '')].filter(Boolean).join(' — '),
    manual_source: s => Array.isArray(s.pages) ? `${s.title || s.name || s.filename || ''} · ${s.pages.length}쪽 · ${s.pages.reduce((n, p) => n + String(p.text || '').length, 0).toLocaleString('ko-KR')}자` : '',
    ontology_catalog: c => Object.entries({ components: '구성 요소', symptoms: '증상', parts: '부품', actions: '세부 동작', roles: '역할', decision_tables: '결정표', failure_modes: '고장 유형', skills: '조치 방법' }).filter(([k]) => Array.isArray(c[k])).map(([k, n]) => `${n} ${c[k].length}개`).join(' · '),
    segment: s => s.index != null ? `${s.index}/${s.total}번째 구간${s.title ? ` · ${s.title}` : ''}` : '',
    proposal: p => Array.isArray(p.procedures) || Array.isArray(p.sections) ? `절 ${(p.sections || []).length}개 · 절차 ${(p.procedures || []).length}개${p.knowledge ? ` · 고장 유형 ${(p.knowledge.failure_modes || []).length}개 · 원인 ${(p.knowledge.causes || []).length}개 · 규칙 ${(p.knowledge.rules || []).length}개` : ''}${(p.warnings || []).length ? ` · 주의 ${p.warnings.length}건` : ''}` : '',
  };
  const plain = (k, x) => x === null || x === '' ? '–' : UI.terms['val.' + x] || UI.valueText(k, x);
  // 값 한 칸(글). d = 이 처리 건의 판단 기록, v = 이 처리 건(고르는 칸의 말을 그 흐름의 양식에서 읽는다)
  function brief(key, value, d, v = null) {
    if (value === undefined || value === null || value === '') return '';
    const chosen = choiceText(key, value, v); if (chosen) return chosen;
    if (typeof value === 'object' && SUMMARY[key]) { const t = SUMMARY[key](value, d); if (t) return t; }
    if (key === 'chosen_skill_kind') return window.hydApprove.kindText({ kind: value }) || String(value);
    if (key === 'approved_role' || key === 'approved_by') return W().who(value);
    if (key === 'pattern') return W().pattern(value);
    if (Array.isArray(value)) return !value.length ? '없음' : value.every(x => x === null || typeof x !== 'object') ? value.slice(0, 6).map(x => plain(key, x)).join(' · ') + (value.length > 6 ? ` 외 ${value.length - 6}개` : '') : `${value.length}건`;
    if (typeof value === 'object') {
      const xs = Object.entries(value).filter(([, x]) => x !== null && x !== '' && typeof x !== 'object');
      return xs.length ? xs.slice(0, 3).map(([k, x]) => `${W().fieldName(k)} ${plain(k, x)}`).join(' · ') + (Object.keys(value).length > 3 ? ` 외 ${Object.keys(value).length - Math.min(3, xs.length)}가지` : '') : `${Object.keys(value).length}가지 값`;
    }
    const t = plain(key, value); return typeof t === 'string' && t.length > 160 ? t.slice(0, 160) + '…' : String(t);
  }
  const ioTable = (head, rows) => `<div class="table-container"><table class="table cr-table io-table"><thead><tr>${head.map(h => `<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => `<td${i === 0 ? ' class="io-name"' : ''}>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  const section = (title, body) => `<section class="cr-sec"><h4 class="cr-h">${esc(title)}</h4><div class="cr-sec-body">${body}</div></section>`;

  /* 옆 판의 「받은 값 · 넘긴 값」 보기. 주고받는 값이 없는 단계면 빈 글(보기 자체를 두지 않는다).
     받은 값은 처리 건의 지금 값이다 — 그 값을 만든 단계가 이 단계보다 늦게 끝났으면(다시 수행 등) 이 단계가 받은 뒤 바뀐 값이므로 그 줄에 그렇게 적는다 */
  function ioHtml(v, w, d) {
    const act = activityOf(v, w.activity_id) || {}, ins = act.inputData || [], out = w.output && Object.keys(w.output).length ? w.output : w.draft && typeof w.draft === 'object' && !w.draft._human_request && !w.draft._deferral ? w.draft : {};
    const outs = [...new Set([...(act.outputData || []), ...Object.keys(out)])].filter(k => !HIDDEN.has(k)); if (!ins.length && !outs.length) return '';
    const now = UI.valuesOf(v.instance), src = v.instance.variable_sources || {}, stepOf = s => s && s.kind === 'workitem' ? v.workitems.find(x => x.id === s.id) || null : null, nameOf = s => UI.flowName(stepOf(s)?.activity_name || s.activity || '');
    const from = (s, has) => !s ? muted(has ? '기록 없음' : '–') : s.kind === 'input' ? UI.givenFrom(v.instance) : s.kind === 'runtime' ? '흐름 엔진' : esc(nameOf(s));
    const later = s => { const p = stepOf(s); return !!(p && w.end_date && p.id !== w.id && p.end_date && p.end_date > w.end_date); };
    const got = ins.map(k => { const t = brief(k, now[k], d, v); return [esc(varName(k, v)), `${t ? esc(t) : muted('값 없음')}${later(src[k]) ? `<br>${muted('이 단계가 끝난 뒤 바뀐 값입니다')}` : ''}`, from(src[k], !!t)]; });
    const takers = k => ((v.definition || {}).activities || []).filter(a => a.id !== w.activity_id && (a.inputData || []).includes(k) && v.workitems.some(x => x.activity_id === a.id && !UI.neverReached(x) && x.status !== 'TODO')).map(a => UI.flowName(a.name));
    const gave = outs.map(k => { const own = src[k]?.kind === 'workitem' && src[k].id === w.id, val = out[k] !== undefined ? out[k] : own ? now[k] : undefined, t = brief(k, val, d, v), to = takers(k);
      return [esc(varName(k, v)), t ? esc(t) : muted(w.status === 'DONE' ? '내지 않음' : '아직 없음'), to.length ? esc([...new Set(to)].join(', ')) : muted('–')]; });
    const raw = UI.raw({ 받은_값: Object.fromEntries(ins.map(k => [k, now[k] ?? null])), 넘긴_값: out }, { title: '주고받은 값 원문', attrs: `data-k="io:${esc(w.id)}"` });
    return `${got.length ? section('받은 값', ioTable(['이름', '값', '준 단계'], got)) : ''}${gave.length ? section('넘긴 값', ioTable(['이름', '값', '읽은 단계'], gave)) : ''}${raw}`;
  }

  /* 아직 시작하지 않은 단계(흐름 정의에 적힌 것만) → 옆 판의 { title, sub, html }. 정의에 그 단계가 없으면 null */
  function planned(v, actId) {
    const act = activityOf(v, actId); if (!act) return null;
    const role = ((v.definition || {}).roles || []).find(r => r.name === act.role), names = keys => (keys || []).filter(k => !HIDDEN.has(k)).map(k => varName(k, v)).join(' · ') || '없음';
    const rows = [['담당', UI.who(act.agent || (role && role.endpoint) || act.role || '')], act.description && act.description !== act.name ? ['하는 일', act.description] : null, ['읽을 값', names(act.inputData)], ['낼 값', names(act.outputData)]].filter(Boolean);
    return { title: UI.flowName(act.name), sub: '아직 시작하지 않은 단계입니다', html: section('흐름에 적힌 내용', `<dl class="kv">${rows.map(([k, x]) => `<dt>${esc(k)}</dt><dd>${esc(x)}</dd>`).join('')}</dl>`) };
  }

  /* 사람이 입력 · 검토하기 전에 읽을 것. 앞 단계가 낸 글을 먼저(문단 → 항목별 확인), 처리 건이 열릴 때 받은 값은 그다음, 조회 근거는 접어 둔다.
     항목별 확인(finding · next_action 이 든 목록)과 조회 근거(tool · result 가 든 목록)는 그 모양으로 알아본다 — 어느 흐름의 양식인지 묻지 않는다 */
  const AREA = { equipment: '설비 상태', work_orders: '정비 요청', parts: '부품 · 재고', work_notes: '작업 메모' }, STATE = { observed: ['확인함', 'success'], needs_check: ['확인 필요', 'warning'], conflict: ['기록이 서로 다름', 'warning'] };
  const said = t => UI.saidText(UI.timeText(String(t ?? '')));
  function listHtml(k, xs) {
    if (xs.every(x => x && (x.finding || x.next_action))) return `<ol class="rd-checks">${xs.map(x => `<li><h5>${esc(AREA[x.area] || x.area || varNameless(k))} ${x.state ? UI.chipText(...(STATE[x.state] || [String(x.state), 'neutral'])) : ''}</h5>${textHtml(said(x.finding))}${x.next_action ? `<p><b>확인할 일</b> ${esc(said(x.next_action))}</p>` : ''}</li>`).join('')}</ol>`;
    return `<ol class="cr-list">${xs.map(x => `<li>${esc(brief(k, x, null))}</li>`).join('')}</ol>`;
  }
  const varNameless = k => W().fieldName(k);
  // 세 문장부터는 문장마다 한 줄(UI.sentences) — 넘겨받는 사람이 하나씩 짚으며 확인한다. 줄을 나눠 적은 글(작업 메모)은 두 줄이어도 적은 줄 그대로다
  const textHtml = t => { const xs = UI.sentences(t); return xs.length > 2 || (xs.length > 1 && t.includes('\n')) ? `<ul class="rd-lines">${xs.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : `<p class="rd-text">${esc(t)}</p>`; };
  /* 받는 사람이 판단하려면 봐야 하는 경보의 속: 무엇이 얼마였고 어떤 조건에 걸렸나. 카드에 「…경보」라는 이름만 두 번 있고 값은 아래 진행 상황에만 있었다.
     사람이 넣은 경보는 측정값을 기준과 견준 적이 없으므로(human_alert.py) 넣은 사람이 고른 것이라고 말한다 */
  function alertRows(a) {
    const ev = (a && a.evidence) || {}, rows = [], put = (k, x) => { if (x !== undefined && x !== null && x !== '') rows.push([k, String(x)]); };
    if (a.source === 'human_input') {
      put('측정값', [ev.item_name || ev.item, ev.value == null ? '적지 않음' : typeof ev.value === 'number' ? `${W().num(ev.value)}${ev.unit ? ' ' + ev.unit : ''}` : ev.value].filter(Boolean).join(' '));
      put('기준', typeof ev.criterion === 'string' ? ev.criterion : ev.criterion?.text);      // 경보가 기준을 싣고 왔을 때만(human_alert.py 항목의 criterion)
      put('기준 이탈 여부', `${a.enteredBy?.name || '담당자'}${W().josa(a.enteredBy?.name || '담당자', '이/가')} 「${ev.out_of_spec ? '기준 이탈' : '기준 안'}」${ev.out_of_spec ? '로' : '으로'} 골랐습니다`);
      put('메모', ev.memo);
      return rows;
    }
    const values = Object.entries(ev.values || {}).map(([k, x]) => [k.toLowerCase(), x]);
    const biz = values.length ? [] : Object.entries(ev).filter(([k, x]) => W().known(k) && x != null && typeof x !== 'object' && typeof x !== 'boolean').slice(0, 6);
    put('그때 값', values.concat(biz).map(([k, x]) => `${W().fieldName(k)} ${UI.valueText(k, x)}`).join(' · '));
    put('경보 조건', W().rule(ev.definition?.rule || ev.definition?.condition || ''));
    return rows;
  }
  function reading(values, v) {
    const src = v?.instance?.variable_sources || {}, xs = Object.entries(values || {}).filter(([, x]) => x !== null && x !== undefined && x !== '' && !(Array.isArray(x) && !x.length)), made = [], given = [], proof = [];
    const told = values && values.alert && typeof values.alert === 'object';      // 경보를 풀어 보이면 같은 말인 경보 종류 · 안쪽 번호는 되풀이하지 않는다
    xs.forEach(([k, x]) => {
      if (told && ['pattern', 'alert_id', 'incident'].includes(k)) return;
      const name = varName(k, v || {}), box = src[k]?.kind === 'input' ? given : made;
      if (told && k === 'alert') { [['경보', W().pattern(x.pattern) || '이름 없는 경보'], ...alertRows(x)].forEach(([n, t]) => box.push(['row', n, esc(t)])); return; }
      if (Array.isArray(x) && x.every(y => y && typeof y === 'object' && y.tool)) proof.push([`AI 에이전트가 조회한 기록 ${x.length}건`, `<ol class="cr-list">${x.map(y => `<li><b>${esc(UI.toolName(y.tool))}</b> ${esc(said(typeof y.result === 'string' ? y.result : ''))}</li>`).join('')}</ol>`]);
      else if (Array.isArray(x) && x.some(y => y && typeof y === 'object')) box.push(['block', x.every(y => y && (y.finding || y.next_action)) ? '항목별 확인' : name, listHtml(k, x)]);
      else if (typeof x === 'string' && (x.length > 60 || x.trim().includes('\n'))) box.push(['block', name, textHtml(said(x.trim()))]);
      else box.push(['row', name, esc(typeof x === 'string' ? said(brief(k, x, null, v)) : brief(k, x, null, v))]);
    });
    const put = box => { const rows = box.filter(b => b[0] === 'row'); return box.filter(b => b[0] === 'block').map(([, n, h]) => `<section class="rd-sec"><h4>${esc(n)}</h4>${h}</section>`).join('') + (rows.length ? `<dl class="kv">${rows.map(([, n, h]) => `<dt>${esc(n)}</dt><dd>${h}</dd>`).join('')}</dl>` : ''); };
    return `${put(made)}${given.length ? `<section class="rd-sec"><h4>${UI.givenFrom(v?.instance)}</h4>${put(given)}</section>` : ''}${proof.map(([t, h]) => UI.fold(esc(t), h)).join('')}`;
  }
  window.hydTaskDetail = { ioHtml, planned, reading, brief, varName };
})();
