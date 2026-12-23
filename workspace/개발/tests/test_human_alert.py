"""사람 입력 경보(procsvc/human_alert.py) — 오일 분석 결과 입력을 센서 경보와 같은 계약으로, 같은 이상이 처리 중이면 다시 열지 않는다."""
import gzip
import re
from pathlib import Path

import pytest

from conftest import OPERATOR
from procsvc import human_alert as ha
from procsvc.inbox import NOT_A_PERSON

ME = OPERATOR['by']
ENTERED = {'id': ME, 'name': '담당자'}          # 확인된 입력자(ha.entered_by 가 사용자 표에서 읽은 모양)
BODY = {'pattern': 'OIL_ANALYSIS', 'asset': 'HYD-01', 'item': 'water', 'out_of_spec': True, 'value': 650, 'by': ME, 'memo': '정기 분석'}


@pytest.mark.parametrize('body, error', [
    (dict(BODY, pattern='PRESSURE'), '받지 않는 종류'),
    (dict(BODY, asset='HYD-09'), '가상 설비 HYD-01, HYD-02, HYD-03만 받습니다'),
    (dict(BODY, item='colour'), '목록에 없습니다'),
    (dict(BODY, out_of_spec='예'), '예/아니요로 고르세요'),
    (dict(BODY, value=float('inf')), '측정값은 숫자여야'),
    (dict(BODY, value=True), '측정값은 숫자여야'),
    (dict(BODY, memo='가' * 2001), '2000자 이내'),
    ('문장', '입력은 객체여야'),
], ids=['모르는 종류', '없는 설비', '모르는 항목', '예아니요 아님', '무한대', '참거짓 값', '메모 2001자', '객체 아님'])
def test_오일_분석_입력은_칸마다_검사하고_칸_이름과_함께_거절한다(body, error):
    with pytest.raises(ValueError, match=error):
        ha.build_alert(body, ENTERED)


@pytest.mark.parametrize('value, kept', [('18/16/13', '18/16/13'), (' 18 / 16 / 13 ', '18/16/13'), ('7', '7'), (7, 7)], ids=['ISO 4406', '띄어 쓴 것', 'NAS 글', 'NAS 수'])
def test_청정도는_등급_코드를_그대로_싣는다(value, kept):
    alert, _ = ha.build_alert(dict(BODY, item='cleanliness', value=value), ENTERED)
    assert alert['evidence']['value'] == kept and alert['evidence']['unit'] == '등급'


@pytest.mark.parametrize('item, value, error', [('cleanliness', '더러움', '18/16/13처럼 등급으로'), ('cleanliness', '18/16/13/9', '등급으로'), ('water', '650', '측정값은 숫자여야')])
def test_등급이_아닌_글과_수를_적는_항목의_글은_거절한다(item, value, error):
    with pytest.raises(ValueError, match=error):
        ha.build_alert(dict(BODY, item=item, value=value), ENTERED)


def test_입력_화면이_보이는_기준은_지식의_감시_기준과_같은_수다():
    """기준의 정본은 지식(seed pattern:oil-analysis 의 기준 글 — 감시 임계값 회사 설정값)이다. 한쪽만 바뀌면 화면이 틀린 기준을 가르친다."""
    seed = (Path(ha.__file__).parents[2] / 'neo4j/v2/instances.cypher').read_text(encoding='utf-8')
    said = re.search(r"\['pattern:oil-analysis'.*?'사람 입력: ([^']+) 중 하나'", seed, re.S).group(1)
    rule = {i['key']: i['criterion'] for i in ha.PATTERNS['OIL_ANALYSIS']['items']}
    tan, water, clean = (re.search(p, said).group(1) for p in (r'TAN ([\d.]+) 이상 상승', r'수분 ([\d,]+) ppm 초과', r'ISO 4406 (\d+)단계 악화'))
    assert rule['tan']['rise'] == float(tan) and rule['tan']['text'].startswith(f'{tan} mgKOH/g 이상')
    assert rule['water']['above'] == float(water.replace(',', '')) and rule['water']['text'].startswith(f'{water} ppm을 넘으면')
    assert f'{clean}단계' in rule['cleanliness']['text']
    # 지식에 점도의 수는 없다 — 화면이 지어내지 않고 없다고 말한다
    assert '점도 등급 이탈' in said and not re.search(r'\d', rule['viscosity']['text']) and '지식에 없습니다' in rule['viscosity']['note']


def test_기준_이탈이면_센서_경보와_같은_모양의_경보를_만든다():
    alert, reason = ha.build_alert(BODY, ENTERED)
    assert {k: alert[k] for k in ('asset', 'pattern', 'state', 'source')} == {'asset': 'HYD-01', 'pattern': 'OIL_ANALYSIS', 'state': 'RAISE',
                                                                               'source': 'human_input'}
    assert alert['evidence'] == {'item': 'water', 'item_name': '수분 함량', 'unit': 'ppm', 'out_of_spec': True,
                                 'oil_analysis_out_of_spec': True, 'criterion': '2,500 ppm을 넘으면 기준 이탈', 'value': 650, 'memo': '정기 분석'}
    assert alert['enteredBy'] == ENTERED and ha.is_human_alert(alert)
    assert reason == '수분 함량의 「기준 이탈」을 「예」로 골라 경보를 보냈습니다'


def test_경보에_실은_기준은_접수가_그대로_받고_진단_도구가_AI에게_주는_근거와_저장된_답에는_닿지_않는다():
    """2026-12-23: 경보 검토 카드가 측정값과 기준을 함께 보이려고 evidence 에 criterion 을 실었다. 접수가 모르는 칸을 거절하거나 버리지 않고, 키 없는 PC 가 틀어 주는 저장된 AI 답이
    이 칸 때문에 어긋나지 않아야 한다 — 진단 도구의 근거는 이 칸이 있어도 같고, 저장된 답 가운데 사람이 입력한 경보로 연 것은 없다."""
    from agentsvc.card import human_evidence
    from hydcommon import topics
    from procsvc.source_inbox import source_record
    alert, _ = ha.build_alert(BODY, ENTERED)
    kept = source_record(topics.K_ALERTS, None, None, alert, source='http')
    assert kept['kind'] == 'RAISE' and not kept.get('error') and kept['payload']['evidence'] == alert['evidence']
    without = dict(alert, evidence={k: v for k, v in alert['evidence'].items() if k != 'criterion'})
    assert human_evidence(alert) == human_evidence(without) and human_evidence(alert)['measured'] == 650
    saved = sorted((Path(ha.__file__).parents[2] / 'agent-worker/replay').glob('*.json.gz'))
    texts = [gzip.decompress(f.read_bytes()).decode('utf-8') for f in saved]
    assert saved and not [f.name for f, text in zip(saved, texts) if 'OIL_ANALYSIS' in text or re.search(r'(?<!_)human_input(?!_)', text)]


def test_기준_이탈이_아니라고_고르면_경보를_만들지_않고_측정값을_비교한_것처럼_말하지_않는다():
    """W2-20: 전에는 「패턴 검사(오일 분석 결과 기준 이탈 == 예)를 충족하지 않습니다」 같은 지식 내부 말이 화면에 그대로 나왔다.
    2026-12-22: 「수분 함량이 기준 안이라」는 서버가 재어 본 것처럼 읽혔다 — 서버는 사람이 고른 것만 본다."""
    alert, reason = ha.build_alert(dict(BODY, out_of_spec=False), ENTERED)
    assert alert is None
    assert reason == ('수분 함량의 「기준 이탈」을 「아니요」로 골라 경보를 만들지 않았습니다. 처리 건은 열리지 않습니다. 측정값이 기준을 '
                      '벗어났는지는 사람이 고릅니다')


def test_사람_입력_패턴의_지식_id는_실제_시드_그래프에_있다(seeded_graph):
    """G3a-13: 전에는 머리말이 없는 시험(tests/test_b7_oil.py)으로 대조한다고 적었다 — 이제 이 테스트가 실제 시드 그래프와 대조한다."""
    k = ha.PATTERNS['OIL_ANALYSIS']['knowledge']
    rows = seeded_graph.query('MATCH (p:AnomalyPattern {id: $p})-[:TESTS]->(i:InputData {id: $i}) OPTIONAL MATCH (s {id: $s}) '
                              'RETURN p.code AS code, i.variable AS variable, s.id AS symptom', p=k['pattern'], i=k['input'], s=k['symptom'])
    assert rows == [{'code': 'OIL_ANALYSIS', 'variable': k['variable'], 'symptom': k['symptom']}], rows


def test_같은_설비의_같은_오일_이상이_처리_중이면_두_번째_입력은_처리_건을_새로_열지_않는다(world):
    """P4-28: 전에는 두 사람이 같은 이상을 입력하면 처리 건 · 사건이 둘 생겼다(수업 버튼의 「진행 중이면 거절」과 같은 규칙으로)."""
    first, body = world.api('POST', '/api/human-alerts', BODY, source_loop=True)
    assert first == 200 and body['raised'] is True and body['instance'], body
    second, refused = world.api('POST', '/api/human-alerts', dict(BODY, item='tan', value=2.1), source_loop=True)
    assert second == 409 and '아직 진행 중입니다' in refused['detail'], refused
    # 어느 건인지: 문장은 시작한 때를 말하고, 응답은 그 건을 칸으로 싣는다(화면이 그 처리 건으로 바로 간다)
    assert refused['instance'] == body['instance'] and refused['started_at'] and '시작)' in refused['detail'], refused
    other_asset, body2 = world.api('POST', '/api/human-alerts', dict(BODY, asset='HYD-02'), source_loop=True)
    assert other_asset == 200 and body2['instance'] != body['instance'], '다른 설비는 따로 연다'


NOT_PEOPLE = [            # (입력자 값 — ... 은 칸 없음, 상태, 사유)
    (..., 400, NOT_A_PERSON), ('  ', 400, NOT_A_PERSON),                                    # 입력자가 없다
    ('김운전', 403, NOT_A_PERSON), ('role:operator', 403, NOT_A_PERSON), ('sys:agent', 403, NOT_A_PERSON),   # 이름만 적음 · 역할 id · 에이전트
    ('user:nobody', 403, '등록되지 않은 사용자입니다: user:nobody'),                              # 등록되지 않은 사람
]


def test_오일_분석_입력은_등록된_사람_사용자만_하고_입력자_이름은_사용자_표에서_읽는다(world):
    """전수 검사 01 지적 6: 입력자를 아무 글이나 받아 경보 근거(enteredBy)와 감사 기록에 사람처럼 남겼다."""
    for by, status, words in NOT_PEOPLE:
        body = {k: v for k, v in BODY.items() if k != 'by'} | ({} if by is ... else {'by': by}) | {'asset': 'HYD-03'}
        got, refused = world.api('POST', '/api/human-alerts', body, source_loop=True)
        assert (got, refused['detail']) == (status, words), (by, refused)
    assert world.rt.repo.list_instances('RUNNING', None, 'hyd', asset='HYD-03') == [], '거절한 입력은 경보도 처리 건도 만들지 않는다'
    got, body = world.api('POST', '/api/human-alerts', dict(BODY, asset='HYD-03', by_name='지어낸 이름', role='role:plant-mgr'), source_loop=True)
    assert got == 200 and body['raised'] is True, body
    assert body['alert']['enteredBy'] == ENTERED, '요청이 적어 보낸 이름 · 역할은 경보에 싣지 않는다'
