/* 한 단계(작업 행 하나)의 실시간 처리 과정 — 도구 호출 · 에이전트 말 · 사람 질문 · 시스템 동작을 한 줄씩. 질문하기 · 문서 등록 등(liveStream.js 의 hydLive.agentWork)과
   처리 건의 단계 옆 판(taskDetail.js)이 같은 줄을 쓴다. 시각 · 걸린 시간의 꼴(fmtMs · hhmmss)과 작은 선 그림(icon)도 여기 하나다.

   입력: 작업 행 하나와 그 기록(events) + liveStream 버스가 미는 새 기록(같은 id 는 한 번만). 2초 다시 읽기가 늦어도 실시간 기록이 먼저 그린다.
   그리기: 열쇠가 있는 부분 갱신. 이미 있는 줄은 내용이 바뀐 것만 바꾸고 펼친 원문은 그대로 둔다.
   화면 정리: 모델 사용량(usage) · 실행 시작(run_start) 줄은 숨기고, PC 경로 · 모델 이름은 UI.clean, 원문 JSON 은 접기에만.
   본: Dify tool-detail.tsx(도구 한 줄 · 펼치면 요청과 응답), process-gpt-vue3 EventTimeline.vue(시작이 줄을 열고 끝이 닫는다 — 짝은 tool_use_id) */
(function () {
  Object.assign(UI.terms, {
    'trace.empty': '아직 기록이 없습니다', 'trace.emptySub': '단계가 시작되면 여기에 바로 나타납니다',
    'trace.request': '요청', 'trace.response': '응답', 'trace.instruction': '에이전트에게 준 지시', 'trace.final': '에이전트 최종 답변', 'trace.file': '결과 파일 작성',
    'trace.truncated': '결과 잘림', 'trace.truncatedText': '결과가 너무 커서 일부만 받았습니다', 'trace.blocked': '안전 장치가 막음', 'trace.blockedText': '허용되지 않은 명령이라 실행하지 않았습니다',
    'trace.failed': '실패', 'trace.running': '실행 중', 'trace.waitHuman': '담당자의 입력을 기다리는 중', 'trace.waitAgent': 'AI 에이전트가 일을 받기를 기다리는 중',
    'trace.thinking': '다음 행동을 정하는 중', 'trace.waitSystem': '시스템이 처리하는 중', 'trace.waitTimer': '정해진 시간까지 기다리는 중',
    'trace.submitted': '결과를 받아 다음 단계로 넘기는 중', 'trace.pending': '조건이 맞을 때까지 보류', 'trace.asked': '사람에게 묻는 중',
    'trace.picked': '담당 배정', 'trace.outputs': '넘긴 값',
  });

  /* ---------------------------------------------------------------- 시간 */
  // 걸린 시간 · 남은 시간: 먼저 보일 자리(0.1초 · 초 · 분)로 반올림한 뒤 나눈다 — 「1분 60초」 · 「1시간 60분」이 나오지 않는다. 단위는 한국어
  function fmtMs(ms) {
    if (!Number.isFinite(ms) || ms < 0) return '';
    const tenth = Math.round(ms / 100) / 10;
    if (tenth < 10) return tenth < 0.1 ? '0.1초 미만' : `${tenth.toFixed(1)}초`;
    const s = Math.round(ms / 1000);
    if (s < 60) return `${s}초`;
    if (s < 3600) return s % 60 ? `${Math.floor(s / 60)}분 ${s % 60}초` : `${s / 60}분`;
    const min = Math.round(s / 60);
    return min % 60 ? `${Math.floor(min / 60)}시간 ${min % 60}분` : `${min / 60}시간`;
  }
  const ts = x => { const t = x ? Date.parse(x) : NaN; return Number.isFinite(t) ? t : null; };

  /* ---------------------------------------------------------------- 아이콘 (16px 선 그림, 브랜드 자산 없음) */
  const P = {
    human: '<circle cx="8" cy="5" r="2.6"/><path d="M2.8 14c.6-2.8 2.7-4.3 5.2-4.3s4.6 1.5 5.2 4.3"/>',
    system: '<circle cx="8" cy="8" r="2.2"/><path d="M8 1.8v2M8 12.2v2M1.8 8h2M12.2 8h2M3.6 3.6l1.4 1.4M11 11l1.4 1.4M3.6 12.4L5 11M11 5l1.4-1.4"/>',
    timer: '<circle cx="8" cy="9" r="5.2"/><path d="M8 6.3V9l1.8 1.4M6.3 1.8h3.4"/>',
    event: '<circle cx="8" cy="8" r="5.4"/>',
    check: '<path d="M3.4 8.4l3 3 6.2-6.6"/>',
    x: '<path d="M4.2 4.2l7.6 7.6M11.8 4.2l-7.6 7.6"/>',
    pause: '<path d="M6 4v8M10 4v8"/>',
    warn: '<path d="M8 2.2l6.2 11H1.8z"/><path d="M8 6.6v3.2M8 11.6v.1"/>',
    note: '<path d="M2.6 3h10.8v7.4H8.4L5 13.2v-2.8H2.6z"/>',
    file: '<path d="M4 1.8h5.2L12 4.6v9.6H4z"/><path d="M9 1.8v3h3"/>',
    ask: '<circle cx="8" cy="8" r="6"/><path d="M6.3 6.2a1.8 1.8 0 113 1.3c-.7.5-1.3.9-1.3 1.9M8 11.4v.1"/>',
    flag: '<path d="M3.4 14.2V2M3.4 2.6h8.8l-1.8 3 1.8 3H3.4"/>',
  };
  const icon = (k, cls = '') => `<svg class="tr-ic ${cls}" viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${P[k] || P.event}</svg>`;
  const spinner = (cls = '') => `<span class="tr-spin ${cls}" role="img" aria-label="${esc(UI.t('trace.running'))}"></span>`;

  /* ---------------------------------------------------------------- 단계 종류 (정의의 종류와 작업 행의 주체로만 가른다) */
  const isAgent = w => UI.doerOf(w) === 'agent';
  function stepKind(w, def) {
    const evDef = ((def || {}).events || []).find(e => e.id === w.activity_id);
    if (evDef) return evDef.eventDefinition === 'timer' ? 'timer' : 'event';
    if (isAgent(w)) return 'agent';
    if ((def?.activities || []).find(a => a.id === w.activity_id)?.type === 'serviceTask') return 'system';
    if (UI.doerOf(w) === 'human') return 'human';
    return 'system';
  }

  /* ---------------------------------------------------------------- 이벤트 → 행 */
  const HIDDEN = d => d && (d.type === 'run_start' || d.session_id && !d.content && !d.message && d.type !== 'text');
  function brief(x, n = 140) {
    if (x == null) return '';
    if (typeof x === 'string') {
      if (/^select:/.test(x)) return x.slice(7).split(',').map(t => UI.toolName(t.trim())).join(', ').slice(0, n);
      return UI.clean(UI.idText(x.replace(/\s+/g, ' '))).slice(0, n);
    }
    if (Array.isArray(x) && x.length && x.every(y => y && typeof y === 'object' && typeof y.tool_name === 'string')) return `${x.length}건 · ` + x.map(y => UI.toolName(y.tool_name)).join(', ').slice(0, n);
    if (Array.isArray(x)) return `${x.length}건`;
    if (typeof x === 'object') {
      for (const k of ['query', 'sql', 'command', 'description', 'pattern', 'file_path', 'path', 'url', 'question']) if (typeof x[k] === 'string') return brief(x[k], n);
      return Object.keys(x).slice(0, 3).map(k => `${UI.terms['var.' + k] || k} ${typeof x[k] === 'object' && x[k] !== null ? (Array.isArray(x[k]) ? x[k].length + '건' : '…') : UI.clean(String(x[k])).slice(0, 40)}`).join(' · ').slice(0, n);
    }
    return String(x).slice(0, n);
  }
  const unescapeU = s => String(s).replace(/\\u([0-9a-fA-F]{4})/g, (m, h) => String.fromCharCode(parseInt(h, 16)));
  // a tool's result in one readable line: rows → "N건 · 값 · 값", an object → its first values, JSON text is parsed first (no raw JSON, no \uXXXX)
  function values(o, out = [], depth = 0) {
    if (out.length >= 4 || o == null || depth > 3) return out;
    if (typeof o === 'string') { const t = UI.clean(UI.idText(unescapeU(o).replace(/\s+/g, ' '))).trim(); if (t && t.length < 80 && !/^(ok|true|false|null)$/i.test(t)) out.push(t.slice(0, 40)); return out; }
    if (typeof o === 'number') { out.push(String(Math.round(o * 1000) / 1000)); return out; }
    if (Array.isArray(o)) { o.slice(0, 3).forEach(x => values(x, out, depth + 1)); return out; }
    if (typeof o === 'object') Object.values(o).forEach(x => values(x, out, depth + 1));
    return out;
  }
  // A161-U1: 잘린 JSON 글(도구 결과가 길어 서버가 자른 것)은 짧은 글 값만 골라 한 줄로 — 원문 JSON 은 펼친 상자에만
  function clipped(t, n) {
    const vals = [...unescapeU(t).matchAll(/"([A-Za-z_]+)"\s*:\s*"([^"\\]{1,60})"/g)].map(m => m[2]).filter(x => !/^(ok|true|false|null)$/i.test(x)).slice(0, 4);
    return vals.length ? UI.clean(UI.idText(vals.join(' · '))).slice(0, n) : '결과를 받았습니다 (펼쳐서 보기)';
  }
  // 코딩 에이전트 도구의 영문 결과 문구 → 화면 말
  function plainResult(t) {
    if (/^File created successfully/i.test(t)) return '파일을 만들었습니다';
    if (/has been updated|updated successfully/i.test(t) && /file/i.test(t)) return '파일을 고쳤습니다';
    if (/^No files found/i.test(t)) return '찾은 파일 없음';
    if (/^No matches found/i.test(t)) return '찾은 내용 없음';
    return '';
  }
  function outBrief(x, n = 120) {
    if (x == null) return '';
    let v = x;
    if (typeof x === 'string') {
      const t = x.trim();
      if (/^[[{]/.test(t)) { try { v = JSON.parse(t); } catch (_) { return clipped(t, n); } }
      else return plainResult(t) || brief(x, n);
    }
    if (Array.isArray(v) && v.length && v.every(y => y && typeof y === 'object' && typeof y.tool_name === 'string')) return brief(v, n);
    if (Array.isArray(v) && v.length && v.every(y => y && typeof y === 'object' && y.type === 'text' && typeof y.text === 'string')) return outBrief(v.map(y => y.text).join('\n'), n);
    const vals = values(v);
    if (Array.isArray(v)) return (`${v.length}건` + (vals.length ? ' · ' + vals.join(' · ') : '')).slice(0, n);
    if (v && typeof v === 'object' && v.result === 'ok' && !vals.length) return '성공';
    return vals.join(' · ').slice(0, n) || brief(v, n);
  }
  const hhmmss = t => Number.isNaN(new Date(t).getTime()) ? '' : UI.time(t);   // 시각 형식은 UI.time 하나
  function pretty(v) {
    if (v == null) return '';
    let s = v;
    if (typeof v === 'string') { try { s = JSON.parse(v); } catch (_) { return UI.clean(v).replace(/\\u([0-9a-fA-F]{4})/g, (m, h) => String.fromCharCode(parseInt(h, 16))); } }
    return UI.clean(JSON.stringify(s, null, 2));
  }
  const codeBlock = (title, body, k) => body ? UI.raw(body, { title, attrs: `data-k="${esc(k)}"` }) : '';

  // events of one work item → rows (chronological). tool start/end pair by tool_use_id (EventTimeline.vue 와 같은 짝짓기)
  function publicNotes(evs) {
    const latest = new Map(), groups = new Map();
    for (const e of evs) {
      const d=e.data || {};
      if (e.event_type !== 'task_working' || !['text','public_text'].includes(d.type) || !d.message_id) continue;
      const key=JSON.stringify([e.proc_inst_id,e.todo_id,e.job_id,d.public_run,d.message_id]);
      const prior=latest.get(key);
      if (!prior || Number(d.sequence)>Number(prior.data.sequence)) latest.set(key,e);
      if (!groups.has(key)) groups.set(key,new Map());
      groups.get(key).set(Number(d.sequence),e);
    }
    for (const [key,last] of latest) {
      if (last.data.content_mode !== 'delta') continue; // old snapshots and final authoritative text
      let content='', expected=1, missing=false;
      for (const [seq,e] of [...groups.get(key)].sort((a,b)=>a[0]-b[0])) {
        if (e.data.content_mode === 'delta') {
          if (seq !== expected) missing=true;
          content += e.data.content || '';
        } else { content=e.data.content || ''; missing=false; }
        expected=seq+1;
      }
      if (missing) content='[일부 진행 기록을 받지 못했습니다] '+content;
      latest.set(key,{...last,data:{...last.data,content,truncated:missing}});
    }
    const shown=new Set();
    return evs.flatMap(e=>{
      const d=e.data || {};
      if (e.event_type !== 'task_working' || !['text','public_text'].includes(d.type) || !d.message_id) return [e];
      const key=JSON.stringify([e.proc_inst_id,e.todo_id,e.job_id,d.public_run,d.message_id]);
      if (shown.has(key)) return [];
      shown.add(key); const last=latest.get(key);
      return last.data.content ? [{...last,id:e.id,timestamp:e.timestamp,data:{...last.data,type:'text'}}] : [];
    });
  }
  function rowsOf(evs, w) {
    evs=publicNotes(evs);
    const rows = [], byTool = new Map();
    for (const e of evs) {
      const d = e.data || {};
      switch (e.event_type) {
        case 'tool_usage_started': {
          const callKey=UI.toolCallKey(e), prior=byTool.get(callKey);
          if (prior) { Object.assign(prior,{t0:e.timestamp,tool:d.tool,title:UI.toolName(d.tool),text:window.hydWords ? hydWords.ask(d.tool,d.input) : '요청 내용 기록 없음',input:d.input,inputEvent:e}); break; }
          const r = { key: 'tool:' + callKey, kind: 'tool', status: 'running', t0: e.timestamp, tool: d.tool, title: UI.toolName(d.tool), text: window.hydWords ? hydWords.ask(d.tool,d.input) : '요청 내용 기록 없음', input: d.input, inputEvent:e };
          byTool.set(UI.toolCallKey(e), r); rows.push(r); break;
        }
        case 'tool_usage_finished': {
          let r = byTool.get(UI.toolCallKey(e));
          if (!r) { r = { key: 'tool:' + UI.toolCallKey(e), kind: 'tool', t0: null, tool: d.tool, title: UI.toolName(d.tool), text: '' }; rows.push(r); byTool.set(UI.toolCallKey(e),r); }
          const result=UI.toolResult(e);
          Object.assign(r, { status:result.status, t1:e.timestamp, output:d.output, result:result.summary, badge:result.badge, ioEvent:e });
          break;
        }
        case 'task_deferred':
          rows.push({key:'deferred:'+e.id,kind:'system',status:'wait',t0:e.timestamp,title:'보류 당시 평가 근거',
            evidenceHtml:window.hydWords?.deferralEvidenceHtml(d.receipt || d),raw:d});
          break;
        case 'task_started':
          rows.push({ key: 'start:' + e.id, kind: 'start', status: 'ok', t0: e.timestamp, title: UI.t('trace.picked'), text: w && isAgent(w) ? UI.t('agent') : UI.who(d.name || d.role || ''), fold: d.task_description ? [UI.t('trace.instruction'), UI.clean(UI.idText(d.task_description))] : null });
          break;
        case 'task_working':
          if (d.type === 'skills_provided') {
            const entries = Array.isArray(d.skills) ? d.skills : null;
            rows.push({key:'w:' + e.id, kind:'system', status:entries?.some(k=>k.written === false) ? 'fail' : 'idle', t0:e.timestamp,
              title:'스킬 전달 기록', text:entries ? UI.skillDeliverySummary(entries) + ((d.missing || []).length ? ` · 본문 없음: ${d.missing.join(', ')}` : '') : '전달 상태 기록 없음', raw:d});
            break;
          }
          if (d.type === 'skill_used') {
            rows.push({key:'w:' + e.id, kind:'system', status:'idle', t0:e.timestamp, title:'스킬 읽기 요청',
              text:`${d.recorded ? `스킬 ${d.skill}` : UI.skillLabel(d,true).label} · ${window.hydWords ? hydWords.toolName(d.via) : UI.toolName(d.via || '') || '도구'} · 실제로 읽었는지는 이 기록에 남지 않습니다`, raw:d});
            break;
          }
          if (e.job_id === 'MCP_RESULT_VALUES') {
            rows.push({ key: 'w:' + e.id, kind: 'system', status: d.attempt_failed ? 'fail' : 'ok', t0: e.timestamp,
              title: '도구 결과에서 가져온 값', text: Object.entries(d.values || {}).map(([k, v]) => window.hydWords ? `${hydWords.fieldName(k)}: ${hydWords.value(k, v)}` : `${UI.terms['var.' + k] || k}: ${v}`).join(' · ') + (d.attempt_failed ? ' · 실패한 시도' : ''), raw: d });
            break;
          }
          if (d.setpoints || ['EFFECT_COMPENSATION', 'EFFECT_REVIEW'].includes(e.job_id)) {
            rows.push({ key: 'w:' + e.id, kind: 'system', status: (d.results || []).some(r => r.ok === false) ? 'fail' : 'ok', t0: e.timestamp,
              title: e.job_id === 'EFFECT_REVIEW' ? '이전 조치 영향 확인' : e.job_id === 'EFFECT_COMPENSATION' ? '이전 조치 되돌리기' : UI.logText(d.name),
              text: window.hydWords ? hydWords.effectText(e.job_id, d) || `${hydWords.who(d.by)} · ${hydWords.setpointsText(d)}` : brief(d), raw: d });
            break;
          }
          if (e.job_id === 'APPROVAL_REJECTED') {
            rows.push({ key: 'w:' + e.id, kind: 'system', status: 'ok', t0: e.timestamp, title: '반려 접수', text: `${UI.who(d.user_id || d.by)}${d.role ? `(${UI.who(d.role)})` : ''} · 사유: ${d.reason || '기록 없음'}`, raw: d });
            break;
          }
          if (HIDDEN(d)) break;
          if (d.type === 'text') { rows.push({ key: 'note:' + e.id, kind: 'note', status: 'ok', t0: e.timestamp, title: 'AI 에이전트의 말', note: UI.clean(UI.idText(d.content || '')) }); break; }
          if (d.type === 'file_artifact') { rows.push({ key: 'file:' + e.id, kind: 'file', status: 'ok', t0: e.timestamp, title: UI.t('trace.file'), text: UI.baseName(d.path || '') || '', fold: [UI.t('trace.response'), pretty(d.content)] }); break; }
          if (d.type === 'evidence') { rows.push({ key: 'ev:' + e.id, kind: 'note', status: 'ok', t0: e.timestamp, title: d.name || '판단 근거', note: UI.clean(UI.idText(d.content || d.method || '')) }); break; }
          rows.push({ key: 'w:' + e.id, kind: 'system', status: 'ok', t0: e.timestamp, title: UI.clean(UI.logText(d.name || '')) || UI.t('stream.working'), text: brief(d.content || d.message || (d.by ? `${UI.who(d.by)}${d.role ? ' · ' + UI.who(d.role) : ''}` : ''), 160), raw: d.content || d.message ? null : d });
          break;
        case 'human_asked':
          rows.push({ key: 'ask:' + e.id, kind: 'ask', status: 'wait', t0: e.timestamp, job: e.job_id, title: UI.t('stream.asked'), note: typeof humanQuestionText === 'function' ? humanQuestionText(d) : (d.text || d.question || ''), options: Array.isArray(d.options) ? d.options.filter(x => typeof x === 'string') : [] });
          break;
        case 'human_response': {
          const ask = rows.find(r => r.kind === 'ask' && r.job === e.job_id); if (ask) ask.status = 'ok';
          rows.push({ key: 'ans:' + e.id, kind: 'answer', status: 'ok', t0: e.timestamp, title: UI.t('stream.answered'), text: d.answer || '' });      // 답하는 사람은 늘 이 PC의 담당자 한 명 — 담당자 id(user:…)를 꼬리에 붙이지 않는다
          break;
        }
        case 'task_completed':
          rows.push({ key: 'done:' + e.id, kind: 'done', status: 'ok', t0: e.timestamp, title: UI.t('stream.done'),
            text: (d.output_keys || []).length ? `${UI.t('trace.outputs')} ${d.output_keys.map(k => hydWords.fieldName(k)).join(', ')}` : brief(d.text, 160),
            fold: d.text && (d.output_keys || []).length ? [UI.t('trace.final'), UI.clean(String(d.text))] : null });
          break;
        case 'task_cancelled':
          rows.push({ key: 'c:' + e.id, kind: 'stop', status: 'fail', t0: e.timestamp, title: e.job_id === 'TASK_CANCEL_REQUESTED' ? UI.t('stream.cancelReq') : e.job_id === 'TASK_CLOSED' ? UI.t('stream.closed') : UI.t('stream.stopped'), text: UI.clean(UI.logText(brief(d.goal || d.reason, 200))) });
          break;
        case 'error':
          if (e.job_id === 'EFFECT_COMPENSATION' && window.hydWords) {
            rows.push({ key: 'err:' + e.id, kind: 'error', status: 'fail', t0: e.timestamp, title: '이전 조치 되돌리기 실패', text: hydWords.effectText(e.job_id, d), raw: d });
            break;
          }
          rows.push({ key: 'err:' + e.id, kind: 'error', status: 'fail', t0: e.timestamp, title: d.name ? UI.clean(d.name) : UI.t('stream.error'), text: UI.clean(d.friendly || d.message || brief(d.raw_error || d.content, 200)), fold: d.raw_error ? [UI.t('raw'), UI.clean(d.raw_error)] : null });
          break;
        default: {
          const name = e.job_id === 'TASK_REVIEW_REQUIRED' ? e.job_id : e.event_type;
          rows.push({ key: 'x:' + e.id, kind: 'system', status: e.job_id === 'TASK_REVIEW_REQUIRED' ? 'wait' : 'ok', t0: e.timestamp, title: UI.eventName(name),
            text: UI.clean(UI.logText(d.message || d.note || d.friendly || d.reason || '') || ((d.assessment || {}).reasons || []).join('; ')), raw: d });
        }
      }
    }
    return rows;
  }

  /* ---------------------------------------------------------------- 모델: 작업 행 하나 → 줄들과 지금 상태 */
  // w: 작업 행, view: { instance, definition }, evs: 그 단계의 기록(시각 차례로 세우고 같은 것은 한 번만)
  function build(w, view, evs) {
    const def = view.definition || {}, seen = new Set();
    const list = evs.filter(e => e && e.id && !seen.has(e.id) && seen.add(e.id)).sort((a, b) => String(a.timestamp || '').localeCompare(String(b.timestamp || '')) || String(a.id).localeCompare(String(b.id)));
    const kind = stepKind(w, def), rows = rowsOf(list, w);
    // 엔진이 작업 행에 남긴 메모(명령을 보냄 …) — 시스템 단계는 제 기록이 없을 수 있다. 「시스템 제출」은 단계가 끝났다는 줄과 같은 말이라 뺀다
    if (kind !== 'agent') String(w.log || '').split(/;\s*/).map(s => s.trim()).filter(s => s && !/^(submitted by sys:|system submitted)/.test(s)).forEach((seg, i) => rows.push({ key: 'log:' + i + ':' + seg.slice(0, 40), kind: 'system', status: 'ok', t0: null, title: UI.clean(UI.logText(seg)), small: true }));
    const live = UI.taskExecution(w, list, view.instance).live, toolsOpen = rows.some(r => r.kind === 'tool' && r.status === 'running');
    const waitText = !live ? '' : w.draft_status === 'HUMAN_ASKED' ? UI.t('trace.asked') : w.status === 'PENDING' ? UI.t('trace.pending') : kind === 'human' ? UI.t('trace.waitHuman') : kind === 'timer' ? UI.t('trace.waitTimer')
      : kind === 'agent' ? (w.status === 'SUBMITTED' ? UI.t('trace.submitted') : w.consumer || rows.length ? (toolsOpen ? '' : UI.t('trace.thinking')) : UI.t('trace.waitAgent')) : w.retry && w.due_date ? `${hhmmss(w.due_date)}에 다시 합니다(${w.retry}번째)` : UI.t('trace.waitSystem');
    return { w, kind, rows, live, waitText, spin: live && !['human', 'timer'].includes(kind) && w.status !== 'PENDING' && w.draft_status !== 'HUMAN_ASKED', running: view.instance?.status === 'RUNNING' };
  }

  /* ---------------------------------------------------------------- HTML */
  const STATE_ICON = { ok: ['check', 'ok'], fail: ['x', 'fail'], skip: ['x', 'skip'], wait: ['pause', 'wait'], ask: ['ask', 'wait'], pending: ['pause', 'wait'], timer: ['timer', 'wait'], idle: ['event', 'idle'], warn: ['warn', 'warn'], blocked: ['warn', 'warn'] };
  function stateMark(state) {
    if (state === 'run' || state === 'running') return spinner();
    const [k, cls] = STATE_ICON[state] || STATE_ICON.idle;
    return `<span class="tr-state ${cls}">${icon(k)}</span>`;
  }
  function durHtml(t0, t1, live) {
    if (t0 && t1) return `<span class="tr-dur">${esc(fmtMs(ts(t1) - ts(t0)))}</span>`;
    if (t0 && live) return `<span class="tr-dur live" data-since="${esc(t0)}">${esc(fmtMs(Date.now() - ts(t0)))}</span>`;
    return '';
  }
  function rowHtml(r, live) {
    const time = r.t0 ? `<time title="${esc(UI.dateTime(r.t0))}">${esc(hhmmss(r.t0))}</time>` : '<time></time>';
    if (r.kind === 'tool') {
      if(r.ioEvent) {const result=UI.toolResult(r.ioEvent,true);r={...r,status:result.status,badge:result.badge,result:result.summary};}
      if(r.inputEvent) r={...r,text:UI.toolAsk(r.inputEvent,true).summary};
      // Dify tool-detail: the line is the toggle; open it for 요청 · 응답 (원문은 여기에만)
      const sec = (title, body) => body ? UI.raw(body, { title, attrs: `data-k="${esc(r.key + ':' + title)}"` }) : '';
      const original=value=>value==null ? '' : typeof value==='string' ? value : JSON.stringify(value,null,2);
      // 같은 것의 「앞부분」과 「전문」을 둘 다 두지 않는다: 보관된 전문이 있으면 그것 하나
      const fullIn = r.inputEvent ? UI.fullToolIOHtml(r.inputEvent,'input') : '', fullOut = r.ioEvent ? UI.fullToolIOHtml(r.ioEvent) : '';
      const io = UI.toolIdentityFold(r.tool) + (fullIn || sec(UI.t('trace.request'), original(r.input))) + (fullOut || sec(UI.t('trace.response'), original(r.output)));
      const mark = r.status === 'running' && live ? spinner('sm') : stateMark(r.status === 'running' ? 'idle' : r.status);
      const line = `<b>${esc(r.title)}</b>${r.text ? `<span class="tr-txt">${esc(r.text)}</span>` : ''}${r.badge ? `<span class="tag" data-tone="${r.status === 'fail' ? 'danger' : r.status === 'ok' ? '' : 'warn'}">${esc(r.badge)}</span>` : ''}${r.t1 ? durHtml(r.t0, r.t1) : r.status === 'running' && live ? durHtml(r.t0, null, true) : ''}`;
      return `<div class="tr-row tr-k-tool ${esc(r.status)}">${time}<span class="tr-mark">${mark}</span><div class="tr-main">
        ${io ? `<details class="tr-tool" data-k="${esc(r.key)}"><summary class="tr-sum"><div class="tr-line">${line}</div>${r.result && r.status !== 'running' ? `<div class="tr-res">${esc(r.result)}</div>` : ''}</summary><div class="tr-io">${io}</div></details>`
          : `<div class="tr-line">${line}</div>${r.result && r.status !== 'running' ? `<div class="tr-res">${esc(r.result)}</div>` : ''}`}${UI.toolIdentityFold(r.tool)}</div></div>`;
    }
    const ic = { start: 'flag', note: 'note', file: 'file', ask: 'ask', answer: 'human', done: 'check', stop: 'x', error: 'warn', system: 'system' }[r.kind] || 'event';
    const body = r.kind === 'note' ? `<blockquote class="tr-note">${esc(r.note.slice(0, 700))}${r.note.length > 700 ? '…' : ''}</blockquote>${r.note.length > 700 ? codeBlock(UI.t('more'), r.note, r.key + ':more') : ''}`
      : r.kind === 'ask' ? `<div class="tr-hitl"><p>${esc(r.note || '')}</p>${r.options && r.options.length ? `<div class="chips">${r.options.map(o => `<span class="badge" data-variant="secondary">${esc(o)}</span>`).join('')}</div>` : ''}</div>` : '';
    return `<div class="tr-row tr-k-${esc(r.kind)} ${esc(r.status)}${r.small ? ' small' : ''}">${time}<span class="tr-mark">${icon(ic, 'k-' + r.kind)}</span><div class="tr-main">
      <div class="tr-line"><b>${esc(r.title)}</b>${r.text ? `<span class="tr-txt">${esc(r.text)}</span>` : ''}</div>${body}${r.evidenceHtml || ''}
      ${r.fold ? codeBlock(r.fold[0], r.fold[1], r.key + ':f') : ''}${r.raw ? codeBlock(UI.t('raw'), pretty(r.raw), r.key + ':raw') : ''}</div></div>`;
  }
  function waitRowHtml(s) {
    if (!s.live || !s.waitText) return '';
    return `<div class="tr-row tr-k-wait"><time></time><span class="tr-mark">${s.spin ? spinner('sm') : icon('pause', 'k-wait')}</span><div class="tr-main"><div class="tr-line"><span class="tr-shimmer">${esc(s.waitText)}</span></div></div></div>`;
  }

  /* ---------------------------------------------------------------- 키 있는 부분 갱신 */
  function patchChildren(box, items, keyOf, htmlOf, make) {
    const want = items.map(keyOf);
    const have = new Map([...box.children].filter(n => n.dataset && n.dataset.key).map(n => [n.dataset.key, n]));
    have.forEach((n, k) => { if (!want.includes(k)) n.remove(); });
    let prev = null;
    items.forEach((it, i) => {
      const k = want[i], html = htmlOf(it);
      let node = have.get(k);
      if (!node) { node = make(it, html); node.dataset.key = k; node.classList.add('tr-new'); setTimeout(() => node.classList.remove('tr-new'), 900); }
      else if (node._html !== html) morph(node, html);
      node._html = html;
      const next = prev ? prev.nextSibling : box.firstChild;
      if (next !== node) box.insertBefore(node, next);
      prev = node;
    });
  }
  // replace the content but keep every <details data-k> the user opened
  function morph(node, html) {
    const open = new Set([...node.querySelectorAll('details[data-k][open]')].map(d => d.dataset.k));
    const scroll = [...node.querySelectorAll('pre')].map(p => p.scrollTop);
    node.innerHTML = html;
    node.querySelectorAll('details[data-k]').forEach(d => { if (open.has(d.dataset.k)) d.open = true; });
    node.querySelectorAll('pre').forEach((p, i) => { if (scroll[i]) p.scrollTop = scroll[i]; });
  }
  const div = (cls, html) => { const d = document.createElement('div'); d.className = cls; d.innerHTML = html; return d; };

  /* ---------------------------------------------------------------- 컨트롤러: mount(host, { workitem(), shown }) → { update(view), ingest(event), model }
     view = { instance, definition, workitems: [그 작업 행], events } — 부르는 쪽(hydLive.agentWork)이 다시 읽을 때마다 준다 */
  function mount(host, opts) {
    const C = { host, view: null, live: new Map(), model: null, raf: 0 };
    host.classList.add('tr');
    host.innerHTML = '<div class="tr-steps" data-tr-steps></div><div class="tr-empty" data-tr-empty></div>';
    C.update = view => { C.view = view; schedule(); };
    C.ingest = e => {
      if (!e || !e.id || C.live.has(e.id) || e.todo_id !== opts.workitem()) return false;
      C.live.set(e.id, e); if (C.live.size > 3000) C.live.delete(C.live.keys().next().value);
      schedule(); return true;
    };
    function schedule() { if (C.raf) return; C.raf = requestAnimationFrame(() => { C.raf = 0; draw(); }); }
    function draw() {
      const w = C.view && C.view.workitems[0]; if (!w) return;
      const pinned = atNewest();                 // 새 줄을 붙이기 전에: 사람이 맨 아래(최신)를 보고 있었는가
      const m = C.model = build(w, C.view, (C.view.events || []).concat([...C.live.values()]));
      const box = host.querySelector('[data-tr-steps]'), items = m.rows.slice(-(opts.shown || 60)).map(r => ({ r }));
      if (m.live && m.waitText) items.push({ wait: m });
      patchChildren(box, items, x => x.wait ? 'wait-now' : x.r.key, x => x.wait ? waitRowHtml(x.wait) : rowHtml(x.r, m.live), (x, html) => div('tr-item', html));
      host.querySelector('[data-tr-empty]').innerHTML = items.length ? '' : UI.empty(UI.t('trace.empty'), UI.t('trace.emptySub'), 'compact');
      followNewest(box, pinned);
    }
    // 처리 과정이 든 스크롤 칸(화면 전체 main 은 아니다 — 진행 중인 처리 건을 열면 화면이 저절로 내려가 맨 위의 「내가 할 일」이 가려지던 결함)
    function scroller() {
      if (typeof getComputedStyle !== 'function') return null;
      let sc = host;
      while (sc && sc !== document.body && !(sc.scrollHeight > sc.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
      return !sc || sc === document.body || sc.tagName === 'MAIN' ? null : sc;
    }
    // 사람이 최신 줄(맨 아래)을 보고 있었는가. 위로 올려 앞 줄을 읽는 중이면 false — 새 줄이 붙어도 읽던 자리를 끌어내리지 않는다
    function atNewest() { const sc = scroller(); return !sc || sc.scrollHeight - sc.scrollTop - sc.clientHeight < 48; }
    function followNewest(box, pinned) {
      if (!pinned) return;
      if (!box.querySelector('.tr-new') || !C.model || !C.model.running) return;
      const sc = scroller(); if (sc) sc.scrollTop = sc.scrollHeight;
    }
    C.draw = draw;
    TR.mounted.add(C);
    return C;
  }
  /* ---------------------------------------------------------------- 1초 시계: 걸린 시간 (다시 그리지 않고 글자만) */
  const TR = { mounted: new Set() };
  setInterval(() => {
    if (typeof document === 'undefined' || !document.querySelectorAll) return;
    const now = Date.now();
    document.querySelectorAll('[data-since]').forEach(n => { const t = ts(n.dataset.since); if (t != null) n.textContent = fmtMs(now - t); });
    TR.mounted.forEach(C => { if (!C.host.isConnected) TR.mounted.delete(C); });
  }, 1000);
  // every pushed SSE event goes to every mounted trace (each filters by its own instance / work item)
  function onEvent(e) { TR.mounted.forEach(C => C.ingest(e)); }
  window.addEventListener('hyd-tool-payload',()=>TR.mounted.forEach(C=>{if(C.host.isConnected)C.draw();}));

  window.hydTrace = { mount, build, rowsOf, publicNotes, onEvent, fmtMs, outBrief, hhmmss, icon, spinner, rowHtml, waitRowHtml, TR };
})();
