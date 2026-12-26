/* 흐름 판본의 배포 · 되돌리기 · 경보에서 내리기 · 비교. 배포한 판본이 다음 경보부터 처리 건을 열고, 이미 열린 처리 건은 열릴 때의 판본으로 끝난다.
   자리: 흐름 화면에서 고른 흐름의 「판본 · 배포」 접기(index.html view-flows 의 #definitionDeployPanel — 안은 이 파일이 그린다), 배포 창(#flowDeploy — 어느 흐름이 받던 경보를
        가져오는지 말하고 사유를 묻는다), 화면 머리의 더 보기 메뉴가 여는 옆 판의 「경보별 운영 흐름」 표(#deployRoutes).
   어느 흐름을 보일지는 흐름 화면(flows.js)이 목록에서 고른 것이다 — select(정의). 이 파일에는 흐름을 고르는 칸이 없다.
   끝나면 흐름 화면(hydFlows.deployed)이 목록 · 다음 할 일을 새로 읽고, 다 읽은 뒤에 창을 닫으며 그 말을 머리 아래에 남긴다.
   API: GET /api/process/definitions/{id}/versions · GET …/{id}/compare?from_version&to_version · POST …/{id}/deploy · POST …/{id}/rollback ·
        POST /api/flows/{id}/withdraw · GET /api/flows/deployments · GET /api/flows/deploy-compare
   화면 기준: process-gpt-vue3 ProcessDefinitionVersionManager(판본 목록 · 반영 버전 표시 · 반영 요청) · VersionComparison(바뀐 요소 목록). */
(function () {
  const $d = id => document.getElementById(id);
  const base = id => API.process + '/api/process/definitions/' + encodeURIComponent(id);
  const josa = (w, p) => window.hydWords.josa(w, p), quote = s => `「${s}」`;
  const D = { chosen: '', status: null, routes: null, ask: null, reason: {}, diff: null };
  const tag = (label, tone) => `<span class="tag"${tone ? ` data-tone="${tone}"` : ''}>${esc(label)}</span>`;
  const nameOf = (id, given) => window.hydFlows?.itemName?.(id) || hydDefinitions.name(id, given);
  // 경보 이름: 서버가 준 이름(경보별 운영 흐름 표 — 내 시스템의 경보 이름까지) → 화면 이름표
  const patName = p => ((D.routes || []).find(x => x.pattern === p) || {}).pattern_name || UI.patternName(p);
  const names = ps => ps.map(patName).join(' · ');

  $d('definitionDeployPanel').innerHTML = `<details class="fold" id="deployFold"><summary>판본 · 배포<span class="muted" id="deploySummary"></span></summary><div class="fold-body">
    <div id="deployMessage"></div><div id="deployVersions"></div><div id="deployDiff" aria-live="polite"></div><div id="deployHistory"></div></div></details>`;

  // ---------------------------------------------------------------- 읽기
  async function loadRoutes() {
    const r = await getJ(API.process + '/api/flows/deployments'); D.routes = r.routes;
    const body = r.routes.map(x => `<tr><th scope="row">${esc(x.pattern_name || patName(x.pattern))}</th><td>${esc(nameOf(x.definition, x.name))}${x.mine ? ` ${tag('내 흐름')}` : ''}</td><td class="num">${esc(x.version)}</td></tr>`).join('');
    const taken = r.flows.flatMap(f => (f.taken || []).map(t => [f, t]));
    $d('deployRoutes').innerHTML = (body ? `<div class="table-container"><table class="table"><thead><tr><th>경보</th><th>받는 흐름</th><th class="num">판본</th></tr></thead><tbody>${body}</tbody></table></div>`
      : UI.empty('경보로 시작하는 흐름이 없습니다', '경보로 시작하는 흐름을 배포하면 어느 경보를 어느 흐름이 받는지 여기에 보입니다.')) +
      (taken.length ? `<h3 class="flow-taken-h">배포했지만 지금은 받지 않는 흐름</h3><ul class="flow-issues">${taken.map(([f, t]) => `<li><b>${esc(nameOf(f.definition, f.name))}</b> ${esc(t.name)} 경보를 ${esc(quote(nameOf(t.by.definition, t.by.name)))}${josa(nameOf(t.by.definition, t.by.name), '이/가')} 받고 있습니다.</li>`).join('')}</ul>` : '');
    $d('deployRoutesNote').textContent = '경보가 나면 이 표의 흐름과 판본으로 처리 건이 열립니다.';
  }
  // 고른 흐름의 판본과 배포 기록. 등록한 판본이 없는 흐름(가져오기만 한 초안)이면 이 절을 숨긴다
  async function loadStatus() {
    const want = D.chosen, panel = $d('definitionDeployPanel');
    if (D.status && D.status.id !== want) { D.status = null; D.diff = null; }
    if (!want) { panel.hidden = true; return; }
    try {
      const got = await getJ(base(want) + '/versions'); if (want !== D.chosen) return;      // 읽는 사이 다른 흐름을 골랐다
      D.status = got; $d('deployMessage').innerHTML = ''; render();
    } catch (e) {
      if (want !== D.chosen) return;
      D.status = null; panel.hidden = e.status === 404;      // 404 = 아직 등록한 판본이 없다
      if (e.status !== 404) { $d('deploySummary').textContent = '읽지 못함'; $d('deployVersions').innerHTML = ''; $d('deployHistory').innerHTML = ''; $d('deployMessage').innerHTML = UI.errorBlock('판본을 읽지 못했습니다', e.message, { retry: true }); }
    }
    window.dispatchEvent(new Event('hyd:deploy-status'));      // 흐름 화면이 머리의 상태 알약과 다음 할 일을 이 상태로 맞춘다
  }
  async function refresh(id) { if (id) D.chosen = id; try { await loadRoutes(); } catch (e) { $d('deployRoutes').innerHTML = UI.errorBlock('경보별 운영 흐름을 읽지 못했습니다', e.message); } await loadStatus(); }

  // ---------------------------------------------------------------- 「판본 · 배포」 접기
  // 비교할 기준이 있는가: 서버가 정한 이 흐름의 비교 기준(versions 응답 compare_base = flow_deploy.compare_base)이 있을 때만, 기준 판본 자신은 빼고.
  // 화면이 기준 규칙(경보 흐름인가 · 처음부터 들어 있던 흐름인가)을 따로 셈하지 않는다
  const refComparable = (s, v) => !!s.compare_base && !(s.compare_base.definition === s.id && s.compare_base.version === v.version);
  // 배포했다가 경보에서 내린 흐름(지금 운영 판본이 없고 마지막 배포 기록이 「내림」): 어느 판본을 언제 내렸는가. 한 번도 배포하지 않은 흐름은 null
  const withdrawn = s => { const x = s && !s.deployed_version && s.history[0]; return x && x.action === 'withdraw' ? { version: String(x.previous_version), at: x.created_at } : null; };
  const ACTION = { seed: '처음 설치', deploy: '배포', rollback: '되돌리기', reset: '기준으로 되돌리기', withdraw: '경보에서 내림' };
  function render() {
    // 지금 운영 판본이 있을 때만 「되돌리기」다. 내린 흐름은 되돌아갈 앞 판본이 없으니 다시 [배포]한다
    const s = D.status, own = !s.class_flow, last = s.versions[s.versions.length - 1], back = s.deployed_version ? s.rollback_version : null;
    $d('definitionDeployPanel').hidden = false;
    $d('deploySummary').textContent = [`판본 ${s.versions.length}개`, s.deployed_version ? `운영 ${s.deployed_version}` : withdrawn(s) ? '경보에서 내림' : s.alert_entry ? '배포 전' : ''].filter(Boolean).join(' · ');
    const small = (label, attrs, variant = 'ghost') => `<button type="button" class="btn" data-variant="${variant}" data-size="sm" ${attrs}>${label}</button>`;
    $d('deployVersions').innerHTML = `<ul class="flow-vers">${[...s.versions].reverse().map(v => `<li><div class="flow-ver"><b>판본 <span class="num">${esc(v.version)}</span></b>${v.deployed ? tag('운영 중', 'ok') : !v.deployable ? tag('쓸 수 없음', 'danger') : ''}` +
        `<span class="muted">${v.registered_at ? '등록 ' + esc(UI.dateTime(v.registered_at)) : ''}</span><span class="flow-ver-acts">` +
        (s.deployed_version && !v.deployed ? small('운영 판본과 비교', `data-compare="${esc(v.version)}"`) : '') +
        (refComparable(s, v) ? small('기본 제공 흐름과 비교', `data-refcompare="${esc(v.version)}"`) : '') +
        (own && s.alert_entry && !v.deployed && v.deployable && v.version !== back ? small('배포', `data-deploy="${esc(v.version)}"`, 'outline') : '') +
        (own && back === v.version && v.deployable ? small('이 판본으로 되돌리기', `data-rollback="${esc(v.version)}"`, 'outline') : '') +
        `</span></div>${v.problem ? `<div class="alert" data-variant="destructive" role="alert">${UI.icon('circle-alert')}<h2>검사에 걸려 배포할 수 없습니다</h2><section>${esc(UI.plain(v.problem))}</section></div>` : ''}</li>`).join('')}</ul>` +
      (own && s.alert_entry && last ? '<p class="muted flow-vers-note">배포한 판본이 다음 경보부터 처리 건을 엽니다. 이미 열린 처리 건은 열릴 때의 흐름과 판본으로 끝납니다.</p>' : '');
    $d('deployDiff').innerHTML = D.diff || '';
    $d('deployHistory').innerHTML = s.history.length ? UI.fold(`배포 기록<span class="muted num">${s.history.length}건</span>`, `<div class="stream-log">${s.history.map(x => `<div class="line">${UI.icon(['deploy', 'seed'].includes(x.action) ? 'upload' : x.action === 'withdraw' ? 'arrow-down' : 'rotate-ccw')}<span class="line-text"><b>${esc(ACTION[x.action] || x.action)}${x.version ? ` — 판본 ${esc(x.version)}` : ''}</b>` +
        `<span class="line-sub">${esc([x.previous_version ? `전에는 판본 ${x.previous_version}` : '', UI.who(x.actor), x.reason].filter(Boolean).join(' · '))}</span></span><time class="line-time num">${esc(UI.dateTime(x.created_at))}</time></div>`).join('')}</div>`) : '';
  }
  const DIFF_TONE = { '추가': 'ok', '삭제': 'danger', '변경': 'warn' };
  // 바뀐 것: 셋으로 센 수 → 한 줄씩(변경은 전 · 후를 표로)
  function diffHtml(title, sub, d) {
    const n = d.counts;
    return `<section class="flow-diff"><h3>${esc(title)}</h3>${sub ? `<p class="muted">${esc(sub)}</p>` : ''}` + (d.same ? '<p>다른 점이 없습니다.</p>'
      : `<p class="flow-diff-sum">${['추가', '삭제', '변경'].filter(k => n[k]).map(k => tag(`${k} ${n[k]}`, DIFF_TONE[k])).join('')}</p><ul class="flow-diff-list">${d.changes.map(c => `<li><div class="flow-ver">${tag(c.change, DIFF_TONE[c.change])}<b>${esc(UI.plain(c.text))}</b></div>` +
        (c.change === '변경' && c.fields && c.fields.length ? `<div class="table-container"><table class="table"><thead><tr><th>항목</th><th>전</th><th>후</th></tr></thead><tbody>${c.fields.map(f => `<tr><th scope="row">${esc(UI.plain(f.label))}</th><td>${esc(UI.plain(f.before))}</td><td>${esc(UI.plain(f.after))}</td></tr>`).join('')}</tbody></table></div>` : '') + '</li>').join('')}</ul>`) + '</section>';
  }
  async function compare(button, run) {
    const end = hydLive.busy(button, '비교하는 중');
    try { D.diff = await run(); $d('deployDiff').innerHTML = D.diff; $d('deployDiff').scrollIntoView({ block: 'nearest' }); }
    catch (e) { $d('deployDiff').innerHTML = UI.errorBlock('비교하지 못했습니다', e.message); }
    finally { if (button.isConnected) end(false); }
  }
  $d('definitionDeployPanel').addEventListener('click', ev => {
    const t = q => ev.target.closest(q), s = D.status; let b;
    if (t('[data-retry]')) return loadStatus();
    if ((b = t('[data-deploy]'))) return ask('deploy', s.id, b.dataset.deploy);
    if ((b = t('[data-rollback]'))) return ask('rollback', s.id, b.dataset.rollback);
    if ((b = t('[data-compare]'))) { const v = b.dataset.compare, from = s.deployed_version;
      return compare(b, async () => diffHtml(`운영 판본 ${from}과 판본 ${v}`, `판본 ${from}에서 판본 ${v}${josa(v, '으로/로')} 가며 바뀐 것입니다.`, await getJ(base(s.id) + `/compare?from_version=${encodeURIComponent(from)}&to_version=${encodeURIComponent(v)}`))); }
    if ((b = t('[data-refcompare]'))) { const v = b.dataset.refcompare;
      return compare(b, async () => { const d = await getJ(API.process + `/api/flows/deploy-compare?definition=${encodeURIComponent(s.id)}&version=${encodeURIComponent(v)}`), r = d.reference;
        return diffHtml(`${quote(nameOf(r.definition, r.name))}과 판본 ${v}`, `${r.pattern ? `이 흐름이 없으면 ${patName(r.pattern)} 경보를 받는 흐름입니다. ` : ''}${quote(nameOf(r.definition, r.name))} 판본 ${r.version}에서 바뀐 것입니다.`, d); }); }
  });

  // ---------------------------------------------------------------- 배포 창(배포 · 되돌리기 · 경보에서 내리기)
  function dialog() {
    let dlg = $d('flowDeploy'); if (dlg) return dlg;
    dlg = document.createElement('dialog'); dlg.className = 'dialog'; dlg.id = 'flowDeploy'; dlg.setAttribute('aria-labelledby', 'flowDeployTitle');
    dlg.innerHTML = `<form method="dialog" novalidate><header><h2 id="flowDeployTitle"></h2></header><section id="flowDeployBody"></section>
      <footer><button type="button" class="btn" data-variant="outline" data-deploy-close>취소</button><button type="submit" class="btn" id="flowDeployDo"></button></footer></form>`;
    $d('view-flows').append(dlg);
    let down = false;
    dlg.addEventListener('pointerdown', e => { down = e.target === dlg; });
    dlg.addEventListener('click', e => { if ((e.target === dlg && down) || e.target.closest('[data-deploy-close]')) dlg.close(); });
    dlg.addEventListener('input', e => { if (e.target.id === 'deployReason' && D.ask) D.reason[D.ask.key] = e.target.value; });
    dlg.querySelector('form').addEventListener('submit', e => { e.preventDefault(); send(); });
    return dlg;
  }
  const TEXT = {
    deploy: { title: v => `판본 ${v} 배포`, go: '배포', why: '왜 배포하나요?', done: v => `판본 ${v}${josa(v, '을/를')} 배포했습니다`, fail: '배포하지 못했습니다' },
    rollback: { title: v => `판본 ${v}${josa(v, '으로/로')} 되돌리기`, go: '되돌리기', why: '왜 되돌리나요?', done: v => `판본 ${v}${josa(v, '으로/로')} 되돌렸습니다`, fail: '되돌리지 못했습니다' },
    withdraw: { title: () => '경보에서 내리기', go: '내리기', why: '왜 내리나요?', done: () => '경보에서 내렸습니다', fail: '경보에서 내리지 못했습니다' },
  };
  // 무엇이 달라지는가: 이 판본이 받을 경보마다 지금 누가 받는지(경보별 운영 흐름 표)를 말한다
  function effects(mode, id, version, patterns) {
    if (mode === 'withdraw') return [`${names(patterns)} 경보를 더는 받지 않습니다. 내리면 원래 받던 흐름이 다시 받습니다.`, '등록한 판본과 이미 열린 처리 건은 그대로입니다.'];
    const by = new Map(); patterns.forEach(p => { const r = (D.routes || []).find(x => x.pattern === p), k = r ? r.definition : ''; if (!by.has(k)) by.set(k, { r, ps: [] }); by.get(k).ps.push(p); });
    const lines = [...by.values()].map(({ r, ps }) => { const who = r && nameOf(r.definition, r.name);
      return !r ? `${names(ps)} 경보가 나면 이 흐름으로 처리 건이 열립니다.` : r.definition === id ? `지금 판본 ${r.version}${josa(String(r.version), '이/가')} 받는 ${names(ps)} 경보를 판본 ${version}${josa(version, '이/가')} 받습니다.` : `지금 ${quote(who)}${josa(who, '이/가')} 받는 ${names(ps)} 경보를 이 흐름이 받습니다.`; });
    return [...lines, '이미 열린 처리 건은 열릴 때의 흐름과 판본으로 끝납니다.'];
  }
  // mode: deploy · rollback · withdraw. 사유는 배포 기록에 남는 값이라 지어 넣지 않고 매번 새로 묻는다. 창을 닫았다 같은 것을 다시 열면 적던 사유만 남아 있다
  async function ask(mode, id, version) {
    const dlg = dialog(), T = TEXT[mode], key = [mode, id, version].join('|'); D.ask = { mode, id, version, key };
    $d('flowDeployTitle').textContent = T.title(version); $d('flowDeployDo').textContent = T.go; $d('flowDeployDo').disabled = true;
    $d('flowDeployBody').innerHTML = `<div id="deployEffects">${UI.loading('', 'compact')}</div>` +
      UI.field({ label: T.why, required: true, input: `<textarea id="deployReason" rows="2" maxlength="500">${esc(D.reason[key] || '')}</textarea>`, hint: '배포 기록에 남습니다.' }) + '<div id="deployError" aria-live="polite"></div>';
    if (!dlg.open) dlg.showModal(); $d('deployReason').focus();
    try {
      await loadRoutes(); const def = await getJ(base(id) + '?version=' + encodeURIComponent(version)); if (!D.ask || D.ask.key !== key) return;
      const st = D.status && D.status.id === id ? D.status : null, all = Object.keys((def.alertPolicy || {}).patterns || {}), mine = mode === 'withdraw' ? all.filter(p => D.routes.some(r => r.pattern === p && r.definition === id)) : all;
      D.ask.patterns = mine; $d('deployEffects').innerHTML = effects(mode, id, version, mine.length ? mine : (st && st.alert_patterns) || []).map(x => `<p>${esc(x)}</p>`).join('');
      $d('flowDeployDo').disabled = false;
    } catch (e) { $d('deployEffects').innerHTML = UI.errorBlock('이 판본을 읽지 못했습니다', e.message); }
  }
  async function send() {
    const A = D.ask, T = TEXT[A.mode], area = $d('deployReason'), reason = area.value.trim(), err = $d('deployError'), by = window.hydInbox?.me?.()?.id;
    const field = area.closest('.field'); field.removeAttribute('data-invalid'); field.querySelector('.field-error')?.remove(); err.innerHTML = '';
    if (!reason) { field.setAttribute('data-invalid', ''); field.insertAdjacentHTML('beforeend', '<p class="field-error" role="alert">사유를 적으세요.</p>'); area.focus(); return; }
    if (!by) { err.innerHTML = UI.errorBlock(T.fail, '담당자 정보를 읽지 못했습니다. 화면을 새로 고친 뒤 다시 해 주세요.'); return; }
    const end = hydLive.busy($d('flowDeployDo'), T.go + ' 중');
    try {
      const out = A.mode === 'withdraw' ? await postJ(`${API.process}/api/flows/${encodeURIComponent(A.id)}/withdraw`, { by, reason })
        : await postJ(base(A.id) + '/' + A.mode, A.mode === 'deploy' ? { by, reason, version: A.version } : { by, reason });
      delete D.reason[A.key]; D.diff = null;
      const body = A.mode === 'withdraw' ? out.message : `다음 ${names(A.patterns)} 경보부터 이 판본으로 처리 건이 열립니다. 이미 열린 처리 건은 열릴 때의 흐름과 판본으로 끝납니다.`;
      // 새 상태를 다 읽을 때까지 창은 「배포 중 · n초」인 채로 둔다 — 먼저 닫고 알리면 「배포했습니다」 아래에 「아직 배포하지 않았습니다」와 [배포]가 읽는 동안 함께 보여, 한 번 더 누르게 된다(2026-12-26)
      await window.hydFlows.deployed(A.id, T.done(A.version), body, refresh);
      if (D.ask === A) { D.ask = null; $d('flowDeploy').close(); }
    } catch (e) { err.innerHTML = UI.errorBlock(T.fail, e.message); }
    finally { end(false); }
  }

  // ask(배포 · 되돌리기 · 내리기, 정의, 판본): 창을 연다. status(): 고른 흐름의 판본 · 배포 상태. withdrawn(): 고른 흐름을 경보에서 내렸으면 { version, at }. select(정의): 흐름 화면이 고른 흐름. reload(정의): 등록 · 지우기 뒤 새로 읽는다
  window.hydDefinitionDeploy = { refComparable, effects, ask, status: () => (D.status && D.status.id === D.chosen ? D.status : null), withdrawn: () => (D.status && D.status.id === D.chosen ? withdrawn(D.status) : null),
    select: id => { D.chosen = id || ''; return D.routes ? loadStatus() : refresh(); }, reload: id => refresh(id) };
  hydTabs.onShow(name => { if (name === 'flows') refresh(); });
})();
