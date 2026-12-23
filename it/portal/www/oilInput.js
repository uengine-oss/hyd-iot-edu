/* B7 오일 분석 결과 입력 — window.hydOilInput.mount(el). 주소 #/oil
   작동유에는 실시간 센서가 없다. 정기 오일 분석 결과(설비 · 분석 항목 · 측정값 · 기준 이탈 여부 · 메모)를 사람이 넣으면 서버가
   센서 경보와 같은 모양의 경보(OIL_ANALYSIS, 출처 = 사람 입력, 입력자 = 이 PC의 담당자)를 만들어 같은 경보 경로로 보낸다. 기준 안이면 경보 없음 + 사유.
   어느 흐름이 여는지는 경보 정책(배포된 흐름)이 정한다 — 배포 흐름이 없으면 사람 검토(경보 분류).
   기준 이탈인지는 사람이 고른다. 항목을 고르면 그 항목의 기준(서버가 준 criterion — 지식의 감시 기준)이 고르는 자리에 보이고, 측정값과 고른 것이 어긋나 보이면 그 자리에서 말하고 보내기 전에 한 번 묻는다.
   서버: process GET /api/human-alerts/form · POST /api/human-alerts (it/process/procsvc/human_alert.py). */
(function () {
  const O = { el: null, form: null, err: '', sending: false, last: null,
              draft: { asset: '', item: '', value: '', out: null, memo: '' } };      // 설비 · 항목은 사람이 고른다(미리 골라 두면 고르지 않은 설비로 경보가 열린다)
  const api = p => API.process + p;

  function meNow() { return (window.hydInbox && window.hydInbox.me && window.hydInbox.me()) || null; }

  window.addEventListener('hyd:me', () => { if (O.el && O.el.isConnected) render(); });
  async function mount(el) {
    O.el = el; render();
    try { O.form = await getJ(api('/api/human-alerts/form')); O.err = ''; }
    catch (e) { O.err = e.message; }
    render();
  }
  function show() { render(); }
  // 입력 칸을 못 읽었으면 셸이 메뉴를 다시 열 때 새로 읽는다(새로 고침 전까지 굳지 않게) — 오류 자리의 [다시 시도]도 같은 길
  const failed = () => !O.form && !!O.err;
  const pattern = () => O.form && O.form.patterns.find(p => p.code === 'OIL_ANALYSIS');
  const itemOf = d => { const p = pattern(); return (p && p.items.find(i => i.key === d.item)) || null; };
  // 측정값과 사람이 고른 것이 어긋나 보이는가 — 어긋나면 까닭 한 문장, 아니면 빈 글. 측정값 하나로 말할 수 있는 것만 말한다:
  // 넘으면 이탈(above)은 값으로 곧바로 갈린다. 오른 폭(rise)은 지난 값을 몰라, 「그만큼 오를 수 없는 값」과 「지난 값에 따라 이탈일 수 있는 값」만 가른다
  function doubt(d) {
    const i = itemOf(d), c = i && i.criterion, v = Number(d.value);
    if (!c || d.out === null || d.value === '' || !Number.isFinite(v)) return '';
    const num = x => `${x.toLocaleString('ko-KR', { maximumFractionDigits: 3 })} ${i.unit}`;
    if (c.above != null && (v > c.above) !== d.out) return `측정값 ${num(v)}${v > c.above ? `은 기준 ${num(c.above)}을 넘는데 「아니요 (기준 안)」을` : `은 기준 ${num(c.above)}을 넘지 않는데 「예 (기준 이탈)」를`} 골랐습니다.`;
    if (c.rise != null && d.out && v < c.rise) return `측정값이 ${num(v)}라서 ${num(c.rise)} 이상 올랐을 수 없는데 「예 (기준 이탈)」를 골랐습니다.`;
    if (c.rise != null && !d.out && v >= c.rise) return `측정값이 ${num(v)}입니다. 지난 분석이 ${num(v - c.rise)} 이하였다면 기준 이탈인데 「아니요 (기준 안)」을 골랐습니다.`;
    return '';
  }

  async function send() {
    const p = pattern(), d = O.draft, m = meNow();
    if (!p || O.sending) return;
    if (!d.asset) { O.err = '설비를 고르세요'; render(); return; }
    if (!d.item) { O.err = '분석 항목을 고르세요'; render(); return; }
    if (d.out === null) { O.err = '기준 이탈 여부를 고르세요'; render(); return; }
    // 입력자는 늘 이 PC의 담당자다. 못 읽었으면 다른 이름으로 대신하지 않고 막는다(자유 글 칸 없음)
    if (!m) { O.err = '담당자 정보를 읽지 못해 보낼 수 없습니다. 화면을 새로 고친 뒤 다시 해 주세요.'; render(); return; }
    const odd = doubt(d);
    if (odd && !await UI.confirm({ title: '이대로 보낼까요?', body: `${odd} 고른 대로 보내면 ${d.out ? '경보를 만들고 처리 건을 엽니다' : '경보를 만들지 않습니다'}.`, ok: '이대로 보내기' })) return;
    O.sending = true; O.since = new Date().toISOString(); O.err = ''; render();
    try {
      O.last = await postJ(api('/api/human-alerts'), {
        pattern: p.code, asset: d.asset, item: d.item, out_of_spec: d.out, memo: d.memo,
        value: d.value === '' ? null : itemOf(d).grade ? d.value.trim() : Number(d.value), by: m.id });      // 입력자는 담당자 id 만 보낸다 — 이름은 서버가 사용자 표에서 읽는다(human_alert.py entered_by)
      if (O.last.raised) { d.memo = ''; d.value = ''; d.out = null; }
    } catch (e) { O.err = e.message; }
    finally { O.sending = false; render(); }
  }

  // 결과(결론 먼저 — 폼 바로 아래, 보낸 뒤에만 나타난다): 경보를 만들었는가(알약) → 서버가 준 까닭 → 어느 흐름이 여는가 → 아래 고정 줄의 「처리 건에서 보기」
  function resultHtml() {
    const r = O.last;
    // 보내는 동안: 앞 결과를 그대로 두지 않고 지금 서버가 하는 일을 말한다(누른 단추가 「보내는 중」으로만 바뀌면 무엇을 기다리는지 모른다)
    if (O.sending) return `<div class="oil-result" data-oil-sending>${hydLive.waitHtml(`분석 결과를 보내는 중 · ${O.draft.out ? '「기준 이탈」이라 경보를 만듭니다' : '「기준 안」이라 경보를 만들지 않습니다'}`, { since: O.since, hint: O.draft.out ? '경보를 맡을 흐름을 찾아 처리 건을 엽니다.' : '' })}</div>`;
    if (!r) return '';
    if (!r.raised) return UI.card({ cls: 'oil-result', attrs: 'role="status"', title: '보낸 결과', chips: UI.chipText('경보를 만들지 않았습니다'), body: `<p>${esc(r.reason)}</p>` });
    const target = r.definition || {};
    return UI.card({ cls: 'oil-result', attrs: 'role="status"', title: '보낸 결과', chips: UI.chipText('경보를 만들었습니다', 'warning'),
      body: `<p>${esc(r.reason)}</p><dl class="kv"><dt>맡은 흐름</dt><dd>${esc(target.name || '이름 기록 없음')}${target.version ? ` <span class="muted">판본 ${esc(target.version)}</span>` : ''}<br><span class="muted">${esc(r.route_text)}</span></dd></dl>`,
      foot: r.instance ? UI.goLink('instances', '처리 건에서 보기', `data-open-inst="${esc(r.instance)}"`) : '' });
  }

  function render() {
    if (!O.el) return;
    const p = pattern(), d = O.draft, m = meNow();
    if (!O.form) {
      O.el.innerHTML = O.err ? UI.errorBlock('입력 칸을 읽지 못했습니다', O.err, { retry: true }) : '<div class="skeleton oil-form" style="height:360px"></div>';
      O.el.querySelector('[data-retry]')?.addEventListener('click', () => mount(O.el));
      return;
    }
    if (!p) { O.el.innerHTML = UI.empty('오일 분석 입력 칸이 서버에 없습니다', '포털과 흐름 엔진의 판본이 다릅니다. 시스템을 껐다 다시 켜세요.'); return; }
    const opt = (v, t, sel) => `<option value="${esc(v)}" ${v === sel ? 'selected' : ''}>${esc(t)}</option>`;
    const item = itemOf(d) || {}, unit = item.unit || '', rule = item.criterion;
    // 폼 한 칸(디자인기준 5-2 의 조건 칸 하나 — 주 단추는 칸 맨 아래 칸 폭 가득) → 그 아래에 보낸 결과. 꺼진 단추의 까닭과 오류는 단추 위에 글로
    const why = !m ? '담당자 정보를 읽지 못해 보낼 수 없습니다. 화면을 새로 고친 뒤 다시 해 주세요.' : O.err;
    O.el.innerHTML = `<form class="oil-form" aria-label="분석 결과"><div class="io-fields">
        ${UI.field({ label: '설비', required: true, input: `<select id="oilAsset"><option value="">설비 선택</option>${O.form.assets.map(a => opt(a, a, d.asset)).join('')}</select>` })}
        ${UI.field({ label: '분석 항목', required: true, input: `<select id="oilItem"><option value="">항목 선택</option>${p.items.map(i => opt(i.key, i.text, d.item)).join('')}</select>` })}
        ${UI.field({ label: `측정값${unit ? ' (' + unit + ')' : ''} (선택)`, input: item.grade ? `<input id="oilValue" type="text" maxlength="12" placeholder="예: ${esc(item.grade)}" value="${esc(d.value)}">` : `<input id="oilValue" type="number" step="any" value="${esc(d.value)}">` })}
        <div role="radiogroup" class="field" aria-labelledby="oilOutLabel"><label id="oilOutLabel">기준 이탈 여부 <span aria-hidden="true">*</span></label><div class="oil-choice">
            <label><input type="radio" class="input" name="oilOut" value="1" ${d.out === true ? 'checked' : ''}>예 (기준 이탈)</label>
            <label><input type="radio" class="input" name="oilOut" value="0" ${d.out === false ? 'checked' : ''}>아니요 (기준 안)</label></div>
          ${rule ? `<p id="oilRule">${esc(rule.text)}입니다.${rule.note ? ' ' + esc(rule.note) : ''}</p>` : ''}<p class="oil-odd" id="oilOdd" role="status"></p></div>
        ${UI.field({ label: '메모 (선택)', input: `<textarea id="oilMemo" rows="3" maxlength="2000">${esc(d.memo)}</textarea>` })}</div>
      ${why ? `<div class="alert oil-why" data-variant="destructive" role="alert">${UI.icon('circle-alert')}<h2>보내지 못했습니다</h2><section>${esc(why)}</section></div>` : ''}
      <footer class="form-foot"><button type="button" class="btn" id="oilSend" ${O.sending || !m ? 'disabled' : ''}>${UI.icon('send')}${O.sending ? '보내는 중' : '입력 보내기'}</button></footer>
      <p class="muted oil-by">입력자는 이 PC의 담당자로 기록됩니다. 로그인으로 본인 확인을 하지는 않습니다.</p></form>${resultHtml()}`;
    wire();
  }
  function wire() {
    const q = s => O.el.querySelector(s), d = O.draft, odd = () => { const text = doubt(d), box = q('#oilOdd'); if (box.textContent !== text) box.textContent = text; };
    q('#oilAsset')?.addEventListener('change', e => { d.asset = e.target.value; });
    // 항목을 바꾸면 앞 항목의 측정값과 고른 것은 비운다 — 단위와 기준이 다른 값이다
    q('#oilItem')?.addEventListener('change', e => { d.item = e.target.value; d.value = ''; d.out = null; render(); q('#oilItem').focus(); });
    q('#oilValue')?.addEventListener('input', e => { d.value = e.target.value; odd(); });
    q('#oilMemo')?.addEventListener('input', e => { d.memo = e.target.value; });
    O.el.querySelectorAll('input[name="oilOut"]').forEach(r => r.addEventListener('change', e => { d.out = e.target.value === '1'; odd(); }));
    odd();
    q('#oilSend')?.addEventListener('click', send);
  }

  window.hydOilInput = { mount, show, failed };
})();
