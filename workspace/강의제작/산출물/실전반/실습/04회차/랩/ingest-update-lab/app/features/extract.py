"""청크마다 LLM에게 SOP를 뽑게 하는 기능 — python run.py extract가 extract(chunks, ask)를 부른다.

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
    text = re.sub(r'(?m)^\s*(#+|\d+\.|-|\|)\s*', '', str(text))
    return re.sub(r'\s+', '', text.replace('|', ''))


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
        toc = '\n'.join('- ' + c['절'] for c in same_doc)
        others = [c['절'] for c in same_doc if c is not chunk]
        picked = json.loads(ask(context_rule + '\n\n## 목차\n' + toc + '\n\n## 청크\n' + chunk['글'], pick_form(numbers, others)))
        sops = list(dict.fromkeys(picked['SOP']))
        unknown = [s for s in sops if s not in numbers]
        titles = [plain(t) for t in picked['같이_읽을_절']]
        missing = [t for t in titles if t not in by_title]
        if unknown or missing:
            raise ValueError(f"{chunk['청크_번호']}: 고르기 답이 청크 · 목차와 맞지 않아요 — 청크에 없는 SOP {unknown} · 목차에 없는 절 {missing}")
        beside = [by_title[t] for t in titles if t != plain(chunk['절'])]
        context = '\n\n'.join(c['글'] for c in beside)
        for sop in sops:
            text = (rule
                    + '\n\n## 청크(SOP를 뽑을 글)\n' + chunk['글']
                    + ('\n\n## 같이 읽을 절\n' + context if context else '')
                    + '\n\n## 뽑을 SOP\n' + sop)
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
