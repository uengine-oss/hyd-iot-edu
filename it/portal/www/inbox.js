/* U5 — 포털 안 알림 · 담당자. process 의 instance-mode API 를 읽는다(procsvc/inbox_api.py):
     GET  /api/inbox/users · /api/inbox/notifications?user_id= · /api/inbox/notifications/unread-count?user_id=
     POST /api/inbox/notifications/read · SSE /api/inbox/notifications/stream?user_id=
   사람이 처리할 열린 단계는 처리 건 화면이 보인다 — 목록의 「내가 할 일」 묶음과 고른 건 맨 위의 「내가 할 일」 카드(instances.js — GET /api/todolist 하나로 읽는다.
   기한도 그 카드에 있다). 탭이나 역할별 보기는 없다. 이 파일은 그 화면 목록 아래의 「알림」 접기(#noticeView)와 위 막대의 종 숫자, 그리고 담당자 정보를 맡는다.
   HYD 포털에는 로그인이 없고 한 사람이 자기 PC에서 쓴다. 그래서 사람을 고르는 자리가 없다 — 쓰는 사람은 늘 담당자 한 명이고
   (사용자 표의 사람 한 명, 모든 역할의 구성원 — seed.sql · migration 000072), 화면에는 사람 이름이 아니라 그 일을 맡는 역할이 보인다.
   승인할 때는 담당자 id 와 그 단계가 요구하는 역할이 들어가고, 서버가 담당자가 그 역할의 구성원인지 · 역할 등급이 카드 승인 역할
   이상인지 검사한다(아니면 403). 기록에는 승인한 역할이 남는다.
   공개: window.hydInbox.unread() — 상단 종(shell.js)이 읽는 안 읽은 알림 수, openNotices() — 처리 건 화면의 「알림」 접기를 펼쳐 보인다(종이 부른다),
         me() — 담당자 행({id, name, roles}), byField(prefix, form) — 제출 폼에 담당자 id 를 싣는다.
         담당자를 읽고 나면 window 에 'hyd:me' 이벤트를 낸다(담당자 id 가 필요한 폼이 다시 그린다). */
(function () {
  const X = { people: null, notes: null, unread: 0, es: null, live: 'off', err: '', readErr: '', loading: false, timer: null, hideTimer: null };
  const HIDE_MS = 30000;      // 화면이 가려진 채 이만큼 지나면 실시간 연결을 놓는다(liveStream.js 와 같은 규칙 — 브라우저는 한 주소에 연결 여섯까지다)

  const me = () => (X.people || []).find(p => p.id === 'user:me') || null;      // 담당자 행이 없으면 다른 사람으로 대신하지 않는다(loadPeople 이 까닭을 보인다)
  const url = (path, params) => API.process + path + (params ? '?' + new URLSearchParams(params) : '');

  /* ------------------------------------------------ load */
  async function loadPeople() {
    try { X.people = requireList(await getJ(url('/api/inbox/users')), '담당자 목록'); X.err = ''; }      // 목록이 아닌 응답을 그대로 두면 me() 가 다른 화면의 제출에서 터진다
    catch (e) {
      X.people = null;
      X.err = `담당자 정보를 읽지 못했습니다: ${e.message}`;
      return;
    }
    // 사람 이름을 포털 전체의 "누가" 표시에 등록한다(기록이 id 대신 이름으로 보인다)
    X.people.forEach(p => { UI.performers[p.id] = p.name; });
    UI.namesVersion = (UI.namesVersion || 0) + 1;
    if (!me()) { X.err = '사용자 표에 담당자가 없습니다 — 시작 파일을 다시 실행해 업무 DB를 최신 판으로 맞추세요.'; return; }
    connect();
    window.dispatchEvent(new Event('hyd:me'));   // 담당자가 확인됐다 — 담당자 id 가 필요한 폼이 다시 그린다
  }

  async function refresh() {
    if (X.loading) return; X.loading = true;
    try {
      if (!X.people || !me()) await loadPeople();
      const m = me();
      if (!m) { X.notes = null; X.unread = 0; render(); return; }
      try {
        const [notes, count] = await Promise.all([getJ(url('/api/inbox/notifications', { user_id: m.id, limit: 50 })), getJ(url('/api/inbox/notifications/unread-count', { user_id: m.id }))]);
        X.notes = requireList(notes, '알림 목록'); X.unread = Math.max(0, Number(count.unread) || 0); X.err = '';
      } catch (e) { X.err = `알림을 읽지 못했습니다: ${e.message}`; }
      render();
    } finally { X.loading = false; }
  }

  /* ------------------------------------------------ SSE: 새 알림 */
  function connect() {
    if (X.es) { X.es.close(); X.es = null; }
    const m = me(); if (!m) { X.live = 'off'; return; }
    const es = new EventSource(url('/api/inbox/notifications/stream', { user_id: m.id }));
    X.es = es; X.live = 'connecting';
    es.onopen = () => { X.live = 'on'; render(); };
    es.onmessage = () => { clearTimeout(X.timer); X.timer = setTimeout(refresh, 200); };   // 새 알림 → 알림 목록 · 안 읽은 수를 다시 읽는다
    es.onerror = () => {
      if (es.readyState !== EventSource.CLOSED) { X.live = 'connecting'; render(); return; }
      es.close(); if (X.es === es) X.es = null;
      X.live = 'off'; render();
      setTimeout(() => { if (!X.es && me() && !document.hidden) connect(); }, 15000);
    };
  }
  // 가려진 탭은 연결을 놓고, 돌아오면 다시 잇고 그 사이 온 알림을 읽는다
  document.addEventListener('visibilitychange', () => {
    clearTimeout(X.hideTimer);
    if (document.hidden) { X.hideTimer = setTimeout(() => { if (X.es) { X.es.close(); X.es = null; X.live = 'paused'; } }, HIDE_MS); return; }
    if (!X.es && me()) { connect(); refresh(); }
  });

  async function markRead(ids) {
    const m = me(); if (!m) return;
    // 실패한 까닭은 읽기(refresh)의 까닭과 따로 둔다 — 바로 뒤의 읽기가 성공하면서 지워져, 눌러도 아무 일이 없는 단추로 보였다
    try { await postJ(url('/api/inbox/notifications/read'), ids ? { user_id: m.id, ids } : { user_id: m.id }); X.readErr = ''; }
    catch (e) { X.readErr = `읽음으로 바꾸지 못했습니다: ${e.message}`; UI.toast(X.readErr, { tone: 'neg' }); }
    await refresh();
  }

  /* ------------------------------------------------ render: 처리 건 화면의 「알림」 접기 */
  function notesHtml() {
    if (!X.notes) return X.err ? '' : '<div class="sk-row"><div class="skeleton sk-line" style="width:55%"></div><div class="skeleton sk-line" style="width:80%"></div></div>';
    if (!X.notes.length) return UI.empty('알림이 없습니다', '승인하거나 입력할 단계가 생기거나, 단계가 멈추거나, AI가 묻거나, 처리 건이 끝나면 여기에 보입니다.', 'compact');
    // 알림은 그때 있었던 일이다(승인을 요청함 · 단계가 멈춤) — 지금 할 일인지는 위 목록의 「내가 할 일」이 말하고, 처리하면 그 알림은 읽음이 된다(서버 settle_task_notifications)
    const KIND = { task_assigned: '요청', task_late: '늦음', step_stuck: '멈춤', workitem_bpm: 'AI의 질문', instance_completed: '처리 완료', process_notice: '진행 상황' };      // process_notice 는 끝난 결과만이 아니라 도중의 승인 지연 · 납기 지연도 온다
    // 한 줄 = 알림 하나: 제목(안 읽은 것은 굵게 + 「안 읽음」 칩 하나) · 둘째 줄에 종류 · 시각 · 설명. 종류는 칩이 아니라 글로 쓴다
    const ICON = { task_assigned: 'user-check', task_late: 'clock', step_stuck: 'triangle-alert', workitem_bpm: 'message-circle-question', instance_completed: 'circle-check', process_notice: 'file-text' };
    // 설명이 제목의 말을 그대로 되풀이하면(「승인 지연: 승인 지연 — …」, 「[정상] … 결과」의 「정상 — …」) 되풀이하는 앞머리를 뺀다
    const said = n => { const t = String(n.description || ''), m = /^([^—:]{1,20}?)\s*[—:]\s*(.+)$/s.exec(t); return m && String(n.title || '').includes(m[1].trim()) ? m[2] : t; };
    const rows = X.notes.map(n => `<a class="row"${n.is_read ? ' data-read' : ''} href="${esc(n.link || '#/instances')}" data-inbox-note="${esc(n.id)}" data-inbox-link="${esc(n.link || '')}">
      <span class="row-ic">${UI.icon(ICON[n.type] || 'bell')}</span><span class="row-title">${esc(n.type === 'task_assigned' ? UI.flowName(n.title) : n.title || '')}</span>${n.is_read ? '<span></span>' : UI.chipText('안 읽음', 'accent')}
      <span class="row-meta">${esc(KIND[n.type] || '알림')} · ${esc(UI.dateTime(n.created_at))}${n.type === 'workitem_bpm' || !n.description ? '' : ' · ' + esc(UI.idText(said(n)))}${n.link_error ? ' · ' + esc(n.link_error) : ''}</span></a>`).join('');
    return `<div class="rows">${rows}</div><footer class="form-foot"><button type="button" class="btn" data-variant="outline" data-size="sm" data-inbox-readall ${X.unread ? '' : 'disabled'}>모두 읽음</button></footer>`;
  }

  function render() {
    badge();
    const count = document.getElementById('noticeFoldCount');
    if (count) { count.hidden = !X.unread; count.textContent = X.unread ? `안 읽음 ${X.unread}건` : ''; }
    const root = document.getElementById('noticeView'); if (!root) return;
    // 담당자 정보를 못 읽으면 알림을 읽을 수 없다 — 까닭과 [다시 시도]
    if (X.err && !me()) {
      root.innerHTML = UI.errorBlock('알림을 열 수 없습니다', X.err, { retry: true, cls: 'compact' });
      root.querySelector('[data-retry]')?.addEventListener('click', () => refresh());
      return;
    }
    const live = { on: '새 알림을 실시간으로 받고 있습니다.', connecting: '실시간 연결을 맺는 중입니다.', off: '실시간 연결이 끊겼습니다. 15초 뒤 다시 연결합니다.', paused: '' }[X.live];
    root.innerHTML =
      (X.err ? UI.errorBlock('알림을 읽지 못했습니다', X.err.replace(/^알림을 읽지 못했습니다: /, '') + (X.notes ? ' 아래는 마지막으로 읽은 목록입니다.' : ''), { retry: true, cls: 'compact' }) : '') +
      (X.readErr ? `<p class="muted" data-tone="danger" role="alert">${esc(X.readErr)}</p>` : '') +
      `<div class="notice-body">${notesHtml()}</div><p class="muted" aria-live="polite">알림을 누르면 그 처리 건이 열리고 읽음으로 바뀝니다. ${esc(live)}</p>`;
    root.querySelectorAll('[data-inbox-link]').forEach(a => a.addEventListener('click', e => {
      e.preventDefault();
      const note = a.dataset.inboxNote, link = a.dataset.inboxLink;
      if (note && !X.notes.find(n => n.id === note)?.is_read) markRead([note]);
      if (link) window.hydShell.navigate(link);      // #/instances/<id>/task/<taskId> — 주소는 셸(shell.js)이 읽는다
    }));
    root.querySelector('[data-inbox-readall]')?.addEventListener('click', () => markRead(null));
    root.querySelector('[data-retry]')?.addEventListener('click', () => refresh());
  }

  const unread = () => (me() && X.unread) || 0;   // 상단 종(shell.js)이 읽는 안 읽은 알림 수(숫자)
  function badge() {
    const n = unread();
    if (X.lastUnread !== n) { X.lastUnread = n; window.dispatchEvent(new Event('hyd:badge')); }   // 종 숫자를 바로 갱신
  }
  // 종을 누르면: 처리 건 화면의 「알림」 접기를 펼치고 그 자리로 간다(부르는 쪽이 먼저 처리 건 화면을 연다)
  function openNotices() {
    const fold = document.getElementById('noticeFold');
    fold.open = true;
    fold.scrollIntoView({ block: 'start', behavior: 'smooth' });
    fold.querySelector('summary').focus({ preventScroll: true });
    refresh();
  }

  /* ------------------------------------------------ 제출 · 답변 폼의 담당자(instances.js 가 부른다 — 담당자를 아직 못 읽었으면 null) */
  // 제출 · 답변 폼: 보일 칸은 없고 담당자 id 만 폼 상태에 싣는다. 담당자가 있으면 참(빈 표식), 없으면 null
  function byField(prefix, form) {
    const m = me(); if (!m) return null;
    form.by = m.id;
    return '<span hidden data-by-owner></span>';
  }

  window.hydInbox = { unread, me, byField, refresh, openNotices };

  async function boot() {
    render();
    await refresh();
    setInterval(() => { if (me() && state.tab === 'instances') refresh(); }, 15000);   // 다른 창에서 읽음 처리한 것을 맞춘다(새 알림은 SSE 가 바로 부른다)
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
