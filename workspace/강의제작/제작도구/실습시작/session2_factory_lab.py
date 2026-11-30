"""실전반 2회차 설계 랩의 정의 — 통합반 설계 랩(build_session2_projects.build_ontology)과 같은 생성 길에 얹는 것만 둔다(코딩랩 K-10).

얹는 것: 공장 규모 자료의 사실에 맞춘 가이드 문장 몇 곳, 끝의 구매팀 응용 네 단계(구매팀이 묻는 것 → 기대 답 먼저 → 스키마에 공급사 · 견적 더하기 → 묻고 조회 결과 내기),
그 응용의 화면 기능 둘(supply · purchase), 빈 틀의 칸 뜻과 결정 지점 줄 하나, AI 경계의 파일 이름. 제공 코드의 공장 규모 몫은 session2_factory.py, 강사 참조 답은 session2_factory_answers.py.
"""
from session2_factory import SUPPLY_POINT

QUOTE_NAME = '공급_조건.csv'
TITLE = '설비 정보를 체계화하는 온톨로지 직접 설계하기'
PURPOSE = ('이론에서 배운 클래스 · 속성 · 관계와 식별자로, 포털 지식 지도에서 살펴본 연결을 직접 설계합니다. '
           '온톨로지 → 에이전트 → 프로세스로 이어지는 과정의 첫 단계로, 제조사가 둘이고 기종이 넷인 유압 설비 일곱 대의 원자료로 역량 질문에서 스키마를 고르고, 원자료를 그 스키마대로 옮겨 설비마다 붙은 센서와 여러 설비가 함께 쓰는 부품을 찾는 온톨로지를 만듭니다. '
           '끝에서는 같은 그래프에 공급사와 견적을 더해, 구매팀이 묻는 부품의 사용 설비와 공급 조건을 한 번에 조회합니다. 결과는 사람마다 조금씩 달라도 되고, 내가 먼저 정한 기대 답과 맞으면 됩니다.')

# 화면 코드: 통합반 화면 코드(session2_steps.DESIGN_INTEGRATED) 뒤에 붙는 두 기능. 옛 이름 그대로 쓰고 session2_project.convert가 새 구조 이름으로 바꾼다.
SUPPLY_ACTIONS = '''

def supply(previous):
    """공급사와 견적 — 견적표를 읽으며 맞춘 값, 줄마다 모델에 담았는지, 같은 공급사 · 같은 부품에 견적이 여럿인 곳. 모델 파일도 새로 쓴다."""
    if '견적' not in guarded(M.read_classes):
        return supply_before()
    info, _ = guarded(M.build, '부품')
    s, off = info['공급'], info['어긋남']
    kept = [x for x in s['줄'] if x[-1] == '담음']
    suppliers = sorted({x[1] for x in kept})
    return [R.verdict('warn', f'견적 {len(kept)}건과 공급사 {len(suppliers)}곳을 모델에 담았습니다 — 원자료가 내 스키마 표와 어긋나는 원자료 줄 {len(off)}곳', '아래 카드에서 정한 줄과 걸린 원자료 줄을 봅니다.') if off else
            R.verdict('ok', f'견적표 {len(s["줄"])}줄 가운데 {len(kept)}건을 모델에 담았습니다 — 공급사 {len(suppliers)}곳', '뺀 줄은 결과/행_처리.csv에 내가 적은 줄입니다. 모델 파일을 새로 썼습니다.')] + (
            [finding_cards(off)] if off else []) + [
            R.gather('공급사가 낸 견적이 부품으로 이어진 모습', ('견적을 낸 공급사 · 견적일', '부품 · 사내 품번'),
                     [dict(left=[dict(text=x[1], kind='공급사', sub=x[3]) for x in kept if x[2] == part], mid=dict(text=part, kind='부품', sub=f'견적 {sum(1 for x in kept if x[2] == part)}건'))
                      for part in sorted({x[2] for x in kept})],
                     note='모델에 담은 견적 한 건이 왼쪽 조각 하나입니다(공급사 → 견적 → 부품). 같은 공급사가 한 부품에 두 번 나오면 그 공급사의 견적 두 건을 따로 담은 것입니다.'),
            R.table('견적표 줄마다 — 모델에 담았는지', ['원자료 행', '공급사', '사내 품번', '견적일', '유효기한', '기준일의 승인 상태', '모델'], s['줄'],
                    note=f'기준일은 {M.AS_OF}입니다. 승인 상태는 승인 공급사 목록(SCM 등록)에서 그 공급사 · 부품을 찾은 값이고, 등록의 유효기한이 기준일에 지났으면 「유효기한 경과」, 등록이 없으면 「미등록」입니다. 견적표의 「승인공급사」 칸은 읽지 않습니다.'),
            shown_if(R.table('같은 공급사 · 같은 부품에 견적이 여럿인 곳', ['공급사', '사내 품번', '견적표 줄'], [(a, b, ' · '.join(map(str, lines))) for (a, b), lines in sorted(s['겹침'].items())],
                             note='식별자를 공급사와 부품으로만 지으면 이 줄들이 한 식별자가 됩니다. 어느 줄을 담을지는 결과/행_처리.csv와 견적의 식별자가 정합니다.')),
            shown_if(R.table('견적표를 읽으며 맞춘 값', ['원자료 행', '칸', '적힌 글', '읽은 값'], s['바꾼_값'],
                             note='공급사는 괄호 풀이를 뗀 이름(승인 공급사 목록의 이름), 품번은 품명으로 적힌 칸을 예비품 목록에서 찾은 사내 품번, 불량률은 0~1 비율, 납기는 일입니다.')),
            R.note('결과/schema.json(스키마) · 결과/graph.json(인스턴스 데이터)을 새로 썼습니다.')]


def supply_before():
    """공급사 · 견적을 스키마 표에 적기 전 — 견적표를 읽은 값으로 제공 코드가 세어 둔 것. 식별자 · 필수 · 담을 줄은 정하지 않는다."""
    rows = guarded(M.quote_rows)
    valid = lambda v: '유효기한 없음' if not v['유효기한'] else '유효기한 지남' if v['유효기한'] < M.AS_OF else '유효'
    pairs = {}
    for line, _, v, _ in rows:
        pairs.setdefault((v['공급사'], v['품번']), []).append((line, v))
    twice = sorted((k, x) for k, x in pairs.items() if len(x) > 1)
    late = [line for line, _, v, _ in rows if valid(v) != '유효']
    both = [k for k, x in twice if sum(1 for _, v in x if valid(v) == '유효') > 1]
    blank = lambda col: [line for line, _, v, _ in rows if not v.get(col)]
    where = lambda lines: ', '.join(f'{M.QUOTES}:{n}' for n in lines[:8]) + (f' … 외 {len(lines) - 8}줄' if len(lines) > 8 else '')
    return [R.verdict('info', f'공급사 · 견적을 아직 스키마 표에 적지 않았습니다 — 견적표 {len(rows)}줄을 읽은 값부터 봅니다',
                      f'기준일 {M.AS_OF}에 유효기한이 지난 줄 {len(late)}곳 · 같은 공급사와 같은 부품에 견적이 여럿인 곳 {len(twice)}곳(그 가운데 두 줄 이상이 기준일에 유효한 곳 {len(both)}곳). 식별자와 필수, 담을 줄은 내가 정합니다.'),
            R.table('같은 공급사 · 같은 부품에 견적이 여럿인 곳', ['공급사', '사내 품번', '견적표 줄(견적일, 기준일에)'],
                    [(a, b, ' / '.join(f'{line}행({v["견적일"]}, {valid(v)})' for line, v in x)) for (a, b), x in twice],
                    note='식별자를 공급사와 부품으로만 지으면 이 줄들이 한 식별자가 되고, 견적일까지 넣어 지으면 줄마다 다른 식별자가 됩니다. 어느 줄을 담을지는 결과/행_처리.csv와 견적의 식별자가 정합니다.'),
            R.table('견적표 줄마다 읽은 값', ['원자료 행', '공급사', '사내 품번', '견적일', '유효기한', '기준일에', '기준일의 승인 상태'],
                    [(f'{M.QUOTES}:{line}', v['공급사'], v['품번'], v['견적일'], v['유효기한'], valid(v), v['승인상태']) for line, _, v, _ in rows],
                    note=f'기준일은 {M.AS_OF}입니다. 승인 상태는 승인 공급사 목록(SCM 등록)에서 그 공급사 · 부품을 찾은 값이고, 등록의 유효기한이 기준일에 지났으면 「유효기한 경과」, 등록이 없으면 「미등록」입니다. 견적표의 「승인공급사」 칸은 읽지 않습니다.'),
            R.table('견적에 쓸 수 있는 칸 — 값이 빈 줄', ['칸', '견적표 줄', '빈 줄', '빈 줄의 자리', '첫 값'],
                    [(col, len(rows), len(blank(col)), where(blank(col)), next((str(v[col]) for _, _, v, _ in rows if v.get(col)), '')) for col in M.columns('견적')],
                    note='어떤 칸을 필수로 두면 그 칸의 「빈 줄」이 넣기 전 검증에서 걸립니다. 승인상태 · 승인조건 · 견적출처 · 승인출처는 제공 코드가 승인 공급사 목록과 줄 번호에서 찾아 주는 칸입니다.'),
            shown_if(R.table('견적표를 읽으며 맞춘 값', ['원자료 행', '칸', '적힌 글', '읽은 값'], [(f'{M.QUOTES}:{line}', col, old, new) for line, _, _, changed in rows for col, old, new in changed],
                             note='공급사는 괄호 풀이를 뗀 이름(승인 공급사 목록의 이름), 품번은 품명으로 적힌 칸을 예비품 목록에서 찾은 사내 품번, 불량률은 0~1 비율, 납기는 일입니다.')),
            R.note('스키마 표 세 장에 공급사 · 견적 줄을 더한 뒤 이 명령을 다시 실행하면, 견적표 줄마다 모델에 담았는지를 보이고 모델 파일을 새로 씁니다.')]


def purchase(previous):
    """구매팀에 줄 조회 결과 — 기대 답 표의 질문 5에 적은 품번 · 표기마다, 그 부품을 쓰는 설비와 기준일에 유효한 공급 조건 · 근거 줄."""
    asked = list(dict.fromkeys(r['물을_값'] for r in expected_rows(['질문', '물을_값', '기대_답'], KEY) if str(r['질문']).strip() == '5'))
    if not asked:
        raise R.Blank('결과/기대_답.csv의 질문 5 줄 — 구매팀 질문으로 물을 품번을 기대 답 표에 먼저 적은 뒤 다시 실행합니다.')
    got = guarded(M.answers, [('5', v) for v in asked], {})
    every_use = {}
    rows, parts, offers = [], set(), {}
    for v in asked:
        mine = [g for g in got if g['물을_값'] == v]
        uses = {g['항목']: g['답'] for g in mine if g['항목'] and '/' not in g['항목']}
        every_use.update(uses)
        for g in mine:
            if '/' in g['항목']:
                pid, sup = g['항목'].split('/', 1)
                parts.add(pid)
                if sup and (sup, g['답']) not in offers.setdefault(pid, []):
                    offers[pid].append((sup, g['답']))
                rows.append((v, pid, uses.get(pid, ''), sup or '(없음)', g['답'], g.get('출처', '').replace('자료/', '')))
            elif not g['항목']:
                rows.append((v, '', '', '', g['답'], ''))
    return [R.verdict('info', f'물은 값 {len(asked)}개 — 부품 {len(parts)}개의 쓰는 설비와 공급 조건', f'기준일 {M.AS_OF}에 유효기한이 남은 견적만 보입니다. 기대 답과 맞는지는 python run.py query로 봅니다.'),
            R.gather('부품 하나에서 양쪽으로 — 쓰는 설비와 살 수 있는 공급사', ('쓰는 설비', '부품 · 사내 품번', '공급사 · 승인 상태'),
                     [dict(left=[dict(text=a, kind='설비') for a in every_use.get(pid, '').split(' · ') if a and a != '쓰는 설비 없음'], mid=dict(text=pid, kind='부품'),
                           right=[dict(text=sup, kind='공급사', sub=answer.split(' · ')[0].split(' / ')[0]) for sup, answer in offers.get(pid, [])]) for pid in sorted(parts)],
                     note='가운데 부품에서 왼쪽은 그 부품을 쓰는 설비, 오른쪽은 기준일에 유효한 견적을 낸 공급사입니다. 단가 · 불량률 · 납기와 근거 줄은 아래 표에 있습니다.'),
            R.table('부품마다 쓰는 설비와 공급 조건', ['물은 값', '사내 품번', '쓰는 설비', '공급사', '승인 상태 · 단가(만원) · 불량률 · 납기(일)', '근거 줄'], rows,
                    note='근거 줄은 견적표의 줄과 승인 공급사 목록의 줄입니다(견적의 출처 칸을 속성으로 담았을 때만 나옵니다). 한 공급사에 유효한 견적이 여럿이면 견적일 차례로 「 / 」로 잇습니다. '
                         '답 「없음」은 물은 품번 · 표기가 모델에 없다는 뜻입니다.')]
'''
SUPPLY_ACTIONS += '''

def purchase_form(asked, item, answer, pieces, say, assets, parts):
    \"\"\"질문 5(구매팀) 줄의 꼴 — 항목은 찾을 사내 품번(쓰는 설비를 보는 줄) 또는 「사내 품번/공급사 이름」(공급 조건을 보는 줄), 원자료에 없는 품번으로 물은 줄만 항목을 비운다.\"\"\"
    names = set(M.supplier_name(r['공급사']) for r in R.read_table(HERE / '자료' / M.QUOTES))
    part, slash, supplier = item.partition('/')
    part, supplier = part.strip(), supplier.strip()
    if not item:
        if answer != '없음':
            say('항목이 비었는데 기대_답이 「없음」이 아닙니다', '항목 칸에는 찾을 사내 품번(쓰는 설비를 보는 줄)이나 「사내 품번/공급사 이름」(공급 조건을 보는 줄)을 적습니다. 원자료에 없는 품번으로 물은 줄만 항목을 비우고 기대_답을 「없음」으로 적습니다')
    elif part not in parts:
        say(f'항목 「{item}」의 품번이 예비품 목록에 적힌 사내 품번이 아닙니다', '항목 칸의 품번 자리에는 물은 표기가 가리키는 사내 품번을 적습니다')
    elif not slash:
        if answer not in ('없음', '쓰는 설비 없음') and not all(p in assets for p in pieces):
            say('쓰는 설비를 보는 줄인데 기대_답에 설비 코드가 아닌 값이 있습니다 — ' + ' · '.join([p for p in pieces if p not in assets][:3]), '기대_답 칸에는 그 부품을 쓰는 설비 코드들을 「 · 」로 이어 적고, 공급 조건은 항목이 「사내 품번/공급사 이름」인 줄에 따로 적습니다')
    elif supplier and supplier not in names:
        near = sorted(n for n in names if supplier.startswith(n))
        say(f'항목 「{item}」의 공급사 이름이 승인 공급사 목록에 적는 이름이 아닙니다',
            f'공급사 이름은 견적표에서 이름 뒤에 붙은 괄호 풀이를 뗀 이름으로 적습니다(「{supplier}」 → 「{near[0]}」)' if near else '공급사 이름은 승인 공급사 목록에 적힌 이름 가운데 하나로 적습니다(' + ' · '.join(sorted(names)) + ')')
    elif supplier and not all(len([x for x in one.split('·') if x.strip()]) == 4 for one in answer.split(' / ')):
        say('공급 조건을 보는 줄인데 기대_답이 네 값이 아닙니다', '기대_답 칸에는 「승인상태 · 단가(만원) · 불량률(0~1) · 납기(일)」 네 값을 이 차례로 적습니다(한 공급사에 유효한 견적이 여럿이면 견적일 차례로 「 / 」로 이음)')


FORM_MORE['5'] = purchase_form


def purchase_evidence(asked, item, answer, pieces):
    \"\"\"질문 5(구매팀) 줄의 근거 줄에 적혀 있어야 하는 것 — 그 부품을 적은 줄이고, 공급 조건을 보는 줄이 견적표 · 승인 공급사 목록의 줄을 댔으면 그 공급사의 줄.\"\"\"
    part, _, supplier = item.partition('/')
    words = (part_words(part.strip()) | set([asked])) if item else set()
    supplier = supplier.strip()

    def wrong(name, c):
        if words and not any(w in x for w in words for x in c) and (name in (M.TABLE['구성 요소'], M.QUOTES, M.AVL) or not set(pieces) & set(c)):
            return M.josa(f'물은 표기 「{asked}」', '이나/나') + ' 그 부품의 사내 품번 · 다른 표기 · 품명이 적힌 줄이 아닙니다'
        if supplier and name in (M.QUOTES, M.AVL) and not any(M.supplier_name(x) == M.supplier_name(supplier) for x in c):      # 항목에 괄호 풀이를 붙여 적은 이름도 원자료 칸과 같은 잣대(괄호 앞 이름)로 견준다 — 그 꼴은 꼴 카드가 짚는다
            return f'공급사 「{supplier}」의 줄이 아닙니다'
    return wrong


EVIDENCE_MORE['5'] = purchase_evidence
'''
SUPPLY_COMMANDS = {'supply': ('공급사와 견적', 'supply'), 'purchase': ('구매팀에 줄 조회 결과', 'purchase')}


def design_lab():
    """실전반 설계 랩 정의 — 통합반(build_labs.design_integrated)과 같은 빈 틀에 결정 지점 줄 하나와 질문 5의 칸 뜻을 더한다."""
    import build_labs as B
    import data_session2 as D
    import lab_frame as F
    import session2_answers as A
    import session2_factory_answers as FA
    D.require('실전반')
    explain = dict(A.DESIGN_EXPLAIN)
    old = '클래스 = 설비 · 구성 요소 · 센서 · 물리량 · 부품(구성 요소 자리와 그 실물을 나눌 때만 실물도)'
    row_old = '파일(구성요소_목록.csv · 센서_목록.csv · 설비_대장.csv)'
    prop_old = '물리량의 「물리량」 · 「기준단위」)'
    for name, piece in (('클래스.csv', old), ('행_처리.csv', row_old), ('속성.csv', prop_old)):
        if explain[name].count(piece) != 1:
            raise ValueError(f'스키마 표 빈 틀 {name}의 칸 뜻 문장이 바뀌었습니다 — 공급사 · 견적 풀이를 넣을 자리를 다시 봅니다.')
    explain['클래스.csv'] = explain['클래스.csv'].replace(old, old[:-1] + ', 공급 조건을 담을 때만 공급사 · 견적도 — 공급사의 칸은 「공급사」(괄호 풀이를 뗀 이름), 견적의 칸은 견적표의 칸)')
    explain['속성.csv'] = explain['속성.csv'].replace(prop_old, '물리량의 「물리량」 · 「기준단위」, 견적의 「승인상태」 · 「승인조건」 · 「견적출처」 · 「승인출처」)')
    explain['행_처리.csv'] = explain['행_처리.csv'].replace(row_old, f'파일(구성요소_목록.csv · 센서_목록.csv · 설비_대장.csv · {QUOTE_NAME})')
    return dict(title=TITLE, course='실전반', kind='design_integrated', steps=[],
                files={'결과/정한_것.csv': B.decision_template(FA.DECISION_POINTS),
                       '결과/기대_답.csv': F.blank_csv(A.EXPECT_COLUMNS_DESIGN, FA.EXPECT_EXPLAIN),
                       **{f'결과/{n}': F.blank_csv(A.DESIGN_COLUMNS[n], explain[n]) for n in A.DESIGN_COLUMNS},
                       '결과/quantity_rules.py': A.QUANTITY_RULES_BLANK})


def design_rule(base):
    """실전반 설계 랩의 랩별 경계 — 통합반 경계(build_session2_projects.DESIGN_RULE)에 공급 쪽 파일 이름을 더한다."""
    pairs = [('- 모델은 `python run.py parts`가 `output/schema.json` · `output/graph.json`에 쓴다.',
              '- 모델은 `python run.py parts`(공급사와 견적을 더한 뒤에는 `python run.py supply`도)가 `output/schema.json` · `output/graph.json`에 쓴다.'),
             ('`classes.csv` · `properties.csv` · `relations.csv`의 실물 줄도 만들거나 고치지 않는다.',
              '`classes.csv` · `properties.csv` · `relations.csv`의 실물 줄, `row_rules.csv`의 견적 줄과 스키마 표 세 장의 공급사 · 견적 줄도 만들거나 고치지 않는다.')]
    pairs.append(('학생이 이미 정한 것에 맞춰 여러 표의 줄을 함께 고쳐 달라는 부탁은 그대로 한다.',
                  '학생이 이미 정한 것에 맞춰 여러 표의 줄을 함께 고쳐 달라는 부탁은 그대로 한다. 학생이 식별자 · 자료형 · 필수 · 관계의 화살표와 카디널리티를 정해 말한 클래스(공급사 · 견적)의 줄을 표 세 장에 함께 더해 달라는 부탁도 그대로 한다.'))
    for old, new in pairs:
        if base.count(old) != 1:
            raise ValueError('통합반 설계 랩의 랩별 경계 문장이 바뀌었습니다 — 실전반 덧댐을 다시 봅니다: ' + old[:40])
        base = base.replace(old, new)
    return base


def factory_asks():
    """실전반 설계 랩의 단계마다 부탁 — 통합반 부탁 글(session2_requests)을 쓸 수 없는 단계만 실전반 글로 바꿔 끼운다. 바꾼 까닭:
    look — 현장 메모가 보낸 파일이 여덟이고 공급 쪽 표 셋은 11단계부터 쓰므로, 통합반 갖춘 부탁에서 파일 수와 살필 표만 바꾼다(네 가지를 갖춘 꼴과 「왜 이렇게 쓰나」는 그대로 — 학생 역 Codex 미검증), expect — 현장 메모의 물음이 셋이 아니라 다섯이고 HYD-03 펌프의 교체부품 칸이 비어 있음, schema — 큰 표의 개수는 화면이 세고 「설비 전체」에 붙은 센서가 있음,
    unit — 겹친 펌프 줄이 16 · 17행이고 물은 설비가 학생마다 다름, parts — 품명만 적은 칸, query — 앞에서 물은 설비와 표기가 학생마다 다름. quantity는 태그 체계가 다른 3라인 설비 때문에 단계째 따로 둔다(factory_quantity)."""
    import session2_answers as ANS
    import session2_requests as R
    questions = ' '.join(m + ' ' + q for m, q in zip('①②③', ANS.COMPETENCY_QUESTIONS))
    twins, rows = R.DESIGN['⑧'], '`components.csv` 13 · 14행'
    if twins['text'].count(rows) != 1:
        raise ValueError('통합반 06단계 부탁 글의 펌프 두 줄이 바뀌었습니다 — 실전반 줄 번호를 다시 봅니다.')
    full, files, tables = R.FULL, '현장 메모에 적힌 파일 다섯 개가', '표마다 몇 행이고'
    if full['text'].count(files) != 1 or full['text'].count(tables) != 1:
        raise ValueError('통합반 02단계 갖춘 부탁의 파일 수 · 표 구절이 바뀌었습니다 — 실전반 글을 다시 봅니다.')
    return dict(
        look=(R.VAGUE, R.ask(full['text'].replace(files, '현장 메모에 적힌 파일 여덟 개가').replace(tables, '설비 · 구성 요소 · 센서 · 예비품 · 품번 표마다 몇 행이고'), full['why'], full['note'])),
        expect=(R.ask('세 역량 질문의 기대 답 후보를 원자료에서 찾아 근거 줄(파일:줄)과 함께 표로 보여 줘. ' + questions
                      + ' 질문 1은 설비 ○○로 물어 줘. 꼴은 `expected.csv` 빈 틀의 첫 줄을 따르고, 파일은 바꾸지 마. 구성 요소 자리와 실물, 같은 물리량의 범위처럼 내가 정해야 답이 갈리는 줄은 갈래마다 답이 어떻게 달라지는지만 보여 주고 정하지는 마.', note=R.FULL['note']),
                R.ask('방금 표에서 내가 근거 줄을 열어 본 ○○ 줄은 맞았어. 펌프 자리의 실물 줄과 질문 2의 줄을 뺀 나머지를 `expected.csv`에 적어 줘. 다른 파일은 바꾸지 마.')),
        schema=(R.ask('파일은 바꾸지 말고, 속성 표와 관계 표에서 내가 정할 것을 선택지와 그 뜻으로 보여 줘. 개수는 `python run.py properties` · `python run.py relations`를 빈 표로 실행한 화면이 세어 둔 것을 쓰고, 원자료 줄을 다시 세지 마'
                      '(`output/result.json`에는 마지막에 실행한 화면만 남으니, 두 명령을 차례로 실행해 읽어 줘). ① 세 질문에 답하는 데 필요한 속성과 원자료 칸 · 자료형 후보, 그리고 화면에서 빈 줄이 있는 칸은 왜 비었는지 예 줄 하나(파일:줄) '
                      '② 센서의 정상값 · 한계를 적힌 그대로 담을 때와 기준 단위로 맞춰 담을 때 질문 2의 답이 달라지는 줄 ③ 관계마다 화살표를 어느 클래스에서 어느 클래스로 그을지와, 「시작 → 읽는 말 → 종료」로 읽은 문장 '
                      '④ 관계마다 카디널리티를 화면에 보이는 지금 개수대로 둘 때와 더 넓게 둘 때 무엇이 달라지는지 ⑤ 관계마다 「적어도 하나」로 두면 화면의 어느 대상이 걸리는지. 항목마다 네 추천과 이유도 적어 줘. 실물은 내가 뒤에서 정할 테니 빼 줘.'),
                R.DESIGN['⑥'],
                R.ask('관계는 이렇게 정했어. 화살표와 읽는 말은 ○○, 카디널리티는 ○○(이유: ○○), 적어도 하나는 ○○(이유: ○○). `app/features/relations.csv`에 적어 줘. 근거 칸에는 내가 말한 이유를 적고, 구성 요소와 실물을 잇는 줄은 내가 정할 때까지 넣지 마. 다른 파일은 바꾸지 마.')),
        unit=(R.ask(twins['text'].replace(rows, '`components.csv` 16 · 17행'), twins['why']),
              R.ask('「구성 요소 자리와 그 실물」 지점은 「○○」로 정했어. 이유는 ○○이고, 열어 본 근거 줄은 ○○야. 그래서 달라지는 답은 ○○야. `decisions.csv`의 이 지점 줄에 적고, 내 선택에 맞는 펌프 자리 줄을 `expected.csv` 질문 1에 더하고, '
                    '`row_rules.csv`의 떼어 낸 펌프 줄과 `classes.csv` · `properties.csv` · `relations.csv`를 내 선택대로 맞춰 줘. 근거 칸에는 내가 말한 이유를 적어 줘. `quantity_rules.py`는 바꾸지 마.')),
        parts=(R.ask('파일은 바꾸지 말고, 결과 화면 「사내 품번을 찾지 못한 교체부품 칸」 · 「교체부품 칸이 빈 구성 요소」 표에 나온 줄들이 왜 부품에 이어지지 않았는지 원자료와 현장 메모의 줄(파일:줄)로 설명해 줘.'),),
        query=(R.ask('질문을 셋 더 넣고 싶어. 1번 질문을 설비 ○○로 물을 때, 3번 질문을 다른 번호 ○○로 물을 때, 3번 질문을 원자료에 없는 품번 ○○로 물을 때야. 셋 다 정답을 원자료에서 찾아서 `expected.csv`에 따로따로 더해 줘. 없는 품번은 「없음」으로 적어 줘.',
                     [(x, w) for x, w in R.DESIGN['⑫']['why'] if x.startswith('셋 다 정답을')]),))


def factory_quantity():
    """실전반 07단계 — 온도 센서가 많고 3라인 설비의 태그 체계가 달라, 통합반처럼 줄을 직접 보고 「태그가 같으면」으로 정하지 않고 갈래와 갈리는 센서를 Codex에게 받아 정한다."""
    import session2_project_guides as G
    import session2_requests as R
    return G.section('같은 대상으로 볼 범위 정하기: 같은 물리량', [G.plan(
        '무엇을 같은 물리량 하나로 셀지 내가 고른다. 누가 무슨 일로 묻느냐에 따라 묶는 범위가 달라지고, 고른 대로 질문 ②의 답이 달라진다.',
        ['펌프 자리를 정했다', '유온 · 쿨러 출구 유온 · 탱크 유온처럼, 모두 작동유의 온도인데 재는 지점이 다른 센서가 있다',
         'HYD-07에는 현장 지시계 두 줄이 있고(유온계 TI-1 · 압력계 PI-1 — 하나는 온도가 아니라 압력을 잰다), 3라인 설비(HYD-05 · 06)는 제조사가 달라 태그 이름도 다르다',
         '`quantity_rules.py`(같은 물리량인지 정하는 규칙 코드)는 비어 있다'],
        ['온도면 다 하나로 묶을 때와 재는 지점마다 나눌 때, 질문 ②의 답이 어떻게 달라지는지 실제 줄로 받아 보자', '고른 것과 내 이유를 말하고, 결정 기록과 질문 ②의 기대 답을 한 번에 부탁하자',
         '규칙을 쓰기 전에, 내 선택만으로는 어느 묶음에 넣을지 갈리는 센서를 Codex가 한 번에 모아서 나에게 묻게 하자', '내 답대로 `quantity_rules.py`에 규칙을 넣어 달라고 하고, 기다리는 동안 아래 첫 명령으로 펌프 두 줄이 풀렸는지 보자',
         '내 답 하나하나가 코드의 어느 줄에 들어갔는지 짚어 달라고 하자'])],
        asks=(R.ask('파일은 바꾸지 말고, 온도 센서를 하나로 묶을 때와 재는 지점마다 나눌 때 질문 2의 답이 어떻게 달라지는지 실제 줄로 보여 줘. HYD-07 현장 지시계가 어느 묶음에 드는지도 알려 줘.'),
              R.ask('「같은 물리량의 범위」 지점은 「○○」로 정했어. 이유는 ○○이고, 열어 본 근거 줄은 ○○야. 그래서 달라지는 답은 ○○야. `decisions.csv`의 이 지점 줄에 적고, 내 선택에 맞는 질문 2의 묶음 줄과 센서 값 줄을 `expected.csv`에 더해 줘. 물리량 이름은 내가 말한 이름으로 적어 줘. 다른 파일은 바꾸지 마.'),
              R.ask('내 선택을 `quantity_rules.py`에 규칙으로 넣으려고 해. 코드를 쓰기 전에, 내 선택만으로는 어느 묶음에 넣을지 갈리는 센서를 셋쯤 골라 원자료 줄(파일:줄)과 함께 한 번에 모아서 물어봐 줘. 아직 파일은 바꾸지 마.'),
              R.ask('방금 내 답대로 `quantity_rules.py`의 두 함수를 규칙으로 구현해 줘. 센서를 한 줄씩 이름표로 옮기지 말고 태그 · 재는것 · 붙은곳 입력으로 가르게 하고, 서로 다른 묶음에는 다른 이름을 주고, `expected.csv` 질문 2에 적은 물리량 이름을 써 줘. 다 쓴 뒤 내 답 하나하나가 코드의 어느 줄에 들어갔는지 짚어 줘. 다른 파일은 바꾸지 마.')),
        cmd='python run.py names', check=G.NAMES_CHECK, ai=4, followup=[('python run.py quantities', G.QUANTITIES_CHECK)])


def ontology_guide():
    """실전반 설계 랩 가이드 단계 — 통합반 단계(session2_project_guides.ontology)를 그대로 받아 공장 규모 자료의 사실만 바꾸고, 끝의 다시 열기 앞에 구매팀 응용 네 단계를 둔다.
    부탁 글은 공장 규모 자료에서도 사실인 것(낱말 나누기 · 식별자 · 속성 적기 · 겹친 펌프 두 줄 묻기 · 새 질문)만 통합반과 같고, 통합반 자료의 사실이 든 것은 리허설을 거친 실전반 글을 쓴다(factory_asks)."""
    import lab_frame as F
    import session2_project_guides as G
    import session2_factory_answers as FA
    steps = G.ontology(factory_asks())
    steps[6] = factory_quantity()
    li = lambda text: f'<li>{F.inline(text)}</li>'
    swaps = {
        0: [('설비 · 구성 요소 · 센서 · 예비품 · 품번 표, 현장 메모, 그리고', '설비 · 구성 요소 · 센서 · 예비품 · 품번 표와 공급 쪽 표 셋(견적 · 승인 공급사 · 입고 이력), 현장 메모, 구매 기준서 발췌, 그리고')],
        1: [('에 표 다섯 개, 현장 메모, 출발 그림이 있다', '에 표 여덟 개, 현장 메모, 구매 기준서 발췌, 출발 그림이 있다. 공급 쪽 표 셋과 구매 기준서는 11단계부터 쓴다'),
            ('표마다 몇 행인지, 어떤 칸으로 이어지는지', '설비 · 구성 요소 · 센서 · 예비품 · 품번 표마다 몇 행인지, 어떤 칸으로 이어지는지')],
        2: [('세 가지 — 현장 메모 맨 아래의 물음이다', '세 가지 — 현장 메모 맨 아래의 물음에서 설비 쪽을 추린 것이다. 공급사를 묻는 물음은 11단계부터 다룬다')],
        3: [(li('`classes.csv`(클래스와 그 의미, 식별자)는 비어 있다'), li('`classes.csv`(클래스와 그 의미, 식별자)는 비어 있다') + li('`row_rules.csv`(모델에 담지 않을 원자료 줄을 적는 표)도 비어 있다')),
            (li('아래 명령으로 확인하자'), li('설비 대장에는 다른 줄과 기능위치 · 일련번호가 같은 줄이 있다. 같은 설비를 두 번 적은 것인지 원자료 줄로 물어보고, 모델에 담지 않을 줄은 내가 정해 `row_rules.csv`에 적어 달라고 하자') + li('아래 명령으로 확인하자')),
            ('「식별자가 겹친 곳」에 HYD-02 펌프 한 곳(원자료 13 · 14행)만 남으면 됩니다. 이 한 곳은 06단계에서 정합니다.',
             '「식별자가 겹친 곳」에 HYD-02 펌프 한 곳(원자료 16 · 17행)과 HYD-01의 TS1 한 곳(원자료 2 · 3행)이 남으면 됩니다. 펌프는 06단계에서 정합니다. TS1 두 줄은 무엇이 다른지 원자료 줄을 견줘 보고, 모델에 담지 않을 줄을 내가 정해 '
             + F.inline('`row_rules.csv`') + '에 적어 달라고 합니다. 이 화면은 원자료 줄을 그대로 세므로, 적은 뒤에도 이 두 곳은 그대로 보입니다.')],
        4: [(li('관계마다 화살표를 어느 클래스에서 어느 클래스로 그을지 받아 보자. 「시작 → 읽는 말 → 종료」로 읽어 말이 되는지 본다'),
             li('관계마다 화살표를 어느 클래스에서 어느 클래스로 그을지 받아 보자. 「시작 → 읽는 말 → 종료」로 읽어 말이 되는지 본다')
             + li('센서 표에는 붙은곳이 구성 요소가 아니라 「설비 전체」인 줄이 있다. 설비와 센서를 바로 잇는 관계를 하나 더 둘 때와 그 줄을 모델에 담지 않을 때 무엇이 달라지는지 받아 보고 내가 고르자'))],
    }
    # 05단계 — 공장 규모 자료에서는 「필수로 두면 걸리는 줄 수」 · 「지금 자료에 보이는 개수」를 Codex가 세느라 한 번에 8.8분을 기다렸다(리허설_실전설계_v30).
    # 개수는 제공 화면(빈 표로 실행한 properties · relations)이 세고, Codex에게는 선택지와 그 뜻, 추천을 묻는다(부탁 글은 factory_asks의 schema).
    head = '표 두 장에서 내가 정할 것을 한 번에 물어보자. 나눠 물으면 그때마다 기다린다'
    swaps[4] += [
        ('<li>' + F.inline(head), li('표를 적기 전에 아래 두 명령을 먼저 실행하자. 빈 표로 실행하면 화면이 클래스마다 쓸 수 있는 칸과 값이 빈 줄 수를, 클래스 짝마다 지금 자료가 이어진 개수와 하나도 이어지지 않은 대상을 세어 보여 준다')
         + '<li>' + F.inline('개수는 그 화면에서 읽고, Codex에게는 표 두 장에서 내가 정할 것의 선택지와 그 뜻, 추천을 한 번에 물어보자. 나눠 물으면 그때마다 기다린다')),
        (li('세 질문에 답하는 데 필요한 속성 후보와 자료형을 받아 보자. 속성마다 **필수**로 두면 그 칸이 비어 걸리는 원자료 줄이 몇 개인지도 함께 받자'),
         li('세 질문에 답하는 데 필요한 속성 후보와 자료형을 받아 보자. **필수**로 둘지는 화면의 「빈 줄」 수를 보고 정한다. 빈 줄이 있는 칸은 왜 비었는지 한 줄을 열어 보자')),
        (li('카디널리티는 지금 자료에 보이는 개수와, 앞으로 이어질 수 있다고 정할 개수를 나눠 물어보자. 「적어도 하나」로 두면 걸리는 줄이 몇 개인지도 받자'),
         li('카디널리티는 화면에 보이는 지금 자료의 개수와, 앞으로 이어질 수 있다고 정할 개수를 나눠 생각하자. 「적어도 하나」로 두면 화면의 「하나도 없는」 대상이 걸린다. 어떻게 둘지 추천과 까닭을 물어보자')),
        ('클래스마다 속성과 그 속성에 들어갈 원자료 값이 보입니다.', '표를 적기 전에는 클래스마다 쓸 수 있는 칸과 값이 빈 줄이 보이고, 적은 뒤에는 클래스마다 속성과 그 속성에 들어갈 원자료 값이 보입니다.'),
        ('관계 카드의 「문장으로 읽기」가 줄마다 말이 되고', '표를 적기 전에는 클래스 짝마다 지금 자료의 이어짐이 보입니다. 적은 뒤에는 관계 카드의 「문장으로 읽기」가 줄마다 말이 되고'),
    ]
    swaps.update({
        7: [('교체부품 칸에 예전 품번, 줄여 쓴 품번, 제조사 품번이 섞여 있다', '교체부품 칸에 예전 품번, 줄여 쓴 품번, 제조사 품번이 섞여 있고, 품명만 적은 칸과 빈 칸도 있다'),
            ('그림에서 다르게 적힌 품번이 사내 품번 하나로 모이고, 부품에 이어지지 않은 구성 요소가 왜 그런지 현장 메모의 줄로 말할 수 있으면 됩니다.',
             '그림에서 다르게 적힌 품번이 사내 품번 하나로 모이면 됩니다. 맨 위에 「사내 품번을 찾지 못한 교체부품 칸」이 몇 개 나오는데, 품명을 줄여 적어 예비품 목록에서 하나로 찾을 수 없는 칸입니다. 이 칸과 빈 칸은 짐작해 잇지 않으며, 왜 이어지지 않았는지 원자료 줄로 말할 수 있으면 됩니다.')],
        8: [(li('원자료가 맞다면 스키마 표의 그 줄을 내가 정해 고쳐 달라고 하고, 모델을 다시 만들어 검증하자'),
             li('원자료가 맞다면 스키마 표의 그 줄을 내가 정해 고쳐 달라고 하고, 모델을 다시 만들어 검증하자')
             + li('화면 끝에 「관계가 하나도 이어지지 않은 인스턴스」 카드가 나오면, 거기 나온 것마다 왜 혼자인지 Codex에게 원자료 줄로 물어보자. 모델에 그대로 둘지는 까닭을 듣고 내가 정한다')),
            ('「구조 검사 통과」가 보이고 「원자료가 내 스키마 표와 어긋나는 곳」 카드가 없으면 됩니다.',
             '「구조 검사 통과」가 보이고 「원자료가 내 스키마 표와 어긋나는 곳」 카드가 없으면 됩니다. 「관계가 하나도 이어지지 않은 인스턴스」 카드에 남은 것은 왜 혼자인지 원자료 줄로 말할 수 있으면 됩니다.')],
    })
    for i, pairs in swaps.items():
        for old, new in pairs:
            if steps[i]['body'].count(old) != 1:
                raise ValueError(f'통합반 설계 가이드 {i + 1:02d}단계의 문장이 바뀌었습니다 — 실전반 덧댐을 다시 봅니다: ' + old[:50])
            steps[i]['body'] = steps[i]['body'].replace(old, new)
    Q = FA.PURCHASE_QUESTION
    app = [
        G.section('구매팀이 묻는 것과 공급 자료 파악하기', [G.plan(
            '같은 그래프를 구매팀의 질문에 써 본다. 구매팀은 부품을 쓰는 설비에 더해 그 부품을 어느 공급사에서 어떤 조건으로 살 수 있는지를 묻는데, 지금 스키마에는 공급사가 없다. 그래서 공급 자료에 무엇이 들어 있는지부터 알아 둔다.',
            ['보전팀의 질문에 답하는 모델이 있다',
             '`data/`의 `supply_terms.csv`(공급사가 낸 견적) · `approved_suppliers.csv`(승인 공급사 등록) · `purchasing_standard_pr07.md`(구매 기준서 발췌)는 아직 쓰지 않았다. `receipts.csv`(입고 이력)는 이 질문에 쓰지 않는다',
             ('구매팀이 묻는 **역량 질문** ⑤', [Q])],
            ['Codex에게 두 표에 무엇이 들어 있고 몇 줄인지, 예비품 표와 어떤 칸으로 이어지는지 물어보자', '같은 공급사나 같은 값을 서로 다르게 적은 곳을 실제 줄(파일:줄)과 개수로 받아 보자. 이 개수는 13단계의 공급 화면이 센 수와 다시 맞춰 본다',
             '두 표에 승인 여부가 다르게 적힌 줄이 있는지, 그럴 때 어느 쪽을 따르는지 구매 기준서의 줄로 물어보자', '기준일은 언제일까? 어디에 적혀 있는지 줄로 받아 두자', '기준일에 유효기한이 지난 줄과, 같은 공급사 · 같은 부품에 견적이 두 줄인 곳도 물어보자',
             '알려 준 줄을 한두 곳 직접 열어서 맞는지 확인하자'])],
            prompt=('파일은 바꾸지 말고 `data/supply_terms.csv` · `data/approved_suppliers.csv` · `data/purchasing_standard_pr07.md`를 살펴봐 줘. 표마다 무엇이 들어 있고 몇 줄인지, 예비품 표와 어떤 칸으로 이어지는지, '
                    '공급사 이름 · 품번 · 불량률 · 납기를 다르게 적은 줄, 두 표의 승인 여부가 다른 줄과 그때 따를 기준, 기준일이 적힌 줄과 그날에 유효기한이 지난 줄, 같은 공급사 · 같은 부품에 견적이 여럿인 줄을 예 줄(파일:줄)과 개수로 짚어 줘.'),
            check=G.ok('Codex의 설명과 직접 연 줄이 같으면 됩니다. 이 단계에서 승인 창이 뜨면 **Deny**를 누릅니다.'), ai=1),
        G.section('구매팀 질문의 기대 답 정하기', [G.plan(
            '질문 ⑤에 어떤 답이 나와야 하는지 스키마를 고치기 전에 먼저 정한다. 앞의 질문들과 같은 차례다.',
            ['공급 자료가 어떻게 생겼는지 알았다', '`expected.csv`에는 앞의 질문들의 기대 답이 있다'],
            ['물어볼 부품 하나를 내가 고르자. 공급사가 둘 이상인 부품이면 견줄 것이 생긴다',
             '그 부품을 쓰는 설비와, 기준일에 유효한 견적을 공급사마다 「승인 상태 · 단가 · 불량률 · 납기」로 근거 줄과 함께 받아 보자', '승인 상태는 구매 기준서가 따르라고 한 표의 것으로 받자. 공급사 이름도 그 표에 적힌 이름으로 받는다(견적표에는 이름 뒤에 괄호 풀이가 붙은 줄이 있다)',
             '같은 공급사에 유효한 견적이 두 줄이면 답이 갈린다. 갈래마다 답만 받아 두고, 고르는 것은 다음 단계에서 한다',
             '근거 줄을 한두 곳 열어 보고, 받아들인 줄을 `expected.csv`에 질문 5로 적어 달라고 하자'])],
            prompt=('구매팀 질문의 기대 답 후보를 원자료에서 찾아 근거 줄(파일:줄)과 함께 표로 보여 줘. 질문 5: ' + Q + ' 부품 ○○로 물어 줘. 기준일은 현장 메모에 적힌 날이고, 승인 상태와 공급사 이름은 구매 기준서가 따르라고 한 표에서 찾아 줘(공급사 이름에 괄호 풀이를 붙이지 마). '
                    '꼴은 `expected.csv` 빈 틀 첫 줄의 질문 5 풀이를 따르고, 파일은 바꾸지 마. 같은 공급사에 유효한 견적이 여럿이면 갈래마다 답이 어떻게 달라지는지만 보여 주고 정하지는 마.',
                    '방금 표에서 내가 근거 줄을 열어 본 ○○ 줄은 맞았어. 견적이 두 줄인 공급사의 줄을 뺀 나머지를 `expected.csv`에 질문 5로 적어 줘. 다른 파일은 바꾸지 마.'),
            cmd='python run.py expected', check=G.ok('결과 화면의 질문 카드에 질문 5의 줄이 내가 받아들인 대로 보이면 됩니다.'), ai=2),
        G.section('스키마에 공급사와 견적 더하기: 견적 두 줄', [G.plan(
            '질문 ⑤에 답하도록 스키마 표 세 장에 줄을 더한다. 단가 · 불량률 · 납기는 공급사 하나의 값도 부품 하나의 값도 아니고 「이 공급사가 이 부품에 낸 조건」이라서, 그 조건 한 건을 견적이라는 클래스로 따로 둔다.',
            ['기대 답을 정했다', '지금 스키마에는 공급사도 견적도 없다', '견적표에는 같은 공급사 · 같은 부품의 견적이 두 줄인 곳이 있고, 그 가운데 한 곳은 두 줄 다 기준일에 유효하다. 원자료만으로는 정할 수 없고, 정답도 없다', G.DECISIONS],
            ['스키마 표에 줄을 더하기 전에 아래 명령을 먼저 실행하자. 화면이 견적표 줄마다 읽은 값과 기준일에 유효한지, 같은 공급사 · 같은 부품에 견적이 여럿인 줄, 칸마다 값이 빈 줄 수를 세어 보여 준다',
             '개수는 그 화면에서 읽고, Codex에게는 공급사와 견적의 **식별자**를 무엇으로 지을 수 있는지와 선택지마다 화면의 겹친 줄이 어떻게 되는지를 물어보자', '겹치는 줄 가운데 기준일에 유효기한이 지난 줄은 모델에 담을지 정하자',
             '둘 다 유효한 두 줄은 나중에 받은 줄만 담을 때, 먼저 받은 줄만 담을 때, 둘 다 담을 때 질문 ⑤의 답이 어떻게 달라지는지 받아 보자', 'Codex의 추천과 이유도 들어 보자', G.ASK_ME,
             '견적의 속성은 필수 여부와 자료형을 내가 정한다. 기준일로 거르려면 유효기한이 어떤 자료형이어야 할지 생각해 보자',
             '구매팀이 값을 원자료 줄로 되짚을 수 있게, 「견적출처」 · 「승인출처」 칸(그 값이 적힌 견적표의 줄 · 승인 등록의 줄)도 속성으로 담을지 정하자', '관계 둘은 「시작 → 읽는 말 → 종료」로 읽어 말이 되는지 보자',
             '고른 것과 내 이유를 모두 말하고, 결정 기록 · 그 공급사의 기대 답 · 스키마 표 맞추기를 한 번에 부탁하자. 06단계에서 실물을 더할 때와 같은 부탁이다', '아래 명령으로 확인하자'])],
            prompt=('파일은 바꾸지 말고 보여 줘. 개수는 `python run.py supply`를 지금 실행한 화면(`output/result.json`)이 세어 둔 것을 쓰고, 견적표를 다시 세지 마. ① 공급사와 견적을 클래스로 둘 때 식별자 선택지와, 선택지마다 화면의 「같은 공급사 · 같은 부품에 견적이 여럿인 곳」 줄이 한 식별자가 되는지 '
                    '② 둘 다 기준일에 유효한 두 줄을 나중 줄만 담을 때 · 먼저 줄만 담을 때 · 둘 다 담을 때 질문 5의 답이 각각 어떻게 되는지 ③ 견적에 담을 속성 후보와 원자료 칸 · 자료형(구매팀이 값을 원자료 줄로 되짚을 견적출처 · 승인출처 칸도), 화면에서 빈 줄이 있는 칸을 필수로 둘지 '
                    '④ 공급사와 견적, 견적과 부품을 잇는 관계 둘의 화살표와 읽은 문장, 카디널리티, 적어도 하나. 항목마다 네 추천과 이유도 적어 줘.',
                    f'「{SUPPLY_POINT}」 지점은 「○○」로 정했어. 이유는 ○○이고, 열어 본 근거 줄은 ○○야. 그래서 달라지는 답은 ○○야. `decisions.csv`의 이 지점 줄에 적고, 내 선택에 맞는 그 공급사의 줄을 `expected.csv` 질문 5에 더해 줘. '
                    '그리고 공급사와 견적을 내가 정한 대로 `classes.csv` · `properties.csv` · `relations.csv`에 함께 더해 줘. 식별자는 ○○로 할게(이유: ○○). 모델에 담지 않을 견적 줄은 ○○이고 `row_rules.csv`에 적어 줘. '
                    '견적의 속성 가운데 필수로 둘 것은 ○○이고, 견적일과 유효기한의 자료형은 ○○야(이유: ○○). 견적출처와 승인출처는 ○○(담을지 · 필수인지)로 할게. 관계 둘의 화살표와 읽는 말은 ○○, 카디널리티는 ○○, 적어도 하나는 ○○야(이유: ○○). '
                    '근거 칸에는 내가 말한 이유를 적고, 꼴은 빈 틀 첫 줄을 따르고, `quantity_rules.py`는 바꾸지 마. 다 쓴 뒤 관계 둘을 「시작 → 읽는 말 → 종료」로 읽어 줘.'),
            cmd='python run.py supply', check=G.ok('스키마 표에 줄을 더하기 전에는 견적표를 읽은 값과 겹친 줄, 칸마다 빈 줄이 보입니다. 더한 뒤에는 견적표의 줄마다 모델에 담았는지가 내가 정한 대로이고, 「견적표를 읽으며 맞춘 값」에서 한두 줄을 원자료와 견줘 맞으면 됩니다. 식별자가 겹쳤다고 멈추면 그 줄을 Codex에게 보여 주고 어느 줄을 담을지 다시 정합니다.'), ai=2),
        G.section('구매팀 질문으로 확인하고 조회 결과 내기', [G.plan(
            '더한 스키마를 검증하고 질문 ⑤를 물어 기대 답과 견준다. 맞으면 구매팀에 건넬 조회 결과를 낸다. 부품마다 쓰는 설비와 공급 조건, 그 근거 줄이 한 표에 나온다.',
            ['공급사와 견적이 모델에 들어갔다', '앞의 질문들은 스키마에 줄을 더한 뒤에도 답이 그대로여야 한다'],
            ['아래 명령으로 검증하자. 걸린 곳이 있으면 카드를 Codex에게 보여 주고 까닭부터 물어보자', '질문 대조에서 질문 ⑤가 「같음」인지 보자. 다르면 물은 값 · 기대 답 · 실제 답을 함께 보여 주며 원인을 물어보자',
             '다른 표기로 적힌 품번 하나와 원자료에 없는 품번 하나로도 질문 ⑤의 기대 답을 먼저 더해 달라고 하자. 다른 표기로 물어도 쓰는 설비와 공급사마다의 조건이 모두 나와야 하니, 공급사마다 한 줄씩 다 적는다',
             '조회 결과에서 공급사 한 줄을 골라 근거 줄을 열어 값이 맞는지 보자. 근거 줄 칸이 비어 있으면 「견적출처」 · 「승인출처」 칸을 속성으로 담지 않은 것이다'])],
            prompt=('결과 화면 「질문별 대조」에서 질문 5의 「같음」이 아닌 줄 하나의 물은 값, `expected.csv`의 기대 답과 근거, 실제 답을 견줘 원인을 설명해 줘. 먼저 파일은 바꾸지 마. 원인을 확인하면 그 파일만 고치도록 요청할게.',
                    '품번 표기 ○○, 원자료에 없는 품번 ○○로 질문 5를 물었을 때의 기대 답을 원자료에서 찾아 근거 줄과 함께 `expected.csv`에 더해 줘. 표기 ○○로 물은 줄은 그 부품을 쓰는 설비 한 줄과, 기준일에 유효한 견적을 낸 공급사마다 한 줄씩 모두 적어 줘. 다른 파일은 바꾸지 마.'),
            cmd='python run.py check', check=G.ok('「구조 검사 통과」가 보이고 「원자료가 내 스키마 표와 어긋나는 곳」 카드가 없으면 됩니다.'), ai=2,
            followup=[('python run.py query', '**확인** 질문 ⑤의 줄이 모두 「같음」이고 앞의 질문들도 그대로 「같음」이면 됩니다.'),
                      ('python run.py purchase', '**확인** 내가 물은 부품마다 쓰는 설비와 공급사별 조건, 근거 줄이 한 표에 나오면 됩니다. 이 표가 구매팀에 건네는 조회 결과입니다.')],
            recovery=[('python run.py supply', '스키마 표(`classes.csv` · `properties.csv` · `relations.csv`)나 `row_rules.csv`를 고쳤으면 모델 파일을 다시 만듭니다.'),
                      ('python run.py check', '**확인** 걸린 곳이 사라졌는지 봅니다.'), ('python run.py query', '**확인** 고친 줄이 「같음」이 됐는지 봅니다.')])]
    last = steps[-1]
    tail = G.paragraph('구매팀 질문 때문에 스키마에 무엇을 더했는지, 견적 두 줄을 왜 그렇게 정했고 그래서 질문 ⑤의 답이 어떻게 나왔는지도 말해 봅니다.')
    return steps[:-1] + app + [dict(last, body=last['body'] + tail)]
