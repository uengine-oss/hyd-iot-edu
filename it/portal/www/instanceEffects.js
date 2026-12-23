/* 이전 조치의 영향 — 이 처리 건이 이미 설비와 업무 시스템에 낸 조치(명령 · 정비 요청 · 발주 …), 그 가운데 업무 시스템이 되돌릴 수 있는 것, 되돌릴 수 없어 사람이 확인하고
   정리하는 것(A072). 모두 정리해야 「다시 수행」을 할 수 있다. 틀: 한 줄 요약 → 표 → 역할 · 사유 → 오른쪽 아래 단추.
   조회(GET …/effects)는 업무 시스템 원장을 읽어 몇 초 걸린다 — 처리 건 화면이 2초마다 다시 그려도 처리 건이 바뀌었을 때(단계 · 승인 · 되돌림 기록)만 다시 읽는다. */
(function () {
  const states = new Map();
  const kinds = { enterprise: '업무 시스템', plc: '설비 명령', cmms: '정비 요청 · 업무 시스템에서 찾지 못함', 'cmms-request': '정비 요청 · 접수됐는지 모름', local: '실행 기록' };
  // A147: a lost response keeps the exact request (same request_id) so a retry never creates a second compensation/review (instanceRework.js pattern)
  const key = id => 'hyd:effects:' + id;
  function stateFor(id, by) {
    // 본 처리 건 상태만 들고 있는다 — 응답을 기다리는 요청이 없는 다른 처리 건 상태는 버린다(요청은 세션 저장소에 따로 남는다)
    for (const [other, st] of states) if (other !== id && !st.pending) states.delete(other);
    if (!states.has(id)) {
      let pending = null;
      try { pending = JSON.parse(sessionStorage.getItem(key(id)) || 'null'); } catch (_) { /* Storage unavailable: in-memory retry still works. */ }
      states.set(id, { data: null, by: pending?.body.by || by || '', role: pending?.body.role || '', reason: pending?.body.reason || '', picked: new Set(), busy: false, error: '', notice: '', pending });
    }
    return states.get(id);
  }
  function clearPending(s, id) {
    s.pending = null;
    try { sessionStorage.removeItem(key(id)); } catch (_) { /* nothing persisted */ }
  }
  // 조치 하나 → 무엇을 했나(굵게) · 어디에 어떤 번호로(둘째 줄). 이름을 모르는 조치는 종류로 부른다 — 내부 id 를 이름 자리에 쓰지 않는다
  const named = id => { const n = UI.names[id]; return n && n !== id ? n : ''; };
  function label(e) {
    const line = (b, xs) => `<b>${esc(b)}</b><br><span class="muted">${xs.filter(Boolean).map(esc).join(' · ')}</span>`;
    if (e.kind === 'plc') {
      const did = (e.actions || []).map(a => hydWords.action({ code: a.code, value: a.fan_pct ?? a.load_pct ?? a.pump })).join(' · '), ack = (e.ack || {}).result;
      return line(did || '설비 명령', ['설비 명령', e.cmdId, `설비 응답 ${ack ? hydSteps.commandText(ack) : '없음'}`]);
    }
    if (e.kind === 'enterprise') return line(UI.idText(String(e.detail || named(e.skill) || '업무 시스템에 넣은 기록').replace(/ · 즉시$/, ' · 요청한 때 바로')), [UI.who(e.system), e.ref]);
    return line(UI.idText(e.detail || kinds[e.kind] || '실행 기록'), [e.detail ? kinds[e.kind] : '', e.ref || e.code, e.status ? UI.status(e.status) : '']);
  }
  // 조치 목록이 바뀔 수 있는 처리 건 변화(단계 상태 · 승인 전달 · 되돌림 기록 · 차수) — 같으면 다시 읽지 않는다
  const basisOf = view => JSON.stringify([view.instance.status, view.instance.rework_generation,
    (view.workitems || []).map(w => [w.id, w.status]), (view.approvals || []).map(a => [a.todo_id, a.status]),
    (view.effects || []).map(r => [r.request_id, r.status])]);
  function mount(host, { view, by, changed }) {
    if (!host) return;
    // 입력 칸에서 글을 쓰는 중이면 다시 그리지 않는다(2초 다시 그리기가 한글 조합을 끊는다)
    const typing = document.activeElement;
    if (typing && host.contains(typing) && /^(INPUT|TEXTAREA|SELECT)$/.test(typing.tagName)) return;
    const id = view.instance.proc_inst_id, s = stateFor(id, by);
    const incident = (view.instance.variables_data || []).find(v => v.key === 'incident');
    if (!incident || !incident.value) { host.innerHTML = ''; return; }
    const roleName = role => (view.definition.roles || []).find(r => r.endpoint === role)?.name || UI.who(role);
    async function load() {
      try { s.data = await getJ(API.process + '/api/instances/' + encodeURIComponent(id) + '/effects'); s.error = ''; }
      catch (e) { s.data = null; s.error = e.message; }
      // 서버에 이 요청의 영수증이 있으면 이미 처리된 것이다(영수증은 결과와 함께 저장된다) — 같은 요청을 다시 보내지 않는다
      const done = s.pending && (s.data?.receipts || []).find(r => r.request_id === s.pending.body.request_id);
      if (done) { clearPending(s, id); s.notice = `답을 받지 못했던 앞 요청은 이미 처리됐습니다(${done.kind === 'review' ? '확인 기록' : '되돌리기 ' + UI.status(done.status)}).`; }
      draw();
    }
    function draw() {
      if (!host.isConnected) return;
      const d = s.data;
      if (!d) {
        UI.swap(host, UI.fold(esc(UI.t('inst.effects')), s.error ? UI.errorBlock('이미 나간 조치를 읽지 못했습니다', s.error, { retry: true }) : UI.loading(), { open: !!s.error }));
        host.querySelector('[data-retry]')?.addEventListener('click', () => { s.basis = null; load(); });
        return;
      }
      const res = d.resolution || { pending: [], compensated: [], acknowledged: [] };
      const pending = new Set(res.pending);
      // 끝난 처리 건은 「다시 수행」을 할 수 없으므로 정리할 까닭이 없다 — 사람 확인 칸 없이, 업무 시스템에 넣은 것을 취소하는 길만 남긴다
      const running = view.instance.status === 'RUNNING', picks = running && (d.effects || []).some(e => pending.has(e.id) && (!e.reversible || e.compensation_refused));
      const rows = (d.effects || []).map(e => {
        const state = res.compensated.includes(e.id) ? UI.chipText('되돌림', 'success') : res.acknowledged.includes(e.id) ? UI.chipText('사람이 확인함', 'success') : e.superseded ? UI.chipText('앞 판단의 조치') : running ? UI.chipText('정리 전', 'warning') : UI.chipText('그대로 둠');
        const how = e.compensation_refused ? `업무 시스템이 되돌리기를 거절했습니다${e.refused_reason ? ` — ${String(e.refused_reason).replace(/[.\s]+$/, '')}` : ''}${running ? '. 사람이 확인하고 정리하세요' : ''}` : e.reversible ? `되돌릴 수 있음${named(e.inverse) ? ` — ${named(e.inverse)}` : ''}` : e.irreversible_reason || '되돌릴 수 없음';
        const pick = picks && pending.has(e.id) && (!e.reversible || e.compensation_refused) ? `<input type="checkbox" class="input" data-effect="${esc(e.id)}" aria-label="${esc(`${kinds[e.kind] || '조치'} ${e.ref || e.cmdId || e.code || ''} 확인함`)}" ${s.picked.has(e.id) ? 'checked' : ''} ${s.busy ? 'disabled' : ''}>` : '';
        return `<tr>${picks ? `<td class="ef-pick">${pick}</td>` : ''}<td>${label(e)}</td><td>${esc(UI.idText(how))}</td><td>${state}</td></tr>`;
      }).join('');
      const reversiblePending = (d.effects || []).filter(e => pending.has(e.id) && e.reversible && !e.compensation_refused).length;
      const receipts = (d.receipts || []).map(r => `<li>${r.kind === 'review' ? '사람이 확인함' : `되돌리기 ${UI.chip(r.status)}`} · ${esc(UI.who(r.request.by))} (${esc(roleName(r.request.role))}) · ${esc(r.request.reason)}${r.error ? ' · <span class="muted" data-tone="danger">' + esc(r.error) + '</span>' : ''}</li>`).join('');
      /* 확인 역할: 서버는 이 흐름에서 사람이 맡는 역할 가운데 하나만 받고, 그 역할이 이전 승인을 한 역할과 같거나 높은지 본다(effect_compensation._authorize_review · _review_level).
         쓰는 사람은 늘 담당자 한 명이고 모든 역할의 구성원이라 고르는 칸을 두지 않는다: 이전 승인을 한 역할이 후보에 있으면 그 역할, 없으면 후보의 첫 역할 */
      const roles = d.review_roles || [];
      const prior = (view.approvals || []).map(a => a.payload && a.payload.role).filter(Boolean).pop() || UI.valuesOf(view.instance).approved_role || '';
      if (roles.length && !s.pending && !roles.includes(s.role)) s.role = roles.includes(prior) ? prior : roles[0];
      const roleField = !roles.length ? UI.readonly('확인 역할', '<span class="muted" data-tone="danger">이 흐름에는 사람이 맡는 역할이 없어 되돌리기와 확인을 요청할 수 없습니다.</span>')
        : UI.readonly('확인 역할', esc(roleName(s.role)));
      const none = !(d.effects || []).length;
      // 정리할 것이 없으면(나간 조치가 없거나 모두 정리됨) 폼을 두지 않는다
      const body = none ? '<p class="muted">이 처리 건이 설비나 업무 시스템에 낸 조치가 없습니다. 정리할 것이 없습니다.</p>' : `<p class="muted">${running ? `이 처리 건에서 이미 나간 조치입니다. 모두 정리해야 「${esc(UI.t('inst.rework'))}」을 요청할 수 있습니다.` : `이 처리 건에서 나간 조치입니다. 처리 건이 끝났으므로 정리하지 않아도 됩니다.${reversiblePending ? ' 업무 시스템에 넣은 것을 취소해야 할 때만 되돌리세요.' : ''}`}</p>
        <div class="table-container"><table class="table ef-table"><thead><tr>${picks ? '<th><span class="sr-only">확인</span></th>' : ''}<th>나간 조치</th><th>정리하는 길</th><th>상태</th></tr></thead><tbody>${rows}</tbody></table></div>
        ${!s.pending && !(running ? pending.size : reversiblePending) ? '' : `        <div><fieldset class="fieldset"><div role="group">
          ${UI.actorInput('id="efBy"', s.by, s.busy ? 'disabled' : '')}
          ${roleField}
          ${UI.field({ label: UI.t('form.reason'), required: true, cls: 'wide', input: `<textarea id="efReason" rows="2" ${s.busy ? 'disabled' : ''}>${esc(s.reason)}</textarea>` })}
        </div></fieldset>
        ${s.pending ? `<p>앞 요청의 답을 받지 못했습니다. [요청 결과 확인]을 누르면 같은 요청의 결과만 확인합니다. 두 번 처리되지 않습니다.</p>${UI.actions(`<button type="button" class="btn" data-variant="outline" id="efRetry" ${s.busy ? 'disabled' : ''}>요청 결과 확인</button>`, s.error)}`
          : UI.actions(`<button class="btn" data-variant="outline" id="efCompensate" ${!reversiblePending || s.busy ? 'disabled' : ''}>되돌릴 수 있는 것 ${reversiblePending}건 되돌리기</button>${picks ? `<button class="btn" id="efReview" ${!s.picked.size || s.busy ? 'disabled' : ''}>고른 ${s.picked.size}건 확인함</button>` : ''}`, s.error)}</div>`}
        ${running && !pending.size ? `<p class="rework-done" role="status">이미 나간 조치를 모두 정리했습니다. 이제 「${esc(UI.t('inst.rework'))}」을 요청할 수 있습니다.</p>` : ''}
        ${receipts ? UI.fold(`정리한 기록 ${(d.receipts || []).length}건`, `<ul class="cr-list">${receipts}</ul>`) : ''}
        ${s.notice ? `<p role="status">${esc(s.notice)}</p>` : ''}`;
      UI.swap(host, UI.fold(`${esc(UI.t('inst.effects'))} ${none ? '' : running && pending.size ? UI.chipText(`정리할 조치 ${pending.size}건`) : UI.chipText(`나간 조치 ${d.effects.length}건`)}`, body, { open: !!s.pending }));   // A161-U1 결함 8: 끝난 처리 건에서 폼이 펼쳐져 나오지 않게(필요할 때 연다)
      host.querySelectorAll('input[data-effect]').forEach(cb => cb.addEventListener('change', e => { e.target.checked ? s.picked.add(e.target.dataset.effect) : s.picked.delete(e.target.dataset.effect); draw(); }));
      host.querySelector('#efBy')?.addEventListener('input', e => s.by = e.target.value);
      host.querySelector('#efReason')?.addEventListener('input', e => s.reason = e.target.value);
      // 업무 시스템의 거래를 실제로 취소하는 요청이다 — 빠진 칸을 먼저 알리고, 확인을 받은 뒤 보낸다
      host.querySelector('#efCompensate')?.addEventListener('click', async () => {
        if (s.busy) return;
        if (lacks()) return;
        const yes = await UI.confirm({ title: `업무 시스템에 넣은 ${reversiblePending}건을 되돌릴까요?`, body: '이미 등록한 정비 요청이나 발주를 취소합니다. 취소한 것은 다시 살릴 수 없습니다.', ok: '되돌리기', danger: true });
        if (yes) send('compensate', null);
      });
      host.querySelector('#efReview')?.addEventListener('click', () => send('review', [...s.picked]));
      host.querySelector('#efRetry')?.addEventListener('click', () => send());
    }
    // 빠진 칸이 있으면 그것 하나를 말한다: 사유를 안 적었거나, 담당자 · 역할을 읽지 못했거나
    function lacks() {
      s.error = !s.reason.trim() ? UI.t('form.err.reason') : !s.by.trim() || !s.role ? UI.t('form.err.byRole') : '';
      if (s.error) draw();
      return !!s.error;
    }
    async function send(kind, effects) {
      if (s.busy) return;
      if (!s.pending) {
        if (lacks()) return;
        s.pending = { kind, body: { request_id: UI.uuid(), by: s.by, role: s.role, reason: s.reason, effects } };
        try { sessionStorage.setItem(key(id), JSON.stringify(s.pending)); } catch (_) { /* Retain exact request in memory. */ }
      }
      ({ kind } = s.pending);
      s.busy = true; s.error = ''; s.notice = ''; draw();
      try {
        const r = await postJ(API.process + '/api/instances/' + encodeURIComponent(id) + '/effects/' + kind, s.pending.body);
        s.notice = kind === 'review' ? '확인한 기록을 남겼습니다.' : `${(r.effects || []).length}건 가운데 ${(r.results || []).filter(x => x.ok).length}건을 되돌렸습니다.`;
        if (r.status === 'FAILED') s.error = r.error || '되돌리지 못했습니다';
        clearPending(s, id); s.picked.clear();
      } catch (e) {
        s.error = e.message;
        if (e.status >= 400 && e.status < 500) clearPending(s, id);    // the server refused this request: a new one is needed
      }
      s.busy = false;
      s.basis = null;
      await load();
      if (changed) changed();
    }
    if (s.data) draw();
    const basis = basisOf(view);
    if (basis !== s.basis) { s.basis = basis; load(); }
    else if (!s.data) draw();
  }
  window.hydEffects = { mount };
})();
