/* 흐름 그림 — bpmn-js NavigatedViewer(보기 전용)로 그린다(디자인 기준 6-2). 포털은 그리지 않는다: 그림의 모양과 배치는 bpmn.io 에서 그린 그대로이고,
   여기서는 색(밝은 캔버스 — 흰 상자 · 회색 선)과 처리 건의 상태 표시(끝남 · 지금 · 남음 · 멈춤)만 얹는다. loaded after instanceSteps.js(단계 상태 규칙 hydSteps).

   그림의 원본(xmlOf):
     ① 포털로 가져와 등록한 흐름(정의에 bpmnImport 가 있다) — GET /api/flows/{id}/versions/{v}/bpmn 이 준 .bpmn 원본.
        배치 정보(BPMNDiagram)가 없으면 hydBpmnLayout.ensureLayout 으로 자동 배치하고 그 사실을 그림 위에 알린다.
     ② 그림 원본 없이 정의(JSON)로만 등록된 흐름 — 정의의 단계 · 갈림 · 선으로 BPMN XML 을 만들고(defToXml) 자동 배치한다. 그 사실도 그림 위에 알린다.
   처리 건 화면(instances.js)이 쓰는 것:
     pathModel(def, workitems, instance)   지나온 단계와 남은 길(「몇 단계 가운데 몇 번째」 · 「남은 단계」 줄)
     show(host, { key, title, load, marks, onPick })  흐름 화면(flows.js)의 흐름 그림: 그림이 차례표다 — 정한 단계는 초록, 지금 정할 단계는 주황(marks), 상자를 누르면 그 단계의 옆 판이 열린다(onPick).
                                            축소 · 확대 · 화면에 맞춤 · 전체 흐름 보기
     forget(흐름 id)                        지우거나 되돌린 흐름의 그림을 잊는다(같은 이름 · 같은 판본 번호를 다시 쓰면 지운 그림이 보였다)
     mount(host, view, { mine, onPick })    처리 건의 흐름 그림 캔버스: 지금 단계가 왼쪽 40 % 자리에 오게 열고, 축소 · 확대 · 지금 단계로 · 전체 흐름(큰 대화상자)
   2초마다 다시 읽어도 같은 처리 건이면 그림을 다시 싣지 않는다 — 상태 표시만 바꾸고, 끌어 옮긴 자리와 배율은 그대로 둔다. 지금 단계가 바뀐 때에만 그 단계로 옮긴다. */
(function () {
  const e = s => esc(s);
  const cv = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

  /* ---------------------------------------------------------------- 지나온 단계와 남은 길(그림과 상관없이 정의 · 작업 행으로 계산) */
  function pathModel(def, workitems, instance) {
    const roles = new Map((def.roles || []).map(r => [r.name, r.endpoint]));
    const acts = new Map((def.activities || []).map(a => [a.id, a]));
    const events = new Map((def.events || []).map(x => [x.id, x]));
    const gateways = new Set((def.gateways || []).map(g => g.id));
    const next = new Map();
    (def.sequences || []).forEach(q => { if (!next.has(q.source)) next.set(q.source, []); next.get(q.source).push(q); });
    // 지나온 단계: 활동마다 가장 최근 작업 행 하나(다시 수행하면 마지막 회차), 시작한 차례대로. 예정(TODO)과 엔진이 시작 전에 취소한 가지는 지나온 것이 아니다
    const latest = latestRows(workitems, id => acts.has(id));
    const order = Object.fromEntries((def.activities || []).map((a, i) => [a.id, i]));
    const passed = [...latest.values()].sort((a, b) => String(a.start_date || '').localeCompare(String(b.start_date || '')) || order[a.activity_id] - order[b.activity_id]);
    const finished = !!instance && ['COMPLETED', 'CANCELLED'].includes(instance.status);
    const who = a => { const ep = a.agent || roles.get(a.role) || ''; return ep === 'sys:agent' || /^agent:/.test(ep) || a.orchestration === 'cliagents' ? 'agent' : /^role:|^user:/.test(ep) ? 'human' : 'system'; };
    const nodes = passed.map(w => ({ id: w.activity_id, wid: w.id, name: acts.get(w.activity_id).name, state: rowState(w), who: who(acts.get(w.activity_id)), role: acts.get(w.activity_id).role || '' }));
    // 남은 길: 지금 단계(없으면 마지막으로 지나온 단계)에서 **정해진 데까지만** 잇는다. 길이 갈리는 곳(나가는 선이 둘 이상인 갈림)을 만나면 거기서 멈추고,
    // 그 뒤는 가지마다 따로 적는다(fork) — 어느 가지로 갈지는 아직 나지 않은 결과(승인 · 반려, 효과 확인의 판정)가 정한다. 한 길을 골라 끝까지 지어 적지 않는다
    let end = null, fork = null;
    const gwName = new Map((def.gateways || []).map(g => [g.id, g.name || '']));
    const outsOf = id => (next.get(id) || []).filter(q => !(events.get(q.target) || {}).attachedTo);
    // 한 점에서 앞으로: 단계 이름을 모으다가 갈림(more) · 끝 이벤트(end) · 이미 지나온 곳에서 멈춘다
    const walk = (from, seen) => {
      const steps = []; let cur = from, more = null, stop = null;
      for (let guard = 0; cur && guard < 200; guard++) {
        if (seen.has(cur)) break;
        seen.add(cur);
        if (acts.has(cur)) { const a = acts.get(cur); steps.push({ id: cur, name: a.name, state: 'todo', who: who(a), role: a.role || '' }); }
        else if ((events.get(cur) || {}).type === 'endEvent') { stop = events.get(cur); break; }
        const outs = outsOf(cur);
        if (outs.length > 1) { more = { id: cur, name: gwName.get(cur) || '', outs }; break; }
        cur = outs[0] && outs[0].target;
      }
      return { steps, more, end: stop };
    };
    if (finished) end = events.get(instance.end_event) || null;
    else {
      const live = nodes.filter(n => n.state === 'now' || n.state === 'hold');
      const at = (live[live.length - 1] || nodes[nodes.length - 1] || {}).id || ((def.events || []).find(x => x.type === 'startEvent') || {}).id;
      const seen = new Set(nodes.map(n => n.id));
      seen.delete(at);
      const ahead = at ? walk(at, seen) : { steps: [], more: null, end: null };
      ahead.steps.filter(x => x.id !== at).forEach(x => nodes.push(x));
      end = ahead.end;
      if (ahead.more) fork = { name: ahead.more.name, branches: ahead.more.outs.map(q => {
        const b = walk(q.target, new Set(seen));
        return { label: q.name || (q.condition ? '' : '그 밖'), steps: b.steps.map(x => x.name), more: b.more ? b.more.name : null, end: b.end ? b.end.name || '' : null };
      }) };
    }
    const start = (def.events || []).find(x => x.type === 'startEvent') || null;
    return { nodes, start, end, fork, finished, started: latest.size > 0 };
  }
  function latestRows(workitems, known) {
    const latest = new Map();
    // 다시 수행으로 새 차수가 열리면 앞 차수의 닫힌 줄(취소됨)은 지금의 상태가 아니다 — 그 줄을 「멈춤」으로 세면 머리 줄과 그림이 지금 단계 대신 옛 줄을 가리킨다
    const maxGen = Math.max(0, ...(workitems || []).map(w => w.generation || 0));
    (workitems || []).forEach(w => {
      if (!known(w.activity_id) || w.status === 'TODO') return;
      if (w.status === 'CANCELLED' && (w.generation || 0) < maxGen) return;
      if (UI.neverReached(w)) return;      // 가지 않은 길의 단계는 지나온 것이 아니다(그림에서 남음으로 흐리게)
      const o = latest.get(w.activity_id);
      if (!o || (w.generation || 0) > (o.generation || 0) || ((w.generation || 0) === (o.generation || 0) && String(w.start_date || '') >= String(o.start_date || ''))) latest.set(w.activity_id, w);
    });
    return latest;
  }
  // 닿았다가 취소된 단계(승인 전에 경보가 풀려 건이 닫힘 · 다른 갈래가 먼저 끝남)는 멈춤이 아니다 — cancel: 그림에서는 남음과 같은 보통 모양이고 빨간 테 · 「멈춤」 꼬리표를 달지 않는다
  const rowState = w => w.draft_status === 'FAILED' || w.status === 'FAILED' ? 'fail' : w.status === 'CANCELLED' ? 'cancel' : hydSteps.stepStateOf(w.status) === 'current' ? (w.status === 'PENDING' ? 'hold' : 'now') : 'done';

  /* ---------------------------------------------------------------- 요소마다의 상태: 끝남(done) · 지금(now) · 보류(hold) · 멈춤(fail) · 남음(todo)
     단계는 가장 최근 작업 행의 상태, 갈림과 선은 실제로 지나간 것만 끝남(가지 않은 가지는 남음으로 흐리게), 끝 이벤트는 흐름이 닿은 것만 끝남. */
  // 갈림에서 간 선. rec = 그 갈림을 지나게 한 작업 행의 판정 기록(gateway_decisions — engine._judge 가 이어진 갈림까지 하나씩 적는다). 고르는 규칙은 엔진(_allowed_targets)과 같다:
  // 배타 갈림은 참인 선 하나(여럿이면 priority, 그다음 id), 없으면 기본 선. 그 밖의 갈림은 조건이 없거나 참인 선 모두
  function takenOf(type, rec, outs) {
    if ((type || 'exclusiveGateway') !== 'exclusiveGateway') return outs.filter(q => (rec.sequences[q.id] || { eval: true }).eval);
    const rank = q => Number(((typeof q.properties === 'string' ? JSON.parse(q.properties) : q.properties) || {}).priority || 0);
    const hit = outs.filter(q => rec.selected.includes(q.id)).sort((a, b) => rank(a) - rank(b) || (a.id < b.id ? -1 : 1))[0];
    return outs.filter(q => q.id === (hit ? hit.id : rec.default));
  }
  function marksOf(view) {
    const def = view.definition || {}, inst = view.instance || {}, st = {};
    const ids = new Set([...(def.activities || []), ...(def.events || []), ...(def.gateways || [])].map(x => x.id));
    const latest = latestRows(view.workitems, id => ids.has(id));
    const evIds = new Set((def.events || []).map(x => x.id));
    // 이벤트(경계 타이머 등)의 작업 행은 울렸을 때(끝났을 때)만 지나간 것이다 — 걸어 둔 타이머를 「지금」으로 그리지 않는다
    latest.forEach((w, id) => { const s = rowState(w); if (!evIds.has(id) || s === 'done') st[id] = s; });
    const start = (def.events || []).find(x => x.type === 'startEvent');
    const started = latest.size > 0 || inst.status === 'RUNNING' || inst.status === 'COMPLETED';
    if (start && started) st[start.id] = 'done';
    const now = [...latest.entries()].filter(([id, w]) => !evIds.has(id) && ['now', 'hold', 'fail'].includes(rowState(w)) && w.status !== 'CANCELLED')
      .sort((a, b) => String(a[1].start_date || '').localeCompare(String(b[1].start_date || ''))).map(([id]) => id);
    // 끝은 갈래마다 하나씩 닿는다(엔진이 닿을 때마다 적는다 — engine._advance end_arrivals). 처리 건의 end_event 는 본 흐름의 끝 하나라(engine.where_ended), 그것만 칠하면 승인을 기다리는 동안 갈라져 나간
    // 알림 길의 끝이 끝까지 「남음」이어서 이미 간 알림이 아직 안 간 것으로 읽혔다(2026-12-26 9회차). 다만 지금 단계가 앞으로 닿을 수 있는 끝은 아직 남음이다 — 알림 길을 본 흐름의 끝으로
    // 모은 그림에서는 승인을 기다리는데 「처리 완료」가 끝남으로 보인다
    const reached = new Set(((inst.flow_state || {}).end_arrivals || []).map(a => a.event)), ahead = new Set();
    const go = id => { if (ahead.has(id)) return; ahead.add(id); (def.sequences || []).forEach(q => { if (q.source === id) go(q.target); }); };
    now.forEach(go);
    reached.forEach(id => { if (!ahead.has(id)) st[id] = 'done'; });
    // 지나온 길: 끝난 곳에서 나가는 선을 따라간다. 갈림은 작업 행이 없어 앞 단계의 행에 적힌 대로 간다 — 양 끝만 보고 짐작하면 이어진 갈림은 서로를 기다려 칠해지지 않고,
    // 같은 단계로 들어가는 가지 않은 선까지 칠해진다(2026-12-26 10회차: 승인? → 300만 원 이하?). 기록이 없는 갈림(시작 바로 뒤 — 시작에는 작업 행이 없다)만 지나간 곳으로 이어지는 선을 간 것으로 본다
    const gates = new Map((def.gateways || []).map(g => [g.id, g]));
    const walk = (id, log, seen) => {      // 하나라도 지나갔으면 true
      const g = gates.get(id), outs = (def.sequences || []).filter(q => q.source === id);
      if (g && g.type === 'parallelGateway' && !judged.has(id) && (def.sequences || []).filter(q => q.target === id).length > 1) return false;
      return (g && log[id] ? takenOf(g.type, log[id], outs) : outs).filter(q => {
        const on = !gates.has(q.target) ? !!st[q.target] || reached.has(q.target) : !seen.has(q.target) && (walk(q.target, log, new Set([...seen, q.target])) || !!log[q.target]);
        if (on) { st[q.id] = 'done'; if (gates.has(q.target)) st[q.target] = 'done'; }
        return on;
      }).length > 0;
    };
    // 되돌아가는 흐름에서는 한 단계를 여러 번 끝낸다 — 지금 차수의 끝난 행마다 그때 간 길이 있다. 울리지 않은 타이머는 끝난 행이 없어 그 선도 칠하지 않는다
    const logsOf = id => (latest.has(id) ? view.workitems.filter(w => w.activity_id === id && (w.generation || 0) === (latest.get(id).generation || 0) && rowState(w) === 'done').map(w => w.gateway_decisions || {}) : [{}]);
    const logs = Object.keys(st).filter(id => st[id] === 'done').flatMap(id => logsOf(id).map(log => [id, log]));
    // 나란히 간 길이 모이는 갈림은 마지막에 닿은 길이 열고, 그 길의 행에만 적힌다. 어디에도 적히지 않았으면 아직 기다리는 중이다 — 그 뒤의 끝에 다른 길이 먼저 닿았어도 지나온 것이 아니다
    const judged = new Set(logs.flatMap(([, log]) => Object.keys(log)));
    logs.forEach(([id, log]) => walk(id, log, new Set()));
    // 끝난 건에서 그림이 처음 보일 자리: 마지막으로 지나온 단계(끝 이벤트 바로 앞)
    const lastDone = [...latest.entries()].filter(([id, w]) => !evIds.has(id) && rowState(w) === 'done').sort((a, b) => String(a[1].end_date || a[1].start_date || '').localeCompare(String(b[1].end_date || b[1].start_date || ''))).map(([id]) => id).pop() || null;
    return { st, now, finished: ['COMPLETED', 'CANCELLED'].includes(inst.status), end: inst.end_event || null, lastDone };
  }

  /* ---------------------------------------------------------------- 그림 원본 */
  const xa = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  /* 정의의 id ↔ 그림(XML)의 id — 대응은 이 한 곳이다.
     정의로만 등록된 흐름의 id 는 task:draft · seq:0 처럼 쌍점을 품는다. XML 의 id 에는 쌍점을 쓸 수 없어(접두사가 붙은 이름으로 읽힌다) 그대로 쓰면
     bpmn-js 가 선의 양 끝을 찾지 못해 선이 하나도 그려지지 않고, 자동 배치 부품도 멈춘다. XML 에 쓸 수 없는 글자를 _x<코드>_ 로 바꾼다.
     XML 에 그대로 쓸 수 있는 id(가져온 그림의 id)는 바뀌지 않는다. 그림을 만드는 쪽(defToXml)과 상태 표시 · 누름을 잇는 쪽(paint · focus · onPick)이 모두 이 둘을 쓴다 */
  const DEF_ID = new Map();
  function xid(id) {
    const s = String(id ?? '');
    if (/^[A-Za-z_][A-Za-z0-9_.-]*$/.test(s)) return s;
    const x = (/^[A-Za-z_]/.test(s) ? '' : '_') + s.replace(/[^A-Za-z0-9_.-]/g, c => `_x${c.codePointAt(0).toString(16)}_`);
    DEF_ID.set(x, s);
    return x;
  }
  const defIdOf = x => (DEF_ID.has(x) ? DEF_ID.get(x) : x);
  // 정의(JSON) → BPMN XML(배치 정보 없음). 이름은 화면 이름 사전(UI.flowName)을 거친다. 경계 이벤트는 붙은 단계와 멈춤 여부를 그대로 싣는다
  function defToXml(def) {
    const pid = 'Process_' + String(def.processDefinitionId || 'flow').replace(/[^A-Za-z0-9_]/g, '_');
    const name = n => n ? ` name="${xa(UI.flowName(n))}"` : '';
    const xa_id = id => xa(xid(id));
    const TASK = { userTask: 'userTask', serviceTask: 'serviceTask', scriptTask: 'scriptTask', manualTask: 'manualTask', task: 'task' };
    const evDef = x => x.eventDefinition === 'timer' ? '<bpmn:timerEventDefinition/>' : x.eventDefinition === 'message' ? '<bpmn:messageEventDefinition/>' : '';
    const parts = [];
    (def.events || []).forEach(x => {
      if (x.type === 'boundaryEvent' || x.attachedTo) parts.push(`<bpmn:boundaryEvent id="${xa_id(x.id)}"${name(x.name)} attachedToRef="${xa_id(x.attachedTo)}"${x.cancelActivity === false ? ' cancelActivity="false"' : ''}>${evDef(x)}</bpmn:boundaryEvent>`);
      else if (x.type === 'endEvent') parts.push(`<bpmn:endEvent id="${xa_id(x.id)}"${name(x.name)}/>`);
      else if (x.type === 'startEvent') parts.push(`<bpmn:startEvent id="${xa_id(x.id)}"${name(x.name)}>${evDef(x)}</bpmn:startEvent>`);
      else parts.push(`<bpmn:intermediateCatchEvent id="${xa_id(x.id)}"${name(x.name)}>${evDef(x)}</bpmn:intermediateCatchEvent>`);
    });
    (def.activities || []).forEach(a => { const t = TASK[a.type] || 'task'; parts.push(`<bpmn:${t} id="${xa_id(a.id)}"${name(a.name)}/>`); });
    (def.gateways || []).forEach(g => { const t = /^(exclusive|parallel|inclusive|eventBased)Gateway$/.test(g.type || '') ? g.type : 'exclusiveGateway'; parts.push(`<bpmn:${t} id="${xa_id(g.id)}"${name(g.name)}/>`); });
    const ids = new Set([...(def.events || []), ...(def.activities || []), ...(def.gateways || [])].map(x => x.id));
    (def.sequences || []).filter(q => ids.has(q.source) && ids.has(q.target)).forEach((q, i) =>
      parts.push(`<bpmn:sequenceFlow id="${xa_id(q.id || `Flow_${i}`)}"${q.name ? ` name="${xa(UI.flowSeq(q.name) || q.name)}"` : ''} sourceRef="${xa_id(q.source)}" targetRef="${xa_id(q.target)}"/>`));
    return `<?xml version="1.0" encoding="UTF-8"?><bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" id="D_${pid}" targetNamespace="http://bpmn.io/schema/bpmn"><bpmn:process id="${pid}"${name(def.processDefinitionName)} isExecutable="false">${parts.join('')}</bpmn:process></bpmn:definitions>`;
  }
  // 기본 제공 흐름의 그림은 AI가 맡은 단계도 사람 단계와 같은 상자(userTask)로 그려져 있어 「AI 에이전트」 칸의 「인계안 작성」에 사람 그림이 붙었다. 누가 하는지는 정의가 안다 —
  // 그 상자만 표시 없는 상자(task)로 바꿔 그린다. 내가 bpmn.io 에서 그린 그림(bpmnImport)은 그린 그대로다. 내려받는 그림 파일은 바뀌지 않는다
  function agentBoxes(xml, def) {
    const ids = def.bpmnImport ? [] : (def.activities || []).filter(a => a.agentMode || a.orchestration === 'cliagents').map(a => xid(a.id));
    if (!ids.length) return xml;
    const doc = new DOMParser().parseFromString(xml, 'application/xml');
    [...doc.getElementsByTagNameNS('*', 'userTask')].filter(n => ids.includes(n.getAttribute('id'))).forEach(n => {
      const box = doc.createElementNS(n.namespaceURI, (n.prefix ? n.prefix + ':' : '') + 'task');
      [...n.attributes].forEach(a => box.setAttributeNS(a.namespaceURI, a.name, a.value)); box.append(...n.childNodes); n.replaceWith(box);
    });
    return new XMLSerializer().serializeToString(doc);
  }
  // 그림 원문 하나({ xml, source, note? }) → 배치 정보가 없으면 자동으로 놓은 것({ …, laidOut: true }). 이미 놓인 것은 그대로 돌려준다
  async function laidOutSrc(src) {
    if (/<(\w+:)?BPMNDiagram[\s>]/.test(src.xml)) return { laidOut: false, ...src };
    await UI.need('bpmn-layout');
    const laid = await hydBpmnLayout.ensureLayout(src.xml);
    return { ...src, xml: laid.xml, laidOut: laid.laidOut };
  }
  // 흐름 판본마다 한 번만 읽고 배치한다(같은 Promise). 실패하면 지워 다음에 다시 읽는다
  const XML = new Map();
  function xmlOf(def) {
    const key = `${def.processDefinitionId}@${def.version}`;
    if (XML.has(key)) return XML.get(key);
    const job = (async () => {
      // 모든 흐름에서 서버에 그림 원본을 묻는다(가져온 흐름의 .bpmn, 기본 제공 흐름의 사람이 배치한 그림). 200 이면 그 그림을 쓰고, 그림이 없으면(204 · 404) 정의에서 만들어 자동으로 놓는다.
      // 그 밖의 상태는 오류다(조용히 자동 배치로 떨어지지 않는다). 서버는 그림의 id 를 xid 규칙(task:draft → task_x3a_draft)으로 바꿔 내준다 — 받은 그림을 쓸 때는
      // 정의의 모든 id 에 xid 를 불러 정의 id ↔ 그림 id 대응(DEF_ID)을 채운다(정의에서 만들 때는 defToXml 이 같은 일을 한다). 상태 표시 · 누름(defIdOf)이 이 대응을 쓴다
      let xml, source = 'definition';
      const r = await fetch(`${API.process}/api/flows/${encodeURIComponent(def.processDefinitionId)}/versions/${encodeURIComponent(def.version)}/bpmn`);
      if (r.status === 200) {
        xml = await r.text(); source = 'file';
        if (!/^\s*</.test(xml)) throw new Error('흐름 그림 원본이 BPMN이 아닙니다(서버가 다른 것을 돌려주었습니다)');
        ['events', 'activities', 'gateways', 'sequences'].forEach(k => (def[k] || []).forEach(x => { if (x && x.id != null) xid(x.id); }));
      }
      else if (r.status !== 204 && r.status !== 404) throw new Error(`흐름 그림 원본을 읽지 못했습니다(${r.status})`);
      if (!xml) xml = defToXml(def);
      return laidOutSrc({ xml: agentBoxes(xml, def), source });
    })();
    XML.set(key, job);
    job.catch(() => XML.delete(key));
    return job;
  }

  const forget = id => { [...XML.keys()].forEach(k => { if (!id || k.startsWith(id + '@')) XML.delete(k); }); };
  window.addEventListener('hyd-config-reset', () => forget());

  /* ---------------------------------------------------------------- 그리기 */
  const viewerOptions = (container, font = 13) => ({ container, bpmnRenderer: { defaultFillColor: cv('--cv-node'), defaultStrokeColor: cv('--cv-edge'), defaultLabelColor: cv('--cv-ink') },
    textRenderer: { defaultStyle: { fontFamily: 'Pretendard Variable, sans-serif', fontSize: font }, externalStyle: { fontSize: font - 1 } } });
  // 그림 원문(배치 정보)에서 그림이 차지하는 폭과 높이 — 글자 크기와 그림 칸의 높이를 그리기 전에 정한다
  function sizeOf(xml) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    const num = (s, k) => Number((new RegExp(`\\b${k}="(-?[\\d.]+)"`).exec(s) || [])[1]);
    for (const [s] of xml.matchAll(/<(?:\w+:)?Bounds\b[^>]*>/g)) { const x = num(s, 'x'), y = num(s, 'y'), w = num(s, 'width'), h = num(s, 'height'); if ([x, y, w, h].some(Number.isNaN)) continue;
      x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x + w); y1 = Math.max(y1, y + h); }
    return x1 > x0 ? { width: x1 - x0, height: y1 - y0 } : null;
  }
  // 이름표의 자리(BPMNLabel)는 bpmn.io 가 제 글자 크기(11px)에 딱 맞게 적어 둔 폭이다. 여기서는 글자를 더 크게 그리므로 그대로 두면 「승인」이 「승 / 인」으로 한 글자씩 꺾인다 —
  // 글자가 커진 만큼 자리도 넓힌다. 이름표가 붙은 요소 쪽의 변은 그대로 두고 바깥쪽으로 넓혀, 넓힌 자리가 그 요소를 덮지 않게 한다
  function roomyLabels(xml, font) {
    const doc = new DOMParser().parseFromString(xml, 'application/xml'), k = font / 11 * 1.12, bounds = n => [...n.children].find(c => c.localName === 'Bounds');
    const read = b => ['x', 'y', 'width', 'height'].map(a => Number(b.getAttribute(a)));
    [...doc.getElementsByTagNameNS('*', 'BPMNLabel')].forEach(label => {
      const b = bounds(label), on = bounds(label.parentNode); if (!b) return;
      const [x, y, w, h] = read(b), dw = w * (k - 1), dh = h * (k - 1), [ox, oy, ow, oh] = on ? read(on) : [];
      const from = (at, size, host, room, grow) => (on && at >= host + room - 4 ? at : on && at + size <= host + 4 ? at - grow : at - grow / 2);
      b.setAttribute('x', from(x, w, ox, ow, dw)); b.setAttribute('y', from(y, h, oy, oh, dh)); b.setAttribute('width', w + dw); b.setAttribute('height', h + dh);
    });
    return new XMLSerializer().serializeToString(doc);
  }
  /* 상자 안의 이름은 상자를 넘지 않는다. 줄여 보이는 만큼 글자를 키워 그리므로(PLAN_FONT) 긴 이름(「정비 요청 등록 · 생산팀 알림」)은 네 줄이 되어 상자 밖으로 나가고, 왼쪽 위의 종류 표시(사람 · 톱니)를 덮었다.
     상자마다 들어가는 가장 큰 글자로 다시 적되, 덜 꺾이는 크기가 조금만 작으면(FIT.near 배까지, 그림 글자의 FIT.even 배 아래로는 아니다) 그 크기를 쓴다 — 더 줄이면 그 상자만 작은 글자로 튄다. 세 줄이 넘고 첫 줄이 종류 표시에 닿으면 그 아래로 내려 적는다 */
  const FIT = { min: 11, near: 0.84, even: 0.8, pad: 3, mark: { wide: 21, down: 13 } }, TAIL = /^(.{2,})(에게서|에게|에서|으로|까지|부터)$/;
  let pen = null;      // 글자 폭을 재는 붓 — 처음 쓸 때 만든다(이 파일의 상태 판정은 화면 없이도 돈다)
  // 이름을 폭에 맞춰 줄로 나눈다. bent: 0 낱말마다 통째 · 1 조사 앞에서 꺾임(「생산관리자 / 에게」) · 2 낱말 가운데서 꺾임
  function wrapName(words, size, room) {
    pen = pen || document.createElement('canvas').getContext('2d'); pen.font = `${size}px "Pretendard Variable", sans-serif`;
    const wide = t => pen.measureText(t).width, lines = []; let line = '', bent = 0;
    const put = w => {
      if (line && wide(`${line} ${w}`) <= room) { line += ' ' + w; return; }
      if (line) lines.push(line);
      line = w; if (wide(w) <= room) return;
      const tail = TAIL.exec(w); let cut = w.length - 1;
      if (tail && wide(tail[1]) <= room) { bent = Math.max(bent, 1); cut = tail[1].length; } else { bent = 2; while (cut > 1 && wide(w.slice(0, cut)) > room) cut--; }
      line = w.slice(0, cut); lines.push(line); line = ''; put(w.slice(cut));
    };
    words.forEach(put); lines.push(line);
    return { lines, bent, first: wide(lines[0]) };
  }
  function fitLabels(viewer, font) {
    const T = viewer.get('textRenderer'), reg = viewer.get('elementRegistry');
    reg.filter(el => isBox(el) && !frame(el) && el.businessObject.name).forEach(el => {
      const old = reg.getGraphics(el).querySelector('.djs-visual > .djs-label'); if (!old) return;
      const words = String(el.businessObject.name).trim().split(/\s+/), best = [];      // best[k]: k 만큼까지 꺾어도 될 때 들어가는 가장 큰 글자
      for (let size = font; size >= FIT.min && !best[0]; size--) {
        const w = wrapName(words, size, el.width - 2 * FIT.pad), top = el.type !== 'bpmn:Task' && w.lines.length > 2 && (el.width - w.first) / 2 < FIT.mark.wide ? FIT.mark.down : 0;
        if (w.lines.length * size * 1.2 > el.height - top - 4 && size > FIT.min) continue;
        [0, 1, 2].forEach(k => { if (!best[k] && w.bent <= k) best[k] = { ...w, size, top }; });
      }
      const w = best.find(x => x && x.size >= Math.max(best[2].size * FIT.near, font * FIT.even)) || best[2], text = T.createText(w.lines.join('\n'), { box: { width: el.width, height: el.height - w.top }, align: 'center-middle', padding: 0, style: { fontSize: w.size, fill: cv('--cv-ink') } });
      if (w.top) text.setAttribute('transform', `translate(0 ${w.top})`);
      text.setAttribute('class', 'djs-label'); old.replaceWith(text);
    });
  }
  /* 이름표가 다른 이름표 · 상자 · 차선 이름과 포개지면 비켜 놓는다. bpmn.io 가 제 글자 크기(11px)에 맞춰 둔 자리에 더 큰 글자를 놓아 생기는 겹침이다(교대 그림: 시계의 「30분」과 갈림의 「이어받나?」가 한 덩어리로
     읽혔다). 그림 파일과 요소는 그대로이고 화면에 놓는 자리만 옮긴다. 겹친 것을 막 벗어나는 자리 → 붙은 요소의 아래 · 위 · 옆 차례로, 선도 지나지 않는 빈 자리를 고르고, 없으면 두 줄로 접어 다시 찾는다. 옆으로 나란한 두 이름표는 APART 만큼 떨어뜨린다 — 바짝 붙으면
     「30분 이어받나?」 한마디로 읽힌다 */
  const APART = 14, GAP = 4;       // 이름표끼리 · 이름표와 상자나 선 사이에 둘 틈(그림 단위)
  function tidyLabels(viewer) {
    const reg = viewer.get('elementRegistry'), all = reg.getAll(), hits = (a, b, m = 1) => a.x + m < b.x + b.width && b.x + m < a.x + a.width && a.y + m < b.y + b.height && b.y + m < a.y + a.height;
    const lanes = all.filter(el => /^bpmn:(Lane|Participant)$/.test(el.type)).map(el => ({ x: el.x, y: el.y, width: 30, height: el.height }));      // 차선 이름이 서 있는 왼쪽 띠
    const bodies = all.filter(el => !skip(el) && !frame(el) && !el.waypoints);
    const lines = all.filter(el => el.waypoints).flatMap(el => el.waypoints.slice(1).map((p, i) => { const o = el.waypoints[i]; return { x: Math.min(o.x, p.x) - 1, y: Math.min(o.y, p.y) - 1, width: Math.abs(o.x - p.x) + 2, height: Math.abs(o.y - p.y) + 2 }; }));
    const labels = all.filter(el => el.type === 'label' && el.businessObject.name).map(el => { const g = reg.getGraphics(el), t = g.querySelector('text'), b = t && t.getBBox(); return b && b.width ? { el, g, dx: b.x, dy: b.y, x: el.x + b.x, y: el.y + b.y, width: b.width, height: b.height } : null; }).filter(Boolean);
    // 이름을 두 줄로 접는다(두 줄의 폭이 가장 비슷한 띄어쓰기에서). 한 낱말이면 접을 수 없다
    const fold = L => {
      const words = String(L.el.businessObject.name).trim().split(/\s+/), T = viewer.get('textRenderer'), style = T.getExternalStyle(), old = L.g.querySelector('text'); if (words.length < 2) return false;
      pen = pen || document.createElement('canvas').getContext('2d'); pen.font = `${style.fontSize}px "Pretendard Variable", sans-serif`;
      const halves = words.slice(1).map((_, i) => [words.slice(0, i + 1).join(' '), words.slice(i + 1).join(' ')]).map(two => ({ two, wide: Math.max(...two.map(t => pen.measureText(t).width)) })).sort((a, b) => a.wide - b.wide)[0];
      const text = T.createText(halves.two.join('\n'), { box: { width: halves.wide + 2, height: L.height * 2 }, align: 'center-top', padding: 0, style: { ...style, fill: cv('--cv-ink') } });
      text.setAttribute('class', 'djs-label'); old.replaceWith(text);
      const b = text.getBBox(), cx = L.x + L.width / 2; Object.assign(L, { dx: b.x, dy: b.y, width: b.width, height: b.height, x: cx - b.width / 2 });
      return true;
    };
    const place = (L, x, y) => { L.x = x; L.y = y; L.g.setAttribute('transform', `matrix(1 0 0 1 ${x - L.dx} ${y - L.dy})`); };
    const settle = L => {
      const host = L.el.labelTarget, own = host && !host.waypoints ? host : null, w = L.width, t = L.height, others = [...bodies.filter(b => b !== own), ...lanes];
      const over = at => [...others.filter(o => hits(at, o, -GAP)), ...labels.filter(o => o !== L && hits({ ...at, x: at.x - APART, width: at.width + 2 * APART }, o))];
      const crossed = at => lines.filter(l => hits(at, l)), at = over(L), on = crossed(L); if (!at.length && !on.length) return true;
      const near = [...at, ...on].flatMap(o => { const gap = o.el ? APART + 1 : GAP + 1; return [[o.x + o.width + gap, L.y], [o.x - w - gap, L.y], [L.x, o.y + o.height + GAP + 1], [L.x, o.y - t - GAP - 1]]; }).sort((a, b) => Math.hypot(a[0] - L.x, a[1] - L.y) - Math.hypot(b[0] - L.x, b[1] - L.y)).filter(([x, y]) => Math.hypot(x - L.x, y - L.y) < 40);
      const h = own || L, cx = h.x + h.width / 2, cy = h.y + h.height / 2, down = h.y + h.height + 3, up = h.y - t - 3;
      const spots = [...near, [cx - w / 2, down], [cx - w / 2, up], [cx - w - 5, down - 2], [cx + 5, down - 2], [cx - w - 5, up + 2], [cx + 5, up + 2], [h.x - w - 5, cy - t / 2], [h.x + h.width + 5, cy - t / 2]].map(([x, y]) => ({ x, y, width: w, height: t }))
        .filter(s => !over(s).length && !(own && hits(s, own)));
      // 선만 지나가는 이름표는 선도 비켜나는 자리가 있을 때만 옮긴다 — 없으면 그린 자리 그대로다
      const to = spots.find(s => !crossed(s).length) || (at.length ? spots[0] : null); if (to) place(L, to.x, to.y);
      return !!to || !at.length;
    };
    labels.forEach(L => { if (!settle(L) && fold(L)) { place(L, L.x, L.y); settle(L); } });
  }
  const MARKERS = ['is-done', 'is-now', 'is-todo', 'is-fail', 'is-hold'];
  const skip = el => !el || el.type === 'label' || el.type === 'bpmn:Lane' || el.type === 'bpmn:Participant' || el.type === 'bpmn:Process' || el.type === 'bpmn:Collaboration' || !el.parent;
  const isBox = el => /Task$|SubProcess$|CallActivity$/.test(el.type || '');
  const frame = el => /SubProcess$|Transaction$|Group$/.test(el.type || '') && !el.collapsed;      // 안에 다른 것을 담은 틀(펼친 하위 프로세스 · 묶음) — 이름표가 그 안에 있는 것이 정상이다
  // 지금 단계의 꼬리표: 누가 하는지(내가 할 일 · AI 판단 중 · 시스템 처리 중) — 멈춤 · 보류는 그 말로
  function tipText(view, id, state, mine) {
    if (state === 'fail') return '멈춤';
    if (state === 'hold') return '보류';
    if ((mine || []).includes(id)) return '지금 · 내가 할 일';
    const def = view.definition || {}, a = (def.activities || []).find(x => x.id === id) || {};
    const ep = a.agent || ((def.roles || []).find(r => r.name === a.role) || {}).endpoint || '';
    if (ep === 'sys:agent' || /^agent:/.test(ep) || a.orchestration === 'cliagents') return '지금 · AI 판단 중';
    if (/^role:|^user:/.test(ep)) return (view.workitems || []).some(w => w.activity_id === id && w.status === 'SUBMITTED') ? '지금 · 다음 단계로 넘기는 중' : '지금 · 담당자 차례';
    return '지금 · 시스템 처리 중';
  }
  function paint(D, view, mine) {
    const canvas = D.viewer.get('canvas'), reg = D.viewer.get('elementRegistry'), overlays = D.viewer.get('overlays');
    const m = marksOf(view);
    overlays.clear();
    reg.forEach(el => {
      if (skip(el)) return;
      MARKERS.forEach(k => canvas.removeMarker(el.id, k));
      const s = m.st[defIdOf(el.id)];
      canvas.addMarker(el.id, s === 'done' ? 'is-done' : s === 'now' ? 'is-now' : s === 'hold' ? 'is-hold' : s === 'fail' ? 'is-fail' : 'is-todo');
      if (s === 'done' && isBox(el)) overlays.add(el.id, { position: { top: -8, right: 10 }, html: '<div class="bpmn-check"></div>' });
    });
    // 지금 단계 꼬리표는 상자 위 가운데에 둔다. 그 자리에 이름표(선 이름 「전달」 · 「예」, 끝 이벤트 이름 「실행하지 않음」)가 놓여 있으면 가리지 않게 상자 아래로 내린다(아래도 가리면 위에 둔다)
    const labels = reg.filter(x => x.type === 'label' && x.labelTarget);
    m.now.forEach(id => { const el = reg.get(xid(id)); if (!el || skip(el)) return; const s = m.st[id];
      const text = tipText(view, id, s, mine), half = Math.max(40, text.length * 7 + 20) / 2, cx = el.x + el.width / 2;      // 꼬리표가 차지할 자리(글자 수로 어림한 폭, 높이 24 + 꼬리 · 틈 16)
      const covers = (top, bottom) => labels.some(l => l.x < cx + half && l.x + l.width > cx - half && l.y < bottom && l.y + l.height > top);
      const below = covers(el.y - 44, el.y - 4) && !covers(el.y + el.height + 4, el.y + el.height + 44);
      overlays.add(el.id, { position: below ? { bottom: -12, left: el.width / 2 } : { top: -12, left: el.width / 2 }, html: `<div class="bpmn-tip" data-state="${e(s)}"${below ? ' data-side="below"' : ''}><i></i>${e(text)}</div>` }); });
    D.marks = m;
    return m;
  }
  // 지금 단계가 캔버스의 왼쪽 40 % 자리에 오게, 끝난 건은 닿은 끝이 오른쪽에 보이게. 그림이 캔버스보다 작으면 가운데에 둔다
  // 0.92 배 아래로는 줄이지 않는다 — 상자 글자(13px)가 읽히는 크기(약 12px)를 지킨다. 넘치는 쪽은 끌어서 본다
  function focus(D) {
    const canvas = D.viewer.get('canvas'), reg = D.viewer.get('elementRegistry');
    const vb = canvas.viewbox(), o = vb.outer, inner = vb.inner;
    if (!o.width || !o.height || !inner.width) return;
    const m = D.marks || { now: [] };
    const at = id => (id ? reg.get(xid(id)) : null);
    // 끝난 건은 닿은 끝이 보여야 「끝까지 갔다」고 읽힌다(끝 원을 줄 오른쪽 끝에 놓은 그림은 마지막 단계 둘레만 보면 끝이 화면 밖이다). 마지막 단계와 함께 들어가면 둘 다, 멀면 끝 쪽을 보인다
    const last = m.finished ? at(m.lastDone) : null, goal = m.finished ? at(m.end) : null, target = at(m.now[m.now.length - 1]) || goal || last;
    const bar = 0;                                                    // 도구 줄은 그림 칸 밖(위)에 따로 선다 — 그림 안에 그 자리를 비우지 않는다(겹치던 때는 44px를 비웠다)
    const z = Math.min(1, Math.max(0.92, (o.height - bar - 16) / inner.height));
    const w = o.width / z, h = o.height / z, pad = 24, side = 48;      // side: 끝 원 아래 이름의 반폭
    const pair = (from, size, room) => goal && last && Math.max(goal[from] + goal[size], last[from] + last[size]) - Math.min(goal[from], last[from]) + 2 * side <= room;      // 끝과 마지막 단계가 함께 들어가나
    const right = goal ? (pair('x', 'width', w) ? Math.max(goal.x + goal.width, last.x + last.width) : goal.x + goal.width) + side : 0;
    const cx = target ? target.x + target.width / 2 : inner.x, mid = e => e.y + e.height / 2, cy = !target ? inner.y + inner.height / 2 : target === goal && pair('y', 'height', h) ? (mid(goal) + mid(last)) / 2 : mid(target);
    let x = inner.width + 2 * pad <= w ? inner.x - (w - inner.width) / 2 : Math.min(Math.max(inner.x - pad, target && target === goal ? right - w : cx - w * (m.finished ? 0.6 : 0.4)), inner.x + inner.width + pad - w);
    let y = inner.height + bar / z + pad <= h ? inner.y - (h - inner.height) / 2 - bar / z / 2 : Math.min(Math.max(inner.y - pad - (bar + 22) / z, cy - h * 0.55), inner.y + inner.height + pad - h);      // 위 도구 줄과 지금 단계의 꼬리표 자리를 비운다
    canvas.viewbox({ x, y, width: w, height: h });
  }
  // 전체를 맞춰 보이되 가장자리에 붙지 않게 조금 물린다(위 도구 줄 자리도 비운다)
  function fit(D) { const canvas = D.viewer.get('canvas'); canvas.zoom('fit-viewport', 'auto'); canvas.zoom(canvas.zoom() * 0.94); }
  /* 흐름 화면의 그림: 차례표라 전체가 한눈에 들어오게 폭에 맞춘다. 줄어든 만큼 상자 글자를 키워 그려(PLAN_FONT — show) 화면에서 11px 밑으로 내려가지 않는다.
     아주 긴 흐름(폭에 맞추면 PLAN_ZOOM 아래)은 전체를 맞추지 않고 지금 정할 단계(없으면 시작) 둘레를 연다 — 나머지는 끌어서 · [전체 흐름]으로 본다. 어차피 한쪽만 보이므로
     PLAN_ZOOM 에 붙이지 않고 PLAN_PART 까지 크게 연다(높이가 칸에 들어가는 만큼): 0.5 배에서는 글자를 20px 로 키워 그려, 12px 자리에 놓은 이름표가 서로 · 끝 원과 겹쳤다(교대 인수인계) */
  const PLAN_ZOOM = 0.5, PLAN_PART = 0.8, PLAN_ROOM = 400, PLAN_FONT = 11.5;
  const partZoom = height => Math.max(PLAN_ZOOM, Math.min(PLAN_PART, PLAN_ROOM / height));
  function fitPlan(D, at) {
    const canvas = D.viewer.get('canvas'), vb = canvas.viewbox(), o = vb.outer, inner = vb.inner;
    if (!o.width || !inner.width) return;
    const pad = 16, whole = Math.min(1, (o.width - 2 * pad) / inner.width, (o.height - 2 * pad) / inner.height);
    D.partial = whole < PLAN_ZOOM;
    const z = D.partial ? partZoom(D.height || inner.height) : whole, w = o.width / z, h = o.height / z;
    D.cut = D.partial && (inner.width > w || inner.height > h);      // 여백만 잘린 것은 「한쪽만 보인다」고 말하지 않는다
    const el = D.partial && at ? D.viewer.get('elementRegistry').get(xid(at)) : null;
    const clamp = (v, from, size, room) => (size + 2 * pad / z <= room ? from - (room - size) / 2 : Math.min(Math.max(from - pad / z, v), from + size + pad / z - room));
    canvas.viewbox({ x: clamp(el ? el.x + el.width / 2 - w * 0.4 : inner.x, inner.x, inner.width, w), y: clamp(el ? el.y + el.height / 2 - h / 2 : inner.y, inner.y, inner.height, h), width: w, height: h });
  }
  // 칸이 보일 때까지 기다린다(가려진 화면에서는 폭이 0이다)
  const shown = el => new Promise(ok => { if (el.clientWidth) return ok(); const seen = new ResizeObserver(() => { if (el.clientWidth) { seen.disconnect(); ok(); } }); seen.observe(el); });
  async function draw(container, view, opts = {}) {
    await UI.need('bpmn');
    if (opts.plan) await shown(container);      // 흐름 화면의 그림은 글자 크기와 칸 높이를 폭에 맞춰 정한다 — 가려진 채로 그리면 작은 글자로 굳는다
    // opts.src: 그림 원문을 주는 함수(흐름 화면 — 가져온 그림 · 등록 전 초안). 없으면 처리 건의 흐름 판본에서 읽는다
    const src = opts.src ? await laidOutSrc(await opts.src()) : await xmlOf(view.definition);
    // 전체를 맞춰 보이는 그림(흐름 화면 · [전체 흐름])은 줄어들 만큼 글자를 키워 그린다. 흐름 화면에서는 칸의 높이도 그림에 맞춘다(위아래에 빈 띠가 생기지 않게)
    const size = opts.plain || opts.fit ? sizeOf(src.xml) : null, room = container.clientWidth;
    let font = 13;
    if (size && room) {
      const whole = Math.min(1, (room - 32) / size.width, opts.plan ? 1 : container.clientHeight / size.height), z = whole >= PLAN_ZOOM ? whole : opts.plan ? partZoom(size.height) : PLAN_ZOOM;
      font = Math.min(20, Math.max(13, Math.round(PLAN_FONT / z)));
      if (opts.plan) container.parentElement.style.height = Math.round(Math.min(440, Math.max(220, size.height * z + 40)) + (container.parentElement.querySelector('.canvas-bar')?.offsetHeight || 0)) + 'px';
    }
    const viewer = new BpmnJS(viewerOptions(container, font));
    try { await viewer.importXML(/<(?:\w+:)?BPMNLabel[\s>]/.test(src.xml) ? roomyLabels(src.xml, font) : src.xml); } catch (err) { viewer.destroy(); throw new Error('BPMN 그림을 열지 못했습니다 — ' + (err.message || err)); }
    fitLabels(viewer, font);
    const D = { viewer, src, marks: null, height: size && size.height };
    // 차선 · 참여자 틀은 옅은 선에 면 없이 그린다(상자와 선이 주인공이다) — 모양은 portal-kit.css .is-lane
    viewer.get('elementRegistry').forEach(el => { if (el.type === 'bpmn:Lane' || el.type === 'bpmn:Participant') viewer.get('canvas').addMarker(el.id, 'is-lane'); });
    if (!opts.plain) paint(D, view, opts.mine);      // plain: 상태 표시 없이 그림만(흐름 화면)
    // 그림을 놓는 일(맞춤 · 지금 단계로)은 캔버스에 크기가 있어야 한다. 가려진 화면에서 그리면 — 다른 화면에 있는 동안 처리 건이 다시 읽힐 때 —
    // 크기가 0 이라 bpmn-js 의 배율이 0 이 되고 다음 배율 계산이 0 으로 나눠 「흐름 그림을 그리지 못했습니다」로 끝났다.
    // 그림은 실어 두고, 캔버스가 보이는 순간 한 번 놓는다(opts.onPlace: 놓은 뒤에 정해지는 알림 — 긴 흐름이라 시작 쪽만 열었는지 — 을 화면이 다시 적는다)
    const place = () => { tidyLabels(viewer); if (opts.fit) { fit(D); D.small = viewer.get('canvas').zoom() < 0.7; } else if (opts.plan) fitPlan(D, opts.at && opts.at()); else { focus(D); if (opts.crop) opts.crop(D); } if (opts.onPlace) opts.onPlace(D); };
    const sized = () => { const r = container.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
    if (sized()) place();
    else {
      const seen = new ResizeObserver(() => { if (!sized()) return; seen.disconnect(); viewer.get('canvas').resized(); place(); });
      seen.observe(container);
      viewer.get('eventBus').on('diagram.destroy', () => seen.disconnect());
    }
    if (opts.onPick) {
      // canPick: 어느 요소를 누를 수 있는지(없으면 상자만 — 처리 건). 바깥 이름표를 눌러도 그 요소를 누른 것이다
      const can = opts.canPick || (el => isBox(el)), hint = opts.pickHint || '눌러서 이 단계의 자세한 내용 보기';
      viewer.get('eventBus').on('element.click', ev => { const el = ev.element && ev.element.labelTarget || ev.element; if (!skip(el) && can(el, defIdOf(el.id))) opts.onPick(defIdOf(el.id)); });
      // 누르면 열리는 상자는 누를 수 있게 보인다(디자인기준 1-6): 손가락 모양 · 올리면 그림자(.can-pick — portal-kit.css) · 올려 두면 뜨는 한 줄
      const reg = viewer.get('elementRegistry'), canvas = viewer.get('canvas');
      reg.forEach(el => { if (skip(el) || el.waypoints || !can(el, defIdOf(el.id))) return; canvas.addMarker(el.id, 'can-pick');
        const g = reg.getGraphics(el), t = document.createElementNS('http://www.w3.org/2000/svg', 'title'); t.textContent = hint; g.prepend(t); });
    }
    return D;
  }
  const LEGEND = '<span><i style="background:var(--cv-green)"></i>끝남</span><span><i style="background:var(--cv-now)"></i>지금</span><span><i></i>남음</span>';
  // 자동 배치 알림은 학생이 가져온 흐름에만, 흐름 화면에서만 띄운다(mine) — 기본 제공 흐름과 처리 건 화면에서는 학생이 할 일이 없는 말이라 띄우지 않는다
  const noticeText = (src, mine) => !mine || !src.laidOut ? '' : src.source === 'file' ? '그림 파일에 상자의 자리가 없어 자동으로 놓았습니다. bpmn.io에서 열어 저장하면 그 자리 그대로 보입니다.'
    : '그림 없이 등록된 흐름이라 단계 정의에서 자동으로 그렸습니다.';
  const zoomBy = (D, dir) => { const canvas = D.viewer.get('canvas'); canvas.zoom(Math.min(2.5, Math.max(0.2, canvas.zoom() * (dir > 0 ? 1.2 : 1 / 1.2)))); };
  // 캔버스 도구의 누름(처리 건의 흐름 그림 · 흐름 화면의 그림이 함께 쓴다): 축소 · 확대 · 지금 단계로 · 화면에 맞춤 · 전체 흐름
  function wireHost(host) {
    if (host._flowWired) return;
    host._flowWired = true;
    host.addEventListener('click', ev => {
      const F = host._flow, D = F && F.D; if (!D) return;
      const zb = ev.target.closest('[data-flow-zoom]');
      if (zb) zoomBy(D, zb.dataset.flowZoom === '1' ? 1 : -1);
      else if (ev.target.closest('[data-flow-now]')) { focus(D); if (F.crop) F.crop(D); }
      else if (ev.target.closest('[data-flow-fit]')) fit(D);
      else if (ev.target.closest('[data-flow-all]')) openFull(F.view, F.plain ? { plain: true, title: F.plain.title, mine: F.plain.mine, src: () => D.src, marks: F.marks } : F.opts);
    });
  }
  const zoomTools = `<button type="button" data-flow-zoom="-1" aria-label="축소" data-tooltip="축소" data-side="bottom">${UI.icon('minus')}</button><button type="button" data-flow-zoom="1" aria-label="확대" data-tooltip="확대" data-side="bottom">${UI.icon('plus')}</button>`;

  /* 처리 건의 흐름 그림(진행 상황 › 흐름 그림). host 는 instances.js 가 한 건의 뼈대에 둔 칸 하나다. 같은 처리 건 · 같은 흐름 판본이면 상태 표시만 고친다.
     opts.autoHeight: 그림 칸의 높이를 지금 보이는 그림에 맞춘다(디자인기준 6-2 — 위아래가 비지 않게). 글자가 읽히는 배율로 지금 단계 둘레를 연 뒤(focus),
     그 가로 범위 안에 있는 상자 · 갈림 · 이름표의 위 끝과 아래 끝만큼만 칸을 세운다(차선의 빈 띠를 그리려고 칸을 키우지 않는다). 창보다 길어지지 않게 묶고, 넘치는 쪽은 끌어서 · [전체 흐름]으로 본다 */
  function cropTo(host, D) {
    const box = host.querySelector('.flow-canvas'), bar = box && box.querySelector('.canvas-bar'); if (!box) return;
    const canvas = D.viewer.get('canvas'), vb = canvas.viewbox(); if (!vb.outer.width || !vb.scale) return;
    const z = vb.scale, x0 = vb.x, x1 = vb.x + vb.width; let top = Infinity, bottom = -Infinity;
    D.viewer.get('elementRegistry').forEach(el => {
      if (el.waypoints || el.x == null || !el.parent || /Lane$|Participant$|Process$|Collaboration$/.test(el.type || '')) return;
      if (el.x + el.width < x0 || el.x > x1) return;
      top = Math.min(top, el.y); bottom = Math.max(bottom, el.y + el.height);
    });
    if (!(bottom > top)) return;
    const padTop = 48, padBottom = 44;                               // 위: 지금 단계의 꼬리표 자리, 아래: bpmn.io 표시 자리
    const max = Math.max(280, Math.min(640, window.innerHeight - 220));
    const stage = Math.min(max, Math.max(200, Math.round((bottom - top + padTop + padBottom) * z)));
    box.style.height = (stage + (bar ? bar.offsetHeight : 0)) + 'px';
    canvas.resized();
    const o = canvas.viewbox().outer;
    canvas.viewbox({ x: x0, y: top - padTop, width: o.width / z, height: o.height / z });
  }
  function mount(host, view, opts = {}) {
    const def = view.definition || {}, pid = view.instance.proc_inst_id;
    if (!(def.activities || []).length) { host.innerHTML = UI.empty('그릴 흐름이 없습니다', '이 처리 건의 흐름 정의에 단계가 없습니다.', 'compact'); host._flow = null; return; }
    const key = `${pid}|${def.processDefinitionId}@${def.version}`;
    const sig = JSON.stringify([(view.workitems || []).map(w => [w.id, w.status, w.draft_status]), view.instance.status, view.instance.end_event, opts.mine || []]);
    let F = host._flow;
    if (F && F.key === key) {
      F.view = view; F.opts = opts;
      if (F.sig === sig || !F.D) { F.sig = sig; return; }      // 그리는 중이면 끝난 뒤 가장 새 view 로 칠한다
      const before = (F.D.marks.now || []).join('|');
      F.sig = sig; paint(F.D, view, opts.mine);
      if ((F.D.marks.now || []).join('|') !== before) { focus(F.D); if (F.crop) F.crop(F.D); }
      return;
    }
    if (F && F.D) F.D.viewer.destroy();
    F = host._flow = { key, sig, view, opts, D: null, crop: opts.autoHeight ? D => cropTo(host, D) : null };
    host.innerHTML = `<div class="canvas flow-canvas"><div class="canvas-bar"><span class="cv-legend" data-flow-legend>${LEGEND}</span><span class="grow"></span>
      <span class="cv-tools" role="group" aria-label="그림 도구">${zoomTools}<button type="button" data-flow-now aria-label="지금 단계로" data-tooltip="지금 단계로" data-side="bottom">${UI.icon('locate-fixed')}</button><button type="button" class="wide" data-flow-all>${UI.icon('maximize-2')}전체 흐름</button></span></div>
      <div class="bpmn" data-flow-stage role="img" aria-label="흐름 그림"></div><div class="flow-wait" data-flow-wait>${UI.loading('', 'compact')}</div></div>`;
    const stage = host.querySelector('[data-flow-stage]'), wait = host.querySelector('[data-flow-wait]');
    draw(stage, view, { mine: opts.mine, crop: F.crop, onPick: opts.onPick ? id => host._flow && host._flow.opts.onPick && host._flow.opts.onPick(id) : null }).then(D => {
      if (host._flow !== F) { D.viewer.destroy(); return; }    // 그리는 사이 다른 처리 건을 골랐다
      F.D = D; wait.remove();
      if (F.view !== view || F.opts !== opts) { paint(D, F.view, F.opts.mine); focus(D); if (F.crop) F.crop(D); }
    }).catch(err => {
      if (host._flow !== F) return;
      console.error('[hydFlow] 처리 건의 흐름 그림을 그리지 못했습니다', key, err);
      wait.innerHTML = UI.errorBlock('흐름 그림을 그리지 못했습니다', err.message, { retry: true });
      wait.querySelector('[data-retry]')?.addEventListener('click', () => { host._flow = null; mount(host, F.view, F.opts); });
    });
    wireHost(host);
  }

  /* 흐름 화면의 그림 한 장 — 차례표. o = { key, title, cap, mine, load() → { xml, source? }, marks { 요소 id: 'done' | 'now' | 'bad' }, at(지금 정할 단계 id), canPick(요소 id), onPick(요소 id), pickHint }.
     같은 key 로 다시 부르면 그림은 그대로 두고 색(marks)만 바꾼다(끌어 옮긴 자리 · 배율이 남는다). 캔버스 위에는 막대 하나: 왼쪽에 무엇을 할 수 있는지(cap)와 색의 뜻, 오른쪽에 도구.
     자동으로 놓은 그림 · 긴 흐름의 한쪽만 연 그림이면 그 사실이 캔버스 바깥 한 줄에 나온다 */
  const PLAN = ['plan-done', 'plan-now', 'plan-bad'];
  function paintPlan(D, marks) {
    const canvas = D.viewer.get('canvas');
    D.viewer.get('elementRegistry').forEach(el => { if (skip(el)) return; PLAN.forEach(k => canvas.removeMarker(el.id, k)); const m = marks && marks[defIdOf(el.id)]; if (m) canvas.addMarker(el.id, 'plan-' + m); });
  }
  const PLAN_LEGEND = '<span class="cv-legend" data-flow-legend><span><i style="background:var(--st-ok)"></i>정함</span><span><i style="background:var(--st-mine)"></i>지금 정할 것</span></span>';
  function show(host, o) {
    let F = host._flow;
    if (F && F.key === o.key) {
      const was = F.plain.at; F.plain = o; F.marks = o.marks || null;
      host.querySelector('[data-flow-legend]')?.toggleAttribute('hidden', !o.marks);
      if (F.D) { paintPlan(F.D, F.marks); if (F.D.partial && o.at && o.at !== was) fitPlan(F.D, o.at); }      // 한쪽만 연 긴 흐름은 지금 정할 단계를 따라간다
      return;
    }
    if (F && F.D) F.D.viewer.destroy();
    F = host._flow = { key: o.key, plain: o, marks: o.marks || null, view: null, D: null };
    host.innerHTML = `<div class="canvas flow-canvas"><div class="canvas-bar">${o.cap ? `<span class="flow-bar-cap" data-flow-cap>${e(o.cap)}</span>` : ''}<span class="grow"></span>${PLAN_LEGEND}
      <span class="cv-tools" role="group" aria-label="그림 도구">${zoomTools}<button type="button" data-flow-fit aria-label="화면에 맞춤" data-tooltip="화면에 맞춤" data-side="bottom">${UI.icon('scan')}</button><button type="button" class="wide" data-flow-all>${UI.icon('maximize-2')}전체 흐름</button></span></div>
      <div class="bpmn" data-flow-stage role="img" aria-label="${e(o.title || '흐름 그림')}"></div><div class="flow-wait" data-flow-wait>${UI.loading('', 'compact')}</div></div>
      <p class="flow-cap muted" data-flow-note hidden></p>`;
    host.querySelector('[data-flow-legend]').toggleAttribute('hidden', !o.marks);
    const wait = host.querySelector('[data-flow-wait]');
    const sayNote = D => { if (host._flow !== F) return;
      const note = host.querySelector('[data-flow-note]'), text = [noticeText(D.src, o.mine), D.cut ? '긴 흐름이라 한쪽만 보입니다. 끌어서 옮기거나 [전체 흐름]에서 한 번에 봅니다.' : ''].filter(Boolean).join(' ');
      note.hidden = !text; note.textContent = text; };
    draw(host.querySelector('[data-flow-stage]'), null, { plain: true, plan: true, src: o.load, onPlace: sayNote, at: () => F.plain.at, pickHint: o.pickHint,
      canPick: o.canPick ? (el, id) => F.plain.canPick(id) : () => false, onPick: o.onPick ? id => F.plain.onPick(id) : null }).then(D => {
      if (host._flow !== F) { D.viewer.destroy(); return; }
      F.D = D; wait.remove(); paintPlan(D, F.marks);
      sayNote(D);
    }).catch(err => {
      if (host._flow !== F) return;
      console.error('[hydFlow] 흐름 그림을 그리지 못했습니다', o.key, err);
      wait.innerHTML = UI.errorBlock('흐름 그림을 그리지 못했습니다', err.message, { retry: true });
      wait.querySelector('[data-retry]')?.addEventListener('click', () => { host._flow = null; show(host, F.plain); });
    });
    wireHost(host);
  }

  /* 전체 흐름: 큰 대화상자. 이름대로 늘 전체를 맞춰 연다 — 글자는 줄어든 만큼 키워 그리고(draw), 그래도 작으면 그림 위 알림이 키우는 길을 말한다(D.small).
     키워서 넘치는 쪽은 끌어서 보고, [화면에 맞춤]을 누르면 다시 전체가 보인다. 닫으면 그림을 치운다 */
  function openFull(view, opts = {}) {
    document.querySelector('dialog.flow-dialog')?.remove();
    const dlg = document.createElement('dialog');
    dlg.className = 'dialog flow-dialog';
    const title = opts.title || UI.flowName(((view || {}).definition || {}).processDefinitionName || '') || '흐름';
    dlg.setAttribute('aria-label', `전체 흐름 — ${title}`);
    dlg.innerHTML = `<div><div class="canvas"><div class="canvas-bar">${opts.plain ? '' : `<span class="cv-legend">${LEGEND}</span>`}<span class="cv-legend flow-title">${e(view && view.instance?.proc_inst_name || title)}</span><span class="grow"></span>
      <span class="cv-tools" role="group" aria-label="그림 도구"><button type="button" data-fd-zoom="-1" aria-label="축소">${UI.icon('minus')}</button><button type="button" data-fd-zoom="1" aria-label="확대">${UI.icon('plus')}</button><button type="button" class="wide" data-fd-fit>${UI.icon('scan')}화면에 맞춤</button><button type="button" class="wide" data-fd-close>${UI.icon('x')}닫기</button></span></div>
      <div class="bpmn" data-fd-stage role="img" aria-label="전체 흐름"></div><p class="flow-note" data-flow-note hidden></p><div class="flow-wait" data-flow-wait>${UI.loading('', 'compact')}</div></div></div>`;
    document.body.append(dlg);
    let D = null, down = false;
    dlg.addEventListener('pointerdown', ev => { down = ev.target === dlg; });
    dlg.addEventListener('click', ev => {
      if ((ev.target === dlg && down) || ev.target.closest('[data-fd-close]')) { dlg.close(); return; }
      if (!D) return;
      const zb = ev.target.closest('[data-fd-zoom]');
      if (zb) zoomBy(D, zb.dataset.fdZoom === '1' ? 1 : -1);
      else if (ev.target.closest('[data-fd-fit]')) fit(D);
    });
    dlg.addEventListener('close', () => { if (D) D.viewer.destroy(); dlg.remove(); });
    dlg.showModal();
    draw(dlg.querySelector('[data-fd-stage]'), view, { mine: opts.mine, fit: true, plain: opts.plain, src: opts.src }).then(d => {
      if (!dlg.isConnected) { d.viewer.destroy(); return; }
      D = d; dlg.querySelector('[data-flow-wait]').remove(); if (opts.marks) paintPlan(d, opts.marks);
      const note = dlg.querySelector('[data-flow-note]'), text = [opts.plain ? noticeText(d.src, opts.mine) : '', d.small ? '전체를 한 화면에 맞췄습니다. 글자가 작으면 [+]로 키우고 끌어서 봅니다.' : ''].filter(Boolean).join(' ');
      note.hidden = !text; note.textContent = text;
    }).catch(err => { console.error('[hydFlow] 전체 흐름을 그리지 못했습니다', err); const w = dlg.querySelector('[data-flow-wait]'); if (w) w.innerHTML = UI.errorBlock('흐름 그림을 그리지 못했습니다', err.message); });
    dlg.querySelector('[data-fd-close]').focus();
    return dlg;
  }

  window.hydFlow = { pathModel, marksOf, defToXml, xmlOf, forget, xid, defIdOf, mount, show, openFull };
})();
