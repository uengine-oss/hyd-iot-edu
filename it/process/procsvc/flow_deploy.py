"""B4 (확정 TODO B4) — 흐름 판본 배포: 경보 패턴 → 지금 배포된 흐름, 기준 흐름으로 되돌리기, 기준과 비교.

경보 하나가 어느 흐름으로 열리는가 (기존 alert_policy 계약 그대로 — `alert_policy.for_definition(raw, pattern)`):
  1. 배포 API로 배포된(마지막 배포 기록이 deploy/rollback) 흐름 중, 메시지 시작 + `alertPolicy.patterns`에 그 패턴이 있는
     흐름 — 학생이 배포한 흐름이 기본 제공 흐름(수업 흐름)보다 먼저이고, 같은 쪽에서 여러 개면 가장 최근에 배포한 것. 시작 6단계가 바뀐
     수업 흐름의 새 판본을 배포해도 학생 흐름이 맡던 경보를 가져가지 않는다(D-5 — 학생 흐름을 내리는 길은 [기준 흐름으로 되돌리기] 하나다).
  2. 없으면 기준 흐름(경보 진입 정의 `anomaly_response`)의 운영 판본(`proc_def.prod_version`). 지원하지 않는 패턴은 그 정의의
     `alertPolicy.unsupported`(사람 검토 alert_triage)로 간다 — 지금까지와 같다.
이미 열린 처리 건은 자기 판본(`bpm_proc_inst.proc_def_version`)으로 끝까지 간다(판본은 열 때 고정).

기준 보호: 기준 흐름 id(`rt.reference_ids` — 기준 파일 `anomaly_response`와 `alert_triage`)의 판본 원문은 불변 등록이라 바뀌지 않고,
"기준 흐름으로 되돌리기"(`POST /api/flows/deploy-reset`)는 운영 포인터만 기준으로 돌린다: 학생 흐름은 경보 경로에서 내리고(withdraw,
등록한 판본은 남음 — 지우는 것은 B3 `POST /api/flows/reset`), 기준 흐름의 운영 판본은 기준 판본(기동 파일 판본)으로(reset).
내 흐름 하나만 내리는 길은 withdraw(flows_api `POST /api/flows/{id}/withdraw`)다 — 전에는 하나를 내리려면 모두 내리고 나머지를 다시 배포해야 했다.
마지막 배포 기록이 seed(기동·마이그레이션 백필)인 흐름은 경보 경로를 가져가지 않는다 — 사람이 배포한 적 없는 옛 등록본이
조용히 경보를 가로채지 않게.

수업 흐름(P9, 사용자 결정 2026-10-23): 시작.bat 이 부르는 수업 흐름 설치(`POST /api/course-bootstrap`, course_bootstrap.py)는 배포 본문에
`class_flow: true`를 실어 배포의 주인을 '수업'으로 남긴다(proc_def.owner = procdb.CLASS_OWNER — 다른 배포 · 되돌리기 · 내리기는 지운다.
그 표시는 프로세스 안 호출만 실을 수 있다 — course_policy). 포털의 [기준 흐름으로 되돌리기]는 그 흐름을 경보 경로에 남기고 학생이 배포한
흐름만 내린다 — 응답 `kept`에 남긴 흐름을 싣는다. 수업 흐름까지 내리는 것은 출발본 불러오기(config_bundle — 파일이 수업 흐름을 다시
배포한다) 하나다. 흐름 id 접두어(c3_*)로 짐작하지 않는다.

제품 근거: process-gpt-vue3 `ProcessDefinitionVersionManager.vue`(반영 버전 = prod_version), `utils/bpmnDiff.ts`(바뀐 요소 목록).
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from hydcommon.words import josa

from .inbox import NOT_A_PERSON
from pydantic import BaseModel, Field

from . import engine

ROUTING_ACTIONS = ('deploy', 'rollback')   # 사람이 배포 API로 올린 흐름만 경보 패턴을 가져간다


def alert_patterns(raw: dict) -> list[str]:
    """Patterns a definition opens on an alert: a message start event plus the patterns named in its alertPolicy."""
    starts = [e for e in raw.get('events') or [] if isinstance(e, dict) and e.get('type') == 'startEvent']
    if not any(e.get('eventDefinition') == 'message' for e in starts):
        return []
    policy = raw.get('alertPolicy')
    patterns = policy.get('patterns') if isinstance(policy, dict) else None
    return sorted(p for p in (patterns or {}) if isinstance(p, str))


def _reference_ids(rt) -> set[str]:
    return set(getattr(rt, 'reference_ids', None) or {rt.defn.id})


def _base_version(rt) -> str:
    return getattr(rt, 'base_version', None) or rt.defn.raw['version']


def _require_base(rt) -> None:
    """P10: 기동 때 기준 파일 판본을 등록하지 못했으면(같은 판본 번호에 다른 원문이 이미 등록됨) 되돌리기 · 비교가 그 판본으로 가지 않는다 —
    같은 번호의 다른 원문을 '기준'으로 배포하면 조용히 틀린 흐름으로 되돌린다."""
    problem = getattr(rt, 'base_problem', None)
    if problem:
        raise ValueError(problem)


def _candidates(rt) -> list[tuple[dict, engine.Definition]]:
    """Flows on the alert path: the student's own deployments first, then the class flows; newest deployment first within each."""
    refs, out = _reference_ids(rt), []
    for head in rt.repo.deployed_heads(rt.tenant_id):
        if head['id'] in refs or head.get('last_action') not in ROUTING_ACTIONS:
            continue
        defn = rt.definition_for({'proc_def_id': head['id'], 'tenant_id': rt.tenant_id, 'proc_def_version': head['prod_version']})
        out.append((head, defn))
    return sorted(out, key=lambda pair: bool(pair[0].get('class_flow')))          # 안정 정렬 — 같은 쪽 안의 최근 배포 차례는 그대로


def route_definition(rt, pattern) -> engine.Definition:
    """The deployed definition an alert of `pattern` opens (see the module docstring)."""
    if isinstance(pattern, str):
        for _head, defn in _candidates(rt):
            if pattern in alert_patterns(defn.raw):
                return defn
    return rt.deployed_definition(rt.defn.id)


def next_versions(repo, tenant_id: str) -> dict[str, dict]:
    """흐름 id → 다음 처리 건이 쓰는 판본의 행. 배포한 흐름은 배포한 판본(경보가 그 판본으로 연다), 배포하지 않은 흐름은 가장 새 판본(직접 시작의 기본값).
    에이전트 카드의 「맡는 단계」 · 단계별 담당 · 도구 서버의 쓰임이 이 하나를 본다 — 전에는 모두 가장 새 판본만 보아, 고친 판본을 등록만 해 두면
    지금 경보를 받는 판본이 쓰는 도구 서버를 「쓰는 흐름 없음」이라고 했다."""
    deployed = {h['id']: str(h['prod_version']) for h in repo.deployed_heads(tenant_id)}
    rows = repo.list_definitions(tenant_id)                  # 정의마다 오래된 판본부터 — 마지막 행이 가장 새 판본이다
    return {r['id']: r for r in rows} | {r['id']: r for r in rows if str(r['prod_version']) == deployed.get(r['id'])}


def alert_name(pattern: str, defn: engine.Definition | None = None) -> str:
    """경보의 화면 이름 — 포털에 등록된 경보는 이름표, 내 시스템의 경보는 흐름이 선언한 이름."""
    from .flow_words import PATTERN_NAMES
    declared = (((defn.raw if defn else {}).get('alertPolicy') or {}).get('patterns') or {}).get(pattern) or {}
    return PATTERN_NAMES.get(pattern) or declared.get('name') or pattern


def _taker(head: dict | None, defn: engine.Definition) -> dict:
    """경보를 받는 흐름 하나(화면이 이름으로 말할 만큼)."""
    return {'definition': defn.id, 'name': defn.name, 'version': defn.raw.get('version'), 'mine': bool(head) and not head.get('class_flow')}


def routes(rt) -> dict:
    """경보 패턴 → 지금 그 패턴을 여는 흐름·판본 표, 배포된 학생 흐름 목록(가린 패턴 포함).
    flows[].state = 고른 경보를 모두 받는가(all) · 일부는 다른 흐름이 받는가(part) · 모두 다른 흐름이 받는가(none), taken = 그 경보를 대신 받는 흐름.
    flows[].class_flow = 강사가 배포한 수업 흐름(포털 되돌리기가 남김). reset_needed = 포털의 [기준 흐름으로 되돌리기]가 바꿀 것이 있는가
    (수업 흐름이 아닌 배포 흐름이 있거나 기준 흐름의 운영 판본이 기준 판본이 아님)."""
    base = rt.deployed_definition(rt.defn.id)
    base_version = _base_version(rt)
    candidates = _candidates(rt)
    owner: dict[str, tuple[dict, engine.Definition]] = {}
    flows = []
    for head, defn in candidates:
        mine = alert_patterns(defn.raw)
        taken = [p for p in mine if p not in owner]
        for p in taken:
            owner[p] = (head, defn)
        flows.append({'definition': defn.id, 'name': defn.name, 'version': defn.raw.get('version'), 'deployed_at': head.get('deployed_at'),
                      'class_flow': bool(head.get('class_flow')),
                      'patterns': mine, 'opens': taken, 'shadowed': [p for p in mine if p not in taken],
                      'state': 'all' if taken == mine else 'part' if taken else 'none',
                      'taken': [{'pattern': p, 'name': alert_name(p, defn), 'by': _taker(*owner[p])} for p in mine if p not in taken]})
    rows = []
    for p in sorted(set(alert_patterns(base.raw)) | set(owner)):
        head, defn = owner.get(p, (None, base))
        rows.append({'pattern': p, 'pattern_name': alert_name(p, defn), 'definition': defn.id, 'name': defn.name, 'version': defn.raw.get('version'),
                     'mine': bool(head) and not head.get('class_flow'),
                     'reference': head is None and defn.raw.get('version') == base_version,
                     'class_flow': bool(head and head.get('class_flow')),
                     'source': ('기본 제공 흐름' if head.get('class_flow') else '내가 배포한 흐름') if head else
                               ('기준 흐름' if defn.raw.get('version') == base_version else '기준 흐름의 다른 판본')})
    return {'reference': {'definition': rt.defn.id, 'version': base_version, 'deployed_version': base.raw.get('version'),
                          'name': base.name, 'changed': base.raw.get('version') != base_version},
            'routes': rows, 'flows': flows,
            'unsupported': (base.raw.get('alertPolicy') or {}).get('unsupported'),
            'at_reference': not flows and base.raw.get('version') == base_version,
            'reset_needed': any(not f['class_flow'] for f in flows) or base.raw.get('version') != base_version}


def withdraw(rt, def_id: str, by: str, reason: str) -> dict:
    """내 흐름 하나만 경보에서 내린다. 등록한 판본과 이미 열린 처리 건은 그대로다. 돌려줌 = 무엇을 내렸고 그 경보를 이제 누가 받는지."""
    head = next((h for h in rt.repo.deployed_heads(rt.tenant_id) if h['id'] == def_id), None)
    if head is None:
        raise ValueError('이 흐름은 배포하지 않아 경보를 받고 있지 않습니다')
    defn = rt.definition_for({'proc_def_id': def_id, 'tenant_id': rt.tenant_id, 'proc_def_version': head['prod_version']})
    if def_id in _reference_ids(rt) or head.get('class_flow'):
        raise ValueError(f"{josa(f'「{defn.name}」', '은')} 기본 제공 흐름이라 경보에서 내릴 수 없습니다")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('경보에서 내리는 까닭을 적으세요. 배포 이력에 남습니다')
    patterns = alert_patterns(defn.raw)
    rt.repo.clear_deployment(def_id, rt.tenant_id, actor=by, reason=reason.strip())
    rt.hooks.audit('-', by, 'DEFINITION_WITHDRAWN', {'definition': def_id, 'previous_version': head['prod_version'], 'reason': reason.strip(), 'class_flow': False})
    now = {r['pattern']: {k: r[k] for k in ('definition', 'name', 'version', 'mine')} for r in routes(rt)['routes']}
    alerts = [{'pattern': p, 'name': alert_name(p, defn), 'by': now.get(p)} for p in patterns]
    takers = {}
    for a in alerts:
        takers.setdefault((a['by'] or {}).get('name'), []).append(a['name'])
    said = [f"{' · '.join(names)} 경보는 이제 {josa(f'「{who}」', '이')} 받습니다" if who else f"{' · '.join(names)} 경보를 받는 흐름은 이제 없습니다" for who, names in takers.items()]
    return {'definition_id': def_id, 'name': defn.name, 'version': head['prod_version'], 'alerts': alerts,
            'message': '. '.join([f"{josa(f'「{defn.name}」', '을')} 경보에서 내렸습니다", *said]) + '.'}


def deploy_reset(rt, by: str, reason: str | None = None, include_class: bool = False) -> dict:
    """운영 포인터를 기준으로: 학생 흐름은 경보 경로에서 내리고, 기준 흐름의 운영 판본은 기준 판본으로. 등록한 판본·열린 처리 건은 그대로.
    include_class=False(포털 · 관리 탭 되돌리기): 수업 흐름(class_flow)은 남기고 응답 kept 에 싣는다. True(출발본 불러오기 — config_bundle):
    수업 흐름도 내린다(파일이 다시 배포한다)."""
    if not isinstance(by, str) or not by.strip():
        raise ValueError('되돌린 사람을 적으세요')
    _require_base(rt)
    by, reason = by.strip(), (reason or '').strip() or '기준 흐름으로 되돌리기'
    refs, changes, kept = _reference_ids(rt), [], []
    names = {head['id']: defn.name for head, defn in _candidates(rt)}
    for head in rt.repo.deployed_heads(rt.tenant_id):
        if head['id'] in refs:
            continue
        if head.get('class_flow') and not include_class:
            defn = rt.definition_for({'proc_def_id': head['id'], 'tenant_id': rt.tenant_id, 'proc_def_version': head['prod_version']})
            kept.append({'definition': head['id'], 'name': defn.name, 'version': head['prod_version'], 'patterns': alert_patterns(defn.raw),
                         'deployed_at': head.get('deployed_at'), 'deployed_by': head.get('deployed_by'),
                         'text': f'「{defn.name}」 판본 {head["prod_version"]} — 기본 제공 흐름이라 남김'})
            continue
        row = rt.repo.clear_deployment(head['id'], rt.tenant_id, actor=by, reason=reason)
        rt.hooks.audit('-', by, 'DEFINITION_WITHDRAWN', {'definition': head['id'], 'previous_version': head['prod_version'], 'reason': reason,
                                                          'class_flow': bool(head.get('class_flow'))})
        changes.append({'definition': head['id'], 'action': 'withdraw', 'from': head['prod_version'], 'to': None, 'class_flow': bool(head.get('class_flow')),
                        'text': f'「{names.get(head["id"]) or head["id"]}」 판본 {josa(head["prod_version"], "을")} 경보에서 내림' + (' (기본 제공 흐름)' if head.get('class_flow') else ''),
                        'deployment': row})
    base_id, base_version = rt.defn.id, _base_version(rt)
    current = rt.repo.deployed_version(base_id, rt.tenant_id)
    if current != base_version:
        out = rt.deploy_definition(base_id, base_version, by, reason, action='reset')
        changes.append({'definition': base_id, 'action': 'reset', 'from': current, 'to': base_version,
                        'text': f'「{rt.defn.name}」 운영 판본 {current} → 처음 판본 {base_version}', 'deployment': out['deployment']})
    if changes:
        message = f'흐름 {len(changes)}개를 처음 상태로 되돌렸습니다. 다음 경보부터 적용되고, 이미 열린 처리 건은 열 때의 판본으로 끝납니다.'
    elif kept:
        message = '경보에 배포한 내 흐름이 없습니다.'
    else:
        message = '이미 처음 상태입니다.'
    if kept:
        message += f" 기본 제공 흐름 {len(kept)}개({' · '.join(k['name'] for k in kept)})는 그대로 경보를 받습니다."
    return {'changes': changes, 'kept': kept, 'include_class': bool(include_class), 'already_reference': not changes and not kept,
            'message': message, 'routes': routes(rt)}


class NoComparisonBase(ValueError):
    """이 정의에는 비교할 기준 흐름이 없다(경보로 시작하지 않는 흐름 · 강사가 설치한 수업 흐름) — 사유는 학생이 읽는 말."""


def compare_base(rt, def_id: str, raw: dict | None = None) -> dict | None:
    """「기준과 비교」의 기준(W3-03 — 어떤 흐름이든 냉각 기준 흐름과 견줘 76건 차이를 보였다). 돌려줌 {definition, version, name, pattern, why} 또는 None(pattern = 견준 경보 코드 — 문장에 넣지 않고 화면이 이름표로).
      기준 흐름(anomaly_response) 자신 → 기준 판본(기동 파일 판본).
      강사가 설치한 수업 흐름 → None(그 흐름이 수업의 기준이다).
      경보로 시작하는 학생 흐름 → 이 흐름이 없을 때 그 첫 경보 패턴을 여는 흐름(다른 배포 흐름 — 수업 흐름 포함 — 이 없으면 기준 흐름의 기준 판본).
      경보로 시작하지 않는 흐름(교대 · 질문 · 직접 시작) → None.
    raw = 견줄 판본 원문(없으면 그 정의의 운영 판본, 그것도 없으면 마지막 등록 판본)."""
    base_version = _base_version(rt)
    if def_id == rt.defn.id:
        return {'definition': rt.defn.id, 'version': base_version, 'name': rt.defn.name, 'pattern': None, 'why': '이 흐름의 처음 판본'}
    heads = rt.repo.deployed_heads(rt.tenant_id)
    if any(h['id'] == def_id and h.get('class_flow') for h in heads):
        return None
    if raw is None:
        version = rt.repo.deployed_version(def_id, rt.tenant_id)
        row = rt.repo.get_proc_def(def_id, rt.tenant_id, version=version) if version else rt.repo.get_proc_def(def_id, rt.tenant_id)
        raw = (row or {}).get('definition')
    patterns = alert_patterns(raw or {})
    if not patterns:
        return None
    for head, defn in _candidates(rt):
        if head['id'] != def_id and patterns[0] in alert_patterns(defn.raw):
            return {'definition': head['id'], 'version': head['prod_version'], 'name': defn.name, 'pattern': patterns[0],
                    'why': '이 흐름이 없으면 같은 경보를 받는 흐름'}
    return {'definition': rt.defn.id, 'version': base_version, 'name': rt.defn.name, 'pattern': patterns[0],
            'why': '이 흐름이 없으면 같은 경보를 받는 흐름'}


def compare_with_reference(rt, def_id: str, version: str | None = None) -> dict:
    """판본(없으면 그 정의의 운영 판본) vs 그 흐름의 비교 기준(compare_base): 바뀐 단계·연결·조건을 사람이 읽는 목록으로 (definition_diff.compare)."""
    from .definition_diff import DRAWN, compare, compare_import
    _require_base(rt)
    version = version or rt.repo.deployed_version(def_id, rt.tenant_id)
    if not version:
        raise LookupError(f'비교할 판본을 지정하세요(배포된 판본이 없는 정의): {def_id}')
    row = rt.repo.get_proc_def(def_id, rt.tenant_id, version=version)
    if not row or not row.get('definition'):
        raise LookupError(f'등록되지 않은 정의 판본입니다: {def_id}@{version}')
    target = compare_base(rt, def_id, row['definition'])
    if target is None:
        raise NoComparisonBase(f"「{row['definition'].get('processDefinitionName') or def_id}」에는 비교할 기준 흐름이 없습니다. 경보로 시작하는 내 흐름만 "
                               '같은 경보를 원래 받던 흐름과 비교합니다')
    base = rt.repo.get_proc_def(target['definition'], rt.tenant_id, version=target['version'])
    if not base or not base.get('definition'):
        raise LookupError(f"기준 판본 원문이 없습니다: {target['definition']}@{target['version']}")
    names = {u['id']: u.get('username') or u['id'] for u in rt.repo.list_users(None, rt.tenant_id)}
    diff = (compare_import if row['definition'].get('bpmnImport') else compare)(base['definition'], row['definition'], names)
    steps = [c['text'] for c in diff['changes'] if c['kind'] in DRAWN]
    return dict(diff, reference=target, target={'definition': def_id, 'version': version},
                steps=steps, summary=(f"{josa(f'「{target["name"]}」', '과')} 같습니다" if diff['same'] else
                                      f"{josa(f'「{target["name"]}」', '과')} 다른 곳: 추가 {diff['counts']['추가']} · 삭제 {diff['counts']['삭제']} · 변경 {diff['counts']['변경']}"))


class ResetReq(BaseModel):
    by: str = Field(default='', max_length=200)                  # 빈 값은 아래에서 학생이 알아듣는 문장으로 거절(422 꼴이 아니라)
    reason: str | None = Field(default=None, max_length=2000)


def mount(app: FastAPI, runtime_factory) -> None:
    def _rt():
        rt = runtime_factory()
        if rt is None:
            from .instances import NOT_READY      # 런타임 모듈 — 이 모듈이 먼저 읽혀도 순환 import 가 되지 않게 여기서
            raise HTTPException(503, NOT_READY)
        return rt

    @app.get('/api/flows/deployments')
    def flow_deployments():
        """경보 패턴 → 지금 여는 흐름·판본, 배포된 학생 흐름, 기준 판본."""
        try:
            return routes(_rt())
        except LookupError as e:
            raise HTTPException(409, str(e))

    @app.post('/api/flows/deploy-reset')
    def flow_deploy_reset(req: ResetReq):
        """기준 흐름으로 되돌리기 — 운영 포인터만(학생 흐름 정의를 지우는 것은 B3 /api/flows/reset)."""
        rt = _rt()
        by = req.by.strip()
        if not by:
            raise HTTPException(400, NOT_A_PERSON)
        try:                                                     # 되돌린 사람 = 포털의 「나」(사용자 표의 사람) — 지어낸 이름이 배포 이력에 남지 않게
            from .inbox import require_person
            require_person(rt.repo, rt.tenant_id, by)
        except PermissionError as e:
            raise HTTPException(403, str(e)) from None
        try:
            return deploy_reset(rt, by, req.reason)        # HTTP 로는 수업 흐름을 내리지 않는다(남김)
        except LookupError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise HTTPException(409, str(e))

    @app.get('/api/flows/deploy-compare')
    def flow_deploy_compare(definition: str, version: str | None = None):
        """학생 판본 vs 기준 판본의 바뀐 단계."""
        try:
            return compare_with_reference(_rt(), definition, version)
        except LookupError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise HTTPException(409, str(e))
