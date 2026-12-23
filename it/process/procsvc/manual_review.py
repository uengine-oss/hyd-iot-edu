"""Registered sources and validated, human-reviewed ontology plans.

Registering a document only stores the source and reports how it was read. Sections and
procedures come from the agent extraction (manual_extraction) and nowhere else: a parser that
read numbered lines was removed 2026-11-13 because it only fit documents written in one layout
and showed a result and warnings before any extraction had run. Reviewed plans are checked here.
"""
from __future__ import annotations

import hashlib
import json
from uuid import uuid4, UUID

from . import kgadmin, manual_knowledge, manual_references, manual_segments, manual_sources


def document_key(tenant, document_id):
    """The graph identity of a reviewed document: `_manual_document` on its nodes and the ManualIngestionDocument id.
    The one place this key is made — previews, conflicts, commit and head lookups all ask the graph with it."""
    return hashlib.sha256(tenant.encode()).hexdigest() + ':' + document_id


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def registered(source):
    """등록한 원문 한 판의 요약 — 화면의 「문서 등록」 응답이자 시작 파일(scripts/class_knowledge.py)이 적재 요청에 쓰는 값.
    절 · 절차는 싣지 않는다(AI 추출 결과가 싣는다). warnings 는 원문을 읽으며 생긴 것(글자 없는 쪽 · 표가 있는 쪽)뿐이다.
    opening 은 읽은 글의 첫 몇 줄 — 글자가 제대로 읽혔는지 올린 사람이 바로 본다. segments 는 AI가 나눠 읽을 구간 수다."""
    return {'source_id': source['source_id'], 'document_id': source['document_id'],
            'filename': source['filename'], 'batch': str(uuid4()), 'previous_batch': None,
            'status': source['status'], 'chars': sum(len(p['text']) for p in source['pages']),
            'pages': len(source['pages']), 'paged': source['media_type'] == 'application/pdf', 'warnings': list(source['warnings']),
            'opening': manual_sources.opening(source), 'segments': len(manual_segments.segments(source)) or 1,
            **({'text_missing_pages': list(source['text_missing_pages'])} if source.get('text_missing_pages') else {})}


def validate(archive, tenant, body):
    """Validate the entire proposal before opening any graph write transaction."""
    if body.get('reviewed') is not True or not isinstance(body.get('by'), str) or not body['by'].strip():
        raise ValueError('원문과 비교해 검토한 뒤 적재하세요(검토 표시나 담당자 정보가 없습니다)')
    if body.get('review_method') is not None and body['review_method'] not in ('human-reviewed', 'user-delegated-ai-review'):
        raise ValueError('모르는 검토 방식(review_method)입니다')
    # review_scope='automatic': 사람이 검토 화면을 열지 않고 자동 검증만 통과한 판(포털의 「한 번에 적재」). 적재 기록이 그 사실을 남긴다 — 전에는 그 판도
    # 「담당자가 검토함」으로만 남았다(C10). review_method(기본 제공 판의 표시 — config_bundle · class_knowledge 가 그것으로 기본 제공 판을 가린다)와는 다른 칸이다
    if body.get('review_scope') not in (None, 'automatic'):
        raise ValueError('검토 범위(review_scope)는 자동 검증만 거친 적재(automatic)일 때만 씁니다')
    # 기본 제공 판의 판 표시: 시작할 때 서명 묶음의 검토본을 넣는 적재(scripts/class_knowledge.py)만 싣는다 — 그 적재가 「지금 묶음 판이 이미
    # 들어 있는가」를 담당자 칸의 자유 글이 아니라 이 칸으로 가린다(담당자 칸에 같은 글을 적은 판이 기본 제공 판으로 읽히던 것).
    revision = body.get('provided_revision')
    if revision is not None and (not isinstance(revision, str) or not 0 < len(revision) <= 80 or not body.get('review_method')):
        raise ValueError('기본 제공 판 표시(provided_revision)는 검토 수행 방식(review_method)과 함께 80자 이내 글로만 받습니다')
    source = archive.get(tenant, body.get('source_id'))
    if source['status'] != 'READY':      # P13: only a document with no text at all (manual_sources.status_of)
        raise ValueError(manual_sources.SCANNED)
    try:
        batch = str(UUID(body['batch']))
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        raise ValueError('이 문서를 연 기록이 없습니다. 문서를 다시 열어 검토하세요') from exc
    sections, procedures = body.get('sections'), body.get('procedures')
    if not isinstance(sections, list) or not sections or not isinstance(procedures, list) or not procedures:
        raise ValueError('적재할 매뉴얼 절과 조치 방법이 하나 이상 있어야 합니다')
    if len(sections) > 1000 or len(procedures) > 500:
        raise ValueError(f'한 번에 매뉴얼 절 1,000개 · 조치 방법 500개까지 적재합니다(지금 절 {len(sections):,}개 · 조치 방법 {len(procedures):,}개). 문서를 장마다 나눠 올리세요')

    def anchor(value):
        return archive.anchor_in_source(source, value)

    checked_sections = {}
    for section in sections:
        if not isinstance(section, dict):
            raise ValueError('절은 필드가 있는 객체여야 합니다')
        ref = section.get('ref')
        if not isinstance(ref, str) or not ref.strip() or ref in checked_sections:
            raise ValueError('문서 안에서 절 식별자는 비어 있지 않고 유일해야 합니다')
        title = section.get('title')
        if not isinstance(title, str) or not title.strip():
            raise ValueError('절 제목이 필요합니다')
        if not isinstance(section.get('excerpt', ''), str):
            raise ValueError('절 본문은 문자열이어야 합니다')
        checked_sections[ref] = dict(ref=ref, title=title, excerpt=section.get('excerpt') or '',
                                     anchor=anchor(section.get('anchor')))
    checked_procedures, seen = [], set()
    sop_ids = {p.get('id') for p in procedures if isinstance(p, dict) and isinstance(p.get('id'), str)}
    links = body.get('links') or {}
    if not isinstance(links, dict):
        raise ValueError('고장 유형 연결은 SOP별 객체여야 합니다')
    for p in procedures:
        if not isinstance(p, dict):
            raise ValueError('SOP는 필드가 있는 객체여야 합니다')
        sop = p.get('id')
        if not isinstance(sop, str) or not kgadmin.SOP_ID_RE.fullmatch(sop) or sop in seen:
            raise ValueError(f'절차 번호 {sop!r}를 확인하세요. SOP-COOL-14처럼 SOP-로 시작하는 대문자 · 숫자이고, 한 문서에서 겹치지 않아야 합니다')
        seen.add(sop)
        if p.get('section') not in checked_sections:
            raise ValueError(f'{sop}: 실제 문서 절을 지정하세요')
        steps = p.get('steps')
        if not isinstance(steps, list) or not 1 <= len(steps) <= 1000:
            raise ValueError(f'{sop}: 단계는 1개에서 1,000개까지입니다')
        values = []
        for order, step in enumerate(steps, 1):
            if not isinstance(step, dict):
                raise ValueError('단계는 필드가 있는 객체여야 합니다')
            if type(step.get('order')) is not int or step['order'] != order:
                raise ValueError(f'{sop}: 단계 순서가 1부터 차례로 이어져야 합니다')
            if not isinstance(step.get('text'), str) or not step['text'].strip():
                raise ValueError(f'{sop}: {order}번째 단계의 글이 비어 있습니다')
            if step.get('manual') not in checked_sections:
                raise ValueError(f'{sop}: 단계의 원문 절이 없습니다')
            values.append(dict(order=order, text=step['text'], manual=step['manual'], anchor=anchor(step.get('anchor'))))
        link = links.get(sop) or {}
        if not isinstance(link, dict):
            raise ValueError('SOP 연결은 객체여야 합니다')
        link = manual_knowledge.blanks_as_absent(link)
        if link.get('kind') == 'reference':
            fields = manual_references.reference_shape(sop, link)
            binding = manual_references.binding_shape(p, link)
            if any(step['text'] not in step['anchor']['quote'] for step in values):
                raise ValueError(f'{sop}: 참고 절차의 단계는 인용한 원문의 문장 그대로여야 합니다')
            checked_procedures.append(dict(id=sop, name=kgadmin.validate_skill(dict(name=p.get('name')))['name'],
                section=p['section'], anchor=anchor(p.get('anchor')), steps=values, affects=[],
                **fields, **binding))
            continue
        if p.get('existing_skill_id') or link.get('existing_skill_id') or p.get('reference_contract_sha256') or link.get('reference_contract_sha256'):
            raise ValueError(f'{sop}: 등록된 절차와 연결하려면 절차의 종류를 「참고 절차」로 바꾸세요')
        affects = kgadmin.validate_affects(link.get('affects'), sop)
        extra = manual_knowledge.validate_link(sop, {k: link.get(k) for k in ('actions', 'addresses')},
                                               sops=sop_ids, require_failure_mode=False)   # C1: CONSISTS_OF · ADDRESSES
        # validate_skill's legacy 30-step slice must never truncate source-backed SOPs.
        fields = kgadmin.validate_skill(dict(name=p.get('name'), sopId=sop,
                    steps=[s['text'] for s in values], failureMode=link.get('failureMode'),
                    relation=link.get('relation'), kind=link.get('kind'),
                    approver=link.get('approver'),
                    **{k: link.get(k) for k in ('scope', 'executable', 'parts', 'supplier_policy', 'maintenance_policy', 'purchase_comparison_policy', 'actions', 'addresses')}), create=True, source_backed=True)
        if fields.get('purchase_comparison_policy'):
            fields['purchase_comparison_policy']['anchor']=anchor(fields['purchase_comparison_policy']['anchor'])
        if fields.get('maintenance_policy'):
            policy=fields['maintenance_policy']
            policy['anchor']=anchor(policy['anchor'])
            policy['model_anchor']=anchor(policy['model_anchor'])
            if any(package['sop'] not in sop_ids for package in policy['packages']):
                raise ValueError(f'{sop}: 정비 묶음이 가리키는 절차가 이 문서에 없습니다')
        checked_procedures.append(dict(id=sop, name=fields['name'], section=p['section'],
                 anchor=anchor(p.get('anchor')), steps=values, failureMode=fields['failureMode'],
                 relation=fields['relation'], kind=fields['kind'], approver=fields.get('approver'), affects=affects,
                 **{k: fields[k] for k in ('scope', 'executable', 'parts', 'supplier_policy', 'maintenance_policy', 'purchase_comparison_policy') if k in fields},
                 **{k: extra[k] for k in ('actions', 'addresses') if extra.get(k)}))
    from hydcommon.maintenance_policy import consistent_packages
    consistent_packages(checked_procedures)
    # C1: the reviewed knowledge part (고장 유형 · 원인 · 증거 · 규칙 · 사람이 넣기를 고른 새 항목). Existence in the graph is checked at commit.
    knowledge = manual_knowledge.validate(body.get('knowledge'), sections=set(checked_sections), sops=sop_ids, anchor=anchor, reviewed=True)
    new = [i for kind in manual_knowledge.NEW_KINDS for i in (knowledge or {}).get(kind) or []]
    if new and body.get('review_scope') == 'automatic':
        # 새 항목은 사람이 항목마다 넣기를 고른 것만 들어간다 — 검토 화면을 열지 않은 적재(한 번에 적재)는 그 고름이 없다(몰래 만들지 않는다)
        raise ValueError(f"자동 검증만 거친 적재에는 새 항목(구성 요소 · 증상 · 센서) {len(new)}개를 넣지 않습니다 — 검토 화면에서 항목마다 「넣기」 · 「제외」를 고른 뒤 적재하세요")
    return dict(batch=batch, tenant=tenant, document=document_key(tenant, source['document_id']),
                source_id=source['source_id'], document_id=source['document_id'],
                sha256=source['sha256'], filename=source['filename'], extractor=source['extractor'],
                previous_batch=body.get('previous_batch'), by=str(body['by']).strip(),
                method=str(body.get('method') or 'human-reviewed'),
                **({'review_method': body['review_method']} if body.get('review_method') else {}),
                **({'review_scope': body['review_scope']} if body.get('review_scope') else {}),
                **({'provided_revision': revision} if revision else {}),
                sections=list(checked_sections.values()), procedures=checked_procedures,
                **({'knowledge': knowledge} if knowledge and any(knowledge.values()) else {}))
