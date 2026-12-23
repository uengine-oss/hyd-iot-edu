"""학생이 넣는 파일마다: 제대로 읽거나, 못 읽으면 까닭과 할 일을 말한다. 전에는 깨진 글자를 「정상」으로 받고(b_utf16 · b_nomap), 다른 DB의 표 정의를 알 수 없는 오류로 거절했다.
자료는 data/uploads(만드는 법은 그 폴더의 make.py)."""
import pathlib
import pytest
from procsvc import ddl, ingest, manual_sources as ms
FILES = pathlib.Path(__file__).parent / 'data' / 'uploads'
read = lambda name, raw=None: ms.extract((FILES / name).read_bytes() if raw is None else raw, name)


@pytest.mark.parametrize('name', ['글자표_KSCms-UHC-H.pdf', '글자표_KSC-EUC-H.pdf', '글자표_KSCpc-EUC-H.pdf', '글자표_KSC-Johab-H.pdf', '글자표_UniKS-UCS2-H.pdf', '글자표_UniKS-UTF16-H.pdf'])
def test_글꼴을_심지_않은_한글_PDF는_글자표마다_제대로_읽는다(name):
    assert '유온이 55도를 넘으면 냉각 팬을 확인한다' in read(name).pages[0]


@pytest.mark.parametrize('name', ['옛한글.txt', '메모장유니코드.txt', '유니코드빅.txt', '유니코드표시없음.txt'])
def test_글자를_저장한_방식이_달라도_한글이_그대로_읽힌다(name):
    text = read(name).pages[0]
    assert '유압 점검 지침' in text and '냉각 팬을 확인한다' in text and '�' not in text and '\x00' not in text


@pytest.mark.parametrize('name, says', [
    ('한글.hwp', ['한글 문서(.hwp)', 'PDF로 저장해 올리세요', '500쪽 · 30 MB까지']), ('한글.hwpx', ['한글 문서(.hwpx)', 'PDF로 저장해 올리세요']),
    ('워드.docx', ['워드 문서(.docx)', '워드에서 PDF로 저장해']), ('엑셀.xlsx', ['엑셀 문서(.xlsx)', '필요한 시트를 PDF로']),
    ('이름만.pdf', ['PDF 파일이 아닙니다', 'PDF로 저장해']), ('빈.md', ['빈 파일']), ('공백만.md', ['내용이 없는 파일']),
    ('깨진채저장.txt', ['깨진 채 저장된', '번째 줄', '원본 파일']), ('둘째쪽깨짐.pdf', ['2쪽에서 글자를 읽지 못했습니다', 'PDF로 다시 저장해', '그 쪽을 뺀']), ('글자표_KSC-Unknown-H.pdf', ['글자를 읽지 못했습니다', 'PDF로 다시 저장해'])])
def test_읽지_못하는_파일은_까닭과_할_일을_말하며_거절한다(name, says):
    with pytest.raises(ValueError) as e: read(name)
    assert all(s in str(e.value) for s in says), e.value


def test_표가_있는_쪽은_쪽_번호로_알리고_줄글뿐인_쪽은_알리지_않는다():
    e = read('표있음.pdf')
    assert e.table_pages == (2,) and any('표가 있는 쪽(2쪽)' in w and '원본 PDF의 표와 비교' in w for w in e.warnings)


def test_읽은_글의_첫_줄들을_준다():
    e = read('옛한글.txt'); told = ms.opening({'pages': [{'page': 1, 'text': e.pages[0]}]})
    assert told[0] == '# 유압 점검 지침' and 1 < len(told) <= 6


def test_큰_PDF를_읽는_동안_센_쪽수를_알린다():
    told = []; ms.extract((FILES / '표있음.pdf').read_bytes(), '표있음.pdf', lambda done, total: told.append((done, total)))
    assert told[-1] == (2, 2)


@pytest.mark.parametrize('name, db', [('mysql.sql', 'MySQL'), ('mssql.sql', 'SQL Server'), ('oracle.sql', 'Oracle')])
def test_다른_DB의_표_정의는_그_이름으로_거절하고_값을_읽을_길을_말한다(name, db):
    with pytest.raises(ValueError) as e: ddl.read(ms.decode_text((FILES / name).read_bytes())[0])
    assert str(e.value).startswith(f'{db}의 표 정의입니다') and 'PostgreSQL의 표 정의만' in str(e.value) and '도구 연결' in str(e.value)


def test_읽지_못한_표는_빼고_이름_줄_까닭을_남긴다():
    r = ddl.read((FILES / 'pg_일부못읽음.sql').read_text(encoding='utf8'))
    assert len(r.tables) == 2 and [(s['table'], s['line']) for s in r.skipped] == [('part_2026', 9), ('copied', 10)] and all(s['why'] for s in r.skipped)


def test_표의_데이터가_섞인_덤프는_데이터를_빼고_읽는다():
    text, rows = ddl.without_rows((FILES / 'pg_자료섞임.sql').read_text(encoding='utf8'))
    assert rows == 1 and [t.name for t in ingest.parse_ddl(text)] == ['work_orders', 'extra']


def test_표_이름의_글자로_출처_시스템을_짐작하지_않고_적힌_것만_읽는다():
    tables = ingest.parse_ddl((FILES / 'order_items.sql').read_text(encoding='utf8'))
    assert [t.system_hint for t in tables] == [None] * len(tables)
    p = ingest.plan(tables, filename='x.sql', batch='b')
    assert {s['id'] for s in p['systems']} == {'sys:db-hyd-enterprise'} and [s['name'] for s in p['systems']] == ['업무 DB']


def test_같은_까닭의_안내는_표가_많아도_한_줄이다():
    text = ''.join(f'create table t{n} (id int primary key, a int);' for n in range(40))
    p = ingest.plan(ingest.parse_ddl(text), filename='x.sql', batch='b')
    assert len(p['warnings']) == 2 and all('표 40개' in w and '외 35개' in w for w in p['warnings'])


def test_적재한_문서가_많아_지식_목록이_길어지면_이_글과_닿는_것만_주고_뺀_수를_적는다():
    """전에는 매뉴얼을 십여 권 적재하면 목록이 시작 값의 한도를 채워, 작은 문서도 AI 추출을 시작하지 못했다(큰데이터입구 7)."""
    from procsvc.manual_extraction import catalog_for
    source = {'pages': [{'page': 1, 'text': '팬 벨트가 늘어지면 쿨러 팬 정비 절차로 교체한다.'}]}
    many = [{'id': f'cause:{n}', 'name': f'다른 설비 원인 {n}', 'aliases': [], 'failureModes': []} for n in range(3000)]
    catalog = {'causes': [{'id': 'cause:belt', 'name': '팬 벨트', 'aliases': [], 'failureModes': ['fm:cool']}, *many], 'failure_modes': [{'id': 'fm:cool', 'name': '냉각 상실', 'component': 'comp:fan'}, {'id': 'fm:x', 'name': '엉뚱한 고장', 'component': 'comp:x'}],
               'components': [{'id': 'comp:fan', 'name': '냉각기'}, {'id': 'comp:x', 'name': '다른 것'}], 'skills': [], 'symptoms': [], 'sensors': [], 'parts': [{'id': 'part:1', 'name': '씰'}]}
    assert catalog_for(source, catalog, 10_000_000) is catalog                         # 들어가면 그대로(제공 문서의 저장된 추출이 그대로 쓰인다)
    small = catalog_for(source, catalog, 20_000)
    assert [c['id'] for c in small['causes']] == ['cause:belt'] and [f['id'] for f in small['failure_modes']] == ['fm:cool'] and [c['id'] for c in small['components']] == ['comp:fan']
    assert small['omitted']['causes'] == 3000 and small['parts'] == catalog['parts']
    with pytest.raises(ValueError, match='장마다 나눠'): catalog_for(source, catalog, 100)
