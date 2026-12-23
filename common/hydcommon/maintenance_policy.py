"""Source-declared PM applicability and cadence, separate from alert generations.

What a PM document may vary (policy()): the base interval and tolerance, the same-model assets and one or more packages whose
intervals are whole multiples of the base interval (the smallest one is the base interval) and whose parts include every
smaller package's parts — the cumulative structure service() relies on when it picks the largest package due. No part
name, package count or interval ratio of one document is required (a PBL document with other parts or packages loads too).
The bundle staffing requirement is the source's compliance rule (crew_required), not a constant here.

What it does not vary — the plant side (CLAUDE.md 4절: 현장 쪽은 넓히지 않는다): the execution scope (scope()) is one unit or a
bundle of exactly two units, and it reads this plant's CMMS rows (ent.pm_status — pm_since_h · pm_total_h · service_position ·
night_window_* · following_window_* · hours_at_next_window · hours_at_following_window · existing_pm_order) and ERP stock rows.
A document whose policy needs a three-unit bundle or other window kinds is refused by policy() / scope() with the reason.
"""
from copy import deepcopy
import json
import math

PM_PATTERN = 'PM_DUE'                    # the business alert that starts a PM decision (business_monitor · scenario B)
CREW_VARIABLE = 'pm_crew_available'      # InputData in:pm-crew — the crew at the target window
#: 아무도 때를 정하지 않은 정비 요청의 시기 — 판단의 조치 후보(agentsvc.cards.UNDECIDED)와 냉각 조치 뒤에 남기는 요청(procsvc.work_orders)이 같은 말을 쓴다
UNSCHEDULED = '일정 미정 — 정비 담당자가 정함'


def consistent_packages(procedures):
    """A package BOM is per asset, including when its scheduling scope is a bundle.

    The execution planner sums it once for each selected asset. Compare the
    same package across proposed policies; do not guess missing source amounts.
    """
    seen = {}
    for procedure in procedures:
        fields = procedure.get('link') or procedure
        contract = fields.get('maintenance_policy') or {}
        for package in contract.get('packages') or []:
            key = (package['sop'], package['interval_h'])
            signature = sorted(((part.get('part_no') or part['name'], part.get('qty'))
                                for part in package['parts']), key=lambda part: part[0])
            if key in seen and seen[key][1] != signature:
                raise ValueError(f"{procedure['id']} / {seen[key][0]}: 같은 정비 패키지 {key[0]}의 부품 수량이 다릅니다. "
                                 'packages.parts.qty는 설비 한 대당 수량입니다. 묶음 총수량을 넣으면 실행 시 다시 합산됩니다. '
                                 '원문 패키지 표를 대조하고 미상 수량은 추정하지 마세요')
            seen[key] = (procedure['id'], signature)


class ScopeError(ValueError):
    def __init__(self,message,diagnostics):
        super().__init__(message)
        self.diagnostics=diagnostics


def policy(value):
    if isinstance(value,str):
        value=json.loads(value)
    if not isinstance(value,dict) or value.get('version') != 1 or value.get('scope') not in ('single','bundle'):
        raise ValueError('정기 정비 규정과 그 범위(한 대 · 두 대 묶음)가 문서에서 정해지지 않았습니다')
    if value.get('stock_effect') not in ('reserve','issue','preserve'):
        raise ValueError('정비 부품을 예약할지 · 출고할지 · 이미 잡아 둔 것을 쓸지가 문서에서 정해지지 않았습니다')
    if type(value.get('interval_h')) not in (int,float) or value['interval_h'] <= 0 or not math.isfinite(value['interval_h']):
        raise ValueError('문서에서 정비 간격(운전시간)을 찾지 못했습니다')
    if type(value.get('tolerance_pct')) not in (int,float) or not 0 <= value['tolerance_pct'] < 100:
        raise ValueError('문서에서 정비 간격의 허용 오차를 찾지 못했습니다')
    assets=value.get('model_assets')
    if not isinstance(assets,list) or not assets or len(set(assets)) != len(assets) or any(not isinstance(a,str) or not a for a in assets):
        raise ValueError('문서에서 이 규정을 적용하는 같은 기종 설비 목록을 찾지 못했습니다')
    for key in ('anchor','model_anchor'):
        if not isinstance(value.get(key),dict) or not value[key].get('quote'):
            raise ValueError('정비 주기와 적용 설비를 적은 문서 문장(인용)이 있어야 합니다')
    packages=value.get('packages')
    if not isinstance(packages,list) or not packages:
        raise ValueError('정비 때 함께 하는 작업 묶음(정비 패키지)이 하나 이상 있어야 합니다')
    periods=[]
    for package in packages:
        if not isinstance(package,dict) or type(package.get('interval_h')) not in (int,float) or not package.get('sop') or not package.get('name'):
            raise ValueError('정비 패키지마다 간격 · 절차 번호(SOP) · 이름이 있어야 합니다')
        ratio=package['interval_h']/value['interval_h']
        if not math.isfinite(ratio) or ratio<1 or not math.isclose(ratio,round(ratio),abs_tol=1e-9):
            raise ValueError(f"패키지 {package['name']}의 간격 {package['interval_h']} h가 기본 정비 간격 {value['interval_h']} h의 정수배가 아닙니다")
        periods.append(package['interval_h'])
        parts=package.get('parts')
        if not isinstance(parts,list) or not parts or len({p.get('part_no') or ('source',p.get('name')) for p in parts if isinstance(p,dict)}) != len(parts):
            raise ValueError('정비 패키지마다 쓰는 부품이 겹치지 않게 모두 있어야 합니다')
        for part in parts:
            if not isinstance(part,dict):
                raise ValueError('정비 패키지의 부품 한 줄이 {부품 · 수량} 꼴이 아닙니다')
            if part.get('part_no') is None:
                if not isinstance(part.get('name'),str) or not part['name'] or not part.get('mapping_reason'):
                    raise ValueError('부품 번호를 모르는 부품에는 문서에 적힌 이름과 번호를 모르는 까닭이 있어야 합니다')
            elif not isinstance(part['part_no'],str) or not part['part_no']:
                raise ValueError('정비 부품의 부품 번호가 비어 있습니다')
            if part.get('qty') is not None and (type(part['qty']) not in (int,float) or not math.isfinite(part['qty']) or part['qty']<=0):
                raise ValueError('부품 수량은 0보다 큰 수이거나, 문서에 없으면 비워 둡니다')
    if len(set(periods))!=len(periods) or min(periods)!=value['interval_h']:
        raise ValueError('패키지 간격이 겹치거나 가장 짧은 패키지가 기본 정비 간격과 다릅니다')
    ordered=sorted(packages,key=lambda p:p['interval_h'])
    previous={(p.get('part_no'),p.get('name'),p.get('qty')) for p in ordered[0]['parts']}
    for package in ordered[1:]:
        current={(p.get('part_no'),p.get('name'),p.get('qty')) for p in package['parts']}
        if not previous <= current:
            raise ValueError('간격이 긴 정비 패키지는 짧은 패키지의 부품을 모두 포함해야 합니다')
        previous=current
    return deepcopy(value)


def crew_required(rules, skill_id):
    """The crew a bundle needs, from the source's compliance rule that applies to this SOP (PM-02: two units bundled need N
    maintenance people -> a rule testing pm_crew_available < N). None when no such rule applies; two values are an error."""
    found = {t['value'] for r in rules or [] if not r.get('applies') or skill_id in r['applies'] for t in r.get('tests') or []
             if t.get('variable') == CREW_VARIABLE and t.get('operator') == '<'
             and type(t.get('value')) in (int, float) and t['value'] > 0}
    if len(found) > 1:
        raise ValueError(f'{skill_id}: 정비 인원 기준 규칙이 서로 다른 값({sorted(found)})으로 둘 이상입니다')
    return next(iter(found)) if found else None


def service(row,contract):
    """No guessed historical phase; aligned actual counters or verified completion position."""
    interval=contract['interval_h'];since=row.get('pm_since_h');total=row.get('pm_total_h')
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in (since,total)) or total<since:
        raise ValueError('누적 운전시간과 마지막 정비 뒤 운전시간이 없거나 서로 맞지 않습니다')
    previous=total-since;recorded=row.get('service_position')
    if recorded is not None:
        if type(recorded) is not int or recorded<0:
            raise ValueError('정비 시스템에 적힌 정비 차례 번호가 올바르지 않습니다')
        position=recorded+1
    else:
        quotient=previous/interval
        if not math.isclose(quotient,round(quotient),abs_tol=1e-8):
            raise ValueError('지난 정비가 정한 간격에 맞지 않고 몇 번째 정비였는지 기록도 없어, 이번에 어느 정비 패키지를 할지 정할 수 없습니다')
        position=round(quotient)+1
    target=previous+interval
    package=max((p for p in contract['packages'] if position % round(p['interval_h']/interval)==0),key=lambda p:p['interval_h'])
    return dict(interval_h=interval,since_pm_h=since,total_h=total,last_service_total_h=previous,
                next_due_total_h=target,service_position=position,package_interval_h=package['interval_h'],
                package_sop=package['sop'],package_name=package['name']),package


def scope(contract,context,asset,window,crew_required=None):
    """The real execution scope of one PM decision. A bundle needs crew_required (the source rule's crew)."""
    rows=context.get('records');stock=context.get('parts')
    def fail(message):
        observed=[]
        for row in rows if isinstance(rows,list) else []:
            if not isinstance(row,dict) or row.get('asset') not in (asset,(next((r.get('bundle_peer') for r in rows if isinstance(r,dict) and r.get('asset')==asset),None))):
                continue
            info=None
            if row.get('pm_interval_h')==contract['interval_h']:
                try:info,_=service(row,contract)
                except ValueError:pass
            lower=contract['interval_h']*(1-contract['tolerance_pct']/100)
            hours=row.get('pm_since_h');prefix='following' if window and window.get('basis')=='hours_at_following_window' else 'night'
            observed.append(dict(asset=row.get('asset'),service=info,parts=[],
                applicability=dict(source_model_member=row.get('asset') in contract['model_assets'],
                    model_source_anchor=contract['model_anchor'],lower_hours=lower,observed_hours=hours,
                    lower_hours_met=hours>=lower if type(hours) in (int,float) else None,
                    actual_window_id=row.get(prefix+'_window_id'),common_start=row.get(prefix+'_window_at'),
                    common_window_verified=row.get(prefix+'_window_at')==window.get('starts_at') if window and window.get('starts_at') else None)))
        raise ScopeError(message,dict(scope=contract['scope'],assets=observed,ready=False,issues=[message]))
    if not isinstance(rows,list) or not isinstance(stock,list):
        fail('정비 시스템(CMMS)의 설비별 정비 상태나 부품 재고를 읽지 못했습니다')
    by_asset={r['asset']:r for r in rows if isinstance(r,dict) and isinstance(r.get('asset'),str)}
    if len(by_asset)!=len(rows) or asset not in by_asset or asset not in contract['model_assets']:
        fail('이 설비는 문서의 정비 규정이 적용되는 같은 기종 설비가 아닙니다')
    selected=[asset];base=by_asset[asset];peer=base.get('bundle_peer')
    if contract['scope']=='bundle':
        eligible=[code for code,row in by_asset.items() if code!=asset and code in contract['model_assets']
                  and type(row.get('pm_since_h')) in (int,float)
                  and row['pm_since_h']>=contract['interval_h']*(1-contract['tolerance_pct']/100)
                  and window and row.get('night_window_at')==window.get('starts_at')]
        if len(eligible)!=1:
            fail('함께 정비할 같은 기종 설비가 하나로 정해지지 않습니다 — 운전시간이 허용 하한을 넘고 같은 정비 시간을 쓰는 설비가 없거나 둘 이상입니다')
        peer=eligible[0]
        if peer==asset or peer not in by_asset or peer not in contract['model_assets']:
            fail('함께 정비할 같은 기종 설비를 확인할 수 없습니다')
        selected.append(peer)
        if not window or not window.get('id') or window.get('basis')!='hours_at_next_window':
            fail('두 대를 묶어 정비하려면 두 설비가 함께 쓰는 이번 예정된 정비 시간이 있어야 합니다')
    parts_by_no={r['part_no']:r for r in stock if isinstance(r,dict) and isinstance(r.get('part_no'),str)}
    if len(parts_by_no)!=len(stock):fail('부품 재고 목록에 부품 번호가 비었거나 겹친 줄이 있습니다')
    assets=[];totals={};issues=[]
    for code in selected:
        row=by_asset[code]
        if row.get('pm_interval_h')!=contract['interval_h'] or row.get('pm_tolerance_pct')!=contract['tolerance_pct']:
            fail('정비 시스템에 설정된 정비 간격 · 허용 오차가 문서의 정비 규정과 다릅니다')
        if type(row.get('pm_since_h')) not in (int,float) or row['pm_since_h']<contract['interval_h']*(1-contract['tolerance_pct']/100):
            fail('정비할 설비의 운전시간이 아직 허용 하한에 이르지 않았습니다')
        if window and window.get('id'):
            prefix='following' if window.get('basis')=='hours_at_following_window' else 'night'
            hours_key='hours_at_following_window' if prefix=='following' else 'hours_at_next_window'
            if code==asset and row.get(prefix+'_window_id')!=window['id']:
                fail('고른 정비 시간이 정비 시스템의 예정된 정비 시간과 다릅니다')
            if not window.get('starts_at') or row.get(prefix+'_window_at')!=window['starts_at']:
                fail('고른 정비 시간의 시작 시각이 없거나 정비 시스템과 다릅니다')
            if row.get(prefix+'_window_id')!=window['id'] and code!=asset:
                # IDs are asset-scoped; equality means shared actual start, not a reused foreign ID.
                if row.get(prefix+'_window_at')!=window.get('starts_at'):
                    fail('두 설비의 정비 시간이 같은 때 시작하지 않습니다')
            hours=row.get(hours_key)
        else:hours=row.get('pm_since_h')
        if type(hours) not in (int,float) or not math.isfinite(hours) or hours>contract['interval_h']*(1+contract['tolerance_pct']/100):
            fail('정비 시간에 닿을 때의 운전시간이 허용 상한을 넘거나 확인되지 않습니다')
        service_info,package=service(row,contract);parts=[]
        for required in package['parts']:
            quantity=required.get('qty');part_no=required['part_no'];actual=parts_by_no.get(part_no)
            owned=(row.get('existing_pm_order') or {}).get('reserved_parts') or []
            allocated=next((a.get('qty') for a in owned if a.get('part_no')==part_no),None)
            verified=type(quantity) in (int,float) and actual is not None and type(actual.get('available')) in (int,float)
            if contract['stock_effect']=='preserve':verified=verified and type(allocated) in (int,float) and allocated>=quantity
            if contract['stock_effect']=='issue':
                verified=verified and type(actual.get('on_hand')) in (int,float) and type(actual.get('reserved')) in (int,float)
            name=required.get('name') or (actual or {}).get('name') or part_no
            if not verified:
                issues.append('정비에 쓰는 부품의 수량이나 재고를 확인할 수 없습니다: '+str(name))
            parts.append(dict(part_no=part_no,name=name,qty=quantity,available=actual.get('available') if actual else None,
                              owned_qty=allocated if contract['stock_effect']=='preserve' else None,
                              on_hand=actual.get('on_hand') if actual else None,reserved=actual.get('reserved') if actual else None,
                              stock_effect=contract['stock_effect'],verified=verified))
            if verified:totals[part_no]=totals.get(part_no,0)+quantity
        assets.append(dict(asset=code,service=service_info,parts=parts,
            window=dict(id=row.get(('following' if window and window.get('basis')=='hours_at_following_window' else 'night')+'_window_id'),
                        starts_at=window.get('starts_at') if window else None,immediate=bool(window and window.get('immediate'))),
            applicability=dict(source_model_member=True,model_source_anchor=contract['model_anchor'],
                lower_hours=contract['interval_h']*(1-contract['tolerance_pct']/100),observed_hours=row['pm_since_h'],lower_hours_met=True,
                target_hours=hours,limit_hours=contract['interval_h']*(1+contract['tolerance_pct']/100),within_limit=True,
                actual_window_id=row.get(('following' if window and window.get('basis')=='hours_at_following_window' else 'night')+'_window_id'),
                common_start=window.get('starts_at') if window else None,common_window_verified=True),
            expected_counter={k:row.get(k) for k in ('cycle','pm_since_h','pm_total_h','pm_planned_wo','service_position')}))
    for part_no,quantity in totals.items():
        if contract['stock_effect']=='reserve' and parts_by_no[part_no]['available']<quantity:
            issues.append('정비에 쓰는 부품의 가용 재고가 모자랍니다: '+str(parts_by_no[part_no].get('name') or part_no))
        if contract['stock_effect']=='issue' and parts_by_no[part_no]['on_hand']-parts_by_no[part_no]['reserved']<quantity:
            issues.append('지금 출고할 수 있는 실물 재고가 모자랍니다: '+str(parts_by_no[part_no].get('name') or part_no))
    observed_crews=[by_asset[code].get(CREW_VARIABLE) for code in selected]
    required=None
    if len(selected)==2:
        if type(crew_required) not in (int,float) or crew_required<=0:
            fail('두 대를 묶어 정비할 때 필요한 정비 인원이 지식의 규칙에 없습니다')
        required=crew_required
    if any(type(crew) not in (int,float) or not math.isfinite(crew) or crew<0 for crew in observed_crews):
        fail('그 정비 시간의 정비 인원을 확인할 수 없습니다')
    crew=min(observed_crews)
    result=dict(scope=contract['scope'],stock_effect=contract['stock_effect'],assets=assets,
                staffing=dict(required=required,available=crew,shortfall=max(required-crew,0) if required else None,
                              arrangement_required=crew<required if required else None,confirmed=False),
                parts_totals=[dict(part_no=k,qty=v,available=parts_by_no[k]['available']) for k,v in sorted(totals.items())],
                model_applicability=dict(assets=contract['model_assets'],source_anchor=contract['model_anchor']))
    if issues:raise ScopeError('; '.join(issues),dict(result,issues=issues,ready=False))
    return result
