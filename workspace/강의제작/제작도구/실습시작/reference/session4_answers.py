"""4회차 VS Code 랩 셋의 강사 판 기능 — 한 곳에만 둔다(학생 폴더에는 넣지 않는다 — 코딩랩 K-4).

- 강사 참조 시험(reference/session4_trials.py)이 이 판으로 미리 준 코드를 돌린다.
- 뒤 편 ZIP은 앞 편의 이 판을 app/features/에 받는다(ingest-load ← EXTRACT, ingest-update ← EXTRACT + LOAD). 녹화 뒤 강사가 실제로 고른 판과 다르면 이 파일을 그 판으로 바꾼다.
  그때 함께 고칠 것(랩 검토 2026-12-17 — 결과_랩검토_extract 7 · _update 4):
  · 녹화의 기능으로 바꿀 때 추출 지시에 이 매뉴얼의 이름(원인 · SOP · 절)이 들어가지 않았는지 본다 — VS Code 1 가이드 8단계가 「한 SOP에 맞춘 답이나 절 이름을 지시에 적지 않는다」로
    가르친다. 이 판의 지시(EXTRACT_PROMPT)에서는 2026-12-19에 예로 든 원인 이름(「핀 오염 · 환기 불량」)을 뺐다.
  · 이 판으로 뽑은 결과(reference/session4/통합반/extract_sop_rows.csv — 뒤 편 data/extracted/)의 흠: SOP-FAN-11의 완화_근본이 까닭 없는 「매뉴얼에 없음」,
    적용_대상이 매뉴얼이 원인으로 든 「팬 구동 불량」, SOP-FAN-12의 적용_대상이 고장 유형이 아닌 「벨트 처짐이 기준을 벗어나거나 균열이 보임」이다. 뽑은 줄은 두고,
    VS Code 2에서 볼 줄로 골라(PICK — 어느 고장에 어떻게 이을지 모르는 SOP의 두 항목 줄) 사람이 매뉴얼을 보고 정한다(2026-12-19 — 앞 판은 안 본 채 넣어 두 조치가 고장 유형에 안 이어졌다).
    녹화의 기능으로 다시 뽑을 때 이 줄들이 어떻게 나오는지 보고, 판정 표도 그 결과로 다시 짓는다.
- 기능은 이 자료의 절 번호 · 부품 이름을 박지 않고, 기준(지시 글 · 같은 대상 기준 · 볼 것 기준)을 읽어 돈다 — 처음 보는 매뉴얼(HX-45)에도 그대로 돈다.
"""
import csv
import io
import json

# ───────────────────────────── ingest-extract(VS Code 1) ─────────────────────────────
SOURCE_CHOICE = '''# 넣을지 뺄지 정한 문서 하나마다 한 줄 — 문서_번호 · 넣음(넣음 · 뺌) · 까닭 (쉼표가 든 값은 큰따옴표로 감싼다)
문서_번호,넣음,까닭
HM-8,넣음,쿨러 고장 때의 조치와 그 부품을 다룬다 — 보전팀 질문 1~3
PM-02,넣음,정기 점검과 그때 드는 부품을 다룬다 — 보전팀 질문 4~6
PR-07,뺌,부품을 어디에 쓰는지는 2회차 그래프에 이미 있고 남는 것은 재고 경보 때의 구매 절차라 이번 질문 밖
HI-01,뺌,교대 전에 설비 상태를 조회하는 참고 절차라 이번 질문 밖
'''
SOURCE_CHOICE_PRACTICAL = 'HX-45,넣음,HPP-45B 설비의 냉각 고장 조치 — 처음 보는 문서에도 기능이 통하는지 본다\n'

SOURCES = '''"""넣을 문서를 고르는 기능 — python run.py sources가 choose_sources(data_folder, features_folder)를 부른다.

무엇을 넣고 뺄지는 사람이 source_choice.csv에 까닭과 함께 적고, 이 기능은 그 파일과 문서 목록을 읽어 고른다.
같은 문서가 여러 판이면 문서 목록에서 상태가 「사용 중」인 판만 넣는다. 새 문서가 오면 source_choice.csv에 한 줄만 더한다.
"""
import csv
from pathlib import Path


def rows(path):
    lines = [l for l in Path(path).read_text(encoding='utf-8-sig').splitlines() if not l.lstrip().startswith('#')]
    return list(csv.DictReader(lines))


def choose_sources(data_folder, features_folder):
    choice = {r['문서_번호']: r for r in rows(Path(features_folder) / 'source_choice.csv')}
    out = []
    for doc in rows(Path(data_folder) / 'document_list.csv'):
        picked = choice.get(doc['문서_번호'])
        if picked is None:
            put, why = False, 'source_choice.csv에 아직 정하지 않은 문서'
        elif picked['넣음'] != '넣음':
            put, why = False, picked['까닭']
        elif doc['상태'] != '사용 중':
            put, why = False, f'지금 쓰는 판이 아님(문서 목록 상태: {doc["상태"]})'
        else:
            put, why = True, picked['까닭']
        out.append({'문서_번호': doc['문서_번호'], '판': doc['판'], '파일': doc['파일'], '넣음': put, '까닭': why})
    return out
'''

CHUNKS = '''"""문서를 청크로 나누는 기능 — python run.py chunks가 make_chunks(documents)를 부른다.

SOP마다 자르면 절 머리에 적힌 조건이 SOP와 떨어지므로 절(「## 」로 시작하는 줄) 하나를 한 청크로 둔다.
청크마다 어느 문서 몇 판의 몇 절인지 붙여, 나중에 지식마다 어디서 왔는지 되짚을 수 있게 한다.
"""
SECTION_MARK = '## '      # 절을 여는 줄의 머리 — 미리 준 두 판 견주기 · 근거 문장의 절 찾기(app/utils)도 「## 」 줄로 절을 가른다


def make_chunks(documents):
    chunks = []
    for doc in documents:
        title, body = None, []
        for line in doc['글'].splitlines():
            if line.startswith(SECTION_MARK):
                if title:
                    chunks.append(piece(doc, title, body, sum(1 for c in chunks if c['문서_번호'] == doc['문서_번호']) + 1))
                title, body = line[len(SECTION_MARK):].strip(), []
            elif title:
                body.append(line)
        if title:
            chunks.append(piece(doc, title, body, sum(1 for c in chunks if c['문서_번호'] == doc['문서_번호']) + 1))
    return chunks


def piece(doc, title, body, n):
    return {'청크_번호': f'{doc["문서_번호"]}-{doc["판"]}-{n:02d}', '문서_번호': doc['문서_번호'], '판': doc['판'],
            '절': title, '글': '## ' + title + '\\n' + '\\n'.join(body).strip()}
'''

EXTRACT = '''"""청크마다 LLM에게 SOP를 뽑게 하는 기능 — python run.py extract가 extract(chunks, ask)를 부른다.

한 청크에서 LLM을 두 차례 부른다.
1. 같이 읽을 절 고르기(context_prompt.md): 그 문서의 목차와 청크를 보여 주고, 청크에 든 SOP 번호와 같이 읽어야 할 절을 고르게 한다
   — 어느 고장을 다루는지 · 끝났는지 보는 기준이 SOP가 든 절이 아니라 다른 절(원인 · 회복 판정)에 있어서다. 절 번호는 정해 두지 않는다.
2. 추출(extract_prompt.md — 항목마다 뜻과, 3회차 SOP 표에서 SOP 하나를 옮겨 둔 본보기): SOP마다 따로, 그 지시 + 청크 + 고른 절을 보내 그 SOP 하나만 항목대로 받는다
   — 한 번에 SOP 넷을 받으면 답이 길이 상한에서 잘린다. 본보기는 이 기능의 지시라 지시 파일에 함께 둔다(받은 3회차 표는 3회차에 확인을 마친 기록이라 고치지 않는다).
청크에 '뽑음': False가 붙어 오면 그 청크에서는 뽑지 않고 목차와 같이 읽을 절로만 쓴다(바뀐 곳만 다시 뽑을 때).
답은 받을 형식(pick_form · ROW_FORM — 칸 이름과 고를 수 있는 값)을 지시와 함께 넘겨 JSON으로 받는다(구조화 출력). 칸 이름은 3회차 표의 열 이름 그대로라 받은 대로 돌려준다.
고르기의 SOP 번호와 절 제목은 그 청크 · 목차에 있는 것만 고를 수 있게 형식에 값을 적는다 — 적지 않으면 LLM이 번호를 줄여(「SOP-」를 떼고) 적을 때가 있고, 그 번호로는 SOP를 뽑을 수 없다.
추출의 SOP 칸에는 값을 적지 않는다 — 뽑을 번호 하나만 값으로 적었더니, 같은 글인데도 적용 대상 · 완화 근본을 「매뉴얼에 없음」으로 적는 일이 늘었다(SOP-COOL-15의 적용 대상 16번 가운데 9번, 적지 않으면 8번에 0번).
근거 문장이 어느 절에서 왔는지(근거_절)는 LLM에게 묻지 않고, 근거 문장을 그 문서의 청크 글에서 찾아 그 청크의 절을 적는다 — LLM은 절 이름 대신 SOP 제목을 적는 일이 잦다.
같은 문장이 여러 절에 있으면 LLM이 읽은 글에서 먼저 찾는다 — SOP가 든 청크, 같이 읽은 절, 그다음이 문서 차례. 정기 점검표는 「승인: 설비보전팀장.」이 점검마다 있어,
문서 차례로만 찾으면 4,000 h 점검의 줄에 2,000 h 점검의 절이 적힌다.
LLM이 내용도 근거 문장도 비워 보낸 항목은 「매뉴얼에 없음」으로 적는다 — 빈칸으로 두면 없는 것인지 빠뜨린 것인지 화면에서 가릴 수 없다.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ITEMS = ['이름', '적용_대상', '구성_요소', '조치_종류', '완화_근본', '없애는_원인', '담당_역할', '작업_전제_조건', '안전_조건', '준비사항', '수행_단계', '금지_사항', '완료_확인_기준']
TEXT = {'type': 'string'}
NUMBER = re.compile(r'SOP(?:-[0-9A-Z]+)+')      # 매뉴얼이 SOP에 붙인 번호


def one_of(values):
    return {'type': 'string', 'enum': values} if values else TEXT      # 고를 것이 없으면(절이 하나뿐인 문서) 값을 적지 않는다 — 빈 목록은 받을 형식이 되지 못한다


def pick_form(numbers, titles):
    return {'type': 'object', 'properties': {'SOP': {'type': 'array', 'items': one_of(numbers)}, '같이_읽을_절': {'type': 'array', 'items': one_of(titles)}}}


ROW_FORM = {'type': 'object', 'properties': {'줄': {'type': 'array', 'items': {'type': 'object', 'properties': {
    'SOP': TEXT, '항목': one_of(ITEMS), '순서': TEXT, '내용': TEXT, '근거_문장': TEXT}}}}}


def squash(text):
    """견줄 꼴 — 줄머리 표시(#, 1., -, |)와 띄어쓰기를 걷는다(근거 문장이 어느 청크 글에 있는지 볼 때)."""
    text = re.sub(r'(?m)^\\s*(#+|\\d+\\.|-|\\|)\\s*', '', str(text))
    return re.sub(r'\\s+', '', text.replace('|', ''))


def plain(title):
    """절 제목을 견줄 꼴로 — 빈칸을 하나로, 목차 줄 머리의 「- 」는 뗀다."""
    text = ' '.join(str(title).split())
    return text[2:] if text.startswith('- ') else text


def extract(chunks, ask):
    context_rule = (HERE / 'context_prompt.md').read_text(encoding='utf-8')
    rule = (HERE / 'extract_prompt.md').read_text(encoding='utf-8')
    rows = []
    for chunk in chunks:
        if chunk.get('뽑음') is False:
            continue
        numbers = list(dict.fromkeys(NUMBER.findall(chunk['글'])))
        if not numbers:      # SOP 번호가 없는 청크에서는 뽑을 것이 없다 — LLM에 묻지 않는다
            continue
        same_doc = [c for c in chunks if c['문서_번호'] == chunk['문서_번호'] and c['판'] == chunk['판']]
        by_title = {plain(c['절']): c for c in same_doc}
        toc = '\\n'.join('- ' + c['절'] for c in same_doc)
        others = [c['절'] for c in same_doc if c is not chunk]
        picked = json.loads(ask(context_rule + '\\n\\n## 목차\\n' + toc + '\\n\\n## 청크\\n' + chunk['글'], pick_form(numbers, others)))
        sops = list(dict.fromkeys(picked['SOP']))
        unknown = [s for s in sops if s not in numbers]
        titles = [plain(t) for t in picked['같이_읽을_절']]
        missing = [t for t in titles if t not in by_title]
        if unknown or missing:
            raise ValueError(f"{chunk['청크_번호']}: 고르기 답이 청크 · 목차와 맞지 않아요 — 청크에 없는 SOP {unknown} · 목차에 없는 절 {missing}")
        beside = [by_title[t] for t in titles if t != plain(chunk['절'])]
        context = '\\n\\n'.join(c['글'] for c in beside)
        for sop in sops:
            text = (rule
                    + '\\n\\n## 청크(SOP를 뽑을 글)\\n' + chunk['글']
                    + ('\\n\\n## 같이 읽을 절\\n' + context if context else '')
                    + '\\n\\n## 뽑을 SOP\\n' + sop)
            got = [r for r in json.loads(ask(text, ROW_FORM))['줄'] if r['SOP'] == sop]
            if not got:
                raise ValueError(f"{chunk['청크_번호']}: {sop}를 뽑아 달라고 했는데 그 SOP의 줄이 답에 없어요")
            for row in got:
                row['청크_번호'] = chunk['청크_번호']
                quote = squash(row['근거_문장'])
                home = [c for c in [chunk] + beside + same_doc if quote and quote in squash(c['글'])]
                row['근거_절'] = home[0]['절'] if home else ''
                if not quote and not row['내용'].strip():
                    row['내용'] = '매뉴얼에 없음'
                rows.append(row)
    return rows
'''

CONTEXT_PROMPT = '''너는 정비 매뉴얼에서 SOP(표준 작업 절차)를 항목대로 옮기기 전에, 같이 읽어야 할 절을 고르는 일을 한다. 아래는 매뉴얼 한 편의 목차와 그 가운데 한 청크다.

1. 청크에 든 SOP(「SOP-」로 시작하는 번호가 붙은 절차)의 번호를 모두 적는다. 청크 안에서 다른 SOP를 가리키기만 하는 번호는 넣지 않는다.
2. 그 SOP들을 항목대로 채우려면 청크와 함께 읽어야 할 다른 절을 목차에서 고른다 — 그 조치가 다루는 고장과 그 고장이 생기는 곳, 없애는 원인,
   지킬 조건, 하면 안 되는 것, 끝났는지 보는 기준이 청크 밖에 있으면 그 절이다. 청크에 든 절은 고르지 않는다.

「SOP」에는 SOP 번호만, 「같이_읽을_절」에는 목차에 적힌 절 제목을 글자 그대로 적는다. 청크에 SOP가 없으면 둘 다 비워 둔다.
'''

EXTRACT_PROMPT = '''너는 정비 매뉴얼에서 SOP(표준 작업 절차)를 항목대로 옮기는 일을 한다. 아래 「청크」에 든 SOP 가운데 「뽑을 SOP」 하나만, 항목 하나에 한 줄씩 「줄」에 적는다.

줄마다: 「SOP」에는 SOP 번호, 「항목」에는 항목 이름, 「순서」에는 수행_단계일 때만 몇째 단계(그 밖은 빈 글), 「내용」에는 그 항목의 값, 「근거_문장」에는 그 내용이 나온 원문 문장.

항목마다 뜻:
- 이름: SOP 제목
- 적용_대상: 이 조치가 다루는 고장 유형 — 고장을 일으킨 원인이 아니라 그 원인으로 생긴 고장을 적고, 원인은 없애는_원인에 적는다. 매뉴얼이 어떤 고장의 원인으로 든 것은 그 아래에 더 자세한 원인이 붙어 있어도 고장이 아니라 원인이다. 고장 나기 전에 막는 정기 점검이면 그 점검이 막으려는 고장을 적는다
- 구성_요소: 그 고장이 생기는 설비 부분(조치로 손대는 곳이 아니라)
- 조치_종류: 원격 조치(설비를 세우지 않고 설정값을 원격으로 바꿈) · 정비 요청(정비 쪽에 요청해 사람이 현장에서 함) 가운데 하나
- 완화_근본: 완화(증상을 우선 낮춤) · 근본(원인을 없앰) · 예방(고장 나기 전에 미리 막음) 가운데 하나
- 없애는_원인: 근본 조치가 없애는 원인(근본이 아니면 적지 않는다)
- 담당_역할: 승인하는 사람
- 작업_전제_조건: 조치 전에 갖춰져 있어야 할 상태(여럿이면 한 줄에 하나)
- 안전_조건: 작업 전에 지킬 안전 조치(여럿이면 한 줄에 하나)
- 준비사항: 챙길 도구 · 부품(여럿이면 한 줄에 하나)
- 수행_단계: 순서대로 하는 일(단계마다 한 줄, 순서에 몇째인지)
- 금지_사항: 하면 안 되는 일(여럿이면 한 줄에 하나)
- 완료_확인_기준: 끝났는지 보는 기준

지킬 것:
- 근거_문장은 원문 문장을 글자 그대로 옮긴다. 원문에 없는 항목은 지어내지 말고 내용에 「매뉴얼에 없음 — 왜 없다고 봤는지」를 적고 근거_문장은 비운다(본보기와 같은 꼴).
- 내용은 근거_문장의 뜻을 그대로 적는다 — 시간 · 수치 · 조건을 빼거나 다른 말로 바꾸지 않는다.
- 청크 글에 없거나 다른 절을 보라고만 적힌 항목은 「같이 읽을 절」에서 찾아 그 절에 적힌 내용으로 채운다.
'''

EXAMPLE = 'SOP-COOL-11'             # 본보기 — VS Code 1의 부탁(EXTRACT)대로 3회차 SOP 표의 첫 SOP
EXAMPLE_UPDATE = 'SOP-COOL-14'      # VS Code 3이 받는 지시의 본보기 — 새 판에서 다시 뽑는 세 SOP(COOL-11 · 12 · 13)가 아닌 것(extract_prompt_update)


def example(table, sop):
    """3회차 SOP 표 글에서 그 SOP의 줄들 → 본보기 JSON. 칸 이름은 LLM에게 받는 형식(EXTRACT의 ROW_FORM)과 같은 표의 열 이름이다."""
    rows = [r for r in csv.DictReader([l for l in table.splitlines() if not l.startswith('#')]) if r['SOP'] == sop]
    if not rows:
        raise ValueError(f'3회차 SOP 표에 본보기로 쓸 {sop}가 없습니다')
    return json.dumps({'줄': [{k: r[k] for k in ('SOP', '항목', '순서', '내용', '근거_문장')} for r in rows]}, ensure_ascii=False, indent=1)


def extract_prompt(sop=EXAMPLE):
    """추출 지시 파일(extract_prompt.md)의 글 — 항목마다 뜻 + 본보기(학생이 받는 3회차 SOP 표의 SOP 하나)."""
    import data_session4      # 실습시작/ — 생성기 · 시험이 sys.path에 둔다
    table = data_session4.session3_table()
    name = next(r['내용'] for r in csv.DictReader([l for l in table.splitlines() if not l.startswith('#')]) if r['SOP'] == sop and r['항목'] == '이름')
    return EXTRACT_PROMPT + f'\n\n## 본보기(3회차 SOP 표의 「{name}」)\n' + example(table, sop)


def extract_files(addon=False):
    """VS Code 1 강사 판 기능. addon = 추가 단계까지 마친 판(넣을 문서에 열교환기 매뉴얼 한 줄 — extra/를 data/에 넣은 실전반 길의 시험 · 완성본만 쓴다)."""
    files = {'source_choice.csv': SOURCE_CHOICE, 'sources.py': SOURCES, 'chunks.py': CHUNKS,
             'extract.py': EXTRACT, 'extract_prompt.md': extract_prompt(), 'context_prompt.md': CONTEXT_PROMPT}
    if addon:
        files['source_choice.csv'] = SOURCE_CHOICE + SOURCE_CHOICE_PRACTICAL
    return files


# ───────────────────────────── ingest-load(VS Code 2) ─────────────────────────────
EXPECTED_HEAD = '# 답안지 — 답 하나마다 한 줄. 번호: 보전팀 질문 번호 · 답: 원문 매뉴얼에서 찾은 답 하나 · 근거_문장: 그 답이 나온 원문 문장(글자 그대로) · 문서_번호: 그 문장이 든 문서 (쉼표가 든 값은 큰따옴표로 감싼다)'
EXPECTED = EXPECTED_HEAD + '''
번호,답,근거_문장,문서_번호
1,원격 자동이면 SOP-COOL-11 팬 최대 운전,원격 조치는 PLC 운전 모드가 REMOTE_AUTO일 때만 한다.,HM-8
1,원격 자동이면 SOP-COOL-12 팬 최대 운전과 부하 80 %,원격 조치는 PLC 운전 모드가 REMOTE_AUTO일 때만 한다.,HM-8
1,원격 자동이면 SOP-COOL-13 부하 70 %와 야간 핀 세척,원격 조치는 PLC 운전 모드가 REMOTE_AUTO일 때만 한다.,HM-8
2,조치 뒤 15분 동안 유온 TS1이 55 ℃ 미만이고 경보가 해제된 상태가 유지되면 완화된 것,조치 뒤 15분 동안 TS1이 55 ℃ 미만이고 경보가 해제된 상태가 유지되면 완화에 성공한 것이다.,HM-8
3,세척 전: 설비를 세우고 현장 패널에서 LOCAL로 바꾼 뒤 잠금(LOTO),설비를 정지하고 현장 패널에서 LOCAL로 전환한 뒤 잠금(LOTO)을 건다.,HM-8
3,세척할 때: 고압수를 쓰지 않는다,고압수는 쓰지 않는다.,HM-8
4,펌프 축 씰 키트,주 펌프 축 씰 키트를 교체한다.,PM-02
4,리턴 필터 엘리먼트,리턴 필터 엘리먼트를 교체하고 필터 차압 지시기를 초기화한다.,PM-02
5,설비를 세우고 LOCAL로 바꾼 뒤 잠금(LOTO),설비를 정지하고 현장 패널에서 LOCAL로 전환한 뒤 잠금(LOTO)을 건다.,PM-02
5,펌프 모터 전원을 끊고 어큐뮬레이터 잔압을 탱크로 뺀다,펌프 모터 전원을 차단하고 어큐뮬레이터 잔압을 탱크로 배출한다.,PM-02
5,압력계 PS1이 0 bar인지 확인한 뒤에만 배관을 연다,압력계 PS1이 0 bar인지 확인한 뒤에만 배관을 연다.,PM-02
6,부하 90 %로 15분 시운전해 토출 압력 PS1 178 bar 이상 · 유량 FS1 8.8 l/min 이상 · 팬 진동 VS1 1.2 mm/s 미만이 유지되면 정상,"정비 뒤 부하 90 %로 15분 시운전해 토출 압력 PS1 178 bar 이상, 유량 FS1 8.8 l/min 이상, 팬 진동 VS1 1.2 mm/s 미만이 유지되면 정상이다.",PM-02
'''

LINK = '''"""뽑은 SOP 줄의 설비 · 부품 이름을 그래프의 노드에 잇는 기능 — python run.py link가 link_rows(rows, graph)를 부른다.

같은 대상 기준: 품번이 적혀 있으면 품번으로 잇고, 없으면 이름을 견준다 — 띄어쓰기와 뒤에 붙은 수량 · 규격(숫자부터)은 표기 차이로 보고,
괄호 속 종류(고온형 같은)는 다른 부품을 가르므로 남겨 견준다. 이름이 같으면 그 노드에, 한 이름이 다른 이름 안에 들어 있으면 그 노드를 후보로 본다.
후보가 서로 다른 부품 여럿이라 어느 것인지 못 정하면 잇지 않고 남기고, 그래프에 없는 이름은 새로 세운다.
설비마다 있는 같은 구성 요소는 그 문서를 쓰는 설비에만 잇는다 — 어느 모델 설비에 쓰는 문서인지는 문서 목록(data/document_list.csv)의 적용_모델이 안다.
"""
import csv
import re
from pathlib import Path

REGISTER = Path(__file__).resolve().parents[2] / 'data' / 'document_list.csv'

SLOTS = {'구성_요소': 'Component', '준비사항': 'Part'}      # 어느 항목의 이름을 어느 레이블에 잇나
PART_NO = re.compile(r'\\bP-[A-Z0-9-]+\\b')
SPEC = re.compile(r'\\s*\\d.*$')      # 뒤에 붙은 수량 · 규격(숫자부터 끝까지) — 「씰 키트 2개」 · 「엘리먼트 10µm」


def norm(name):
    name = SPEC.sub('', str(name)).strip()
    return re.sub(r'[\\s·()]', '', name).lower()


def candidates(name, nodes):
    key = norm(name)
    same = [n for n in nodes if norm(n.get('name', '')) == key]
    if same:
        return same, '이름'
    near = [n for n in nodes if key and norm(n.get('name', '')) and (key in norm(n.get('name', '')) or norm(n.get('name', '')) in key)]
    return near, '이름'


def scope():
    """{문서 번호: 적용 모델} — 문서 목록의 적용_모델."""
    lines = [l for l in REGISTER.read_text(encoding='utf-8-sig').splitlines() if not l.startswith('#')]
    return {r['문서_번호']: r['적용_모델'] for r in csv.DictReader(lines) if r.get('적용_모델')}


def link_rows(rows, graph):
    models = scope()
    model_of = {a['id']: a.get('model') for a in graph.get('Asset', [])}
    out = []
    for row in rows:
        label = SLOTS.get(row['항목'])
        name = row['내용'].strip()
        if not label or not name or name.startswith('매뉴얼에 없음'):
            continue
        nodes = graph.get(label, [])
        if label == 'Component' and row.get('문서_번호') in models:      # 그 문서를 쓰는 모델의 설비에 든 구성 요소만
            nodes = [n for n in nodes if model_of.get(n.get('asset')) == models[row['문서_번호']]]
        number = PART_NO.search(name)
        if number and label == 'Part':
            hit = [n for n in nodes if n.get('partNo') == number.group(0)]
            if hit:
                out.append(dict(줄=row['줄'], SOP=row['SOP'], 항목=row['항목'], 이름=name, 노드=hit[0]['id'], 레이블=label, 방법='품번', 까닭='품번이 같다'))
                continue
        found, how = candidates(name, nodes)
        kinds = {norm(n['name']) for n in found}
        if found and len(kinds) == 1:
            for n in found:      # 설비마다 있는 같은 구성 요소는 모두 잇는다
                why = '이름이 같다' if n['name'] == name else (f'그래프의 「{n["name"]}」와 표기만 다르다' if norm(n['name']) == norm(name) else f'이름이 일부만 맞는 노드가 「{n["name"]}」 하나뿐이다')
                out.append(dict(줄=row['줄'], SOP=row['SOP'], 항목=row['항목'], 이름=name, 노드=n['id'], 레이블=label, 방법=how, 까닭=why))
        elif found:
            out.append(dict(줄=row['줄'], SOP=row['SOP'], 항목=row['항목'], 이름=name, 노드='', 레이블=label, 방법='남김', 까닭='맞는 노드가 여럿이라 못 정함: ' + ', '.join(sorted({n['name'] for n in found}))))
        else:
            out.append(dict(줄=row['줄'], SOP=row['SOP'], 항목=row['항목'], 이름=name, 노드='new:' + name, 레이블=label, 방법='새로', 까닭='그래프에 없는 이름'))
    return out
'''

PICK = '''"""사람이 볼 줄을 고르는 기능 — python run.py pick이 pick_rows(rows, links, quotes)를 부른다.

볼 것 기준: 틀렸을 때 위험한 줄 — 근거 문장이 원문에서 안 찾아진 것, 못 이었거나 새로 세운 이름이 든 것,
적용 대상이나 완화 · 근본이 「매뉴얼에 없음」이라 어느 고장에 어떻게 이을지 모르는 SOP의 그 두 항목 줄(그대로 넣으면 고장 유형에서 그 조치를 찾아가지 못한다),
안전 조건과 금지 사항은 「매뉴얼에 없음」인 줄까지 모두(하나만 잘못 적혀도 사람이 다칠 수 있다 — 빠진 말이나 뒤집힌 뜻은 낱말을 견주는 일로 다 잡히지 않는다),
그 밖의 항목은 근거 문장과 견줘 부정(않는다 · 금지)이 달라졌거나 근거 문장에 없는 숫자 · 단위가 든 것(부정이나 숫자가 들기만 한 줄은 절반 가까이라 고르는 뜻이 없다)
— 그리고 나머지에서 무작위로 몇 줄(나머지가 괜찮은지 보려고). 줄마다 고른 까닭을 붙인다.
"""
import random
import re

NEGATIVE = re.compile(r'않|금지|말고|없으면|없이')
VALUE = re.compile(r'\\d+(?:[.,]\\d+)?\\s*(?:%|℃|°C|분|시간|h\\b|bar|mm/s|l/min|µm|L\\b|명|개)?')      # 숫자와 붙은 단위
SAMPLE = 5


def values(text):
    return {v.replace(' ', '') for v in VALUE.findall(text)}


def pick_rows(rows, links, quotes):
    loose = {l['줄'] for l in links if l['방법'] in ('남김', '새로')}
    unsure = {r['SOP'] for r in rows if r['항목'] in ('적용_대상', '완화_근본') and r['내용'].startswith('매뉴얼에 없음')}
    picked, rest = [], []
    for row in rows:
        why = []
        if quotes.get(row['줄']) is False:
            why.append('근거 문장이 원문에 없음')
        if row['줄'] in loose:
            why.append('못 이었거나 새로 세운 이름')
        if row['SOP'] in unsure and row['항목'] in ('적용_대상', '완화_근본'):
            why.append('어느 고장에 어떻게 이을지 모름')
        if row['항목'] in ('안전_조건', '금지_사항'):
            why.append(row['항목'].replace('_', ' '))
        if row['근거_문장'] and bool(NEGATIVE.search(row['내용'])) != bool(NEGATIVE.search(row['근거_문장'])):
            why.append('근거 문장과 부정이 다름')
        if row['근거_문장'] and values(row['내용']) - values(row['근거_문장']):
            why.append('근거 문장에 없는 숫자')
        (picked if why else rest).append((row, why))
    chooser = random.Random(4)
    extra = chooser.sample(rest, min(SAMPLE, len(rest)))
    return [{'줄': r['줄'], '까닭': ' · '.join(w)} for r, w in picked] + [{'줄': r['줄'], '까닭': '나머지에서 무작위로'} for r, _ in extra]
'''

LOAD = '''"""판정을 거친 SOP 줄을 그래프에 넣는 쿼리를 짓는 기능 — python run.py load가 build_statements(rows, links, reviews)를 부른다.

넣을 모양: 고장 유형(FailureMode) -완화된다 · 근본 해결된다 · 예방된다(MITIGATED_BY · REMEDIED_BY · PREVENTED_BY)-> 조치 방법(Skill),
조치 방법 -HAS_STEP-> 순서를 단 작업 단계(Step), 조치 방법 -HAS_ 뒤에 그 이름-> 작업 전제 조건(Precondition) · 안전 조건(SafetyCondition) · 금지 사항(Prohibition) ·
완료 확인 기준(CompletionCriterion) — 보전팀 질문이 묻는 항목이라 저마다 노드로 세운다. 담당 역할 · 준비사항의 글 · 없애는 원인은 그 밖의 항목(OtherItem),
조치 방법 -WORKS_ON-> 구성 요소(개체 연결이 이은 구성 요소 모두 — 설비가 구성 요소를 가진다는 2회차의 HAS_COMPONENT와 뜻이 달라 다른 이름), 조치 방법 -NEEDS_PART-> 부품.
판정에서 이름을 고친 줄은 개체 연결 결과(고치기 전 이름의 노드)가 아니라 판정 표의 그 이름으로 잇는다. 준비사항은 그 이름(뒤에 붙은 수량은 뗀다)의 부품이 그래프에 있으면 그 노드에, 없으면 새로 세운다.
구성 요소는 설비마다 같은 이름이 있으니 개체 연결과 같은 기준(link.py의 norm · scope)으로 그 문서를 쓰는 모델의 설비에서 다시 찾는다(RELINK).
작업 단계 · 항목 노드와 고장 유형을 이은 관계에는 항목 이름(item) · 근거 문장 · 문서 · 판 · 절과 판정 기록(판정 · 까닭 · 판정한 사람 · 때)을 붙인다.
검토하며 근거 문장을 고친 줄은 고친 문장이 실제로 있는 절을 원문에서 찾아 적는다(미리 준 section_of — 같은 문장이 여러 절에 있으면 그 줄을 뽑은 절, 앞서 근거를 찾은 절부터 본다)
— 처음 뽑은 절을 그대로 두면, 그 문장이 있는 절이 바뀔 때 이 지식을 놓친다.
같은 것 기준: 고장 유형은 이름, 조치 방법은 SOP 번호, 작업 단계는 SOP 번호 + 몇 번째 단계 — MERGE라 고쳐서 다시 넣어도 늘지 않는다.
뺄 것: 판정 표에서 제외 · 보류인 줄과 「매뉴얼에 없음」이거나 내용이 빈 줄(넣을 내용이 없다 — 왜 없는지는 뽑은 줄과 판정 표에 남는다). 수정인 줄은 고친 내용으로 넣는다.
"""
import re

from app.features.link import norm, scope
from app.utils.actions import section_of

KIND = {'완화': 'MITIGATED_BY', '근본': 'REMEDIED_BY', '예방': 'PREVENTED_BY'}
ITEMS = {'작업_전제_조건': ('Precondition', 'HAS_PRECONDITION'), '안전_조건': ('SafetyCondition', 'HAS_SAFETY_CONDITION'),
         '금지_사항': ('Prohibition', 'HAS_PROHIBITION'), '완료_확인_기준': ('CompletionCriterion', 'HAS_COMPLETION_CRITERION')}
OTHER = ('OtherItem', 'HAS_OTHER_ITEM')
SKIP = ('제외', '보류')
NONE = '매뉴얼에 없음'
COUNT = re.compile(r'\\s*\\d.*$')      # 이름 뒤에 붙은 수량 · 규격(숫자부터 끝까지) — 개체 연결과 같은 기준
# 이름을 고친 구성 요소를 다시 찾아 잇는다. 띄어쓰기 · 괄호만 다른 이름은 같은 이름이고, 같은 이름이 없으면 한쪽이 다른 쪽 안에 든 이름을 본다. 설비마다 있는 같은 구성 요소에는 모두 잇는다.
# 서로 다른 구성 요소가 여럿 걸리면 잇지 않고(넣은 뒤 화면이 이어지지 않은 줄로 알린다), 하나도 없으면 새로 세운다 — link.py의 candidates · link_rows가 하는 것과 같다.
RELINK = \'\'\'MATCH (p:Skill {id: $sop})
OPTIONAL MATCH (c:Component) WHERE $model = '' OR EXISTS { (c)<-[:HAS_COMPONENT]-(:Asset)-[:HAS_MODEL]->(:Model {id: $model}) }
WITH p, collect({node: c, name: reduce(t = toLower(c.name), x IN [' ', '·', '(', ')'] | replace(t, x, ''))}) AS every
WITH p, [x IN every WHERE x.name = $key] AS same, [x IN every WHERE x.name CONTAINS $key OR $key CONTAINS x.name] AS near
WITH p, CASE WHEN size(same) > 0 THEN same ELSE near END AS found
WITH p, [x IN found | x.node] AS nodes, size(reduce(names = [], x IN found | CASE WHEN x.name IN names THEN names ELSE names + [x.name] END)) AS kinds
FOREACH (c IN CASE WHEN kinds = 1 THEN nodes ELSE [] END | MERGE (p)-[:WORKS_ON]->(c))
FOREACH (_ IN CASE WHEN kinds = 0 THEN [1] ELSE [] END | MERGE (n:Component {id: 'new:' + $name}) SET n.name = $name, n.fromManual = true MERGE (p)-[:WORKS_ON]->(n))\'\'\'


def build_statements(rows, links, reviews):
    verdict = {r['줄']: r for r in reviews}
    keep = []
    for row in rows:
        v = verdict.get(row['줄'], {})
        if v.get('판정') in SKIP:
            continue
        if v.get('판정') == '수정' and v.get('고친_내용'):
            quote = v.get('근거_문장') or row['근거_문장']
            home = row.get('근거_절', '') if quote == row['근거_문장'] else section_of(quote, row.get('문서_번호', ''), row.get('판', ''), row.get('절', ''), row.get('근거_절', ''))
            row = dict(row, 내용=v['고친_내용'], 근거_문장=quote, 근거_절=home)
        keep.append((row, v))
    sops = {}
    for row, v in keep:
        sops.setdefault(row['SOP'], []).append((row, v))
    out = []
    for sop, items in sops.items():
        first = lambda item: next((r['내용'] for r, _ in items if r['항목'] == item), '')
        out.append(('MERGE (p:Skill {id: $sop}) SET p.sopId = $sop, p.name = $name, p.actionType = $type, p.doc = $doc, p.rev = $rev',
                    {'sop': sop, 'name': first('이름'), 'type': first('조치_종류'), 'doc': items[0][0].get('문서_번호', ''), 'rev': items[0][0].get('판', '')}))
        kind = KIND.get(first('완화_근본'))
        for row, v in items:
            if not row['내용'].strip() or row['내용'].startswith(NONE):
                continue
            prov = {'item': row['항목'], 'evidence': row['근거_문장'], 'section': row.get('근거_절') or row.get('절', ''), 'doc': row.get('문서_번호', ''), 'rev': row.get('판', ''),
                    'verdict': v.get('판정', ''), 'reason': v.get('까닭', ''), 'reviewer': v.get('판정한_사람', ''), 'reviewedAt': v.get('판정한_때', ''), 'line': row['줄']}
            if row['항목'] == '적용_대상':
                if kind:
                    out.append((f'MERGE (f:FailureMode {{id: $name}}) SET f.name = $name WITH f MATCH (p:Skill {{id: $sop}}) MERGE (f)-[r:{kind}]->(p) SET r.text = $name, r += $prov',
                                {'name': row['내용'], 'sop': sop, 'prov': prov}))
            elif row['항목'] == '수행_단계':
                out.append(('MATCH (p:Skill {id: $sop}) MERGE (k:Step {id: $id}) SET k.order = toInteger($order), k.text = $text, k += $prov MERGE (p)-[:HAS_STEP]->(k)',
                            {'sop': sop, 'id': f'{sop}:{row["순서"]}', 'order': row['순서'] or '0', 'text': row['내용'], 'prov': prov}))
            elif row['항목'] not in ('이름', '구성_요소', '조치_종류', '완화_근본'):
                label, relation = ITEMS.get(row['항목'], OTHER)
                out.append((f'MATCH (p:Skill {{id: $sop}}) MERGE (k:{label} {{id: $id}}) SET k.text = $text, k += $prov MERGE (p)-[:{relation}]->(k)',
                            {'sop': sop, 'id': row['줄'], 'text': row['내용'], 'prov': prov}))
    skipped = {r['줄'] for r in reviews if r.get('판정') in SKIP}
    # 판정에서 이름을 정한 준비사항 줄 — {줄: (SOP, 부품 이름)}. 개체 연결이 못 정했거나 다르게 이었어도 사람이 정한 이름이 앞선다
    named = {r['줄']: (r['SOP'], COUNT.sub('', r['내용']).strip()) for r, v in keep
             if r['항목'] == '준비사항' and v.get('판정') == '수정' and v.get('고친_내용') and not r['내용'].startswith(NONE)}
    # 판정에서 이름을 고친 구성 요소 줄 — {줄: 그 줄(내용은 고친 이름)}
    moved = {r['줄']: r for r, v in keep if r['항목'] == '구성_요소' and v.get('판정') == '수정' and v.get('고친_내용') and not r['내용'].startswith(NONE)}
    for l in links:
        if not l['노드'] or l['줄'] in skipped or l['줄'] in named or l['줄'] in moved:
            continue
        if l['노드'].startswith('new:'):
            out.append((f'MERGE (n:{l["레이블"]} {{id: $id}}) SET n.name = $name, n.fromManual = true', {'id': l['노드'], 'name': l['이름']}))
        if l['항목'] == '구성_요소':
            out.append(('MATCH (p:Skill {id: $sop}), (c:Component {id: $node}) MERGE (p)-[:WORKS_ON]->(c)', {'sop': l['SOP'], 'node': l['노드']}))
        elif l['항목'] == '준비사항':
            out.append(('MATCH (p:Skill {id: $sop}), (n:Part {id: $node}) MERGE (p)-[:NEEDS_PART]->(n)', {'sop': l['SOP'], 'node': l['노드']}))
    for sop, name in named.values():
        out.append(('MATCH (p:Skill {id: $sop}) MERGE (n:Part {name: $name}) ON CREATE SET n.id = $id, n.fromManual = true MERGE (p)-[:NEEDS_PART]->(n)',
                    {'sop': sop, 'name': name, 'id': 'new:' + name}))
    models = scope() if moved else {}
    for r in moved.values():
        out.append((RELINK, {'sop': r['SOP'], 'name': r['내용'].strip(), 'key': norm(r['내용']), 'model': models.get(r.get('문서_번호'), '')}))
    return out
'''

QUESTIONS = '''// 보전팀 질문마다 「// 질문 1」 같은 줄 아래 쿼리 하나 — 쿼리 끝은 ;
// 질문 1 — 쿨러 냉각 성능이 떨어져 경보가 뜨면 바로 할 수 있는 조치: 그 고장의 완화 조치와 그 조건
MATCH (f:FailureMode)-[:MITIGATED_BY]->(p:Skill)
WHERE f.name CONTAINS '쿨러'
OPTIONAL MATCH (p)-[:HAS_PRECONDITION]->(k:Precondition)
RETURN p.sopId AS SOP, p.name AS 조치, collect(k.text) AS 작업_전제_조건, collect(k.evidence) AS 근거_문장, p.doc + ' ' + p.rev + '판' AS 출처;

// 질문 2 — 팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나
MATCH (p:Skill)-[:HAS_COMPLETION_CRITERION]->(k:CompletionCriterion)
WHERE p.name CONTAINS '팬 최대 운전'
RETURN p.sopId AS SOP, p.name AS 조치, k.text AS 완료_확인_기준, k.evidence AS 근거_문장, k.doc + ' ' + k.rev + '판 · ' + k.section AS 출처;

// 질문 3 — 쿨러 핀 세척 전에 할 것과 세척할 때 하면 안 되는 것
MATCH (p:Skill)-[:HAS_SAFETY_CONDITION|HAS_PROHIBITION]->(k)
WHERE p.name CONTAINS '쿨러 핀 세척'
RETURN p.sopId AS SOP, p.name AS 조치, k.item AS 항목, k.text AS 내용, k.evidence AS 근거_문장, k.doc + ' ' + k.rev + '판 · ' + k.section AS 출처;

// 질문 4 — 2,000시간 정기 점검에 드는 부품
MATCH (p:Skill)-[:NEEDS_PART]->(n:Part)
WHERE p.name CONTAINS '2,000 h'
RETURN p.sopId AS SOP, p.name AS 조치, n.name AS 부품, n.id AS 노드;

// 질문 5 — 주 펌프를 분해 점검하기 전에 확인할 것: 작업 단계에 분해 점검이 든 조치의 안전 조건
MATCH (p:Skill)-[:HAS_STEP]->(s:Step)
WHERE s.text CONTAINS '분해'
WITH DISTINCT p
MATCH (p)-[:HAS_SAFETY_CONDITION]->(k:SafetyCondition)
RETURN p.sopId AS SOP, p.name AS 조치, k.text AS 안전_조건, k.evidence AS 근거_문장, k.doc + ' ' + k.rev + '판 · ' + k.section AS 출처;

// 질문 6 — 정기 점검을 마친 뒤 끝났다고 보는 기준: 고장을 미리 막는(예방) 조치의 완료 확인 기준
MATCH (:FailureMode)-[:PREVENTED_BY]->(p:Skill)-[:HAS_COMPLETION_CRITERION]->(k:CompletionCriterion)
RETURN p.sopId AS SOP, p.name AS 조치, k.text AS 완료_확인_기준, k.evidence AS 근거_문장, k.doc + ' ' + k.rev + '판 · ' + k.section AS 출처;
'''

REVIEW_HEAD = '# 판정 하나마다 한 줄 — 줄: 판정한 줄(sop_rows.csv의 줄 열 그대로) · 판정: 채택 · 수정 · 제외 · 보류 · 내용: 판정할 때 본 그 줄의 내용(sop_rows.csv에서 그 줄을 읽어 글자 그대로, 손으로 옮겨 적지 않는다 — 다시 뽑아 내용이 바뀌면 그 판정은 쓰지 않는다) · 고친_내용: 수정이면 고친 값 · 근거_문장: 고친 값이나 판정의 근거 문장(원문 글자 그대로 — 매뉴얼이 고쳐져 이 문장이 원문에서 사라지면 그 판정은 쓰지 않는다) · 까닭 · 판정한_사람 · 판정한_때 (쉼표가 든 값은 큰따옴표로 감싼다)'
REVIEW_COLUMNS = '줄,판정,내용,고친_내용,근거_문장,까닭,판정한_사람,판정한_때'


def load_files():
    """VS Code 2 강사 판 기능(판정 표 review_log.csv는 강사 참조 시험이 실제 뽑힌 줄로 채운다)."""
    return {'expected_answers.csv': EXPECTED, 'link.py': LINK, 'review_pick.py': PICK, 'load.py': LOAD, 'questions.cypher': QUESTIONS}


# ───────────────────────────── ingest-update(VS Code 3) ─────────────────────────────
CHANGED = '''// 바뀐 절에서 온 지식을 찾는 쿼리 — python run.py changed가 $doc(문서 번호) · $old_rev(넣어 둔 판) · $new_rev · $sections(바뀐 절 이름 목록)를 넘긴다
// 근거 문장마다 적어 둔 절(section)로 찾으므로, SOP가 든 절이 그대로여도 그 절에서 기준을 끌어온 줄이 걸린다
// 출처는 작업 단계 · 항목 노드에도 있고, 고장 유형과 이은 관계(적용 대상)에도 있다 — 둘 다 본다
MATCH (p:Skill)-[r]-(n)
WITH DISTINCT p, CASE WHEN r.section IS NULL THEN n ELSE r END AS k
WHERE k.doc = $doc AND k.rev = $old_rev AND k.section <> ''
  AND any(s IN $sections WHERE s CONTAINS k.section OR k.section CONTAINS s)
RETURN p.sopId AS SOP, k.item AS 항목, k.text AS 내용, k.section AS 근거_절, k.evidence AS 근거_문장
ORDER BY SOP, 항목;
'''

# VS Code 3에서 바뀌는 곳: 같은 줄의 글이 판마다 다르면 지난 글을 지우지 않고 HAD_* 로 남겨(지금 쓰는 답은 HAS_* 만 따라간다) 새 글로 바꾼다
ARCHIVE = """ WITH p, k, k.text AS before, k.rev AS beforeRev, k.evidence AS beforeEv, k.section AS beforeSec, k.verdict AS beforeVerdict
FOREACH (_ IN CASE WHEN before IS NOT NULL AND before <> $text THEN [1] ELSE [] END |
  MERGE (old:{label} {{id: $id + '@' + beforeRev}})
  SET old.text = before, old.item = k.item, old.evidence = beforeEv, old.section = beforeSec, old.doc = k.doc, old.rev = beforeRev,
      old.verdict = beforeVerdict, old.current = false, old.retiredBy = $prov.doc + ' ' + $prov.rev + '판'
  MERGE (p)-[:{had}]->(old))
"""
LOAD_V2 = LOAD.replace(
    "out.append(('MATCH (p:Skill {id: $sop}) MERGE (k:Step {id: $id}) SET k.order",
    "out.append(('MATCH (p:Skill {id: $sop}) MERGE (k:Step {id: $id})' + ARCHIVE.format(label='Step', had='HAD_STEP') + 'SET k.current = true, k.order"
).replace(
    "out.append((f'MATCH (p:Skill {{id: $sop}}) MERGE (k:{label} {{id: $id}}) SET k.text",
    "out.append((f'MATCH (p:Skill {{id: $sop}}) MERGE (k:{label} {{id: $id}})' + ARCHIVE.format(label=label, had=relation.replace('HAS_', 'HAD_')) + f'SET k.current = true, k.text"
).replace('KIND = {', 'ARCHIVE = """' + ARCHIVE + '"""\nKIND = {', 1).replace(
    '수정인 줄은 고친 내용으로 넣는다.\n"""',
    '수정인 줄은 고친 내용으로 넣는다.\n고친 판을 넣을 때: 같은 줄의 글이 바뀌면 지난 글은 지우지 않고 HAD_STEP · HAD_COMPLETION_CRITERION 같은 관계로 남긴다(current = false · retiredBy) — 지금 쓰는 답(HAS_*)에는 나오지 않는다.\n"""')
assert LOAD_V2.count('ARCHIVE.format') == 2 and LOAD_V2.count('ARCHIVE = """') == 1 and 'HAD_COMPLETION_CRITERION 같은' in LOAD_V2


def update_files():
    return {'changed.cypher': CHANGED, 'load.py': LOAD_V2}


# VS Code 3 6단계(같은 질문을 다시 묻기 앞 — 부탁 OURS): 답안지의 질문 2 답을 새 판(3판 8.6 — data_session4.RECOVER_NEW) 원문으로 고친 것(새 틀 가이드의 명령 창 대조가 쓴다)
EXPECTED_Q2 = ('2,조치 뒤 15분 동안 유온 TS1이 55 ℃ 미만이고 경보가 해제된 상태가 유지되면 완화된 것,'
               '조치 뒤 15분 동안 TS1이 55 ℃ 미만이고 경보가 해제된 상태가 유지되면 완화에 성공한 것이다.,HM-8\n')
EXPECTED_Q2_NEW = ('2,"조치 뒤 15분 동안 유온 TS1이 55 ℃ 미만이고 경보가 해제된 상태가 유지되며, 같은 15분 동안 냉각 효율 CE가 조치 전보다 떨어지지 않으면 완화된 것",'
                   '"조치 뒤 15분 동안 TS1이 55 ℃ 미만이고 경보가 해제된 상태가 유지되며, 같은 15분 동안 냉각 효율 CE가 조치 전보다 떨어지지 않으면 완화에 성공한 것이다.",HM-8\n')
assert EXPECTED.count(EXPECTED_Q2) == 1
EXPECTED_UPDATE = EXPECTED.replace(EXPECTED_Q2, EXPECTED_Q2_NEW)


def extract_prompt_update():
    """VS Code 3 랩이 받는 추출 지시 — 뜻은 VS Code 1과 같고 본보기만 이번에 다시 뽑지 않는 쿨러 핀 세척이다. 새 판에서 다시 뽑는 세 줄은 모두 회복 판정 절의 한 문장에서
    나오는데, 그 문장을 쓰는 팬 최대 운전을 본보기로 두면 LLM에게 답(또는 지난 판의 답)을 먼저 보여 주고 뽑게 하는 것이 된다 — 새 판 문장을 본보기에 적어 준 시험에서
    본보기에만 있는 말(「유온 TS1이」)이 세 줄에 그대로 나왔다(작업 2026-12-16_통합4-정독윤문 검토/실제장면_실습2.md 1-1). 쿨러 핀 세척은 2판과 3판이 같고 완료 확인 기준도 제 절에서 나온다."""
    return extract_prompt(EXAMPLE_UPDATE)


# ───────────────────────────── 추가 단계 강사 판(extra/를 data/에 넣은 뒤 — 강사 참조 시험 · 완성본이 쓴다) ─────────────────────────────
# VS Code 2 덧붙임: 조치 방법을 그 문서의 적용 모델(문서 목록)에도 잇는다(APPLIES_TO) — 같은 모델 설비가 나중에 들어와도 다시 넣지 않고 모델을 따라 찾는다.
SCOPE_READ = '''


def model_scope():
    """문서 목록(data/document_list.csv)의 적용_모델 — {문서 번호: 모델 id}."""
    import csv
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / 'data' / 'document_list.csv'
    lines = [l for l in path.read_text(encoding='utf-8-sig').splitlines() if not l.startswith('#')]
    return {r['문서_번호']: r['적용_모델'] for r in csv.DictReader(lines) if r.get('적용_모델')}
'''
SCOPE_LINK = """    scope = model_scope()
    for sop, items in sops.items():
        doc = items[0][0].get('문서_번호', '')
        if doc in scope:
            out.append(('MATCH (p:Skill {id: $sop}), (m:Model {id: $model}) MERGE (p)-[:APPLIES_TO]->(m)', {'sop': sop, 'model': scope[doc]}))
    return out
"""
assert LOAD.count('    return out\n') == 1
LOAD_MODEL = LOAD.replace('    return out\n', SCOPE_LINK) + SCOPE_READ
# 질문 7(부탁 MODEL — 06덧 10-3): 설비마다, 그 설비 모델에 쓰는 매뉴얼에서 냉각 성능이 떨어질 때 할 완화 조치와 근본 조치를 빠짐없이.
# 답 표의 열은 부탁이 정한 넷(설비 · 조치 · 근거_문장 · 출처), 답안지는 앞에서 만든 답안지에 일곱 번째 질문으로 두 모델(1~3호기 HPP-45A · 4호기 HPP-45B)에 한 번씩.
# A 모델은 완화 셋 · 근본 넷(쿨러 팬 점검 · 벨트 교체는 검토에서 근본으로 정한 것), B 모델은 완화 둘 · 근본 둘이다.
QUESTION_MODEL = '''
// 질문 7 — 설비마다 그 설비 모델에 쓰는 매뉴얼에서 냉각 성능이 떨어질 때 할 완화 · 근본 조치
MATCH (a:Asset)-[:HAS_MODEL]->(:Model)<-[:APPLIES_TO]-(p:Skill)<-[:MITIGATED_BY|REMEDIED_BY]-(f:FailureMode)
WHERE f.name CONTAINS '냉각 성능'
OPTIONAL MATCH (p)-[:HAS_STEP]->(s:Step)
WITH a, p, s ORDER BY s.order
WITH a, p, collect(s.evidence) AS 근거, head(collect(s.section)) AS 절
RETURN a.id AS 설비, p.name AS 조치, 근거 AS 근거_문장, p.doc + ' ' + p.rev + '판 · ' + coalesce(절, '') AS 출처
ORDER BY 설비, p.sopId;
'''


EXPECTED_MODEL = ('7,1~3호기(HPP-45A): 완화 SOP-COOL-11 팬 최대 운전 · SOP-COOL-12 팬 최대 운전과 부하 80 % · SOP-COOL-13 부하 70 %와 야간 핀 세척 / '
                  '근본 SOP-FAN-11 쿨러 팬 점검 · SOP-FAN-12 벨트 교체 · SOP-COOL-14 쿨러 핀 세척 · SOP-COOL-15 캐비닛 환기 보강,'
                  '원격 조치는 PLC 운전 모드가 REMOTE_AUTO일 때만 한다. | 최근 2분 팬 진동 VS1 평균이 0.9 mm/s 이상이면 HM-8.1 점검으로 넘어간다. | 원인에 맞는 근본 조치를 CMMS 작업지시로 발행한다.,HM-8\n'
                  '7,4호기(HPP-45B): 완화 SOP-HX-11 냉각수 밸브 전개 · SOP-HX-12 냉각수 밸브 전개와 부하 80 % / '
                  '근본 SOP-HX-21 냉각수 스트레이너 청소 · SOP-HX-22 플레이트 팩 세척,'
                  '원격 조치는 PLC 운전 모드가 REMOTE_AUTO일 때만 한다. | 원인에 맞는 근본 조치를 CMMS 작업지시로 발행한다.,HX-45\n')
assert all(len(r) == 4 for r in csv.reader(io.StringIO(EXPECTED_MODEL))), '답안지 한 줄은 번호 · 답 · 근거_문장 · 문서_번호 넷 — 값에 쉼표가 들면 큰따옴표로 감싼다'


def load_addon_files():
    """VS Code 2 실전반 덧붙임까지 마친 강사 판 — 통합반 강사 판에 모델로 잇는 개체 연결 · 질문 7과 그 답안지 줄을 더한 것."""
    return {**load_files(), 'expected_answers.csv': EXPECTED + EXPECTED_MODEL, 'load.py': LOAD_MODEL, 'questions.cypher': QUESTIONS + QUESTION_MODEL}


# VS Code 3 덧붙임: 문서 목록에서 폐기된 문서에서 온 조치 방법 · 작업 단계 · 항목은 지우지 않고 표시만 하고, 질문은 표시된 것을 빼고 답한다.
RETIRE_READ = '''

def retired_docs():
    """문서 목록(data/document_list.csv)에서 상태가 폐기인 문서 번호."""
    import csv
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / 'data' / 'document_list.csv'
    lines = [l for l in path.read_text(encoding='utf-8-sig').splitlines() if not l.startswith('#')]
    return sorted({r['문서_번호'] for r in csv.DictReader(lines) if r['상태'] == '폐기'})
'''
RETIRE_MARK = """    for doc in retired_docs():
        out.append(("MATCH (p:Skill {doc: $doc}) SET p.retired = true, p.retiredBy = $doc + ' 폐기' "
                    'WITH p OPTIONAL MATCH (p)-->(k) WHERE k.doc = $doc SET k.retired = true', {'doc': doc}))
    return out
"""
assert LOAD_V2.count('    return out\n') == 1
LOAD_RETIRE = LOAD_V2.replace('    return out\n', RETIRE_MARK) + RETIRE_READ
LIVE = 'coalesce(p.retired, false) = false'
QUESTIONS_RETIRE = (QUESTIONS
    .replace("WHERE f.name CONTAINS '쿨러'\n", f"WHERE f.name CONTAINS '쿨러' AND {LIVE}\n")
    .replace("WHERE p.name CONTAINS '팬 최대 운전'\n", f"WHERE p.name CONTAINS '팬 최대 운전' AND {LIVE}\n")
    .replace("WHERE p.name CONTAINS '쿨러 핀 세척'\n", f"WHERE p.name CONTAINS '쿨러 핀 세척' AND {LIVE}\n")
    .replace("WHERE p.name CONTAINS '2,000 h'\n", f"WHERE p.name CONTAINS '2,000 h' AND {LIVE}\n")
    .replace("WITH DISTINCT p\n", f"WITH DISTINCT p WHERE {LIVE}\n")
    .replace("[:PREVENTED_BY]->(p:Skill)-[:HAS_COMPLETION_CRITERION]->(k:CompletionCriterion)\n",
             f"[:PREVENTED_BY]->(p:Skill)-[:HAS_COMPLETION_CRITERION]->(k:CompletionCriterion)\nWHERE {LIVE}\n"))
assert QUESTIONS_RETIRE.count(LIVE) == 6


def update_addon_files():
    """VS Code 3 실전반 덧붙임까지 마친 강사 판 — 통합반 강사 판에 폐기 표시 · 질문 거르기를 더한 것."""
    return {'changed.cypher': CHANGED, 'load.py': LOAD_RETIRE, 'questions.cypher': QUESTIONS_RETIRE}
