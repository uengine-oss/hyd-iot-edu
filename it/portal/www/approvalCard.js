/* 승인 판이 쓰는 판단의 말과 표 — 처리 건 화면(instances.js)의 「내가 할 일 · 승인」, 진행 상황과 단계 옆 판(caseRecord.js · taskDetail.js), 결과 카드(resultReport.js)가 함께 쓴다.
   ① 승인하면 실제로 무엇이 일어나는가(outlook) — 고른 안의 동작과 흐름 정의를 함께 읽어 조치마다 맞는 동사로 말한다. 흐름에 없는 단계는 말하지 않는다
   ② 승인 기록(records) — 승인 단계마다 하나. 역할 · 시각 · 고른 안 · 사유는 그 단계의 것만 쓴다
   ③ 고를 수 있는 안의 표(choicesHtml · proposalHtml), 안마다의 까닭(reasons · partDiff · cautions), 모든 안이 제외됐을 때의 까닭(noneSummary)
   시나리오 이름 · 단계 id 를 코드에 두지 않는다: 안의 동작 코드, 흐름 정의의 tool 과 분기 조건만 읽는다. */
(function () {
  const e = s => (typeof esc === 'function' ? esc(s) : String(s ?? ''));
  const num = v => Number.isFinite(+v) ? window.hydWords.num(+v) : '';   // 숫자 형식은 포털 하나(plainWords W.num — 크기별 자릿수, W1-12)

  // 판단 설명에서 그 안을 말한 문장 하나를 꺼낸다("2순위 '팬 최대'(…)는 … 남습니다.") — 진 이유를 판단 서비스 설명(규칙 문장) 그대로 보인다
  function sentenceAbout(text, name) {
    if (!text || !name) return '';
    const parts = String(text).split(/(?<=[.。])\s+/);
    return parts.find(p => p.includes(`'${name}'`) || p.includes(`‘${name}’`) || p.includes(`"${name}"`)) || '';
  }
  // 만 원 단위의 금액(385 → 「385만 원」). 모르면 빈 글
  const won = v => typeof v === 'number' && Number.isFinite(v) ? `${v.toLocaleString('ko-KR', { maximumFractionDigits: 2 })}만 원` : '';
  // 구매 안은 점수가 아니라 비교 총비용으로 순위를 가른다(판단 서비스의 점수는 그 비용에 빼기를 붙인 값이라 그대로 보이면 읽을 수 없다). 구매 안이 아니면 null
  const costOf = o => { const c = window.hydWords?.purchaseEconomics(o); return c ? (typeof c.total_cost === 'number' && Number.isFinite(c.total_cost) ? c.total_cost : NaN) : null; };
  const costText = o => { const c = costOf(o); return c == null ? '' : won(c) || '비용 기록 없음'; };
  // 0 이하의 점수는 글로만 적는다(표의 막대는 크기만 그려, 감점이 큰 안의 막대가 추천안보다 길었다). 양수면 null — 표가 점수와 막대를 그린다
  const minus = score => score != null && Number.isFinite(+score) && !(+score > 0) ? `${+score < 0 ? '−' : ''}${Math.abs(+score).toFixed(2)}` : null;
  // 조치의 종류 이름. o = 안 하나 또는 { kind }(처리 건 값 chosen_skill_kind). 발주 동작이 있으면 구매다 — 종류 칸이 work_order 이던 때의 판단 기록도 바르게 읽는다
  function kindText(o) {
    if (!o) return '';
    if (o.kind === 'purchase' || (o.actions || []).some(a => a.code === 'PR_CREATE')) return '구매 절차';
    return { control: UI.t('chip.control'), work_order: UI.t('chip.workOrder'), other: '그 밖' }[o.kind] || '';
  }

  /* 머리말 값(라이브 3차): 예측은 "이 안을 고르면 설비가 어떻게 되나"다. 판단 서비스는 모든 안에 예측을 붙인다(순위 식의 예측 · 품질 성분,
     규정의 예측 유온 검사, 승인 순간 재확인이 쓴다). 그러나 머리말에는 고르는 근거일 때만 둔다 — 설비를 바꾸는 안(kind control)이거나,
     안마다 예측이 달라 비교가 되는 때. 설비 명령이 없는 업무 안(발주 · 정비 오더)끼리 예측이 모두 같으면 그 값은 '지금 설비 그대로'라
     고르는 데 쓰이지 않으므로, 그 안의 업무 값(카드마다 다른 사실 · 작업지시의 정비 시점)을 머리말로 둔다. 시나리오 이름으로 가르지 않는다. */
  const fcKey = o => (o.forecast || []).map(f => `${f.variable}=${num(f.value)}`).join('|');
  const halted = o => !!(o.window && o.window.immediate === true);
  function forecastDecides(o, options) {
    if (!Array.isArray(options)) throw new Error('forecastDecides: 같은 판단의 안 목록(options)이 필요합니다');
    if (!(o.forecast || []).length) return false;
    if (o.kind === 'control') return true;
    // 세우고 하는 정비의 예측은 서 있는 동안의 값이라, 돌아가는 설비의 값과 다르다고 해서 업무 안을 고르는 근거가 되지 않는다(정기 정비의 첫 값이 씰 교체와 상관없는 「평형 유온 48 ℃」였다)
    return options.some(x => x.id !== o.id && (x.forecast || []).length && fcKey(x) !== fcKey(o) && (x.kind === 'control' || halted(x) === halted(o)));
  }
  // 이 안의 업무 값(글): 판단 수준에서는 비어 있는 카드별 사실(발주 금액 · 공급사 불량률 · 납기 여유 · AVL — 규칙이 이 값으로 감점 · 제외)
  // + 예측이 머리말이 아닌 업무 안이 작업지시를 내면 카드가 실어 온 정비 시점과 그때의 운전시간
  // ownPairs 는 [이름, 값, 값 칸에 놓을 [짧은 값, 딸린 말](있을 때만)] 묶음, ownValues 는 그것을 「이름 값」 글로 이은 것
  function ownPairs(o, d) {
    const W = window.hydWords, facts = d.facts || {};
    const out = Object.entries(o.facts || {}).filter(([k, x]) => W.known(k) && x != null && typeof x !== 'object' && facts[k] == null)
      .map(([k, x]) => [W.fieldName(k,o.facts), UI.valueText(k, x)]);
    const w = o.window;
    if (w && !forecastDecides(o, d.options) && (o.actions || []).some(a => a.code === 'WO_CREATE')) {
      out.push(['정비 시점', w.immediate === true ? '지금 바로 (설비를 세우고)' : `${w.name}${w.starts_at ? ` (${UI.dateTime(w.starts_at)})` : ''}`, w.immediate === true ? ['지금 바로', '설비를 세우고'] : w.starts_at ? [UI.dateTime(w.starts_at), w.name] : null]);
      if (w.basis && W.known(w.basis) && facts[w.basis] != null) out.push([W.fieldName(w.basis), UI.valueText(w.basis, facts[w.basis])]);
    }
    return out;
  }
  const ownValues = (o, d) => ownPairs(o, d).map(([k, x]) => `${k} ${x}`);
  /* 추천안의 값 칸(UI.factCells 의 [이름, 값, 단위]): 예측마다 한 칸(예측이 고르는 근거가 아니면 이 안의 업무 값마다 한 칸) · 좋아지는 것 · 감수할 것.
     진행 상황의 AI 결론 아래가 쓴다 — 한 줄 글 「예측 평형 유온 49.8 °C · 토출 압력 182 bar · 좋아지는 것 …」은 어디까지가 이름이고 어디부터 값인지 보이지 않았다 */
  /* 이 안이 성과 지표에 주는 영향의 이름들: [[머리말, 이름들]]. 한 안의 두 동작이 같은 지표를 서로 반대로 움직이면(팬은 전력을 더 쓰고 부하를 낮추면 덜 쓴다) 지식에는 좋아지는 것과
     나빠지는 것에 모두 있다. 둘 다에 적으면 어느 쪽인지 알 수 없어 그 지표는 따로 말한다.
     후보 표 · 근거 판 · 「데이터 · 지식」이 모두 이 목록을 쓴다 — 자리마다 따로 뽑아 같은 안의 득과 실이 달랐다. 화살표는 그 지표가 늘어나는지(↑) 줄어드는지(↓)이고(「좋아지는 것 전력
     사용량」은 더 쓴다는 말인지 덜 쓴다는 말인지 모른다), 조건이 붙은 영향은 그 조건과 함께 따로 적는다 */
  const arrow = x => x.dir === 1 ? '\u00a0↑' : x.dir === -1 ? '\u00a0↓' : '';      // 화살표만 다음 줄로 떨어지지 않게
  const condText = x => (x.conds || []).map(window.hydWords.condition).join(', ');
  // 돌려주는 값: [[머리말, [{ text(지표 이름 + 화살표 + 조건), owner(그 지표를 맡는 부서) }]]]
  function effectRows(o) {
    const gains = o.gains || [], losses = o.losses || [], sure = xs => xs.filter(x => !x.conditional), once = xs => [...new Map(xs.map(x => [x.text, x])).values()];
    const good = new Set(sure(gains).map(x => x.name)), mixed = new Set(sure(losses).map(x => x.name).filter(x => good.has(x)));
    const said = xs => once(sure(xs).filter(x => !mixed.has(x.name)).map(x => ({ text: x.name + arrow(x), owner: x.owner }))), both = once(sure(gains).filter(x => mixed.has(x.name)).map(x => ({ text: x.name, owner: x.owner })));
    const maybe = once([...gains, ...losses].filter(x => x.conditional).map(x => ({ text: `${x.name}${arrow(x)}${condText(x) ? `(${condText(x)})` : ''}`, owner: x.owner })));
    return [['좋아지는 것', said(gains)], ['감수할 것', said(losses)], ['좋아지기도 나빠지기도 하는 것', both], [UI.t('card.expected'), maybe]].filter(([, xs]) => xs.length);
  }
  const effectsOf = o => effectRows(o).map(([k, xs]) => [k, xs.map(x => x.text)]);
  function reasonFacts(o, d) {
    const out = forecastDecides(o, d.options) ? (o.forecast || []).slice(0, 2).map(x => [`예측 ${UI.idText(x.name)}`, num(x.value), x.unit || ''])
      : ownPairs(o, d).map(([k, x, cell]) => cell ? [k, cell[0], '', cell[1]] : [k, x, '']);
    return out.concat(effectsOf(o).filter(([k]) => k !== UI.t('card.expected')).map(([k, xs]) => [k, xs.join(' · '), '']));
  }
  // 이 안에 걸린 주의(감점 · 경고 규칙의 글) — 승인 카드는 까닭 줄 끝에, 진행 상황의 AI 결론은 근거 줄 하나로 따로 보인다
  function cautions(o) { return [...(o.penalties || []), ...(o.warnings || [])].map(v => UI.ruleText(v)).filter(Boolean); }

  // 핵심 근거: 지식 그래프 경로 하나(조치 → … → 지표) + 출처 절(매뉴얼 · 규칙 근거)
  function evidence(o) {
    // 조건 없이 걸리는 길 가운데 가장 센 것 하나 — 조건이 붙은 길(「유온 60 ℃ 이상에서 크게」)이 먼저 와서, 표에는 없는 지표를 근거로 들었다
    const path = (o.tradeoffEvaluation || []).filter(p => (p.nodes || []).length > 1).sort((a, b) => !!a.conditional - !!b.conditional || (b.weight || 0) - (a.weight || 0))[0] || null;
    // 경로의 첫 노드는 이 안(스킬) 자신이다 — 문서에서 적재한 스킬 id 는 정적 이름 사전(names.json)에 없으므로 카드의 이름을 쓴다
    const pathHtml = path ? path.nodes.map(n => `<span class="ap-node">${e(n === o.id ? UI.idText(o.name || n) : UI.name ? UI.name(n) : n)}</span>`).join(UI.icon('arrow-right')) : '';
    const refs = new Map();
    (o.steps || []).forEach(s => { if (s.manual && s.manual.ref) refs.set(s.manual.ref, s.manual.title || ''); });
    (o.selectedBy || []).forEach(r => (r.sources || []).forEach(src => { if (!refs.has(src)) refs.set(src, ''); }));
    const refHtml = [...refs].slice(0, 4).map(([ref, title]) => `<span class="badge" data-variant="secondary" title="${e(title)}">${e(ref)}${title ? ' ' + e(title) : ''}</span>`).join(' ');
    if (!pathHtml && !refHtml) return '';
    return `<div class="ap-evidence">${pathHtml ? `<div class="ap-row"><span class="ap-label">지식 지도 근거</span><span class="ap-path">${pathHtml}</span></div>` : ''}
      ${refHtml ? `<div class="ap-row"><span class="ap-label">출처</span><span class="chips">${refHtml}</span></div>` : ''}</div>`;
  }

  // 추천안과의 점수 항목 차이(지는 쪽 큰 것 2개 · 이기는 쪽 큰 것 1개) — 어디서 졌는지를 말로
  function partDiff(o, rec, options) {
    const a = o.scoreParts || {}, b = (rec && rec.scoreParts) || {};
    const d = Object.keys({ ...a, ...b }).map(k => [k, (+a[k] || 0) - (+b[k] || 0)]).filter(([, x]) => Math.abs(x) >= 0.05);
    const lose = d.filter(([, x]) => x < 0).sort((x, y) => x[1] - y[1]).slice(0, 2).map(([k]) => UI.t('score.' + k));
    const win = d.filter(([, x]) => x > 0).sort((x, y) => y[1] - x[1]).slice(0, 1).map(([k]) => UI.t('score.' + k));
    const f = forecastDecides(o, options) ? (o.forecast || [])[0] : null, rf = rec && (rec.forecast || []).find(x => f && x.variable === f.variable);
    const fc = f && rf ? `${UI.idText(f.name)} ${num(f.value)}${f.unit ? ' ' + f.unit : ''} (추천 ${num(rf.value)}${rf.unit ? ' ' + rf.unit : ''})` : '';
    return [lose.length ? `${lose.join(' · ')}에서 뒤짐` : '', win.length ? `${win.join(' · ')}에서 앞섬` : '', fc].filter(Boolean).join(' · ');
  }

  /* ================================================================ 지금 설비 · 막힌 까닭
     승인 판은 누르기 바로 앞에서 읽는다 — 설비가 명령을 받을 수 있는지, 막혔으면 무엇을 어디서 풀면 되는지를 화면의 이름으로 말한다. */
  // 화면이 1초마다 읽는 가상 설비의 지금 상태(app.js state.plant). 가상 설비가 아니거나 아직 못 읽었으면 null — 지어내지 않는다
  const unitOf = asset => { const u = typeof state === 'object' && state && state.plant && state.plant.units ? state.plant.units[asset] : null; return u && u.status ? u : null; };
  // 지금 이 설비가 이 안의 원격 명령을 받지 못하는 까닭과 푸는 자리. 받을 수 있거나, 명령이 없는 안이거나, 상태를 모르면 빈 글
  function plantBlock(o, asset) {
    const u = unitOf(asset), s = u && u.status, W = window.hydWords; if (!s || !(o?.actions || []).some(a => a.kind === 'command')) return '';
    const panel = `「${UI.t('nav.scenario')}」 화면의 ${asset} [현장 패널]에서`, name = UI.status(s.mode);
    if (s.state === 'TRIP') return `${asset}${W.josa(asset, '이/가')} 지금 보호 정지로 서 있어 이 조치를 할 수 없습니다. ${panel} [보호 정지 해제]를 누른 뒤 승인하세요.`;
    if (s.mode && s.mode !== 'REMOTE_AUTO') return `${asset}의 운전 모드가 지금 「${name}」${W.josa(name, '이라/라')} 원격 명령을 받지 않습니다. ${panel} 「${UI.status('REMOTE_AUTO')}」으로 바꾼 뒤 승인하세요.`;
    return '';
  }
  // 규칙의 조건이 본 값: 「… 2,200 h를 넘으면 미루지 않는다」 뒤의 「(그때 2,230시간)」. 조건식(when)에 적힌 값 가운데 이 판단이 아는 것만 붙인다
  function seenValues(v, facts) {
    if ((v.unknown || []).length) return '';
    const keys = [...new Set(String(v.when || '').split(/\s+(?:and|or)\s+/i).map(t => (/^\s*([a-z][a-z0-9_]*)\s*(?:==|!=|>=|<=|>|<)/.exec(t) || [])[1]).filter(Boolean))];
    return keys.filter(k => window.hydWords.known(k) && (typeof facts[k] === 'number' || UI.states[facts[k]])).map(k => `${/^hours_at_/.test(k) ? '그때' : '지금'} ${UI.valueText(k, facts[k])}`).join(', ');
  }
  // 보호 정지에 걸린다는 예측(forecast:predicted-interlock): 설비 코드(OVERTEMP)가 아니라 무엇이 얼마까지 가는지
  const STOPS = { OVERTEMP: ['유온', 'ts1_peak', '℃', '까지 오름'], LOW_PRESSURE: ['토출 압력', 'ps1', 'bar', '까지 떨어짐'], HIGH_VIBRATION: ['팬 진동', 'vs1_peak', 'mm/s', '까지 오름'] };
  const span = s => s >= 60 ? `${Math.round(s / 60)}분` : `${s}초`;
  function interlockWhy(o) {
    const fc = o.forecastContext || {}, values = fc.values || {}, trip = typeof TS_TRIP === 'number' ? `, 보호 정지는 ${TS_TRIP} ℃` : '';
    const said = (fc.predicted_interlocks || []).filter(k => STOPS[k]).map(k => { const [name, key, unit, way] = STOPS[k]; return Number.isFinite(values[key]) ? `${name} ${num(values[key])} ${unit}${way}${k === 'OVERTEMP' ? trip : ''}` : name; });
    return `이대로 운전하면 ${fc.horizon_s ? span(fc.horizon_s) + ' 안에 ' : ''}보호 정지에 걸린다고 예측했습니다${said.length ? ` (${said.join(' · ')})` : ''}`;
  }
  // 정비 실행 계획을 세우지 못한 까닭(execution:pm-plan): 검사가 남긴 설비별 근거(maintenanceDiagnostics)에서 어느 설비의 무엇인지를 말한다
  function planWhy(v, o, facts) {
    const W = window.hydWords, dx = o.maintenanceDiagnostics || {}, text = UI.ruleText(v), at = facts[(o.window || {}).basis], limit = facts.pm_limit_hours ?? (dx.assets || []).map(a => a.applicability?.limit_hours).find(Number.isFinite);
    if (/운전시간이 허용 상한을 넘거나/.test(text)) return typeof at === 'number' ? [`그때의 운전시간이 ${W.num(at)}시간이라 허용 상한${typeof limit === 'number' ? ` ${W.num(limit)}시간` : ''}을 넘습니다`] : ['그때의 운전시간을 확인하지 못했습니다'];
    // 까닭이 여럿이면 「; 」로 이어져 온다(maintenance_policy.scope) — 하나씩 푼다
    const lost = (dx.assets || []).flatMap(a => (a.parts || []).filter(p => p.verified === false).map(p => [a, p]));
    return text.split(/;\s*/).flatMap(t => { const hits = /부품의 수량이나 재고를 확인할 수 없/.test(t) ? lost.filter(([, p]) => t.trim().endsWith(p.name || p.part_no || '부품')) : [];
      return hits.length ? hits.map(([a, p]) => { const pack = a.service?.package_name, part = p.name || p.part_no || '부품';
        return `${a.asset}${W.josa(a.asset, '은/는')} ${pack ? `이번이 「${pack}」 차례라 ` : ''}${part}${W.josa(part, '이/가')} 드는데, ${p.qty == null ? '문서에 얼마나 드는지가 없어' : '재고 기록이 없어'} 재고가 되는지 확인할 수 없습니다`; }) : [t.replace(/[.\s]+$/, '')]; });
  }
  // 제외된 안의 까닭 목록. d = 그 안이 든 판단(값을 읽는다). 같은 사실을 두 규칙이 말하면 값을 말하는 쪽 하나만 남긴다(원문은 접기에 그대로 있다)
  function excludedWhy(o, d) {
    const facts = factsOf(o, d), vs = o.violations || [], hot = (o.forecastContext?.predicted_interlocks || []).includes('OVERTEMP') && vs.some(v => v.rule === 'forecast:predicted-interlock');
    const late = vs.some(v => /^\s*hours_at_\w+\s*>/.test(v.when || '') && seenValues(v, facts));
    return [...new Set(vs.flatMap(v => {
      if (v.rule === 'forecast:predicted-interlock') return [interlockWhy(o)];
      if (hot && /^\s*forecast_ts1\s*>/.test(v.when || '')) return [];
      if (v.rule === 'execution:pm-plan') return late && /운전시간이 허용 상한을 넘거나/.test(v.annotation || '') ? [] : planWhy(v, o, facts);
      const text = UI.ruleText(v).replace(/[.\s]+$/, ''), now = seenValues(v, facts);
      return [now ? `${text} (${now})` : text];
    }).filter(Boolean))];
  }
  // 정비 인원이 모자라는 안: 몇 명이 드는데 몇 명이 있는지(제외 까닭이 따로 있는 안에도 덧붙인다 — 접힌 칸 안에만 있던 말)
  function crewShort(o) {
    const s = (o.maintenancePlan || o.maintenanceDiagnostics || {}).staffing;
    return s && s.arrangement_required === true && s.confirmed !== true && typeof s.shortfall === 'number' && s.shortfall > 0 ? `정비 인원이 ${num(s.shortfall)}명 모자랍니다(${num(s.required)}명이 드는데 ${num(s.available)}명)` : '';
  }
  /* 효과 확인에서 미달이 될 것이 지금 예측에 이미 보이는가: 조치 뒤 효과를 재는 흐름이면, 그 기준(흐름 정의의 회복 기준 {tag, op, limit})과 예측 끝의 값을 견준다.
     평형 유온만 보이면 기준 안으로 읽힌다 — 평형에 닿기 전에 잰다. 회복은 값이 기준 안이고 경보도 꺼져야 하므로, 다 내려간 값(평형)이 경보가 꺼지는 문턱에 못 미치는
     안도 미달이 된다(팬 85 % — 53.4 ℃에서 멈추는데 경보는 52 ℃ 아래에서 꺼진다). def · stepId: 이 승인 단계가 든 흐름. 견줄 수 없거나 기준 안이면 빈 글 */
  function recoveryRisk(def, stepId, o, d, pattern, alert) {
    const c = def?.alertPolicy?.patterns?.[pattern], fc = o.forecastContext || {}, tag = String(c?.tag || '').toLowerCase(), v = fc.values?.[tag], W = window.hydWords;
    if (!c || !Number.isFinite(c.limit) || !Number.isFinite(v) || !(o.actions || []).some(a => a.kind === 'command') || !ahead(def, stepId, knownAfter(o, d)).steps.some(x => x.tool === 'incident:reobserve')) return '';
    const unit = W.unit(tag), name = W.fieldName(tag), said = x => `${num(x)}${unit ? ' ' + unit : ''}`, value = said(v);
    if ({ '<': v < c.limit, '<=': v <= c.limit, '>': v > c.limit, '>=': v >= c.limit }[c.op] !== false) {
      const need = c.requireClear ? W.clearNeed(alert, c.tag) : null, settled = (o.forecast || []).find(f => f.variable === 'sv:' + tag)?.value;
      return need && Number.isFinite(settled) && !need.met(settled) ? `${need.text}. 지금 계산으로는 이 안으로 ${name}${W.josa(name, '이/가')} ${said(settled)}에서 멈춥니다. 승인하면 「미달」로 끝날 수 있습니다.` : '';
    }
    return `지금 계산으로는 ${fc.horizon_s ? span(fc.horizon_s) + ' 뒤에도 ' : ''}${name}${W.josa(name, '이/가')} ${value}라 효과 확인 기준(${W.num(c.limit)}${unit ? ' ' + unit : ''} ${{ '<': '아래', '<=': '이하', '>': '위', '>=': '이상' }[c.op]})에 들지 못합니다. 승인하면 「미달」로 끝날 수 있습니다.`;
  }
  /* 모든 안이 제외됐을 때의 까닭을 화면 말로: 안마다의 첫 사유(다른 값을 몰라서 따라 걸린 규칙 — unknown 이 붙은 것 — 은 뺀다)에서
     운영자에게 하는 말(「— … 확인하고 다시 판단하세요」)과 내부 이름 괄호(「(forecast_ts1)」)를 떼어 낸 문장. 모든 안의 까닭이 같으면 same = true 로 한 번만 말한다.
     받은 원문은 noneHtml 의 접기 안에 그대로 있다 */
  function noneSummary(d) {
    const opts = d.options || [];
    const plain = t => UI.idText(String(t || '')).split(' — ')[0].replace(/\s*\([a-z][a-z0-9_]*(?:,\s*[a-z][a-z0-9_]*)*\)/g, '').replace(/\s+/g, ' ').trim().replace(/[.:]+$/, '');
    const main = o => { const vs = o.violations || []; const own = vs.filter(v => !(v.unknown || []).length); return [...new Set(excludedWhy({ ...o, violations: own.length ? own : vs }, d).map(plain).filter(Boolean))]; };
    const per = opts.map(o => ({ name: UI.idText(o.name || o.id), reasons: main(o) }));
    const key = r => r.reasons.join('|');
    const same = per.length > 0 && !!per[0].reasons.length && per.every(r => key(r) === key(per[0]));
    return { same, reasons: same ? per[0].reasons : [], per };
  }
  /* ================================================================ 승인하면 무엇이 일어나는가
     안의 동작 목록(서버가 준 option.actions)과 이 처리 건의 흐름 정의를 함께 읽는다 — 이 흐름에 정말 있는 단계만 말하고, 다음이 또 사람 승인이면 그 사실을 먼저 말한다.
     서버의 approval_turn.after 는 지금 열린 승인 단계 하나에 대한 것이라, 다른 안을 고를 때마다 달라지는 이 문장은 여기서 만든다. */
  const GATE = new Set(['formHandler:select_card', 'formHandler:approve']);
  // 정의의 분기 조건(「approval == '승인'」 꼴)을 아는 값으로 판정한다: 참 · 거짓 · null(모르는 값이거나 이 꼴이 아닌 식 — 그 길도 갈 수 있는 길로 본다)
  function judge(cond, known) {
    const m = /^\s*([A-Za-z_]\w*)\s*(==|!=|>=|<=|>|<)\s*('[^']*'|"[^"]*"|True|False|-?\d+(?:\.\d+)?)\s*$/.exec(String(cond || ''));
    if (!m || known[m[1]] === undefined || known[m[1]] === null) return null;
    const have = known[m[1]], raw = m[3], want = /^['"]/.test(raw) ? raw.slice(1, -1) : raw === 'True' ? true : raw === 'False' ? false : Number(raw);
    return { '==': have === want, '!=': have !== want, '>': have > want, '>=': have >= want, '<': have < want, '<=': have <= want }[m[2]];
  }
  /* 한 단계가 끝난 뒤 닿을 수 있는 단계를 흐름의 차례대로. 다음 사람 승인(gates)에서 멈춘다 — 그 뒤는 그 사람이 정한다.
     분기 규칙은 엔진(engine.reachable_activities)과 같다: 참인 선으로, 없으면 「그 밖의 경우」 선으로. 모르는 값으로 갈리면 두 길 모두 본다(unsure) */
  function ahead(def, from, known) {
    const acts = new Map((def.activities || []).map(a => [a.id, a])), gws = new Map((def.gateways || []).map(g => [g.id, g])), outs = new Map();
    (def.sequences || []).forEach(q => { if (!outs.has(q.source)) outs.set(q.source, []); outs.get(q.source).push(q); });
    const isDefault = q => { const x = typeof q.properties === 'string' ? JSON.parse(q.properties || '{}') : q.properties || {}; return x.default === true; };
    const steps = [], gates = [], seen = new Set([from]), queue = (outs.get(from) || []).map(q => [q.target, false, false]);
    // 실제로 무엇을 하는 단계(설비 명령 · 업무 거래 · 정비)나 AI가 다시 판단하는 단계를 지난 뒤의 승인은 「다음 사람의 승인」이 아니다 — 미달이면 판단으로 되돌아가는
    // 흐름에서는 그 길로 첫 승인에 다시 닿는다
    const works = a => !!a.agentMode || !/^(formHandler:|process:(report|wait))/.test(a.tool || 'formHandler:');
    while (queue.length) {
      const [id, unsure, done] = queue.shift(); if (seen.has(id)) continue; seen.add(id);
      const a = acts.get(id), list = outs.get(id) || [];
      if (a && GATE.has(a.tool)) { if (!done) gates.push({ id, name: UI.flowName(a.name || id), unsure }); continue; }
      if (a) steps.push({ id, name: a.name || id, tool: a.tool || '', unsure });
      const past = done || !!(a && works(a));
      if (gws.has(id) && (gws.get(id).type || 'exclusiveGateway') === 'exclusiveGateway') {
        const judged = list.filter(q => q.condition && !isDefault(q)).map(q => [q, judge(q.condition, known)]);
        const other = list.find(isDefault) || list.find(q => !q.condition), sure = judged.find(([, ok]) => ok === true);
        const open = sure ? [sure] : judged.filter(([, ok]) => ok === null);
        open.forEach(([q, ok]) => queue.push([q.target, unsure || ok !== true, past]));
        if (!sure && other) queue.push([other.target, unsure || open.length > 0, past]);
      } else list.forEach(q => queue.push([q.target, unsure, past]));
    }
    return { steps, gates };
  }
  const factsOf = (o, d) => ({ ...(d?.facts || {}), ...(o.facts || {}) });
  // 승인한 뒤 분기가 읽는 값 가운데 지금 아는 것(승인 경로가 처리 건에 넣는 값과 같은 이름)
  function knownAfter(o, d) {
    const acts = o.actions || [], codes = new Set(acts.map(a => a.code)), c = window.hydWords?.purchaseEconomics(o) || {}, f = factsOf(o, d);
    const kind = acts.some(a => a.kind === 'command') ? 'control' : codes.has('WO_CREATE') || codes.has('WO_RESCHEDULE') ? 'work_order' : codes.has('PR_CREATE') ? 'purchase' : 'other';
    return { approval: '승인', chosen_skill: o.id, chosen_skill_kind: kind, ...(kind === 'purchase' ? { approved_amount: c.purchase_amount ?? f.po_amount, approved_qty: c.quantity ?? f.need_qty, approved_supplier: o.resolvedSupplier?.id } : {}) };
  }
  const SAY = { up: ['올리고', '올립니다'], down: ['낮추고', '낮춥니다'], same: ['그대로 두고', '그대로 둡니다'], set: ['맞추고', '맞춥니다'], pump: ['바꾸고', '바꿉니다'], send: ['보내고', '보냅니다'] };
  // 설비에 보내는 값 하나를 앞말과 동사로. now = 지금 설비 값 { fan_pct, load_pct } — 모르면 올린다 · 낮춘다를 지어내지 않는다(100 %는 더 올릴 곳이 없으니 올리는 것이다)
  function commandPart(a, now) {
    const v = Number(a.value), cur = now?.[a.param], way = cur != null && Number.isFinite(Number(cur)) ? (v > cur ? 'up' : v < cur ? 'down' : 'same') : v >= 100 ? 'up' : 'set';
    if (a.code === 'FAN_SET') return [`쿨러 팬 속도를 ${num(v)} %로`, way];
    if (a.code === 'LOAD_SET') return [`펌프 부하를 ${num(v)} %로`, way];
    if (a.code === 'PUMP_SELECT') return [`운전 펌프를 ${UI.idText(String(a.value))}${hydWords.josa(String(a.value), '으로/로')}`, 'pump'];
    const name = `「${UI.idText(a.name || a.code)}」`;
    return a.value != null ? [`${name} 값을 ${UI.idText(String(a.value))}${hydWords.josa(String(a.value), '으로/로')}`, 'set'] : [`${name} 명령을`, 'send'];
  }
  // 정비 시기: 지금 세우고 하는 정비와 정해진 시각만 말한다. 정하지 않은 시기는 서버의 이름(「일정 미정 — 정비 담당자가 정함」)이나 「일정 미정」이다(지어내지 않는다)
  const timeOf = w => w && w.immediate === true ? '설비를 세우고 하는 정비, 시기는 지금 바로' : w && w.starts_at ? `예정된 정비 시간 ${UI.dateTime(w.starts_at)}` : (w && w.undecided && w.label) || '일정 미정';
  // 정비 요청의 할 일 이름: 정기 정비 계획이면 설비와 「정기 정비」, 아니면 그 동작이 가리키는 조치 방법(「부하 70 %와 야간 핀 세척」은 SOP-COOL-14, 비어 있으면 이 안의 것)의 이름.
  // AI 가 처음 낸 안들에서 찾는다(서버 main._work_task 와 같다) — 값을 바꿔 승인한 판단에는 그 안 하나만, 바꾼 값이 붙은 이름으로 남는다
  function workName(a, o, d) {
    const plan = o.maintenancePlan, assets = (plan?.assets || []).map(x => x && x.asset).filter(Boolean);
    if (plan) return `${assets.length ? assets.join(' · ') + ' ' : ''}정기 정비`;
    const sop = a.value || o.sopId, work = (UI.asProposed(d)?.options || []).find(x => x.sopId === sop);
    return UI.idText(work ? work.name : (sop !== o.sopId && UI.names['skill:' + String(sop || '').toLowerCase()]) || o.name || '');
  }
  // from 다음의 길에서 stop 단계(효과 확인)를 지나지 않고 tool 단계에 닿는가 — 그 단계에서 나가는 선을 지운 그림에서 같은 규칙(ahead)으로 본다
  function reachedBefore(def, from, known, tool, stop) {
    const ends = new Set((def.activities || []).filter(a => a.tool === stop).map(a => a.id));
    return ahead({ ...def, sequences: (def.sequences || []).filter(q => !ends.has(q.source)) }, from, known).steps.some(x => x.tool === tool);
  }
  /* 승인하면 일어나는 일. 돌려주는 값: { lines(문장들), gate(다음 사람 승인 — 없으면 null), toast(승인을 누른 뒤의 알림) }
     def: 처리 건의 흐름 정의, stepId: 이 승인 단계, o: 고른 안(값을 바꿔 다시 본 안이면 그것), d: 판단, now: 지금 설비 값 */
  function outlook(def, stepId, o, d, now, came = []) {
    const skipped = new Set((o.flow_skips || []).map(x => x.code)), acts = (o.actions || []).filter(a => !skipped.has(a.code)), known = knownAfter(o, d);
    const path = ahead(def || {}, stepId, known), has = tool => path.steps.some(x => x.tool === tool), first = [], after = [];
    const parts = acts.filter(a => a.kind === 'command').map(a => commandPart(a, now)), command = parts.map(([text, way], i) => `${text} ${SAY[way][i === parts.length - 1 ? 1 : 0]}`).join(', ');
    // 정비 요청을 효과 확인보다 먼저 등록하게 그린 흐름이면 「효과가 확인되면」이라 하지 않는다 — 회복하지 못해도 이미 나간다
    const checks = has('incident:reobserve'), afterCheck = checks && !reachedBefore(def || {}, stepId, known, 'enterprise:WO_CREATE', 'incident:reobserve');
    if (command) first.push(`${command}.`);
    acts.forEach(a => {
      if (a.code === 'WO_CREATE') {
        const when = o.maintenancePlan?.window || o.window, work = workName(a, o, d), text = `${work}${/정비$/.test(work) ? '' : ' 정비'} 요청을 등록합니다(${timeOf(when)}).`;
        if (command && afterCheck) after.push('효과가 확인되면 ' + text); else first.push(text);
        if (!command && checks && (when?.immediate || when?.starts_at)) after.push('정비가 끝나면 효과를 확인합니다.');
      } else if (a.code === 'WO_RESCHEDULE') first.push(`이미 등록한 정비 요청${o.maintenancePlan?.ref ? ' ' + o.maintenancePlan.ref : ''}의 일정을 바꿉니다(${timeOf(o.maintenancePlan?.window)}).`);
      else if (a.code === 'PR_CREATE') {
        const c = window.hydWords?.purchaseEconomics(o) || {}, f = factsOf(o, d), quote = o.resolvedSupplier?.quote?.name, part = d?.origin?.part, no = part?.partNo || f.part_no, qty = c.quantity ?? f.need_qty, price = won(c.purchase_amount ?? f.po_amount);
        const goods = `${part?.name || (no ? `부품 ${no}` : '부품')}${qty != null ? ` ${num(qty)}개` : ''}`;
        first.push(`${goods}${hydWords.josa(goods, '을/를')} ${quote ? `${quote}에` : '고른 공급사에'} 발주합니다${price ? `(${price})` : ''}.`);
        if (has('enterprise:GR_CONFIRM')) after.push('물건이 오면 수량과 검사 결과를 확인합니다.');
      } else if (a.kind !== 'command') first.push(`「${UI.idText(a.name || a.code)}」 조치를 실행합니다.`);
    });
    const orders = acts.some(a => /^WO_/.test(a.code));
    // 흐름이 조치 뒤에 덧붙이는 정비 요청(안의 동작에 없는 것): 대상은 판단이 실어 온 고장 난 구성 요소(option.component), 시기는 아무도 정하지 않았다
    if (command && !orders && has('enterprise:WO_CREATE')) after.push(`${afterCheck ? '효과가 확인되면 ' : '이어서 '}${o.component ? UI.idText(o.component) : '고장 원인'} 점검 요청도 남깁니다(일정 미정).`);
    if (command && checks && (!after.length || !afterCheck && has('enterprise:WO_CREATE'))) after.push('그 뒤 효과를 확인합니다.');
    const does = [...first, ...after], gate = path.gates.find(g => ![stepId, ...came].includes(g.id)) || null;
    // 서버는 승인을 저장하자마자 답하고, 그 뒤에 지금 조건을 다시 확인한다 — 알림이 이미 실행한 것처럼 말하지 않게
    const next = `지금 조건을 다시 확인한 뒤 ${command ? '설비에 명령을 보냅니다' : orders ? '정비 요청을 등록합니다' : acts.some(a => a.code === 'PR_CREATE') ? '발주합니다' : '다음 단계로 넘어갑니다'}`;
    // 안의 동작을 모르는 승인(학생이 그린 흐름의 안 고르기)은 다음 단계의 이름만 말한다
    if (!gate && !does.length) { const n = path.steps[0]; return { gate, lines: n && !n.unsure ? [`승인하면 「${UI.flowName(n.name)}」 단계로 넘어갑니다.`] : [], toast: '승인했습니다. 다음 단계로 넘어갑니다.' }; }
    if (!gate) return { gate, lines: [`승인하면 ${does[0]}`, ...does.slice(1)], toast: `승인했습니다. ${next}.` };
    const to = `${/승인$/.test(gate.name) ? gate.name : `「${gate.name}」 단계`}${/승인$/.test(gate.name) ? '으로' : '로'}`;
    // 다음 사람도 승인한 뒤에 일어날 일은 그 승인 단계 뒤의 흐름에서 읽는다
    const rest = gate.unsure ? { lines: [] } : outlook(def, gate.id, o, d, now, [stepId, ...came]), then = rest.lines.length ? [rest.lines[0].replace(/^승인하면 /, '그 승인까지 끝나면 '), ...rest.lines.slice(1)] : [];
    return gate.unsure ? { gate, lines: [`승인하면 조건에 따라 ${to} 넘어가거나 바로 실행합니다.`, ...does], toast: '승인했습니다. 다음 단계로 넘어갑니다.' }
      : { gate, lines: [`승인하면 ${to} 넘어갑니다.`, ...then], toast: `승인했습니다. ${to} 넘어갑니다.` };
  }

  // 반려하면 일어나는 일 한 문장: 흐름의 반려 갈래에서 읽는다(알림 · 보고만 남으면 처리 건이 끝나는 것이다)
  function rejectLine(def, stepId) {
    const path = ahead(def || {}, stepId, { approval: '반려' }), next = path.steps.find(x => x.tool !== 'process:report') || path.gates[0];
    return `반려하면 제안한 조치를 실행하지 않고 ${next ? `「${UI.flowName(next.name)}」 단계로 넘어갑니다` : '처리 건을 끝냅니다'}.`;
  }

  /* ================================================================ 승인 기록 — 승인 단계마다 하나(누가 어느 역할로 · 언제 · 무엇을 · 왜)
     조치 후보 승인은 승인 기록 행(view.approvals[] — todo_id 가 그 단계의 작업 id), 안 고르기 승인과 반려는 그 단계의 접수 기록(APPROVAL_ACCEPTED · APPROVAL_REJECTED)에서 읽는다.
     처리 건 값의 approved_by · approved_role 은 마지막 승인자의 것이라 단계의 기록으로 쓰지 않는다 — 두 사람이 승인한 건에서 앞사람이 뒷사람으로 보였다 */
  function recordOf(view, w, events) {
    const own = (events || view.events || []).filter(x => x.todo_id === w.id), last = job => [...own].reverse().find(x => x.job_id === job) || null;
    const a = (view.approvals || []).find(x => x.todo_id === w.id) || null, no = last('APPROVAL_REJECTED'), yes = last('APPROVAL_ACCEPTED');
    if (no || w.output?.approval === '반려') {
      const x = no?.data || {};
      return { step: w, no: true, by: x.user_id || x.by || '', role: x.role || w.user_id, reason: x.reason || w.output?.approval_reason || '', t: no?.timestamp || w.end_date, option: null, row: null };
    }
    if (a) { const p = a.payload || {}; return { step: w, no: false, by: p.by || '', role: p.role || '', reason: p.reason || '', t: a.created_at || w.end_date, option: p.plan?.option || (p.option ? { id: p.option } : null), row: a, void: a.status === 'DISCARDED' }; }
    if (yes || w.output?.approval === '승인') { const x = yes?.data || {}; return { step: w, no: false, by: x.by || '', role: x.role || '', reason: x.reason || w.output?.approval_reason || '', t: yes?.timestamp || w.end_date, option: x.option && typeof x.option === 'object' ? x.option : null, row: null }; }
    return null;
  }
  function records(view) {
    const tool = new Map((view.definition?.activities || []).map(a => [a.id, a.tool]));
    return (view.workitems || []).filter(w => GATE.has(w.tool || tool.get(w.activity_id))).map(w => recordOf(view, w)).filter(Boolean).sort((x, y) => String(x.t || '').localeCompare(String(y.t || '')));
  }

  /* ================================================================ 고를 수 있는 안의 표 */
  // 지금 승인할 안과 추천안 · 평가 상태. 추천안은 AI 가 처음 낸 것이다 — 앞사람이 다시 보고 승인한 판단에는 그 안 하나만 남아, 거기서 추천을 찾으면 사람이 고른 안이 추천안이 된다
  function pick(d, chosenId) {
    const opts = d.options || [], first = UI.asProposed(d) || d, usable = opts.find(o => o.feasible) || opts[0] || {};
    const rec = (first.options || []).find(o => o.id === first.recommended) || usable;
    const cur = opts.find(o => o.id === chosenId) || opts.find(o => o.id === rec.id) || usable;
    return { rec, cur, changed: cur.id !== rec.id, state: UI.evaluationInfo(cur, d).state, blocked: UI.executionBlocked(cur, d), none: opts.length > 0 && !d.recommended && !opts.some(o => o.feasible) };
  }
  const explained = d => d.explanation ? UI.fold('판단 서비스의 설명 전문', `<p class="prose" style="margin:0">${e(UI.idText(d.explanation))}</p>`) : '';
  const lines = xs => xs.filter(Boolean).map(x => `<span class="opts-line">${x}</span>`).join('');
  // 추천안과의 거리 한 줄: 얼마나 낮은가 — 어디서 뒤지고 앞서는가
  function gapLine(o, rec, opts) {
    const cost = costOf(o), base = costOf(rec);
    if (cost != null && base != null) return Number.isFinite(cost) && Number.isFinite(base) ? (cost === base ? '추천안과 비교 총비용이 같습니다' : `추천안보다 비교 총비용이 ${won(Math.abs(cost - base))} ${cost > base ? '높습니다' : '낮습니다'}`) : '';
    const diff = Number.isFinite(+o.score) && Number.isFinite(+rec.score) ? +rec.score - +o.score : NaN, part = partDiff(o, rec, opts);
    return [Number.isFinite(diff) && diff > 0 ? `추천안보다 점수가 ${num(diff)} 낮습니다` : '', part].filter(Boolean).join(' — ');
  }
  // 한 안의 까닭 줄들(HTML): 제외된 안은 제외 까닭, 추천안은 예측, 나머지는 추천안과의 거리 → 좋아지는 것 · 감수할 것 → 선례 → 주의. 승인 판의 표와 진행 상황의 후보 비교가 같은 줄을 쓴다
  function whyLines(o, d) {
    const all = d.options || [], { rec } = pick(d, null), warn = cautions(o).map(e);
    if (!o.feasible) return lines([`제외 — ${e(excludedWhy(o, d).join(' · ') || '실행 검사를 통과하지 못했습니다')}`, crewShort(o) ? `<b>주의</b> ${e(crewShort(o))}` : '']);
    const head = forecastDecides(o, all) ? (o.forecast || []).slice(0, 2).map(x => `${e(UI.idText(x.name))} <b class="num">${e(num(x.value))}${x.unit ? ' ' + e(x.unit) : ''}</b>`).join(' · ') : '';
    const own = !head && costOf(o) == null ? ownPairs(o, d).map(([k, x]) => `${e(k)} <b class="num">${e(x)}</b>`).join(' · ') : '';      // 예측이 고르는 근거가 아닌 업무 안은 그 안의 값(정비 시점과 그때의 운전시간)
    return lines([o.id === rec.id ? (head ? `예측 ${head}` : own) : e(gapLine(o, rec, all)), o.id === rec.id ? '' : own, ...effectsOf(o).map(([k, xs]) => k === UI.t('card.expected') ? `${k} — ${xs.map(e).join(' · ')}` : `${k} <span class="opts-val">${xs.map(e).join(' · ')}</span>`), o.precedent?.n ? `과거 같은 선택 ${o.precedent.n}건(${e(UI.t('card.precedentFixed'))})${o.precedent.reasons?.[0] ? ` — ${e(o.precedent.reasons[0])}` : ''}` : '', warn.length ? `<b>주의</b> ${warn.slice(0, 2).join(' · ')}` : '']);
  }
  /* 안 전부를 표 한 장으로: 고르기 · 조치 후보(까닭 줄들) · 점수(구매 안은 비교 총비용). opt: { pending, only(두 번째 승인 — 이 안만 고를 수 있다), adjust(html), extra(html) }
     안마다의 값(구매 안은 열두 줄)은 고른 안만 펴고 나머지는 접어 둔다. 펴 둔 접기는 data-ap-open(다시 그려도 펴 둔다) */
  const detailFold = (html, open) => !String(html || '').trim() ? '' : `<details class="fold ap-detail" data-plain${open ? ' open data-ap-open' : ''}><summary>이 안의 값</summary><div class="fold-body">${html}</div></details>`;
  const byPlace = (d, rec) => [...(d.options || [])].sort((a, b) => (b.id === rec.id) - (a.id === rec.id) || (b.feasible - a.feasible) || ((a.rank || 99) - (b.rank || 99)));
  function choicesHtml(d, chosenId, opt = {}) {
    const { rec, cur } = pick(d, chosenId), byCost = (d.options || []).some(o => costOf(o) != null);
    const rows = byPlace(d, rec).map(o => {
      const out = !o.feasible, can = opt.pending && !out && !UI.executionBlocked(o, d) && (!opt.only || opt.only === o.id);
      const values = UI.evaluationHtml(o, d, { raw: false }) + (window.hydWords?.purchaseContextHtml(o, d) || '') + (window.hydWords?.maintenanceHtml(o, { told: true, asset: d.asset }) || '');
      return { pick: o.id === cur.id, out, name: UI.idText(o.name), forId: `hopt-${o.id}`, score: out || byCost || !(+o.score > 0) ? null : +o.score, scoreHtml: out ? '제외' : byCost ? e(costText(o)) : minus(o.score),
        lead: `<input type="radio" class="input" name="hopt" id="hopt-${e(o.id)}" value="${e(o.id)}" ${o.id === cur.id ? 'checked' : ''} ${can ? '' : 'disabled'} aria-label="${e(UI.idText(o.name))} 안 고르기">`,
        nameHtml: o.id === rec.id && o.name === rec.name ? ` ${UI.chipText('추천안')}` : '', noteHtml: `${whyLines(o, d)}${detailFold(values, o.id === cur.id)}` };
    });
    return `${UI.optionsTable(rows, { lead: '고르기', cls: 'ap-choices', scoreLabel: byCost ? '비교 총비용' : undefined })}${evidence(cur)}${opt.adjust || ''}${explained(UI.asProposed(d))}${opt.extra || ''}${UI.evaluationRawHtml(cur, d)}`;
  }
  // 모든 안이 제외됐을 때: 까닭이 모두 같으면 판의 머리가 이미 한 번 말했으므로 안의 이름만 두고, 다르면 안마다 까닭을 한 줄로 보인다. 사유 원문은 접어 둔다
  function noneHtml(d, opt = {}) {
    const opts = d.options || [], sum = noneSummary(d);
    const raw = UI.fold('제외된 까닭 원문', UI.optionsTable(opts.map(o => ({ rank: '–', name: UI.idText(o.name || o.id), noteHtml: lines((o.violations || []).map(v => e(UI.ruleText(v)))) || '실행 검사를 통과하지 못했습니다' }))));
    return `<div class="ap-none" data-ap-none>${sum.same ? `<div class="ap-row"><span class="ap-label">제외된 안 ${opts.length}개</span><span class="chips">${sum.per.map(r => `<span class="badge" data-variant="secondary">${e(r.name)}</span>`).join('')}</span></div>`
      : UI.optionsTable(sum.per.map(r => ({ rank: '–', name: r.name, note: r.reasons.join(' · ') || '실행 검사를 통과하지 못했습니다' })))}${raw}${explained(d)}${opt.extra || ''}</div>`;
  }

  /* ================================================================ 사람 승인(formHandler:approve): 앞 AI 단계가 낸 안 가운데 하나를 고르는 승인
     에이전트 단계가 낸 처리 건 값(예: proposal)을 승인 설정(approval: options · key · recommended · losers · docs)으로 읽는다.
     받는 모양: options[{<구분 칸, 기본 slot>, reason, score, …}] · recommended = 추천 안의 구분 값 · losers[{<구분 칸>, why}] · docs[{title, link}].
     모양이 다르면 숨기지 않는다 — 무엇이 다른지 말하고 받은 값을 펼쳐 보인다(problems). 서버 검사는 procsvc/approval_part.py. */
  const KEY_DEFAULT = 'slot';
  const isObj = x => x !== null && typeof x === 'object' && !Array.isArray(x);
  function at(values, path) {
    let cur = values;
    for (const part of String(path).split('.')) {
      if (Array.isArray(cur) && /^\d+$/.test(part) && +part < cur.length) cur = cur[+part];
      else if (isObj(cur) && Object.prototype.hasOwnProperty.call(cur, part)) cur = cur[part];
      else return undefined;
    }
    return cur;
  }
  /* values: 이 단계가 받은 값, cfg: 활동의 approval 설정 → { key, options, usable, rec, losers, docs, problems, raw } */
  function proposal(values, cfg) {
    cfg = cfg || {};
    const key = cfg.key || KEY_DEFAULT, problems = [], raw = {};
    if (!cfg.options) return { key, options: [], usable: false, rec: null, losers: [], docs: [], raw, problems: ['승인 단계의 설정에 어느 값에서 안을 고르는지가 없습니다'] };
    const options = at(values || {}, cfg.options);
    raw[cfg.options] = options;
    let usable = Array.isArray(options) && options.length > 0;
    if (options === undefined) problems.push(`앞 단계가 고를 안(${cfg.options})을 내지 않았습니다`);
    else if (!usable) problems.push(`고를 안(${cfg.options})이 비어 있거나 목록이 아닙니다`);
    const list = usable ? options : [], seen = new Set();
    list.forEach((o, i) => {
      const n = i + 1;
      if (!isObj(o) || o[key] == null || o[key] === '') { problems.push(`${n}번째 안에 이름(${key})이 없습니다`); usable = false; return; }
      if (seen.has(String(o[key]))) { problems.push(`이름이 「${o[key]}」인 안이 둘입니다`); usable = false; }
      seen.add(String(o[key]));
      if (typeof o.reason !== 'string' || !o.reason.trim()) problems.push(`「${o[key]}」 안에 까닭(reason)이 없습니다`);
      if (!Number.isFinite(o.score)) problems.push(`「${o[key]}」 안의 점수(score)가 숫자가 아닙니다`);
    });
    let rec = null;
    if (cfg.recommended) {
      const r = at(values || {}, cfg.recommended);
      raw[cfg.recommended] = r;
      rec = list.find(o => isObj(o) && String(o[key]) === String(r)) || null;
      if (r !== undefined && !rec) problems.push(`추천한 「${r}」${hydWords.josa(String(r), '이/가')} 고를 안에 없습니다`);   // 값이 없으면 추천 없음(선택 칸 — approval_part.CONFIG)
    }
    const listOf = (field, ok, what) => {
      if (!cfg[field]) return [];
      const v = at(values || {}, cfg[field]);
      raw[cfg[field]] = v;
      if (v === undefined) return [];   // 선택 칸 — 없으면 빈 목록(서버 approval_part 와 같은 규칙)
      if (!Array.isArray(v)) { problems.push(`${what}(${cfg[field]})이 목록이 아닙니다`); return []; }
      v.forEach((x, i) => { const why = ok(x); if (why) problems.push(`${what} ${i + 1}번째: ${why}`); });
      return v.filter(x => !ok(x));
    };
    const losers = listOf('losers', x => !isObj(x) || x[key] == null ? `이름(${key})이 없습니다` : typeof x.why !== 'string' || !x.why.trim() ? '추천하지 않은 까닭(why)이 없습니다' : '', '추천하지 않은 안');
    const docs = listOf('docs', x => !isObj(x) || typeof x.title !== 'string' ? '제목(title)이 없습니다' : !/^https?:\/\//.test(String(x.link || '')) ? '링크(link)가 http(s) 주소가 아닙니다' : '', '근거 자료');
    return { key, options: list.filter(isObj), usable, rec, losers, docs, problems, raw };
  }
  // 안이 실어 온 나머지 값을 「이름 값」으로: 이름은 화면 사전 · 이 흐름이 붙인 칸 이름, 묶음 값은 그 안의 값까지 풀고 더 깊은 것은 개수로(전체는 표 아래 「받은 값 원문」)
  function plainValue(k, v) {
    if (Array.isArray(v)) return v.every(x => x === null || typeof x !== 'object') ? v.map(x => UI.idText(String(x))).join(' · ') : `${v.length}건`;
    if (isObj(v)) return Object.entries(v).map(([x, y]) => `${hydWords.fieldName(x)} ${y !== null && typeof y === 'object' ? `${Object.keys(y).length}건` : UI.valueText(x, y)}`).join(', ');
    return UI.valueText(k, v);
  }
  const proposalFacts = (o, key) => Object.entries(o).filter(([k, v]) => ![key, 'reason', 'score'].includes(k) && v != null && v !== '').map(([k, v]) => `${hydWords.fieldName(k)} ${plainValue(k, v)}`).join(' · ');
  /* m: proposal(...) 결과, chosenId: 지금 고른(또는 승인된) 안의 구분 값, opt: { pending, only }. 조치 후보 승인과 같은 표로 보인다 */
  function proposalHtml(m, chosenId, opt = {}) {
    const key = m.key, cur = m.options.find(o => String(o[key]) === String(chosenId)) || (opt.pending ? m.rec || m.options[0] : null);
    const rows = m.options.map((o, i) => ({ pick: o === cur, name: String(o[key]), score: Number.isFinite(o.score) ? o.score : null, forId: opt.pending ? `hopt-${i}` : '', nameHtml: o === m.rec ? ` ${UI.chipText('추천안')}` : '', noteHtml: lines([o.reason ? e(o.reason) : '', e(proposalFacts(o, key))]),
      ...(opt.pending ? { lead: `<input type="radio" class="input" name="hopt" id="hopt-${i}" value="${e(o[key])}" ${o === cur ? 'checked' : ''} ${m.usable && (!opt.only || opt.only === String(o[key])) ? '' : 'disabled'} aria-label="${e(o[key])} 안 고르기">` } : { rank: i + 1 }) }))
      .concat(m.losers.filter(x => !m.options.some(o => String(o[key]) === String(x[key]))).map(x => ({ out: true, name: String(x[key]), score: null, noteHtml: lines([`추천하지 않음 — ${e(x.why)}`]), ...(opt.pending ? { lead: '<span class="muted" aria-hidden="true">–</span>' } : { rank: '–' }) })));
    const docs = m.docs.map(d => `<a class="chip" href="${e(d.link)}" target="_blank" rel="noopener noreferrer">${e(d.title)}</a>`).join(' ');
    const off = m.problems.length ? `<div class="alert ap-off" data-variant="destructive" role="alert">${UI.icon('circle-alert')}<h2>AI 에이전트가 낸 결과의 형식이 맞지 않습니다</h2><section><ul>${m.problems.map(p => `<li>${e(p)}</li>`).join('')}</ul></section></div>` : '';
    return `${off}${rows.length ? UI.optionsTable(rows, { lead: opt.pending ? '고르기' : '', cls: 'ap-choices' }) : '<p class="muted">고를 안이 없습니다.</p>'}
      ${docs ? `<div class="ap-evidence"><div class="ap-row"><span class="ap-label">근거 자료</span><span class="chips">${docs}</span></div></div>` : ''}${Object.values(m.raw).some(x => x !== undefined) ? UI.raw(m.raw, { title: '받은 값 원문', open: !m.usable }) : ''}`;
  }

  window.hydApprove = { reasonFacts, effectRows, excludedWhy, crewShort, unitOf, plantBlock, recoveryRisk, cautions, partDiff, gapLine, whyLines, forecastDecides, ownValues, sentenceAbout, kindText, minus, costOf, costText, won, outlook, rejectLine, records, recordOf, pick, choicesHtml, noneHtml, noneSummary, proposal, proposalHtml };
})();
