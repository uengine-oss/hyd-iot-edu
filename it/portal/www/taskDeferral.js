/* 다시 평가 — AI 에이전트가 판단을 보류한 단계에서, 값을 새로 읽어 다시 판단하게 한다. 승인이 아니다: 조치가 제안되면 승인 단계가 따로 열린다. */
(function () {
  const states = new Map();
  // 사람이 접은 판은 접힌 채로 둔다 — 이 판은 처리 건을 다시 읽을 때마다 새로 그려지므로 열림 상태를 판마다 기억한다(처음은 펴서 보인다)
  const folded = new Set();
  const keepFold = (panel, key) => { const d = panel.querySelector('details'); if (d) d.addEventListener('toggle', () => { if (d.open) folded.delete(key); else folded.add(key); }); };
  function mount(host, { view, by, changed }) {
    if (!host) return;
    const rows = view.workitems.filter(w => view.instance.status === 'RUNNING' && w.status === 'PENDING' && w.draft?._deferral
      && (w.generation || 0) === (view.instance.rework_generation || 0));
    host.innerHTML = '';
    // A lost response can outlive the original PENDING state. Keep its receipt lookup available even after the task advances or defers again.
    for (const w of view.workitems) {
      const prefix = 'hyd:reassess:' + w.id + ':';
      let keys = [];
      try { keys = Object.keys(sessionStorage).filter(k => k.startsWith(prefix)); } catch (_) {}
      for (const key of keys) {
        if (rows.some(r => key === 'hyd:reassess:' + r.id + ':' + r.draft._deferral.id)) continue;
        let request;
        try { request = JSON.parse(sessionStorage.getItem(key)); } catch (_) { continue; }
        if (!request?.request_id) continue;
        const panel = document.createElement('div');
        panel.innerHTML = UI.fold(`${esc(UI.t('inst.reassess'))} 요청 확인 — ${esc(UI.flowName(w.activity_name))}`, `<p>앞서 보낸 다시 평가 요청의 답을 받지 못했습니다. [요청 결과 확인]을 누르면 같은 요청의 결과만 확인합니다.</p><p class="muted">요청 사유: ${esc(request.reason)}</p>${UI.actions('<button class="btn" data-reassess-receipt>요청 결과 확인</button>')}<p role="status"></p>`, { open: !folded.has(key) });
        keepFold(panel, key);
        panel.querySelector('button').addEventListener('click', async e => {
          e.target.disabled = true;
          try {
            await postJ(API.process + `/api/todolist/${encodeURIComponent(w.id)}/reassess`, request);
            try { sessionStorage.removeItem(key); } catch (_) {}
            states.delete(key); await changed(); panel.remove();
          } catch (error) {
            // 서버가 거절한 요청(4xx)은 다시 보내도 같은 거절이다 — 붙잡아 둔 요청을 버리고 이유만 남긴다(다시 수행 · 승인 폐기와 같은 규칙)
            if (error.status >= 400 && error.status < 500) { try { sessionStorage.removeItem(key); } catch (_) {} states.delete(key); panel.querySelector('[role=status]').textContent = error.message + ' 이 요청은 지웠습니다.'; return; }
            panel.querySelector('[role=status]').textContent = error.message; e.target.disabled = false;
          }
        });
        host.appendChild(panel);
      }
    }
    rows.forEach(w => {
      const d = w.draft._deferral, key = 'hyd:reassess:' + w.id + ':' + d.id;
      if (!states.has(key)) {
        let pending = null;
        try { pending = JSON.parse(sessionStorage.getItem(key) || 'null'); } catch (_) {}
        states.set(key, { by: pending?.by || by || '', reason: pending?.reason || '', pending, error: '', busy: false });
      }
      const s = states.get(key), panel = document.createElement('div');
      panel.dataset.deferralTask = w.id;
      const draw = () => {
        const locked = s.busy || s.pending ? 'disabled' : '';
        // 보류 사유와 근거는 다른 화면(처리 기록 · 처리 과정)과 같은 그리기 하나(hydWords.deferralEvidenceHtml) — 원문은 그 안의 접기에 있다
        panel.innerHTML = UI.fold(`${esc(UI.t('inst.reassess'))} — ${esc(UI.flowName(w.activity_name))} ${UI.chipText('보류', 'warning')}`, `
          <p class="muted">${esc(UI.dateTime(d.at))}에 보류했습니다. ${d.assessment.status === 'UNKNOWN' ? '판단에 쓸 값을 확인하지 못했기 때문입니다.' : '그때의 값이 조건에 맞지 않았기 때문입니다.'}</p>
          ${hydWords.deferralEvidenceHtml(d)}
          <div><fieldset class="fieldset"><div role="group">
            ${UI.actorInput('data-reassess-by', s.by, locked)}
            ${UI.field({ label: UI.t('form.reason'), required: true, cls: 'wide', hint: '값을 새로 읽어 다시 판단합니다. 조치가 제안되면 승인 단계가 따로 열립니다.', input: `<textarea data-reassess-reason rows="2" ${locked}>${esc(s.reason)}</textarea>` })}
          </div></fieldset>${s.pending ? '<p>앞 요청의 답을 받지 못했습니다. [요청 결과 확인]을 누르면 같은 요청의 결과만 확인합니다.</p>' : ''}${UI.actions(`<button class="btn" data-reassess ${s.busy ? 'disabled' : ''}>${s.pending ? '요청 결과 확인' : esc(UI.t('btn.reassess'))}</button>`, s.error)}</div>`, { open: !folded.has(key) });
        keepFold(panel, key);
        panel.querySelector('[data-reassess-by]').addEventListener('input', e => s.by = e.target.value);
        panel.querySelector('[data-reassess-reason]').addEventListener('input', e => s.reason = e.target.value);
        panel.querySelector('[data-reassess]').addEventListener('click', async () => {
          if (s.busy) return;
          if (!s.by.trim() || !s.reason.trim()) { s.error = UI.t('form.err.required'); draw(); return; }
          s.pending ||= { deferral_id: d.id, request_id: UI.uuid(), by: s.by.trim(), reason: s.reason.trim() };
          try { sessionStorage.setItem(key, JSON.stringify(s.pending)); } catch (_) {}
          s.busy = true; s.error = ''; draw();
          try {
            await postJ(API.process + `/api/todolist/${encodeURIComponent(w.id)}/reassess`, s.pending);
            s.pending = null;
            try { sessionStorage.removeItem(key); } catch (_) {}
            await changed();
          } catch (e) {
            s.error = e.message;
            // 4xx = 서버가 이 요청을 거절했다(보류가 바뀜 · 사유 길이 등): 같은 요청을 다시 보내도 같은 거절이므로 요청을 놓고 폼을 풀어 고쳐 다시 보낼 수 있게 한다
            if (e.status >= 400 && e.status < 500) {
              s.pending = null;
              try { sessionStorage.removeItem(key); } catch (_) {}
              s.error += ' 내용을 고쳐 다시 평가를 요청하세요.';
            }
          }
          finally { s.busy = false; if (panel.isConnected) draw(); }
        });
      };
      host.appendChild(panel); draw();
    });
  }
  window.hydTaskDeferral = { mount };
})();
