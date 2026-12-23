/* 다시 수행 — 고른 단계부터 새 차수로 다시 한다. 틀: 시작할 단계 → [영향 보기] → 무엇이 바뀌는가(이름–값) → 역할 · 사유 → 오른쪽 아래 단추.
   답을 잃은 요청은 같은 요청(같은 번호)으로 결과만 다시 확인한다. 막힌 까닭은 서버가 막힘마다 함께 주는 문장(procsvc/rework.py BLOCKER_TEXT)을 그대로 보인다. */
(function () {
  const states = new Map();
  const key = id => 'hyd:rework:' + id;
  const valueName = k => UI.t('var.' + k) === 'var.' + k ? hydWords.fieldName(k) : UI.t('var.' + k);   // 화면 사전에 없는 값은 값 이름 사전(plainWords)으로
  const names = keys => keys.map(valueName).join(', ');
  function stateFor(view, by) {
    const id = view.instance.proc_inst_id;
    // 본 처리 건 상태만 들고 있는다 — 다른 처리 건 상태는 응답을 기다리는 요청이 없으면 버린다(세션 저장소에 요청이 따로 남는다)
    for (const [other, st] of states) if (other !== id && !st.pending) states.delete(other);
    if (!states.has(id)) {
      let pending = null;
      try { pending = JSON.parse(sessionStorage.getItem(key(id)) || 'null'); } catch (_) { /* Storage unavailable: in-memory retry still works. */ }
      states.set(id, { workitem: pending?.workitem_id || '', by: pending?.by || by || '', role: pending?.role || '',
        reason: pending?.reason || '', preview: null, confirmed: false, busy: false, error: '', pending, success: null });
    }
    const s = states.get(id);
    const receipt = s.pending && (view.reworks || []).find(r => r.request_id === s.pending.request_id);
    if (receipt) completed(s, id, receipt.result);
    return s;
  }
  function completed(s, id, result) {
    s.success = result; s.pending = null; s.preview = null; s.workitem = ''; s.confirmed = false; s.reason = ''; s.error = '';
    try { sessionStorage.removeItem(key(id)); } catch (_) { /* In-memory state remains authoritative for this page. */ }
  }
  function snapshot(view) { return JSON.stringify([view.instance, view.workitems, view.approvals]); }
  function choices(view) {
    const activities = new Set((view.definition.activities || []).map(a => a.id));
    const latest = new Map();
    (view.workitems || []).forEach(w => {
      const old = latest.get(w.activity_id);
      if (!old || (w.generation || 0) > (old.generation || 0) || ((w.generation || 0) === (old.generation || 0) && w.start_date > old.start_date)) latest.set(w.activity_id, w);
    });
    return [...latest.values()].filter(w => activities.has(w.activity_id) && ['DONE', 'PENDING', 'IN_PROGRESS', 'SUBMITTED'].includes(w.status));
  }
  function mount(host, { view, by, changed }) {
    if (!host) return;
    // 입력 칸에서 글을 쓰는 중이면 다시 그리지 않는다(2초 다시 그리기가 한글 조합을 끊는다) — 칸을 벗어난 뒤 다음 그리기에서 반영된다
    const typing = document.activeElement;
    if (typing && host.contains(typing) && /^(INPUT|TEXTAREA|SELECT)$/.test(typing.tagName)) return;
    const id = view.instance.proc_inst_id, s = stateFor(view, by);
    if (s.preview && s.basis !== snapshot(view) && !s.pending) {
      s.preview = null; s.confirmed = false; s.error = '그 사이 처리 건이 바뀌었습니다. [영향 보기]로 다시 확인하세요.';
    }
    const taskName = wid => { const name = (view.workitems || []).find(w => w.id === wid)?.activity_name; return name ? UI.flowName(name) : '이름을 찾지 못한 단계'; };
    const roleName = role => (view.definition.roles || []).find(r => r.endpoint === role)?.name || UI.who(role);
    const editable = () => !s.busy && !s.pending;
    const eligible = () => editable() && s.preview?.execution_available && s.by.trim() && s.role && s.reason.trim() && s.confirmed;
    function draw() {
      if (!host.isConnected) return;
      const list = choices(view), p = s.preview;
      const locked = !editable() ? 'disabled' : '';
      /* 요청 역할: 서버는 이 흐름에서 사람이 맡는 역할 가운데 하나만 받고(rework_runtime.request_rework), 이전 승인을 폐기할 때는 그 역할이 그 승인을
         할 수 있는 역할인지 본다(approval_delivery._discard_owner). 쓰는 사람은 늘 담당자 한 명이고 모든 역할의 구성원이라 고르는 칸을 두지 않는다:
         이 처리 건에서 이전 승인을 한 역할이 후보에 있으면 그 역할(그 승인을 폐기할 수 있는 역할이다), 없으면 후보의 첫 역할로 요청하고 어느 역할로 기록되는지 한 줄로 보인다.
         서버가 그 역할을 받지 않으면 까닭이 아래 오류 줄에 그대로 나온다. */
      const roles = p?.request_roles || (s.role ? [s.role] : []);
      const prior = (view.approvals || []).map(a => a.payload && a.payload.role).filter(Boolean).pop() || UI.valuesOf(view.instance).approved_role || '';
      if (p && roles.length && !roles.includes(s.role)) s.role = roles.includes(prior) ? prior : roles[0];
      const noRole = !!p && !roles.length;      // 사람이 맡는 역할이 없는 흐름(질문 · 문서 추출): 요청할 수 없다 — 폼을 내지 않고 까닭만 말한다
      const roleField = !roles.length ? ''
        : UI.readonly('요청 역할', esc(roleName(s.role)));
      let detail = '';
      if (p) {
        const effects = p.effects, inc = effects?.incident;
        const receipts = effects ? Object.values(effects.enterprise_receipts || {}).flat().length : null;
        // 영향을 받는 단계 가운데 이미 했거나 하고 있는 것만 「다시 하는 단계」다. 아직 시작하지 않은 뒤 단계는 원래도 앞으로 할 일이라 적지 않는다
        // (서버의 affected_workitems 는 { id, activity, status } 묶음이고, 기한 알림의 행도 들어 있다)
        const acts = new Set((view.definition.activities || []).map(a => a.id)), hit = new Set(p.affected_workitems.map(x => x.id));
        const begun = (view.workitems || []).filter(w => hit.has(w.id) && acts.has(w.activity_id) && !['TODO', 'CANCELLED'].includes(w.status)).sort(UI.workitemOrder(view));
        const stopped = begun.filter(w => p.cancel_workitems.includes(w.id));
        const steps = xs => [...new Set(xs.map(w => taskName(w.id)))].join(' · '), kv = rows => `<dl class="kv">${rows.filter(Boolean).map(([k, x]) => `<dt>${esc(k)}</dt><dd>${x}</dd>`).join('')}</dl>`;
        detail = UI.card({ title: '다시 수행하면 바뀌는 것', cls: 'soft', body: `${kv([['시작하는 단계', `<b>${esc(taskName(p.start_workitem))}</b>`], ['다시 하는 단계', esc(steps(begun) || '없음')], stopped.length ? ['지금 하던 단계', `${esc(steps(stopped))} <span class="muted">취소하고 새로 엽니다</span>`] : null,
            ['새로 만드는 값', esc(names(p.invalidated_variables) || '없음')], p.restored_input_variables.length ? ['시작할 때로 되돌리는 값', esc(names(p.restored_input_variables))] : null, ['그대로 쓰는 값', esc(names(p.retained_outputs.map(x => x.variable)) || '없음')],
            inc ? ['사건', `${UI.chip(inc.state)} 설비 명령 ${inc.cmdId ? '보냄' : '보내지 않음'} · 업무 시스템 기록 ${esc(receipts)}건`] : null, (p.retire_approvals || []).length ? ['폐기하는 승인', `${esc(p.retire_approvals.length)}건 — 새 판단에는 새 승인이 필요합니다`] : null])}
          ${Object.values(p.reasons || {}).some(items => items.some(x => x.kind === 'condition_recheck')) ? '<p class="muted">바뀐 값을 쓰는 갈림길 앞의 단계도 다시 합니다.</p>' : ''}
          ${noRole ? '' : p.blockers.length ? `<div class="rework-blocked"><b>지금은 다시 수행할 수 없습니다</b><ul class="cr-list">${p.blockers.map(b => `<li>${esc(b.text)}${b.variable ? ` <span class="muted">(값: ${esc(valueName(b.variable))})</span>` : b.workitem ? ` <span class="muted">(단계: ${esc(taskName(b.workitem))})</span>` : ''}</li>`).join('')}</ul></div>` : ''}
          ${UI.raw({ workitems: p.affected_workitems, reasons: p.reasons, candidate_variables: p.candidate_variables, blockers: p.blockers, effects: p.effects })}` });
      }
      const finished = view.instance.status !== 'RUNNING' && !s.pending;   // A091: a finished instance folds this panel to one line
      const body = `${s.success ? `<p class="rework-done" role="status">${esc(Number(s.success.generation) + 1)}${esc(UI.t('inst.gen'))} 수행을 시작했습니다. 진행 상황에서 새 단계를 확인하세요.</p>` : ''}
        ${finished ? '<p class="muted">끝난 처리 건은 다시 수행할 수 없습니다.</p>' : `<div>
        <fieldset class="fieldset"><div role="group">${UI.field({ label: '다시 시작할 단계', required: true, hint: '고른 단계와 그 뒤의 단계를 새로 합니다. 이전 결과는 기록에 남습니다.', input: `<select id="rwStart" ${locked}><option value="">${esc(UI.t('step'))} 선택</option>${list.map(w => `<option value="${esc(w.id)}" ${w.id === s.workitem ? 'selected' : ''}>${esc(UI.flowName(w.activity_name))}${w.generation ? ` · ${esc(w.generation + 1)}${esc(UI.t('inst.gen'))}` : ''} · ${esc(UI.status(w.status))}</option>`).join('')}</select>` })}
          <div class="rework-go"><button type="button" class="btn" data-variant="outline" id="rwPreview" ${locked}>${esc(UI.t('btn.effects'))}</button></div></div></fieldset>
        ${detail}
        ${noRole ? `<div class="alert" data-rework-norole role="status">${UI.icon('info')}<h2>이 처리 건은 다시 수행을 요청할 수 없습니다</h2><section>다시 수행은 사람이 맡는 역할로 요청하는데, 이 흐름에는 그런 역할이 없습니다.</section></div>` : `
        <div class="rework-who">
          ${UI.actorInput('id="rwBy"', s.by, locked)}
          ${roleField}
          ${UI.field({ label: UI.t('form.reason'), required: true, cls: 'wide', input: `<textarea id="rwReason" rows="2" ${locked}>${esc(s.reason)}</textarea>` })}
        </div>`}
        ${noRole ? '' : s.pending ? `<p>앞 요청의 답을 받지 못했습니다. [요청 결과 확인]을 누르면 같은 요청의 결과만 확인합니다. 두 번 처리되지 않습니다.</p> ${UI.actions(`<button type="button" class="btn" data-variant="outline" id="rwRetry" ${s.busy ? 'disabled' : ''}>요청 결과 확인</button>`, s.error)}` : `
         <label class="rework-check"><input type="checkbox" id="rwConfirm" ${s.confirmed ? 'checked' : ''} ${!p?.execution_available || s.busy ? 'disabled' : ''}> 위 내용을 확인했습니다.</label>
        ${UI.actions(`<button class="btn" id="rwSubmit" ${eligible() ? '' : 'disabled'}>${esc(UI.t('btn.rework'))}</button>`, s.error)}`}</div>`}
        ${s.busy && window.hydLive ? hydLive.waitHtml('다시 수행 요청을 보내는 중', { hint: '바뀌는 것을 다시 확인하고 새 단계를 만듭니다.' }) : ''}${finished && s.error ? `<p class="muted" data-tone="danger" role="alert">${esc(s.error)}</p>` : ''}`;
      // 사람이 연 접기는 다시 그려도 열린 채다(UI.swap). 응답을 못 받은 요청이 있으면 늘 펴서 [요청 결과 확인]을 보인다
      UI.swap(host, UI.fold(esc(UI.t('inst.rework')), body, { open: !finished && (!!s.workitem || !!s.pending) }));
      if (s.pending) host.querySelector('details').open = true;
      host.querySelector('#rwStart')?.addEventListener('change', e => {
        s.workitem = e.target.value; s.preview = null; s.confirmed = false; s.error = ''; draw();
      });
      for (const [field, selector] of [['by', '#rwBy'], ['reason', '#rwReason']]) {
        const update = e => {
          s[field] = e.target.value; s.confirmed = false;
          const confirm = host.querySelector('#rwConfirm'); if (confirm) confirm.checked = false;
          const submit = host.querySelector('#rwSubmit'); if (submit) submit.disabled = !eligible();
        };
        host.querySelector(selector)?.addEventListener('input', update);
        host.querySelector(selector)?.addEventListener('change', update);
      }
      host.querySelector('#rwConfirm')?.addEventListener('change', e => { s.confirmed = e.target.checked; host.querySelector('#rwSubmit').disabled = !eligible(); });
      host.querySelector('#rwPreview')?.addEventListener('click', preview);
      host.querySelector('#rwSubmit')?.addEventListener('click', () => { if (eligible()) send(); });
      host.querySelector('#rwRetry')?.addEventListener('click', () => { if (!s.busy) send(); });
    }
    async function preview() {
      if (!editable()) return;
      if (!s.workitem) { s.error = '다시 시작할 단계를 고르세요.'; draw(); return; }
      s.busy = true; s.preview = null; s.confirmed = false; s.error = ''; draw();
      try {
        s.preview = await getJ(API.process + `/api/instances/${encodeURIComponent(id)}/rework-preview?workitem_id=${encodeURIComponent(s.workitem)}`);
        s.basis = snapshot(view);
      } catch (e) { s.error = e.message; }
      finally { s.busy = false; draw(); if (!host.isConnected) await changed(); }
    }
    async function send() {
      if (!s.pending) {
        s.pending = { workitem_id: s.workitem, request_id: UI.uuid(), snapshot_token: s.preview.snapshot_token,
                      by: s.by.trim(), role: s.role, reason: s.reason.trim() };
        try { sessionStorage.setItem(key(id), JSON.stringify(s.pending)); } catch (_) { /* Retain exact request in memory. */ }
      }
      s.busy = true; s.error = ''; draw();
      try {
        const result = await postJ(API.process + `/api/instances/${encodeURIComponent(id)}/rework`, s.pending);
        completed(s, id, result);
      } catch (e) {
        s.error = e.message;
        if (e.status >= 400 && e.status < 500) {
          s.pending = null; s.preview = null; s.confirmed = false;
          try { sessionStorage.removeItem(key(id)); } catch (_) { /* no persistent pending request */ }
          s.error += ' [영향 보기]로 다시 확인한 뒤 요청하세요.';
        }
      } finally { s.busy = false; draw(); await changed(); }
    }
    draw();
  }
  window.hydRework = { mount };
})();
