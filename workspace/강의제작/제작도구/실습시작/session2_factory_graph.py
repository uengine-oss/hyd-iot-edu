"""실전반 2회차 그래프 랩의 정의 — 통합반 그래프 랩(build_session2_projects.build_graph)과 같은 생성 길에 얹는 것만 둔다(코딩랩 K-10).

얹는 것: 공장 규모 자료의 사실을 받는 일반 로직 둘(제공 코드 cypher.py에 덧댐), 끝의 구매팀 응용 두 단계(공급사 · 견적을 부품까지 잇는 관계 넣기 → 구매팀 질문을 쿼리로 묻기)와
그 화면 기능 둘(supply · purchase), 빈 틀의 칸 뜻, AI 경계의 한 문장, 공장 규모 자료의 사실에 맞춘 가이드 문장 몇 곳. 통합반 원본은 한 글자도 바꾸지 않고 그 글에 조각을 덧댄다 —
원본의 그 자리가 바뀌면 조용히 지나가지 않고 멈춘다. 제공 모델은 설계 랩 강사 참조(session2_factory_answers.PROVIDED_SUPPLY 갈래)의 출력이다. 강사 참조 답은 이 파일 끝의 함수들이다.
"""
import session2_factory_answers as FA
import session2_requests as R

# 2026-12-01 통합반 그래프 가이드는 대본 07을 부탁 하나에 할 일 하나로 나눈 글(session2_requests.GRAPH)과 그에 맞춘 힌트로 바뀌었다(판정/가이드고침_1201.md).
# 나눈 부탁은 실전반 공장 규모 자료로 시험하지 않았으므로, 실전반 가이드는 그 앞 판(11-30 — v36 · v37-practical과 같은 바이트)의 글을 그대로 쓴다:
# 통합반 글을 빌려 쓰던 부탁(KEPT_ASKS — 유일 제약 · 넣기 전 실험 · 질문 1 쿼리는 12-01 판과 글이 같아 R.GRAPH를 쓴다)과 통합반 단계의 바뀐 문장을 되돌리는 표(graph_guide의 kept).
# 실전반 2회차 랩을 나눈 부탁으로 맞추는 작업이 이 둘을 지운다.
KEPT_ASKS = dict(
    load=(R.ask('`load.cypher`에 설비 노드를 넣는 쿼리랑, 설비–구성 요소, 구성 요소–부품을 잇는 쿼리를 써 줘. 다시 돌려도 늘지 않게 식별자로만 찾아서 없을 때만 만들고, 나머지 값은 처음 만들 때만 넣어 줘. 관계는 양 끝 노드를 레이블이랑 식별자로 찾아서 이어 주는데, 끝 노드가 없으면 새로 만들지 말고 건너뛰어 줘. 구성 요소–부품 관계에는 원자료에 적힌 번호도 같이 넣고, 설치일은 날짜로 넣어 줘. 노드 쿼리를 관계 쿼리보다 먼저 적어 줘.',
                [('식별자로만 찾아서 없을 때만 만들고', '앞 단계 실험에서 본 MERGE가 하는 일입니다'),
                 ('나머지 값은 처음 만들 때만 넣어 줘', '매번 적으면 다시 넣을 때 고친 값을 덮어씁니다'),
                 ('레이블이랑 식별자로 찾아서 이어 주는데', '레이블을 같이 적으면 DB가 바로 찾습니다'),
                 ('끝 노드가 없으면 새로 만들지 말고 건너뛰어 줘', '모자란 관계가 개수에서 바로 드러납니다'),
                 ('원자료에 적힌 번호도 같이 넣고', '설비마다 어떤 번호로 적었는지는 그 관계에 남깁니다'),
                 ('설치일은 날짜로 넣어 줘', '글자로 넣으면 날짜끼리 앞뒤를 견줄 수 없습니다'),
                 ('노드 쿼리를 관계 쿼리보다 먼저 적어 줘', '관계를 이을 때 양 끝 노드가 있어야 합니다')]),),
    parts=(R.ask('1번은 그대로 두고 2번 질문을 더해 줘. 설비 코드를 받아서 구성 요소마다 교체 부품의 사내 품번이랑 품명을 돌려주고, 부품이 없는 구성 요소도 빠지지 않게 「없음」으로.',
                 [('1번은 그대로 두고', '이미 맞은 쿼리까지 바뀌면 어디서 달라졌는지 찾기 어렵습니다'),
                  ('부품이 없는 구성 요소도 빠지지 않게 「없음」으로', '기대 답에 그렇게 적었습니다')]),),
    usage=(R.ask('3번 질문은 먼저 작게 해 보자. 사내 품번 하나를 받아서 그 부품을 쓰는 설비 코드랑 설비 상태를 돌려주는 쿼리만 더해 줘.',
                 [('먼저 작게 해 보자', '한꺼번에 시켰다가 틀리면 어느 조각이 틀렸는지 모릅니다')]),
           R.ask('다른 번호로 물은 줄이 0줄이야. 왜 그런지 쿼리랑 모델 파일로 설명해 줘. 파일은 아직 고치지 마.',
                 [('왜 그런지 쿼리랑 모델 파일로 설명해 줘', '고칠 곳을 근거로 짚어 두면 고친 다음에 그 자리를 볼 수 있습니다'),
                  ('파일은 아직 고치지 마', '까닭을 안 다음에 고칩니다')]),
           R.ask('다른 번호로도 찾게 넓혀 줘. 여러 덩어리로 나누지 말고 부품을 찾는 데서 이어지는 짧은 쿼리 하나로 쓰고, 원자료에 없는 품번이면 「원자료에 없는 품번」이라고 한 줄로 돌려주고.',
                 [('짧은 쿼리 하나로 쓰고', '돌리기 전에 읽을 수 있어야 합니다'),
                  ('「원자료에 없는 품번」이라고 한 줄로 돌려주고', '기대 답에 그 한 줄을 적어 두었습니다')])),
    decide=(R.ask('파일은 고치지 말고, 불용이 된 설비랑 목록에서 빠진 센서를 그래프에 상태로 남길 때랑 지울 때 1번 · 3번 질문 답이 어떻게 달라지는지, 그래프 보는 사람이 뭘 보고 뭘 못 보게 되는지 표 하나로 짧게 견줘 줘. 센서를 남기려면 스키마에 뭘 더 정해야 하는지도, 그리고 네 추천도.',
                  [('1번 · 3번 질문 답이 어떻게 달라지는지', '고를 근거는 답입니다'),
                   ('그래프 보는 사람이 뭘 보고 뭘 못 보게 되는지', '질문에 안 나오는 것도 쓰는 사람에게는 중요할 수 있습니다'),
                   ('표 하나로 짧게 견줘 줘', '나란히 놓여야 한눈에 보입니다'),
                   ('스키마에 뭘 더 정해야 하는지도', '남기는 데 드는 일까지 보고 고릅니다')]),
            R.ask('둘 다 상태로 남길게. 이 설비가 이 부품을 썼다는 기록, 이 센서가 붙어 있었다는 기록이 남아야 나중에 물어볼 수 있어서야. `decisions.csv` 두 줄에 적어 줘. 이유랑 열어 본 수정본 줄은 근거 칸에 같이 적고, 바뀌는 답 칸에는 그래서 답이 어떻게 달라지는지 적어 줘.',
                  [('나중에 물어볼 수 있어서야', '다음 사람이 왜 안 지웠는지를 이 표에서 읽습니다'),
                   ('이유랑 열어 본 수정본 줄은 근거 칸에 같이 적고', '칸마다 무엇을 적을지 말해 줍니다')],
                  note=R.CHOSEN)),
    update=(R.ask('센서 상태를 담을 속성을 `schema_additions.csv`에 더해 줘. 이름은 status, 자료형은 글자, 필수는 아니야. 떼어 낸 센서는 「떼어 냄」으로 적을 거야. 떼어 낸 센서도 지우지 않고 남겨 두려는 거라서야.',
                  [('이름은 status', '설비의 상태와 같은 뜻이라 이름도 같게 둡니다'),
                   ('필수는 아니야', '멀쩡히 붙어 있는 센서는 적을 상태가 없습니다'),
                   ('떼어 낸 센서는 「떼어 냄」으로 적을 거야', '기대 답과 쿼리가 같은 낱말을 써야 맞춰 볼 수 있습니다')],
                  note=R.KEEP_ONLY),
            R.ask('내 선택대로 수정본을 반영한 뒤의 정답으로 `expected.csv` 1번 · 3번 줄을 고쳐 줘. 수정본에 새로 생긴 번호로 묻는 3번 줄 하나를 더하고, 빠진 센서는 상태도 보이게 한 줄 더 넣어 줘. 그 줄에는 그 설비의 센서를 다 적고, 상태가 없는 센서는 「없음」으로. 반영 뒤 종류마다, 관계마다 몇 개여야 하는지도 세어 줘.',
                  [('내 선택대로 수정본을 반영한 뒤의 정답으로', '보전팀의 새 자료에 비춰 옛 답이 틀려졌습니다'),
                   ('수정본에 새로 생긴 번호로 묻는 3번 줄 하나를 더하고', '바뀐 것이 답에 드러나는 줄이 있어야 고쳐졌는지 봅니다'),
                   ('그 줄에는 그 설비의 센서를 다 적고', '쿼리는 센서를 다 돌려주니 하나만 적으면 나머지가 다르다고 나옵니다'),
                   ('몇 개여야 하는지도 세어 줘', '엉뚱한 노드를 건드리면 개수에서 드러납니다')],
                  note='센서를 지우기로 했으면 「빠진 센서는 상태도 보이게」부터 「없음」까지는 빼고 보냅니다.'),
            R.ask('`query.cypher` 1번 질문이 그 센서 상태도 돌려주게 고쳐 줘.',
                  [('그 센서 상태도 돌려주게 고쳐 줘', '기대 답에 상태가 생겼으니 견줄 칸이 있어야 합니다')],
                  note=R.KEEP_ONLY),
            R.ask('`update.cypher`에 수정본을 반영해 줘. 먼저 수정본 열 이름이 모델의 어느 속성인지 표로 보여 주고, 물어볼 게 없으면 멈추지 말고 이어서 `update.cypher`까지 써 줘. 식별자로 노드를 찾아서 수정본에 적힌 칸만 고쳐 줘. 설비 코드 같은 값은 쿼리에 적지 말고 수정본 줄에서 받아 오고, 수로 담을 값은 수로 바꿔 넣고, 새 번호는 이미 있으면 다시 더하지 않게. 관계는 건드리지 마. 불용 설비랑 빠진 센서는 `decisions.csv`에 내가 정한 대로 하고, 빠진 센서 상태는 아까 정한 status에 「떼어 냄」으로 적어 줘. 어떻게 고칠지 애매한 줄이 있으면 쓰기 전에 먼저 물어봐.',
                  [('어느 속성인지 표로 보여 주고', '짝이 어긋나면 개수는 맞는데 값이 엉뚱한 자리에 들어갑니다'),
                   ('물어볼 게 없으면 멈추지 말고 이어서', '표만 보이고 멈출 수 있습니다'),
                   ('수정본에 적힌 칸만 고쳐 줘', '다른 속성까지 건드리면 따로 고쳐 둔 값이 덮입니다'),
                   ('값은 쿼리에 적지 말고 수정본 줄에서 받아 오고', '값을 적어 두면 다음 수정본의 다른 설비를 놓칩니다'),
                   ('수로 담을 값은 수로 바꿔 넣고', '글자로 들어가면 크기를 견줄 수 없습니다'),
                   ('새 번호는 이미 있으면 다시 더하지 않게', '두 번 돌려도 결과가 같아야 합니다'),
                   ('관계는 건드리지 마', '이번 수정본에는 관계가 바뀐 줄이 없습니다'),
                   ('애매한 줄이 있으면 쓰기 전에 먼저 물어봐', '그래프에 든 값을 바꾸는 일이라 한 번 더 짚습니다')],
                  note='센서를 지우기로 했으면 「빠진 센서 상태는」으로 시작하는 구절은 빼고 보냅니다.')),
)

TITLE = '설계한 온톨로지를 그래프 DB에 구현하고 검증하기'
LATER = ('공급사-견적', '견적-부품')      # 구매팀 질문 단계에서 학생의 쿼리로 넣는 관계(두 클래스의 짝 — 관계 이름은 스키마의 links에서 읽는다)
QUESTION = '이 부품을 기준일에 어느 공급사에서 어떤 조건(승인 상태 · 단가 · 불량률 · 납기)으로 살 수 있는가? 다른 표기나 원자료에 없는 품번으로 물으면 어떻게 구별되는가?'


def replaced(text, pairs, what):
    for old, new in pairs:
        if text.count(old) != 1:
            raise ValueError(f'{what}의 그 자리가 바뀌었습니다({text.count(old)}번 나옴) — 실전반 덧댐을 다시 봅니다: ' + old[:70])
        text = text.replace(old, new)
    return text


# ───────────── 제공 코드(app/utils/cypher.py) — 통합반 판(session2_graph_project.cypher_source(integrated=True))의 새 구조 글에 덧댄다 ─────────────
CYPHER_PATCHES = [
    # 뒤 단계에서 내 쿼리로 넣는 관계는, 그 쿼리를 쓰기 전에는 지금 쓰는 모델에서 뺀다(개수 견줌 · 수정본 견줌이 아직 넣지 않은 관계를 어긋남으로 세지 않게)
    ("    return path, json.loads(path.read_text(encoding='utf-8-sig'))\n",
     "    graph = json.loads(path.read_text(encoding='utf-8-sig'))\n"
     "    wait = waiting(path)\n"
     "    if wait:      # 뒤 단계에서 내 쿼리로 넣는 관계 — 그 쿼리를 쓰기 전에는 지금 쓰는 모델에서 뺀다\n"
     "        graph = dict(graph, rels=[r for r in graph['rels'] if r['type'] not in wait])\n"
     "    return path, graph\n"),
    # 원자료 표의 줄을 그대로 넘길 때, 모델이 담지 않은 줄(설계에서 빼기로 한 줄)은 넘기지 않는다
    ("        table = raw_rows(name)\n",
     "        table = kept_rows(label, name, nodes.get(label, []))[0]\n"),
]
CYPHER_MORE = '''

LATER = %r      # 구매팀 질문 단계에서 내 쿼리로 넣는 관계(두 클래스의 짝 — 관계 이름은 스키마의 links에서 읽는다)


def later_names(path=None):
    """LATER의 관계 이름들(지금 쓰는 모델의 스키마에서). 공급사 · 견적을 담지 않은 모델이면 빈 목록."""
    if path is None:
        mine = HERE / 'app/features/model/graph.json'
        path = mine if mine.is_file() else HERE / 'data/model/graph.json'
    links = json.loads(path.with_name('schema.json').read_text(encoding='utf-8-sig')).get('links') or {}
    return [links[x] for x in LATER if x in links]


def waiting(path=None):
    """LATER 가운데 app/features/load.cypher에 아직 `// 넣을 것:` 쿼리가 없는 관계 이름들."""
    plan = HERE / 'app/features/load.cypher'
    lines = plan.read_text(encoding='utf-8-sig', errors='replace').splitlines() if plan.is_file() else []
    written = {m.group(1) for m in (TARGET.match(x) for x in lines) if m}
    return [n for n in later_names(path) if n not in written]


def kept_rows(label, name, nodes=None):
    """원자료 표의 줄 가운데 지금 쓰는 모델이 담은 줄만 — 스키마의 식별자 틀로 지은 식별자가 모델의 그 종류에 있는 줄. 돌려주는 것: (넘길 줄, 모델에 없어 넘기지 않은 줄의 편집기 줄 번호).
    모델을 설계할 때 담지 않기로 한 원자료 줄을 적재 쿼리가 다시 넣지 않게 한다. 식별자 틀이 스키마에 없으면 줄을 모두 넘긴다."""
    path, graph = model_graph()
    table = raw_rows(name)
    if nodes is None:
        nodes = [n['props'] for n in graph['nodes'] if n['labels'][0] == label]
    template = (json.loads(read(path.with_name('schema.json'))).get('identity') or {}).get(label)
    if not template:
        return table, []
    have = {n.get('id') for n in nodes}
    made = [re.sub(r'\\{([^}]*)\\}', lambda m: row.get(m.group(1), ''), template) for row in table]
    return [row for row, i in zip(table, made) if i in have], [n for n, i in enumerate(made, 2) if i not in have]
''' % (list(LATER),)


def cypher_source(base):
    return replaced(base, CYPHER_PATCHES, '그래프 랩 제공 코드(cypher.py)') + CYPHER_MORE


# ───────────── 화면 기능(app/utils/actions.py) — 통합반 판(session2_graph_project.actions_source) 뒤에 붙는다 ─────────────
ACTION_PATCHES = [("STUDENT = ['Asset', '설비-구성 요소', '구성 요소-부품']", "STUDENT = ['Asset', '설비-구성 요소', '구성 요소-부품', *C.LATER]")]
ACTION_MORE = '''

def later_note():
    """아직 넣지 않은 뒤 단계 몫의 관계를 사실로 알린다."""
    wait = db(C.waiting)
    if not wait:
        return []
    path, kept = C.model_graph()
    whole = json.loads(path.read_text(encoding='utf-8-sig'))['rels']      # 모델 파일에 적힌 관계 전부(지금 쓰는 모델은 여기서 아직 넣지 않은 관계를 뺀 것)
    each = ' · '.join(f"{n} {sum(1 for r in whole if r['type'] == n)}개" for n in wait)
    return [R.note(f'모델 파일({R.rel(path)})에는 관계가 {len(whole)}개 적혀 있습니다. 그 가운데 공급사와 견적, 견적과 부품을 잇는 관계 {len(whole) - len(kept["rels"])}개({each})는 구매팀 질문 단계에서 내 쿼리로 넣습니다. '
                   f'그때까지 화면의 관계 수와 개수 견줌은 이 둘을 뺀 {len(kept["rels"])}개로 셉니다.')]


def raw_note():
    """원자료 표의 줄 가운데 지금 쓰는 모델이 담지 않아 내 쿼리로 넘기지 않은 줄."""
    out = []
    for label, name in RAW.items():
        rows, skipped = db(C.kept_rows, label, name)
        if skipped:
            out.append(R.note(f'data/{name}의 {len(rows) + len(skipped)}줄 가운데 지금 쓰는 모델이 담은 {len(rows)}줄만 {label} 쿼리로 넘겼습니다. 모델에 없어 넘기지 않은 줄: '
                              + ' · '.join(f'data/{name}:{n}' for n in skipped) + ' — 모델을 설계할 때 담지 않기로 한 줄입니다.'))
    return out


def supply(previous):
    """구매팀 질문 단계의 넣기 — 내 적재 쿼리 가운데 공급사와 견적, 견적과 부품을 잇는 관계 쿼리만 실행한다(앞에서 넣은 것과 수정본으로 고친 것은 건드리지 않는다).
    모델 파일의 그 관계 수와 랩 DB를 견주고, 같은 쿼리를 한 번 더 실행해 늘지 않는지 본다."""
    names = db(C.later_names)
    if not names:
        raise R.Stop('지금 쓰는 모델에 공급사 · 견적을 잇는 관계가 없습니다 — 공급 조건을 담지 않은 모델입니다.')
    path = HERE / 'app/features/load.cypher'
    plan = [x for x in db(C.load_plan, path, None, RAW) if x[1] in names]
    missing = [n for n in names if n not in {x[1] for x in plan}]
    if missing:
        raise R.Blank('app/features/load.cypher에 「// 넣을 것: ' + '」 · 「// 넣을 것: '.join(missing) + '」 쿼리가 아직 없습니다.')

    def run():
        out = []
        for line, target, s, rows, _ in plan:
            try:
                out.append((R.rel(path) + f':{line}', target, len(rows), changed(C.cypher([(s, {'rows': rows})])[0].get('stats', {}))))
            except C.LabDbOff as e:
                raise R.Stop(str(e))
            except RuntimeError as e:
                raise R.Stop(f'{R.rel(path)}:{line}: 실행 실패 — {e}')
        return out

    done = run()
    first = db(C.counts)
    run()
    second = db(C.counts)
    _, model = graph_counts()
    rows = [('관계 ' + n, model.get('관계 ' + n, 0), second.get('관계 ' + n, 0)) for n in names]
    differ = [k for k, v, h in rows if v != h]
    grew = [k for k, _, _ in rows if second.get(k, 0) != first.get(k, 0)]
    inside = db(C.export_graph)
    turned = [c for c in relation_cards(C.model_graph()[1], inside) if c['title'] in names]      # 개수가 같아도 화살표가 거꾸로 들어갔으면 이어진 것이 아니다
    label = {n['props'].get('id'): n['labels'][0] for n in inside['nodes']}
    starts = sorted({r['a'] for r in inside['rels'] if r['type'] in names} - {r['b'] for r in inside['rels'] if r['type'] in names}, key=str)
    return [R.verdict('bad', f'모델 파일과 랩 DB의 개수가 다른 관계 {len(differ)}개', ' · '.join(differ) + ' — 아래 막대에서 어느 쪽이 모자라는지 봅니다.') if differ else
            R.verdict('bad', '개수는 같지만 모델 파일과 다르게 이어진 관계가 있습니다 — ' + ' · '.join(c['title'] for c in turned), '아래 카드에서 화살표가 어느 쪽으로 들어갔는지 보고, 내 관계 쿼리의 시작과 종료가 스키마와 같은지 봅니다.') if turned else
            R.verdict('bad', '같은 쿼리를 한 번 더 실행하니 관계가 늘었습니다 — ' + ' · '.join(grew), '이미 있는 관계를 찾지 못해 새로 만든 것입니다. 쿼리가 관계를 무엇으로 알아보는지 봅니다.') if grew else
            R.verdict('ok', '공급사 → 견적 → 부품이 이어졌습니다 — ' + ' · '.join(f'{k} {h}개' for k, _, h in rows), '모델 파일의 수와 같고, 같은 쿼리를 한 번 더 실행해도 늘지 않았습니다.'),
            R.bars('모델 파일 ↔ 랩 DB — 이번에 넣은 관계', ('모델 파일', '랩 DB'), rows)] + (
            [R.cards('모델 파일과 다르게 이어진 관계', turned, wide=True, note=TURNED_NOTE.replace('python run.py reset으로 넣은 것을 비우고 다시 넣습니다.', '거꾸로 들어간 관계는 그대로 남으므로 python run.py reset으로 넣은 직후로 되돌린 뒤, 수정본 반영(python run.py update)과 이 명령을 다시 실행합니다.'))] if turned else []) + (
            [R.around_figure(f'랩 DB에서 {label.get(starts[0], "")} 「{starts[0]}」에서 두 걸음', inside, starts[0],
                             note='이번에 넣은 관계를 따라간 모습입니다. 화살표가 내가 읽은 문장(시작 → 읽는 말 → 종료)과 같은 쪽을 가리키는지 봅니다.')] if starts else []) + (
            [R.cards('모델보다 적게 들어간 관계', [dict(title=k, badge=f'모델 {v}개 → 랩 DB {h}개', state='bad', icon='warn') for k, v, h in rows if h < v],
                     note='관계는 양 끝 노드를 찾았을 때만 만들어집니다. 끝 노드를 찾지 못한 줄은 오류 없이 빠집니다. 쿼리가 양 끝을 무엇으로 찾는지 봅니다.')] if any(h < v for _, v, h in rows) else []) + seek_cards() + [
            R.folded(R.table('이번에 실행한 내 쿼리마다 넘긴 행과 바뀐 것', ['쿼리', '넣을 것', '넘긴 행', '바뀐 것'], done))] + browser()


def q4(previous):
    """구매팀 질문 — 내 질문 4 쿼리의 답을 기대 답과 견주고, 같은 값으로 내 질문 3 쿼리(쓰는 설비)를 물은 결과를 함께 보인다. 이 화면이 구매팀에 건네는 조회 결과다."""
    out = ask_question(4)
    link = browser()
    core = out[:len(out) - len(link)]
    path = HERE / 'app/features/query.cypher'
    qs = db(C.questions, path)
    asked = list(dict.fromkeys(r['물을_값'] for r in expected_rows(['질문', '물을_값', '볼_열', '기대_답'], ['질문', '물을_값', '볼_열']) if r['질문'] == '4'))
    if '3' in qs:
        names = sorted(set(C.PARAM.findall(qs['3'][1])))
        for value in asked:
            (_, _, cols, data), = db(C.query, path, '3', {names[0]: value} if names else {})
            core.append(R.table(f'같은 값 「{value}」으로 내 질문 3 쿼리에 물은 결과 — 이 부품을 쓰는 설비', cols, [[shown(v) for v in row] for row in data]))
    return core + link


def with_notes(fn, *notes):
    def run(previous):
        return fn(previous) + [b for note in notes for b in note()]
    return run


COMMANDS['supply'] = ('구매팀 질문: 공급사 · 견적 관계 넣기', supply)
COMMANDS['purchase'] = ('구매팀 질문: 공급 조건', q4)
ASKED.append('4')      # 구매팀 질문 — 기대 답 표의 질문 칸과 쿼리 파일의 「// 질문 4」
for _name, _notes in (('sources', [later_note]), ('db', [later_note]), ('status', [later_note]), ('load', [later_note, raw_note]), ('reset', [later_note])):
    COMMANDS[_name] = (COMMANDS[_name][0], with_notes(COMMANDS[_name][1], *_notes))
'''


def actions_source(base):
    return replaced(base, ACTION_PATCHES, '그래프 랩 화면 코드(actions.py)') + ACTION_MORE


# ───────────── 빈 틀 · 경계 ─────────────
def graph_lab():
    """실전반 그래프 랩 정의 — 통합반(build_labs.graph_integrated)과 같은 빈 틀 · 같은 결정 지점 둘에 질문 4의 칸 뜻과 적재 쿼리 머리의 두 문장을 더한다."""
    import build_labs as B
    import data_session2 as D
    import lab_frame as F
    import session2_answers as A
    D.require('실전반')
    blanks = dict(A.BLANKS_INTEGRATED)
    blanks['결과/load.cypher'] = replaced(blanks['결과/load.cypher'], [
        ('구성 요소와 부품을 잇는 관계(관계 이름과 시작 · 종료는 입력/schema.json에 있습니다).',
         '구성 요소와 부품을 잇는 관계(관계 이름과 시작 · 종료는 입력/schema.json에 있습니다). 구매팀 질문 단계에서 공급사와 견적을 잇는 관계, 견적과 부품을 잇는 관계 둘을 더 씁니다.'),
        ('(열 이름과 값이 모두 글자)', '(열 이름과 값이 모두 글자, 모델이 담지 않은 줄은 넘어오지 않음)')], '적재 쿼리 빈 틀의 머리')
    explain = replaced(A.GRAPH_EXPECT_EXPLAIN['통합반'], [('(질문 1 · 2는 설비 코드, 질문 3은 품번이나 표기)', '(질문 1 · 2는 설비 코드, 질문 3 · 4는 품번이나 표기)')], '그래프 랩 기대 답 틀의 칸 뜻')
    return dict(title=TITLE, course='실전반', kind='graph_integrated', change=True, steps=[],
                files={'결과/정한_것.csv': B.decision_template(B.GRAPH_POINTS['통합반']), '결과/기대_답.csv': F.blank_csv(A.GRAPH_EXPECT_COLUMNS, explain), **blanks})


def graph_rule(base):
    """실전반 그래프 랩의 랩별 경계 — 통합반 경계(build_session2_projects.GRAPH_RULE)의 적재 쿼리 문장에 구매팀 질문 단계의 두 쿼리를 더한다."""
    return replaced(base, [('- `app/features/load.cypher`에는 그 파일 첫머리에 적힌 쿼리 셋만 쓴다.',
                            '- `app/features/load.cypher`에는 그 파일 첫머리에 적힌 쿼리만 쓴다(처음에는 셋이고, 공급사와 견적 · 견적과 부품을 잇는 관계 쿼리 둘은 학생이 구매팀 질문 단계에서 요청했을 때 더한다).')],
                    '통합반 그래프 랩의 랩별 경계')


PURPOSE_TAIL = ' 끝에서는 같은 그래프에서 공급사와 견적을 부품까지 이어, 구매팀이 묻는 부품의 공급 조건을 쿼리로 조회합니다.'


def purpose():
    import session2_project_guides as G
    return replaced(G.GRAPH_PURPOSE, [(' 결과는 사람마다 조금씩 달라도 되고,', PURPOSE_TAIL + ' 결과는 사람마다 조금씩 달라도 되고,')], '그래프 랩 가이드의 목적 문장')


def graph_guide(model):
    """실전반 그래프 랩 가이드 단계 — 통합반 단계(session2_project_guides.graph)를 그대로 받아 공장 규모 자료의 사실만 바꾸고, 끝의 저장 · 검사 앞에 구매팀 응용 두 단계를 둔다.
    부탁 글은 통합반 11-30 판과 같고(KEPT_ASKS), 04단계(기대 답)만 실전반 글을 쓴다 — 통합반 글은 「설비 전체」에 붙은 센서를 답에 넣을지 정하지 않고, 물을 설비를 이미 골라 두었다.
    통합반 단계에서 12-01에 바뀐 문장은 먼저 11-30 판으로 되돌린다(kept — 이 파일 머리의 KEPT_ASKS와 같은 까닭).
    model = 제공 모델의 인스턴스 데이터(화면에 나올 수를 원자료 줄 수와 함께 적는다)."""
    import build_labs as B
    import lab_frame as F
    import session2_project_guides as G
    steps = G.graph(dict(KEPT_ASKS, expect=(
        R.ask('세 역량 질문의 기대 답 후보를 원자료와 제공 모델에서 찾아 근거 줄(파일:줄)과 함께 표로 보여 줘. ' + G.GRAPH_QUESTIONS + ' 질문 1은 설비 ○○로, 질문 2는 설비 ○○로 물어 줘. 꼴은 `expected.csv` 빈 틀의 첫 줄을 따르고, 볼_열은 component · tag · quantity · limit · part · asset · status · note 가운데 그 줄에 맞는 이름으로 붙여 줘. '
              '질문 1은 같은 설비로 볼_열이 component+tag, tag+quantity, tag+limit인 줄을 하나씩 두고(기대 답은 결과 줄마다 「값=값」), 한계가 없는 센서는 「없음」으로 적어 줘. 질문 2의 부품은 사내 품번으로 적고, 교체 부품이 없는 구성 요소는 빠지지 않게 품번 칸을 「없음」으로 적어 줘. '
              '원자료에 없는 품번으로 물은 줄은 볼_열을 note로, 기대 답을 「원자료에 없는 품번」으로 적어 줘. 질문 3은 수정본에서 상태가 바뀌는 설비가 쓰는 부품과 그 부품의 다른 표기로 묻고, 수정본을 반영하기 전의 답으로 해 줘. 파일은 바꾸지 마.', note=R.FULL['note']),
        R.ask('방금 표에서 내가 근거 줄을 열어 본 ○○ 줄은 맞았어. 표의 줄을 `expected.csv`에 적어 줘. 다른 파일은 바꾸지 마.'))))
    li = lambda text: f'<li>{F.inline(text)}</li>'
    left, right = ('쓰지 않기로 한 설비와 목록에서 빠진 센서', '불용 설비와 목록에서 빠진 센서')
    kept = {   # 통합반 12-01 문장 → 실전반이 쓰는 11-30 문장
        3: [(li('정답은 질문마다 하나씩 나눠 찾자. 질문마다 받을 표의 모양이 다르다')
             + li('질문 ①의 정답은 Codex에게 센서마다 한 줄인 표로 보여 달라고 하자. 줄 맨 앞에 센서를 TS1 같은 태그로 적고, 그 옆에 그 센서가 붙은 구성 요소 · 재는 물리량 · 한계를 나란히 둔다. 한계가 없는 센서는 「없음」으로 둔다')
             + li('쿼리가 돌려줄 값과 같은 꼴이어야 견줄 수 있다. 구성 요소는 원자료에 적힌 이름과 모델에 적힌 이름 가운데 어느 쪽으로, 부품은 어느 번호로 적어 달라고 할까? 다른 번호로 적힌 부품은 어디서 사내 품번을 찾을까?')
             + li('질문 ③은 사내 품번으로 물은 줄과 다른 표기로 물은 줄, 원자료에 없는 품번으로 물은 줄을 함께 두자. 다른 표기로 적힌 줄의 설비도 빠뜨리지 않는다')
             + li('세 질문 모두 수정본을 반영하기 전의 답으로 정한다'),
             li('질문 ①은 값만 모아 두면 짝이 틀려도 맞아 보인다. 구성 요소와 센서, 센서와 물리량, 센서와 한계를 줄마다 짝지어 적어 달라고 하자. 한계가 없는 센서는 「없음」으로 둔다')
             + li('쿼리가 돌려줄 값과 같은 꼴이어야 견줄 수 있다. 구성 요소는 원자료에 적힌 이름과 모델에 적힌 이름 가운데 어느 쪽으로, 부품은 어느 번호로 적어 달라고 할까?')
             + li('질문 ③은 사내 품번으로 물은 줄과 다른 표기로 물은 줄, 원자료에 없는 품번으로 물은 줄을 함께 두자. 다른 표기로 적힌 줄의 설비도 빠뜨리지 않는다. 수정본을 반영하기 전의 답으로 정한다')),
            (li('`expected.csv`에 적는 줄은 Codex에게 받은 표와 모양이 다르다. 맨 위 설명의 꼴을 따르게 하자. 질문 칸에는 번호만 숫자로 적고, 볼_열 칸에는 쿼리 결과에서 견줄 열의 이름을 적는다')
             + li('두 열을 짝지어 맞춰 볼 줄은 볼_열에 두 이름을 「+」로 잇고, 기대 답 칸에는 「오일 쿨러=TS1 · 오일 쿨러=TS2」처럼 결과 줄마다 짝을 하나씩 다 적게 한다. 센서마다 한 줄이던 표를 무엇과 무엇을 짝지은 줄들로 나눌까? 다음 명령이 글자 그대로 맞춰 본다'), ''),
            (F.inline(' 「질문 칸이 번호가 아닌 기대 답 줄」이나 「볼_열과 꼴이 맞지 않는 기대 답 줄」 카드가 나오면 그 카드의 글을 Codex에게 그대로 보여 주고 고쳐 달라고 합니다.'), '')],
        6: [(li('어느 열을 어느 속성에 넣을지는 어디에 적힌 짝을 따를까? 쿼리 위 「넣을 것」 줄에는 무엇을 적을까? `python run.py load`는 거기 적힌 종류 · 관계 이름을 보고, 그 이름의 줄만 골라 그 쿼리에 넘겨준다'), '')],
        7: [(F.inline(' 「기대 답의 볼_열이 쿼리 결과에 없습니다」 카드가 나오면 값이 아니라 열 이름이 다른 것이니, 그 카드의 글을 Codex에게 그대로 보여 줍니다.'), '')],
        8: [(li('질문 ①은 그대로 두고 질문 ②만 더해 달라고 하자. 교체 부품이 없는 구성 요소는 04단계에서 정한 대로 나오게 하고, 열 이름은 질문 ①처럼 짓게 한다'),
             li('질문 ①은 그대로 두고 질문 ②만 더해 달라고 하자. 교체 부품이 없는 구성 요소는 04단계에서 정한 대로 나오게 한다'))],
        9: [(li('먼저 사내 품번으로 부품을 찾아, 그 부품을 쓰는 설비와 설비의 상태를 돌려주는 짧은 쿼리만 써 달라고 하자. 열 이름은 질문 ①처럼 짓게 한다'),
             li('먼저 사내 품번으로 부품을 찾아, 그 부품을 쓰는 설비와 설비의 상태를 돌려주는 짧은 쿼리만 써 달라고 하자')),
            (li('바로 고쳐 달라고 하지 말고, 그 줄이 왜 그렇게 나왔는지 쿼리와 모델 파일로 설명해 달라고 하자. 다른 표기가 모델 파일의 어디에 들어 있는지 그 줄도 보여 달라고 한다'),
             li('바로 고쳐 달라고 하지 말고, 그 줄이 왜 그렇게 나왔는지 쿼리와 모델 파일로 설명해 달라고 하자')),
            (li('다른 표기로도 찾게 넓히자. 찾는 자리는 방금 본 그 한 곳으로 정해 주고, 원자료에 없는 품번은 04단계에서 정한 대로 나오게 하자. 읽을 수 있게 짧은 쿼리 하나로 받는다'),
             li('다른 표기로도 찾게 넓히고, 원자료에 없는 품번은 04단계에서 정한 대로 나오게 하자. 읽을 수 있게 짧은 쿼리 하나로 받자')),
            (F.inline('처음 실행에서는 다른 표기로 물은 줄과 원자료에 없는 품번 줄이 0줄이라 「같음」이 아니고, 고쳐서 다시 실행하면 모든 줄이 기대 답과 같으면 됩니다.'),
             F.inline('처음 실행에서는 다른 표기로 물은 줄이 「같음」이 아니고 원자료에 없는 품번 줄은 「견줄 수 없음」으로 나오며, 고쳐서 다시 실행하면 모든 줄이 기대 답과 같으면 됩니다.'))],
        10: [(li('설비 하나는 더 이상 쓰지 않기로 했고, 센서 하나는 담당 목록에서 빠졌다'), li('설비 하나는 불용이 됐고, 센서 하나는 담당 목록에서 빠졌다')),
             (li(left + '를 상태로 남길 때와 지울 때, 질문 ① · ③의 답이 어떻게 달라질까? 이 그래프를 보는 사람은 무엇을 보고 무엇을 못 보게 될까?')
              + li('센서에는 상태를 적을 속성이 스키마에 없다. 남기려면 무엇을 더 정해야 할까?') + li('이것들을 표 하나로 견줘 달라고 하자. 줄과 칸을 무엇으로 할지 정해 준다'),
              li(right + '를 상태로 남길 때와 지울 때, 질문 ① · ③의 답이 어떻게 달라질까? 이 그래프를 보는 사람은 무엇을 보고 무엇을 못 보게 될까? 표로 견줘 달라고 하자')
              + li('센서에는 상태를 적을 속성이 스키마에 없다. 남기려면 무엇을 더 정해야 하는지도 물어보자')),
             (li('근거의 줄은 파일:줄 꼴로 적게 하자. 결정 표를 읽는 명령이 그 꼴을 찾는다'), '')],
        11: [(li(left + '를 어떻게 할지 골랐다'), li(right + '를 어떻게 할지 골랐다')),
             (li('이 단계는 파일 넷을 고친다. 부탁은 할 일 하나씩 보내자'), li('이 단계는 파일 넷을 하나씩 고친다. 부탁도 하나씩 보내자')),
             (li('기대 답을 반영한 뒤의 답으로 고쳐 달라고 하자. 질문마다 나눠 부탁하고, 새로 등록된 표기로 물은 줄과 떼어 낸 센서의 상태가 보이는 줄도 두어 내 선택이 답에 보이게 하자')
              + li('상태가 보이는 줄의 볼_열 이름은 내가 정해 주자. 질문 ① 쿼리가 같은 이름으로 열을 돌려줘야 맞춰 본다'),
              li('기대 답을 반영한 뒤의 답으로 고쳐 달라고 하자. 새로 등록된 표기로 물은 줄과, 떼어 낸 센서의 상태가 보이는 줄도 두어 내 선택이 답에 보이게 하고, 반영한 뒤 종류마다 몇 개여야 하는지도 세어 달라고 하자')),
             (li('쿼리를 받기 전에, 수정본에서 노드를 찾는 열과 고칠 열이 모델의 어느 속성인지 표로 먼저 받자. 짝이 맞는지 본 다음에 쿼리를 부탁한다')
              + li('쿼리는 식별자로 노드를 찾아 수정본에 적힌 칸만 고치게 한다. 설비 코드 같은 값은 쿼리에 적을까, 수정본 줄의 칸으로 받을까? 쿼리 위 「반영할 것」 줄에는 무엇을 적을까?'),
              li('수정본의 열 이름이 모델의 어느 속성인지 표로 먼저 받자. 쿼리는 식별자로 노드를 찾아 수정본에 적힌 칸만 고치게 한다. 설비 코드 같은 값은 쿼리에 적을까, 수정본 줄의 칸으로 받을까?')),
             (li('반영한 뒤 개수가 내 선택대로인지 보고, 모델을 한 번 더 넣어도 고친 값이 그대로인지 보자'), li('반영한 뒤 개수를 다시 세고, 모델을 한 번 더 넣어도 고친 값이 그대로인지 보자')),
             (F.inline('「자세히 보기」를 펼치면 나오는 「지금 개수」가 내 선택대로인지도 봅니다(둘 다 남겼으면 넣은 직후와 같은 개수). '),
              F.inline('「자세히 보기」를 펼치면 나오는 「지금 개수」가 Codex가 센 수와 같은지도 봅니다. 짝 표만 보이고 쿼리를 쓰지 않았으면 `update.cypher`까지 이어서 써 달라고 합니다. '))],
        12: [(left + '를 왜 그렇게 처리했고', right + '를 왜 그렇게 처리했고')],
    }
    for i, pairs in kept.items():
        for new, old in pairs:
            if steps[i]['body'].count(new) != 1:
                raise ValueError(f'통합반 그래프 가이드 {i + 1:02d}단계의 12-01 문장이 바뀌었습니다 — 실전반 되돌림을 다시 봅니다: ' + new[:60])
            steps[i]['body'] = steps[i]['body'].replace(new, old)
    steps[10]['name'] = replaced(steps[10]['name'], [(left.replace('와 목록에서 빠진 센서', ''), right.replace('와 목록에서 빠진 센서', ''))], '그래프 가이드 11단계 이름')
    count = lambda label: sum(1 for n in model['nodes'] if n['labels'] == [label])
    raw = lambda name: len(B.numbered(name))
    swaps = {
        2: [(li('`data/model/`에 바로 쓸 모델이 있다. `schema.json`은 스키마(클래스와 관계), `graph.json`은 인스턴스 데이터다'),
             li('`data/model/`에 바로 쓸 모델이 있다. `schema.json`은 스키마(클래스와 관계), `graph.json`은 인스턴스 데이터다')
             + li('모델에는 공급사와 견적도 들어 있다. 이 둘은 구매팀의 질문을 다루는 13단계부터 쓴다')),
            ('원자료의 구성 요소는 41행인데 모델에는 40개인 까닭을 말할 수 있으면 됩니다.',
             f'원자료의 설비는 {raw("설비_대장.csv")}행인데 모델에는 {count("Asset")}개이고, 구성 요소는 {raw("구성요소_목록.csv")}행인데 {count("Component")}개, 센서는 {raw("센서_목록.csv")}행인데 {count("Sensor")}개인 까닭을 말할 수 있으면 됩니다.')],
        3: [(li('교체 부품이 없는 구성 요소는 질문 ② 답에서 뺄지, 「없음」으로 남길지도 지금 정해 두자'),
             li('교체 부품이 없는 구성 요소는 질문 ② 답에서 뺄지, 「없음」으로 남길지도 지금 정해 두자')
             + li('센서 표에는 붙은곳이 구성 요소가 아니라 「설비 전체」인 줄이 있다. 질문 ①은 구성 요소마다 붙은 센서를 묻는다. 이 줄을 답에 넣을지 뺄지도 지금 정해 두자'))],
        6: [('설비 쿼리에는 원자료 표 `data/equipment.csv`의 줄이 적힌 그대로 넘어온다. 나머지 종류와 관계는 미리 만들어 둔 코드가 모델 파일에서 넣는다',
             '설비 쿼리에는 원자료 표 `data/equipment.csv`의 줄이 적힌 그대로 넘어온다(모델이 담지 않은 줄은 넘어오지 않는다). 나머지 종류와 관계는 미리 만들어 둔 코드가 모델 파일에서 넣는다. '
             '공급사와 견적도 그때 들어가고, 그 둘을 부품까지 잇는 관계 둘만 13단계에서 내가 넣는다')],
        12: [('결과 화면 「랩 DB」 막대가 0이 아니고 12단계 뒤의 개수 그대로면 됩니다.', '결과 화면 「랩 DB」 막대가 0이 아니고 13단계 뒤의 개수 그대로면 됩니다.'),
             ('DB가 막아 주지 않아 내가 확인한 것은 무엇이었는지 말해 봅니다.',
              'DB가 막아 주지 않아 내가 확인한 것은 무엇이었는지 말해 봅니다. 구매팀 질문 때문에 그래프에 무엇을 더 이었고, 기준일을 쿼리의 어디에서 어떻게 걸렀는지도 말해 봅니다.')],
    }
    for i, pairs in swaps.items():
        body = steps[i]['body']
        for old, new in pairs:
            for a, b in ((old, new), (F.inline(old), F.inline(new))):
                if body.count(a) == 1:
                    body = body.replace(a, b)
                    break
            else:
                raise ValueError(f'통합반 그래프 가이드 {i + 1:02d}단계의 문장이 바뀌었습니다 — 실전반 덧댐을 다시 봅니다: ' + old[:50])
        steps[i]['body'] = body
    app = [
        G.section('구매팀 질문에 답할 관계 넣기: 공급사 · 견적 · 부품', [G.plan(
            '같은 그래프를 구매팀의 질문에 써 본다. 구매팀은 부품을 어느 공급사에서 어떤 조건으로 살 수 있는지를 묻는데, 랩 DB의 공급사와 견적은 아직 부품과 이어져 있지 않다. 그래서 그 둘을 부품까지 잇는 관계부터 넣는다.',
            ['보전팀의 세 질문에 답하는 그래프가 랩 DB에 있다', '공급사와 견적 노드는 07단계에서 함께 들어갔다. 공급사와 견적을 잇는 관계, 견적과 부품을 잇는 관계 둘은 아직 넣지 않았다',
             ('구매팀이 묻는 **역량 질문** ④', [QUESTION])],
            ['두 관계의 이름과 화살표가 어느 쪽을 가리키는지 `schema.json`에서 찾아 달라고 하자. 「시작 → 읽는 말 → 종료」로 읽어 말이 되는지 본다',
             '07단계에서 쓴 관계 쿼리를 떠올려 보자. 양 끝 노드는 무엇으로 찾고, 다시 넣어도 늘지 않으려면 무엇으로 이을까?',
             '`load.cypher`에 두 쿼리만 더해 달라고 하자. 앞의 쿼리 셋은 그대로 둔다', '아래 명령으로 넣자. 같은 쿼리를 한 번 더 실행해도 늘지 않는지까지 화면이 보여 준다'])],
            prompt='`load.cypher`에 쿼리 둘을 더해 줘. `data/model/schema.json`에서 공급사와 견적을 잇는 관계, 견적과 부품을 잇는 관계의 이름과 시작 · 종료를 찾아, 양 끝 노드를 레이블과 식별자로 찾아 MERGE로 이어 줘. '
                   '행은 $rows로 받고, 쿼리마다 바로 위에 `// 넣을 것: <관계 이름>`을 적어 줘. 앞의 쿼리 셋과 다른 파일은 바꾸지 마. 쓴 뒤 두 관계를 「시작 → 읽는 말 → 종료」로 읽어 줘.',
            cmd='python run.py supply', check=G.ok('맨 위에 「공급사 → 견적 → 부품이 이어졌습니다」가 나오고, 그림의 화살표가 내가 읽은 문장과 같은 쪽을 가리키면 됩니다. '
                                                 '개수가 모델과 다르거나, 화살표가 모델과 다르게 들어갔거나, 한 번 더 실행해 늘었다고 나오면 그 카드를 Codex에게 보여 주고 까닭부터 묻습니다.'), ai=1),
        G.section('구매팀 질문을 쿼리로 묻기: 기준일의 공급 조건', [G.plan(
            '질문 ④를 쿼리로 묻는다. 앞의 질문들과 같은 차례로, 기대 답을 먼저 정하고 쿼리를 돌려 견준다. 맞으면 이 화면이 구매팀에 건네는 조회 결과가 된다.',
            ['공급사에서 견적을 지나 부품까지 이어졌다', '견적마다 유효기한이 날짜로 들어 있고, 기준일은 현장 메모에 적혀 있다', '같은 공급사가 같은 부품에 견적을 두 번 낸 곳이 있고, 이 모델은 그 둘을 따로 담았다'],
            ['물어볼 부품 하나는 내가 고르자. 공급사가 둘 이상인 부품이면 견줄 것이 생긴다',
             '기대 답 후보를 원자료의 견적표와 승인 공급사 목록에서 근거 줄과 함께 받아 보자. 공급사와 승인 상태, 공급사와 단가처럼 줄마다 짝지어 견주게 둔다',
             '기준일에 유효기한이 지난 견적은 답에 넣을까, 뺄까? 승인 상태는 두 표 가운데 어느 쪽 것을 따를까? 구매 기준서의 줄로 물어보고 정하자',
             '그 부품의 다른 표기로 물은 줄과 원자료에 없는 품번으로 물은 줄도 하나씩 두자', '근거 줄을 한두 곳 열어 보고, 받아들인 줄만 `expected.csv`에 질문 4로 적어 달라고 하자',
             '그다음 `query.cypher`에 질문 ④만 더해 달라고 하자. 유효기한을 기준일과 어떻게 견줄지는 Codex에게 쿼리 한 줄로 풀어 달라고 하고, 내 말로 말해 보자',
             '아래 명령으로 실행하자. 「같음」이 아닌 줄은 물은 값 · 기대 답 · 실제 결과를 함께 보여 주며 까닭부터 물어보자'])],
            prompt=('구매팀 질문의 기대 답 후보를 `data/supply_terms.csv` · `data/approved_suppliers.csv`에서 찾아 근거 줄(파일:줄)과 함께 표로 보여 줘. 질문 4: ' + QUESTION + ' 부품 ○○로 물어 줘. '
                    '기준일은 현장 메모에 적힌 날이고, 승인 상태는 구매 기준서가 따르라고 한 표의 것으로 해 줘. 꼴은 `expected.csv` 빈 틀의 첫 줄을 따르고, 볼_열이 supplier+approval, supplier+price인 줄을 하나씩 두고(기대 답은 결과 줄마다 「값=값」), '
                    '같은 공급사의 유효한 견적이 둘이면 두 줄 다 적어 줘. 그 부품의 다른 표기 ○○로 물은 줄과, 원자료에 없는 품번 ○○로 물은 줄(볼_열 note, 기대 답 「원자료에 없는 품번」)도 넣어 줘. 파일은 바꾸지 마.',
                    '방금 표에서 내가 근거 줄을 열어 본 ○○ 줄은 맞았어. 표의 줄을 `expected.csv`에 질문 4로 적어 줘. 다른 파일은 바꾸지 마.',
                    '`query.cypher`에 질문 4만 더해 줘. 품번이나 다른 표기를 $ 자리 하나로 받아 그 부품의 사내 품번(part)과, 기준일에 유효기한이 남은 견적을 낸 공급사 이름(supplier), 그 견적의 승인 상태(approval) · 단가(price) · 불량률 · 납기 · 근거 줄을 돌려줘. '
                    '원자료에 없는 품번이면 note 열에 「원자료에 없는 품번」이라고 한 줄 돌려줘. 질문 1 · 2 · 3은 그대로 둬. 쓴 뒤 유효기한을 기준일과 견주는 줄이 무엇을 하는지 쉬운 말로 풀어 줘.'),
            cmd='python run.py purchase', check=G.ok('질문 ④의 모든 줄이 기대 답과 같고, 그림에 쿼리의 패턴이 부품에서 견적을 지나 공급사까지 간 길이 보이면 됩니다. 아래 표에는 같은 부품을 쓰는 설비가 함께 나옵니다. '
                                                   '공급사 한 줄을 골라 근거 줄을 열어 값이 맞는지 봅니다.'), ai=3)]
    return steps[:-1] + app + [steps[-1]]


# ───────────── 강사 참조 답(학생 폴더에 들어가지 않는다) ─────────────
def load_later_answer(schema):
    """구매팀 질문 단계에서 학생이 더하는 적재 쿼리 둘의 참조 답 — 양 끝을 레이블과 식별자로 찾아 MERGE로 잇는다."""
    lines = []
    for link in LATER:
        name = schema['links'][link]
        spec = schema['relations'][name]
        lines += [f'// 넣을 것: {name}', f"UNWIND $rows AS row MATCH (a:{spec['from']} {{id: row.a}}), (b:{spec['to']} {{id: row.b}}) MERGE (a)-[r:{name}]->(b);", '']
    return '\n'.join(lines).rstrip() + '\n'


def purchase_query(schema, as_of=True, aliases=True):
    """질문 4의 참조 쿼리 (머리 주석, 쿼리) — 품번이나 다른 표기로 부품을 찾고, 기준일에 유효기한이 남은 견적을 낸 공급사와 그 조건 · 근거 줄을 돌려준다.
    as_of=False · aliases=False = 강사 참조 시험이 보는 틀린 선택(기준일로 거르지 않음 · 사내 품번으로만 찾음)."""
    import data_session2 as D
    import session2_answers as A
    rel, prop, arrow = A.schema_names(schema)
    no, other, sname = prop('Part', '품번'), prop('Part', '다른표기'), prop('Supplier', '공급사')
    q = {c: prop('Quote', c) for c in ('유효기한', '승인상태', '단가(만원)', '불량률', '납기(일)', '견적일', '견적출처', '승인출처')}
    chain = arrow('공급사-견적', 's:Supplier', 'q:Quote', 'Supplier') + arrow('견적-부품', '', 'p', 'Quote')[2:]
    found = f"p.{no} = $part" + (f" OR $part IN coalesce(p.{other}, [])" if aliases else '')
    return ('// 질문 4 — 품번이나 다른 표기로 부품을 찾고, 기준일에 유효기한이 남은 견적을 낸 공급사와 그 조건 · 근거 줄',
            f"OPTIONAL MATCH (p:Part) WHERE {found}\n"
            f"OPTIONAL MATCH {chain}" + (f" WHERE q.{q['유효기한']} >= date('{D.REF_DATE}')" if as_of else '') + "\n"
            f"RETURN p.{no} AS part, s.{sname} AS supplier, q.{q['승인상태']} AS approval, q.{q['단가(만원)']} AS price, q.{q['불량률']} AS defect_rate, q.{q['납기(일)']} AS lead_days,\n"
            f"       q.{q['견적일']} AS quote_date, q.{q['견적출처']} AS quote_source, q.{q['승인출처']} AS approval_source,\n"
            "       CASE WHEN p IS NULL THEN '원자료에 없는 품번' WHEN q IS NULL THEN '기준일에 유효한 견적 없음' END AS note\n"
            "ORDER BY supplier, quote_date;")


PURCHASE_ASK = dict(part=FA.ASKED_PART, alias='PS-4510', missing='P-PMP-SEAL-X')      # 구매팀 질문의 기대 답 예: 셋째 결정이 걸린 부품 · 기한 지난 견적이 있는 부품의 다른 표기 · 없는 품번


def live_quotes(part):
    """그 사내 품번에 기준일에 유효한 견적들 [(공급사, 승인 상태, 단가, 견적표 줄)] — 자료 생성기의 정답 구조(data_session2.TRUTH)에서 바로 센다(같은 공급사의 유효한 견적 둘은 둘 다)."""
    import data_session2 as D
    late, early = D.TRUTH['supply_modes'][D.QUOTE_MODES[0]], D.TRUTH['supply_modes'][D.QUOTE_MODES[1]]
    seen = {}
    for mode in (early, late):
        for (sup, p), v in mode.items():
            if p == part:
                seen[(sup, v['quote_line'])] = (sup, v.get('avl_status', '미등록'), '%g' % v['price_manwon'], v['quote_line'])
    return [seen[k] for k in sorted(seen)]


def purchase_expect_rows():
    """질문 4의 기대 답 줄(그래프 랩 기대 답 표의 꼴 — 질문 · 물을_값 · 볼_열 · 기대_답 · 근거)."""
    import data_session2 as D
    rows = []
    part = PURCHASE_ASK['part']
    quotes = live_quotes(part)
    where = f'입력/자료/{D.QUOTE_FILE}:' + ' · '.join(str(q[3]) for q in quotes)
    rows.append(['4', part, 'supplier+approval', ' · '.join(f'{q[0]}={q[1]}' for q in quotes), where + f' · 입력/자료/{D.AVL_FILE} 승인상태 칸'])
    rows.append(['4', part, 'supplier+price', ' · '.join(f'{q[0]}={q[2]}' for q in quotes), where + ' 단가(만원) 칸'])
    alias = PURCHASE_ASK['alias']
    (inner,) = sorted({c[0] for c in D.CROSS if c[1] == alias})
    quotes = live_quotes(inner)
    rows.append(['4', alias, 'supplier+price', ' · '.join(f'{q[0]}={q[2]}' for q in quotes),
                 f'입력/자료/품번_교차표.csv · 입력/자료/{D.QUOTE_FILE}:' + ' · '.join(str(q[3]) for q in quotes) + ' 단가(만원) · 유효기한 칸'])
    rows.append(['4', PURCHASE_ASK['missing'], 'note', '원자료에 없는 품번', '입력/자료/예비품_목록.csv · 입력/자료/품번_교차표.csv에 없음'])
    return rows


def chosen(change):
    """결정 지점 둘의 정한_것.csv 행(통합반 build_labs.graph_chosen과 같은 지점 · 같은 갈래) — 바뀌는 답의 설비 목록은 공장 규모 원자료에 적힌 그대로 센다(session2_factory_answers.usage)."""
    import build_labs as B
    import data_session2 as D
    D.require('실전반')
    retired, status = D.LAB_RETIRED
    where = B.retired_change_line()
    users = FA.usage(B.GRAPH_SHARED_PART)
    if retired not in users:
        raise ValueError(f'{B.GRAPH_SHARED_PART}를 불용 결정 설비 {retired}가 쓰지 않아 두 갈래의 바뀌는 답이 같습니다.')
    code, tag, _ = D.LAB_SENSOR_REMOVED
    gone = f'입력/자료_변경분/{D.CHANGE_DATE}_수정본/센서_변경.csv:{next(i for i, r in enumerate(D.changes()["센서_변경.csv"], 2) if r[0] == "삭제")}'
    return {'남김': [['불용 결정 설비', '상태로 남김', f'매각 전까지는 공장에 있는 설비라 기록을 지우지 않으려고 — {where}',
                    f'{B.GRAPH_SHARED_PART} 사용 설비에 {retired}이 「{status}」 상태로 남음 — 보전팀은 매각 전까지 그 설비에 어떤 예비품이 들어갔는지 그래프에서 봄'],
                   ['목록에서 빠진 센서', '상태로 남김', f'그 자리에 센서가 있었다는 것과 지금은 떼어 냈다는 것을 그래프에서 바로 보려고 — {gone}',
                    f'질문 1에서 {code}의 {tag} 줄이 「떼어 냄」 상태로 나옴(센서의 상태 속성을 스키마에 더함) — 운전은 그 자리의 값이 지금은 오지 않는다는 것을 그래프에서 봄']],
            '삭제': [['불용 결정 설비', '하위 대상과 지움', f'보전팀이 묻는 것은 지금 가동하는 설비의 예비품이라 쓰지 않을 설비는 답에서 빼려고 — {where}',
                    f'{B.GRAPH_SHARED_PART} 사용 설비가 {" · ".join(a for a in users if a != retired)} — 보전팀은 남은 설비 몫만 예비품을 준비하고, {retired}의 지난 기록은 CMMS에서 찾음'],
                   ['목록에서 빠진 센서', '지움', f'운전이 묻는 것은 지금 값이 오는 센서라 떼어 낸 센서는 답에서 빼려고 — {gone}',
                    f'질문 1에서 {code}의 {tag} 줄이 나오지 않음 — 운전은 지금 붙어 있는 센서만 받고, 떼어 낸 이력은 정비 기록에서 찾음']]}[change]
