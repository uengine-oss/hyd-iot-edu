/* 데이터 원천(#/fabric) — 업무 DB(Supabase ent)와 시계열 DB(TimescaleDB)를 읽기만 해서 AI가 쓰는 값이 어느 원천 · 표 · 열에서 오는지 본다.
   window.hydFabric.mount(el). 보기 탭 셋(디자인 기준 4-6): 원천과 표(목록 + 상세 — 처음 보이는 보기) · 두 DB 묶어 보기(왼쪽 조건 · 오른쪽 결과) · 지식 지도 ↔ 표 · 열.
   원천과 연결의 지금 상태는 그 탭 안의 한 줄로 말한다(같은 숫자를 카드 · 탭 · 표에 겹쳐 두지 않는다). 색은 상태에만 쓴다 — 어느 원천인지는 글로 쓰고, 알약은 문제가 있는 상태에만 붙인다.
   쿼리(SQL)와 연결 정보는 접기 안에 있다. 화면 제목과 한 문장은 index.html 에, 배치는 knowledge.css 에 있다.
   API: process /api/fabric/* (procsvc/fabric_api.py) — 에이전트의 MCP 도구 hyd-dmn fabric_query 와 같은 함수다. 쓰기 버튼 없음. */
(function () {
  const S = { el: null, tab: 'sources', sources: null, links: null, queries: [], errors: {}, result: null, resultError: '', busy: false,
              picked: null, sample: {}, asset: '', query: 'asset' };      // 설비는 서버가 준 목록의 첫 설비로 고른다(joinTab) — 화면에 설비 코드를 적어 두지 않는다
  const KLASS = { Asset: '설비', Sensor: '센서', Actuator: '구동기 설정값', InputData: '입력 데이터', Part: '부품', Supplier: '공급사' };      // 지식 지도의 항목 종류 이름
  const STATE = { OK: ['연결됨', 'success'], MISSING: ['원천에 없음', 'danger'], SOURCE_DOWN: ['원천 연결 실패', 'danger'],
    UNBOUND: ['표와 열이 정해지지 않음', 'warning'], DERIVED: ['계산하는 값', 'neutral'], OUTSIDE: ['DB에 없는 값', 'neutral'], UNREGISTERED: ['등록 안 된 원천', 'danger'],
    NOT_ONE_ROW: ['설비마다 한 행이 아님', 'warning'], NO_DATA: ['기록 없음', 'warning'], TYPE_CHANGED: ['형식 바뀜', 'danger'], COMMENT_CHANGED: ['뜻 바뀜', 'warning'],
    NO_ASSET_KEY: ['설비 식별 열 없음', 'warning'], NOT_IN_VIEW: ['묶어 보기 밖의 원천', 'neutral'] };
  // 상태: 연결됨은 글로, 문제가 있는 상태만 칩으로(한 화면에 색 있는 칩이 줄줄이 서지 않게)
  const chip = (state) => { const [l, t] = STATE[state] || [state || '–', 'neutral']; return state === 'OK' ? esc(l) : UI.chipText(l, t); };
  const srcName = (id, label) => esc(label || id);
  const group = (label, body) => body ? `<h3>${label}</h3>${body}` : '';
  const table = (head, rows) => `<div class="table-container"><table class="table"><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table></div>`;
  const srcLabel = id => ((S.sources || []).find(s => s.id === id) || {}).label || id;   // 원천 이름은 서버(fabric.SOURCES) 한 곳
  // DB에서 읽은 시각(2026-12-23T02:00:00+00:00)은 다른 화면과 같은 꼴의 이 PC 시각으로 보인다 — 그 밖의 글은 원천에 적힌 그대로
  const plain = v => typeof v === 'number' ? window.hydWords.num(v) : typeof v === 'string' && /^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(v) ? UI.dateTime(v) : v;
  const val = (v, unit) => v == null ? '<span class="muted">값 없음</span>' : `<b>${esc(plain(v))}</b>${unit ? (/^[가-힣]/.test(unit) ? '' : ' ') + esc(unit) : ''}`;
  /* 표의 우리말 이름: 업무 DB의 표 설명은 「설비 대장 — 설비 코드 · 이름 · 놓인 라인」 꼴이다. 줄표 앞이 이름이고, 줄표가 없으면 설명만 있는 것이다. 이름이 없는 표(옛 설비 DB)는 원래 이름으로 부른다 */
  const named = text => { const [head, ...rest] = String(text || '').split(' — '); return rest.length ? { name: head, about: rest.join(' — ') } : { name: '', about: head }; };
  const tableName = (sid, table) => { const s = (S.sources || []).find(x => x.id === sid), t = s && s.ok && s.tables.find(x => x.name === table); return t ? named(t.comment).name : ''; };
  // 「ent.assets.name」 → 그 표의 우리말 이름
  const nameAt = (sid, from) => tableName(sid, String(from || '').replace(/"/g, '').split('.')[1]);
  const code = (t) => t ? `<code class="inline">${esc(t)}</code>` : '';
  const when = (t) => t ? esc(UI.dateTime ? UI.dateTime(t) : t) : '';

  const cell = v => String(v).length > 20 ? esc(v) : `<span class="nowrap">${esc(v)}</span>`;      // 날짜 · 번호가 줄표에서 두 줄로 갈라지지 않게
  // meaning: 열의 원래 이름 → 뜻(표의 열 설명, 「짧은 이름 — 설명」). 있으면 원래 이름 밑에 줄표 앞의 이름만 적는다 — 설명까지는 그 위의 열 목록이 보인다
  function rowsTable(columns, rows, max = 10, meaning = {}) {
    if (!rows || !rows.length) return '<p class="muted">이 표에는 아직 행이 없습니다.</p>';
    const body = rows.slice(0, max).map(r => `<tr>${r.map(v => `<td>${v == null ? '<span class="muted">–</span>' : cell(typeof v === 'object' ? JSON.stringify(v) : plain(v))}</td>`).join('')}</tr>`).join('');
    return table(columns.map(c => `<th><span class="mono">${esc(c)}</span>${meaning[c] ? `<small>${esc(String(meaning[c]).split(' — ')[0])}</small>` : ''}</th>`).join(''), body) + (rows.length > max ? `<p class="muted">${rows.length}행 중 ${max}행을 보입니다.</p>` : '');
  }

  /* ---------- 지금 상태: 그 탭 안의 한 줄 ---------- */
  // 원천과 표: 원천 몇 개가 연결됐는지. 연결되지 않았거나 읽기 전용이 아닌 원천만 이름과 까닭을 적는다
  const line = (text, tone) => `<p class="fab-line"${tone ? ` data-tone="${tone}"` : ''}>${esc(text)}</p>`;
  function sourcesLine() {
    const bad = S.sources.filter(x => !x.ok), rw = S.sources.filter(x => x.ok && !x.read_only), n = S.sources.length;
    const names = S.sources.map(x => x.label).join(' · ');      // 원천의 수만 적으면 목록의 첫 원천(표가 많아 한 화면을 채운다)만 보여 「3개인데 하나뿐」으로 읽혔다 — 수 옆에 그 이름을 적는다(아래 목록의 묶음 머리와 같은 이름)
    if (!n) return line('등록된 원천이 없습니다. 흐름 엔진의 원천 설정을 확인하세요.', 'warn');
    if (bad.length) return line(`원천 ${n}개(${names}) 가운데 ${bad.length}개에 연결하지 못했습니다. ${bad.map(x => `${x.label}: ${x.reason}`).join(' · ')}`, 'danger');
    if (rw.length) return line(`원천 ${n}개(${names})가 연결돼 있습니다. 읽기 전용이 아닌 원천: ${rw.map(x => x.label).join(', ')}`, 'warn');
    return line(`원천 ${n}개(${names})가 모두 연결돼 있고 읽기 전용입니다.`);
  }
  // 지식 지도 ↔ 표 · 열: 항목 종류가 원천의 열과 연결됐는가, 입력 데이터 가운데 표 · 열을 정하지 않은 것이 몇 개인가(「다 좋다」로 읽히지 않게)
  function linksLine() {
    const L = S.links, cls = L.classes, ok = cls.filter(c => c.state === 'OK').length, unbound = L.inputs.filter(i => i.state === 'UNBOUND').length;
    if (!L.graph.ok) return line(L.graph.reason, 'danger');
    return line(`지식 지도의 항목 종류 ${cls.length}개${ok === cls.length ? '가 모두' : ` 가운데 ${ok}개가`} 원천의 열과 연결됩니다.` + (unbound ? ` 입력 데이터 ${unbound}개는 표와 열이 아직 정해지지 않았습니다.` : ''), unbound || ok < cls.length ? 'warn' : '');
  }

  /* ---------- 탭 1: 두 DB 묶어 보기 ---------- */
  function assetCodes() {
    const a = S.links && S.links.classes.find(c => c.klass === 'Asset' && c.source === 'hyd-enterprise');
    return a ? [...(a.matched || []), ...(a.unmatched || [])].map(m => m.key) : [];
  }
  const ASSET_QUERY = '설비 하나의 값을 두 DB에서 모으기';
  // 왼쪽에 조건, 오른쪽에 결과(디자인 기준 5-2)
  function joinTab() {
    const opts = [['asset', ASSET_QUERY], ...S.queries.map(q => [q.id, q.title])];
    const q = S.queries.find(x => x.id === S.query);
    // 설비는 고르기 칸이다(지식 지도에 이어진 업무 DB 의 설비 코드). 목록을 못 읽었으면 적는 칸으로 둔다
    const codes = assetCodes();
    if (codes.length && !codes.includes(S.asset)) S.asset = codes[0];
    const assetInput = codes.length ? `<select id="fabAsset">${codes.map(c => `<option${c === S.asset ? ' selected' : ''}>${esc(c)}</option>`).join('')}</select>`
      : `<input id="fabAsset" value="${esc(S.asset)}">`;
    const form = `<form class="panel io-in" aria-label="조건" onsubmit="return false"><div class="panel-head"><div><h2>조건</h2></div></div><div class="panel-sec"><div class="io-fields">` +
      UI.field({ label: '설비', input: assetInput }) +
      UI.field({ label: '질문', input: `<select id="fabQuery">${opts.map(([k, l]) => `<option value="${esc(k)}"${k === S.query ? ' selected' : ''}>${esc(l)}</option>`).join('')}</select>`,
                 error: S.errors.queries ? `질문 목록을 읽지 못했습니다. ${S.errors.queries}` : '',
                 hint: q ? q.question : '업무 DB와 시계열 DB에서 이 설비의 값을 모아, 어느 표의 어느 열에서 왔는지 함께 보입니다.' }) + `</div>` +
      `<footer class="form-foot"><button type="button" class="btn" id="fabRun"${S.busy ? ' disabled aria-busy="true"' : ''}>${UI.icon('database')}${S.busy ? '읽는 중' : '묶어 보기'}</button></footer></div></form>`;
    return `<div class="io">${form}<div class="io-out fab-out" id="fabResult">${result()}</div></div>`;
  }
  // 결과의 차례: 무엇을 물었나(결론 한 문장) → 읽은 값 표 → 접기(실행한 조회문과 받은 행)
  function result() {
    if (S.resultError) return UI.errorBlock('조회하지 못했습니다', S.resultError);
    const r = S.result;
    if (!r) return UI.empty({ title: '아직 묶어 본 결과가 없습니다', sub: '조건에서 설비와 질문을 고르고 [묶어 보기]를 누르세요. 두 DB에서 읽은 값과, 그 값이 있던 표와 열이 나옵니다.' });
    const down = Object.entries(r.sources || {}).filter(([, s]) => !s.ok);
    const warn = down.length ? `<div class="alert" data-variant="destructive" role="alert">${UI.icon('circle-alert')}<h2>일부 원천을 읽지 못했습니다</h2><section>${down.map(([id, s]) => `${esc(srcLabel(id))}: ${esc(s.reason)}`).join(' · ')}</section></div>` : '';
    const notes = (r.notes || []).map(n => `<p class="muted">${esc(n)}</p>`).join('');
    const answer = r.query === 'asset' ? assetAnswer(r) : table('<th>항목</th><th>값</th><th>원천</th><th>위치</th>',
      r.answer.map(a => `<tr><td>${esc(a.label)}</td><td>${a.value == null ? chip(a.state) + `<small>${esc(a.reason || '')}</small>` : val(a.value, a.unit)}</td>` +
        `<td>${srcName(a.source, a.source_label)}</td><td>${from(a.source, partTable(r, a), { where: a.where, at: a.at ? when(a.at) : '' })}</td></tr>`).join(''));
    const parts = r.parts.map(p => group(`${srcName(p.source, p.source_label)} · ${esc(p.purpose)}`,
      (p.ok ? `<pre class="code">${esc(p.statement)}</pre>${Object.keys(p.params || {}).length ? `<p class="muted">조회 조건: ${Object.entries(p.params).map(([k, v]) => `${esc(window.hydWords.fieldName(k))} ${esc(v !== null && typeof v === 'object' ? JSON.stringify(v) : v)}`).join(' · ')}</p>` : ''}` +
              rowsTable(p.columns, p.rows) + (p.at_row_limit ? '<p class="muted">행이 많아 일부만 보입니다.</p>' : '')
            : `<p class="muted" data-tone="danger">${esc(p.reason)}</p><pre class="code">${esc(p.statement)}</pre>`))).join('');
    const used = [...new Set(r.parts.map(p => p.source))].map(id => srcLabel(id)).join(' · ');
    // 결론 한 줄: 값을 몇 개 읽었고 그 가운데 AI 판단의 입력으로 쓰이는 것이 몇 개인지(설비 하나 묶어 보기), 또는 물은 항목 가운데 값이 있는 것이 몇 개인지
    const got = r.answer.filter(a => a.value != null), inputs = r.answer.filter(a => a.inputs && a.inputs.length || a.klass === 'InputData');
    const main = r.query === 'asset' ? `${r.asset}의 값 ${got.length}개를 두 원천에서 읽었습니다${inputs.length ? `. 그 가운데 ${inputs.length}개를 AI가 판단에 씁니다` : ''}`
      : got.length === r.answer.length ? `물은 항목 ${r.answer.length}개의 값을 모두 읽었습니다` : `물은 항목 ${r.answer.length}개 가운데 ${got.length}개만 값이 있습니다`;
    return `<section class="panel"><div class="panel-head"><div><div class="result-label">${esc(r.query === 'asset' ? ASSET_QUERY : r.question || r.title)}</div><h2>${esc(main)}</h2>` +
      `<p>${esc(r.asset)} · ${when(r.at)} · 읽은 원천 ${esc(used)}${r.partial ? ' · 일부만 읽었습니다' : ''}</p></div></div>` +
      `<div class="panel-sec fab-answer">${warn}${notes}${answer}</div><div class="panel-sec">${UI.fold(`실행한 조회<span class="muted num">${r.parts.length}</span>`, `<p class="muted">조회마다 ${r.row_limit}행까지, 5초 안에 읽습니다(읽기 전용).</p>` + parts)}</div></section>`;
  }
  // 위치 한 칸: 표 · 열의 원래 이름, 그 밑에 표의 우리말 이름과 언제 잰 값인지. 스키마와 행을 고른 조건은 말풍선에(조회문은 「실행한 조회」에 있다)
  const from = (sid, path, { where = '', at = '' } = {}) => { const under = [nameAt(sid, path), at].filter(Boolean).map(t => `<span class="nowrap">${esc(t)}</span>`).join(' · '), parts = String(path || '').split('.'), short = parts.slice(-2).join('.');
    return (path ? `<code class="inline" title="${esc([path, where].filter(Boolean).join(' · '))}">${esc(short).replace(/\./g, '.<wbr>')}</code>` : '') + (under ? `<small>${under}</small>` : ''); };
  function partTable(r, a) {
    const p = r.parts.find(x => x.id === a.part);
    const m = p && /from\s+([\w."]+)/i.exec(p.statement);
    return m ? m[1].replace(/"/g, '') + (a.column ? '.' + a.column : '') : a.column || '';
  }
  // 설비 하나 묶어 보기: 원천마다 지식 지도의 항목에 이어진 값이 먼저(AI 판단에 쓰는 것이 맨 위), 지식 지도에 없는 태그는 접어 둔다(판단에 쓰이지 않는 값이 위를 덮지 않게)
  function assetAnswer(r) {
    const groups = [['hyd-enterprise', '업무 DB'], ['hyd-legacy', '옛 설비 DB'], ['hyd-timeseries', '시계열 DB']];
    const row = v => `<tr><td>${esc(KLASS[v.klass] || '없음')}</td><td>${v.klass ? esc(v.label) : ''}${v.klass !== 'InputData' ? ` ${code(v.field)}` : ''}` +
      `${v.inputs && v.inputs.length ? `<small>${v.inputs.every(n => n === v.label) ? 'AI 판단에 씀' : `AI 판단에 쓰는 이름: ${esc(v.inputs.join(', '))}`}</small>` : ''}</td>` +
      `<td>${v.value == null ? chip(v.state) + `<small>${esc(v.reason || '')}</small>` : val(v.value, v.unit)}${v.anchor ? `<small>저장값 ${when(v.anchor)}</small>` : ''}</td>` +
      `<td>${from(v.source, v.from, { where: v.where, at: v.age_s != null ? v.age_s + '초 전' : '' })}</td></tr>`;
    const head = '<th>지식 지도의 항목</th><th>이름</th><th>값</th><th>위치</th>', values = rows => table(head, rows).replace('class="table"', 'class="table fab-values"');      // 원천마다 표가 따로라 칸 폭을 맞춘다
    return groups.map(([id, label]) => {
      const rows = r.answer.filter(v => v.source === id);
      if (!rows.length && !r.sources[id]) return '';      // 이 설비 묶어 보기가 읽지 않는 원천(옛 설비 DB): 이어진 입력 데이터가 있을 때만 그 까닭과 함께 보인다
      if (!rows.length) return group(label, `<p class="muted">${esc(!r.sources[id].ok ? r.sources[id].reason : '연결된 값이 없습니다.')}</p>`);
      const linked = rows.filter(v => v.klass).sort((a, b) => ((b.inputs || []).length ? 1 : 0) - ((a.inputs || []).length ? 1 : 0)), loose = rows.filter(v => !v.klass);
      return group(`${label} · 지식 지도에 이어진 값 ${linked.length}개`, (linked.length ? values(linked.map(row).join('')) : '<p class="muted">지식 지도에 이어진 값이 없습니다.</p>') +
        (loose.length ? UI.fold(`지식 지도에 없는 태그<span class="muted num">${loose.length}개</span>`, values(loose.map(row).join(''))) : ''));
    }).join('');
  }

  /* ---------- 탭 2: 원천 · 표 · 샘플 — 목록 + 상세(.split) ---------- */
  // 왼쪽 = 원천마다 묶은 표 목록(묶음 머리 = 원천 이름, 줄 = 표 이름), 오른쪽 = 고른 표(머리 → 열 → 최신 행 → 조회문 · 연결 정보 접기)
  function sourcesTab() {
    if (!S.sources) return S.errors.sources ? UI.errorBlock('원천 상태를 읽지 못했습니다', S.errors.sources, { retry: true }) : UI.loading('');
    const cur = S.picked;
    const list = S.sources.map(s => `<div class="rows-group">${esc(s.label)}<span class="muted num">${s.ok ? s.tables.length : ''}</span></div>` +
      (s.ok ? s.tables.map(t => `<button type="button" class="row" data-fab-table="${esc(s.id)}|${esc(t.name)}"${cur && cur.sid === s.id && cur.name === t.name ? ' aria-current="true"' : ''}>${named(t.comment).name ? `<span class="row-title">${esc(named(t.comment).name)}</span><span class="row-meta mono">${esc(t.name)}</span>` : `<span class="row-title mono">${esc(t.name)}</span>`}</button>`).join('')
        : `<div class="pane-list-note">${UI.errorBlock('이 원천에 연결하지 못했습니다', s.reason)}</div>`)).join('');
    const src = cur && S.sources.find(s => s.id === cur.sid);
    const detail = src ? tableDetail(src, cur.name)
      : `<div class="pane-none">${UI.empty('표를 고르세요', '왼쪽 목록에서 표를 고르면 그 표의 열과 뜻, 최신 행이 여기에 보입니다.')}</div>`;
    return sourcesLine() + `<div class="split"><div class="pane-side"><div class="rows fab-tables" aria-label="원천과 표">${list}</div></div><section class="panel" aria-label="고른 표">${detail}</section></div>`;
  }
  function tableDetail(s, name) {
    const sid = s.id;
    const meta = (S.tablesBySource && S.tablesBySource[sid] || []).find(t => t.name === name);
    const listError = S.tablesError && S.tablesError[sid];
    // 뜻이 하나도 적혀 있지 않은 표(옛 설비 DB)는 빈 칸을 늘어놓지 않고 그 사실을 한 줄로 말한다
    const told = !!meta && meta.columns.some(c => c.comment), title = named(meta && meta.comment);
    const key = c => [c.pk ? '기본 키' : '', c.fk ? esc(c.fk + hydWords.josa(c.fk, '을/를')) + ' 가리킴' : ''].filter(Boolean).join(' · ');
    const cols = meta ? (told ? '' : '<p class="muted">이 표에는 열의 뜻이 적혀 있지 않습니다.</p>') + table(`<th>열</th>${told ? '<th>뜻</th>' : ''}<th>형식</th><th>키</th>`,
      meta.columns.map(c => `<tr><td>${code(c.name)}</td>${told ? `<td>${c.comment ? esc(c.comment) : '<span class="muted">–</span>'}</td>` : ''}<td>${esc(c.type)}</td><td>${key(c)}</td></tr>`).join(''))
      : listError ? UI.errorBlock('표의 열 목록을 읽지 못했습니다', listError + ' 표를 다시 누르면 다시 읽습니다.') : UI.loading('열을 읽는 중');
    const sm = S.sample[sid + '|' + name];
    const sample = !sm ? UI.loading('최신 행을 읽는 중') : sm.error ? UI.errorBlock('최신 행을 읽지 못했습니다', sm.error) : rowsTable(sm.columns, sm.rows, 10, Object.fromEntries((meta ? meta.columns : []).map(c => [c.name, c.comment])));
    const more = (sm && sm.statement ? group('최신 행을 읽은 조회문', `<pre class="code">${esc(sm.statement)}</pre>`) : '') + group('연결 정보', `<p class="muted">DB 계정 ${esc(s.user)} · 스키마 ${esc(s.schema)}</p>`);
    const sec = (title, side, body) => `<div class="panel-sec"><h3>${title}${side ? `<span class="muted num">${side}</span>` : ''}</h3>${body}</div>`;
    return `<header class="panel-head pane-head"><div class="pane-title"><h2>${title.name ? `${esc(title.name)} <span class="mono muted fab-raw">${esc(name)}</span>` : `<span class="mono">${esc(name)}</span>`}${s.read_only ? '' : UI.chipText('읽기 전용 아님', 'danger')}</h2>` +
      `${title.about ? `<p>${esc(title.about)}</p>` : ''}<p class="muted">${esc([s.label, s.engine, s.read_only ? '읽기 전용' : ''].filter(Boolean).join(' · '))}</p></div></header>` +
      sec('열', meta ? meta.columns.length + '개' : '', cols) + sec(sm && !sm.error ? `최신 ${sm.row_count}행` : '최신 행', '', sample) +
      `<div class="panel-sec pane-fold">${UI.fold('조회문 · 연결 정보', more)}</div>`;
  }

  /* ---------- 탭 3: 클래스 ↔ 표·열 ---------- */
  function linksTab() {
    const L = S.links;
    if (!L) return S.errors.links ? UI.errorBlock('연결을 읽지 못했습니다', S.errors.links, { retry: true }) : UI.loading('');
    // 원천에 없음: 원천에서 찾았는데 없는 것, 그 아래에 원천에서 찾지 않는 다른 설비의 센서와 그 까닭(서버 fabric.OTHER_EQUIPMENT 한 곳) — 둘을 한 목록에 섞으면
    // 다른 설비의 센서가 이 시스템 원천의 빠진 값처럼 읽혔다
    const keys = list => (list || []).map(m => `${m.key}${m.name ? ` (${m.name})` : ''}`).join(', ');
    const classes = table('<th>항목 종류(식별 키)</th><th>위치</th><th>상태</th><th>원천에 있음</th><th>원천에 없음</th>',
      L.classes.map(c => `<tr><td>${esc(c.label)}<small>${esc(c.key_label || c.key)}</small></td><td>${code(c.table + '.' + c.column)}<small>${[srcName(c.source, c.source_label), esc(tableName(c.source, c.table))].filter(Boolean).join(' · ')}${c.window ? ' · ' + esc(c.window) : ''}</small></td>` +
        `<td>${chip(c.state)}${c.reason ? `<small>${esc(c.reason)}</small>` : ''}</td><td>${esc((c.matched || []).map(m => m.key).join(', '))}</td>` +
        `<td>${esc(keys(c.unmatched))}${(c.other || []).length ? `<small data-fab-other>${esc(`${c.other.length}개(${keys(c.other)}): ${c.other_reason}`)}</small>` : ''}</td></tr>`).join(''));
    const order = ['MISSING', 'SOURCE_DOWN', 'UNREGISTERED', 'TYPE_CHANGED', 'COMMENT_CHANGED', 'UNBOUND', 'OK', 'DERIVED', 'OUTSIDE'];
    const byState = order.map(st => [st, L.inputs.filter(i => i.state === st)]).filter(([, l]) => l.length);
    const inputTable = (st, list) => {
      const reasons = new Set(list.map(i => i.reason || ''));
      // 까닭이 하나면 제목 밑 한 줄로, 항목마다 다르면 표의 칸으로
      const multi = reasons.size > 1, shared = multi ? '' : list[0].reason || (st === 'OK' ? '원천의 표와 열에서 바로 읽습니다.' : '');
      return group(`${esc((STATE[st] || [st])[0])} ${list.length}개` + (st === 'UNBOUND' ? ` <button type="button" class="btn" data-variant="outline" data-size="sm" data-go-tab="knowledge" data-go-doc-kind="ddl">문서 등록 열기${UI.icon('arrow-right')}</button>` : ''),
        (shared ? `<p class="muted">${esc(shared)}</p>` : '') + table(`<th>입력 데이터</th><th>출처</th><th>위치</th>${multi ? '<th>까닭</th>' : ''}`, list.map(i =>
          // 이름은 다른 화면과 같은 이름 사전에서(판단에 쓴 값 · 지식 지도가 쓰는 names.json). 사전에 없는 학생의 입력은 서버가 준 이름을 화면 말로
          `<tr><td>${esc((UI.names && UI.names[i.id]) || UI.idText(i.name))}</td><td>${esc(UI.name(i.source) || i.sourceName || '')}</td><td>${code(i.table ? i.table + '.' + i.column : '')}` +
          `<small>${[i.datasource ? srcName(i.datasource, i.source_label || srcLabel(i.datasource)) : '', esc(tableName(i.datasource, i.table)), i.where ? esc(String(i.where).replace(/^name = '(.+)'$/, '태그 $1')) : i.key ? `${esc(i.key)} 열로 설비를 고름` : ''].filter(Boolean).join(' · ')}</small></td>${multi ? `<td>${esc(i.reason || '')}</td>` : ''}</tr>`).join('')));
    };
    // 문제가 있는 것이 먼저, 연결된 것이 다음. DB 밖의 값(계산 · 입력)은 연결할 표가 없는 것이라 접기에 둔다
    const inside = byState.filter(([st]) => st !== 'DERIVED' && st !== 'OUTSIDE').map(([st, list]) => inputTable(st, list)).join('');
    const outside = byState.filter(([st]) => st === 'DERIVED' || st === 'OUTSIDE');
    const outsideCount = outside.reduce((n, [, l]) => n + l.length, 0);
    return linksLine() + `<section class="panel"><div class="panel-sec"><h3>지식 지도의 항목 종류 ↔ 표 · 열</h3><p class="muted">설비 · 센서 · 부품처럼 지식 지도에 있는 항목이 원천의 어느 표, 어느 열의 값과 같은 것인지입니다. 지금 DB의 값과 비교합니다.</p>${classes}</div></section>` +
      `<section class="panel"><div class="panel-sec"><h3>입력 데이터의 원천</h3><p class="muted">AI가 판단할 때 읽는 입력 데이터가 어느 표와 열에서 오는지입니다. 문서 등록의 「업무 DB 표 정의」에서 정합니다.</p><div class="fab-out">` +
      (inside || (outside.length ? '' : UI.emptyGo('입력 데이터가 없습니다', '문서 등록의 「업무 DB 표 정의」에서 표 정의를 올려 적재하면 여기에 나옵니다.', 'knowledge', '문서 등록 열기'))) + `</div></div>` +
      (outside.length ? `<div class="panel-sec pane-fold">${UI.fold(`DB에 없는 값(계산 · 입력)<span class="muted num">${outsideCount}개</span>`, `<div class="fab-out">${outside.map(([st, list]) => inputTable(st, list)).join('')}</div>`)}</div>` : '') + `</section>`;
  }

  /* ---------- 그리기 · 이벤트 ---------- */
  function render() {
    if (!S.el) return;
    const listTop = S.el.querySelector('.fab-tables')?.scrollTop || 0;      // 다시 그려도 표 목록의 스크롤 자리는 그대로(고른 줄이 화면 밖으로 달아나지 않게)
    S.el.innerHTML = UI.viewTabs([['sources', '원천과 표', S.sources ? S.sources.length : null], ['join', '두 DB 묶어 보기'], ['links', '지식 지도 ↔ 표 · 열']], S.tab, 'data-fab-tab') +
      `<div class="fab-body">${S.tab === 'join' ? joinTab() : S.tab === 'sources' ? sourcesTab() : linksTab()}</div>`;
    const list = S.el.querySelector('.fab-tables'); if (list) list.scrollTop = listTop;
  }
  async function load() {
    const [src, links, queries] = await Promise.allSettled([getJ(API.process + '/api/fabric/sources'), getJ(API.process + '/api/fabric/links'), getJ(API.process + '/api/fabric/queries')]);
    S.sources = src.status === 'fulfilled' ? src.value : null; S.errors.sources = src.status === 'rejected' ? src.reason.message : '';
    S.links = links.status === 'fulfilled' ? links.value : null; S.errors.links = links.status === 'rejected' ? links.reason.message : '';
    // 질문 목록을 못 읽으면 조용히 빈 목록으로 두지 않는다 — 사유를 질문 칸 아래에(기본 질문 하나로는 계속 묶어 볼 수 있다)
    S.queries = queries.status === 'fulfilled' ? queries.value : []; S.errors.queries = queries.status === 'rejected' ? queries.reason.message : '';
    render();
  }
  async function run() {
    S.asset = (document.getElementById('fabAsset').value || '').trim(); S.query = document.getElementById('fabQuery').value;
    const known = assetCodes();
    if (known.length && !known.includes(S.asset)) { S.result = null; S.resultError = `「${S.asset || '(빈 값)'}」은 업무 DB에 없는 설비입니다. 고를 수 있는 설비: ${known.join(', ')}`; render(); return; }
    S.busy = true; S.resultError = ''; render();
    try { S.result = await postJ(API.process + '/api/fabric/query', { asset: S.asset, query: S.query, limit: 50 }); }
    catch (e) { S.result = null; S.resultError = e.message; }
    finally { S.busy = false; render(); }
  }
  async function pickTable(sid, name) {
    S.picked = { sid, name };
    S.tablesBySource = S.tablesBySource || {}; S.tablesError = S.tablesError || {};
    delete S.tablesError[sid]; delete S.sample[sid + '|' + name];
    render();
    if (!S.tablesBySource[sid]) {
      try { S.tablesBySource[sid] = (await getJ(`${API.process}/api/fabric/sources/${encodeURIComponent(sid)}/tables`)).tables; }
      catch (e) { S.tablesError[sid] = e.message; }
    }
    try { S.sample[sid + '|' + name] = await getJ(`${API.process}/api/fabric/sources/${encodeURIComponent(sid)}/tables/${encodeURIComponent(name)}/sample?limit=5`); }
    catch (e) { S.sample[sid + '|' + name] = { error: e.message }; }
    render();
  }
  function mount(el) {
    if (!el) return;
    if (S.el !== el) {
      S.el = el;
      el.addEventListener('click', e => {
        const tab = e.target.closest('[data-fab-tab]'); if (tab) { S.tab = tab.dataset.fabTab; render(); return; }
        if (e.target.closest('#fabRun')) { run(); return; }
        if (e.target.closest('[data-retry]')) { load(); return; }
        const t = e.target.closest('[data-fab-table]'); if (t) { const [sid, name] = t.dataset.fabTable.split('|'); pickTable(sid, name); }
      });
      el.addEventListener('change', e => { if (e.target.id === 'fabQuery') { S.query = e.target.value; S.asset = document.getElementById('fabAsset').value; render(); } });
    }
    render(); load();
  }
  // 셸이 처음 열 때 mount, 다시 열면 show 로 상태를 새로 읽는다
  window.hydFabric = { mount, show: mount };
})();
