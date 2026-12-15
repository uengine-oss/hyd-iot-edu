"""스키마 초안을 내는 기능 — LLM에 보낼 부탁을 만든다(python run.py draft가 make_request를 부른다).

data 폴더의 표마다 칸 이름 · 줄 수 · 앞 다섯 줄만 모으고(표가 커져도 쓸 수 있게 원자료를 통째로 보내지 않는다),
questions.md의 질문과 criteria.md의 기준을 붙인다. 답의 꼴(JSON)은 미리 들어 있는 코드가 이 부탁 끝에 그대로 붙여 보낸다.
"""
import csv
from pathlib import Path

SAMPLE_ROWS = 5      # 표마다 보낼 앞 줄 수


def table_summary(path):
    """표 하나 — 이름, 줄 수, 칸 이름, 앞 몇 줄."""
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    header, body = rows[0], rows[1:]
    sample = '\n'.join(','.join(row) for row in body[:SAMPLE_ROWS])
    return f'### {path.name} — {len(body)}줄\n칸: {", ".join(header)}\n앞 {min(SAMPLE_ROWS, len(body))}줄:\n{",".join(header)}\n{sample}'


def make_request(data_folder, features_folder):
    """LLM에 보낼 부탁 — [시스템 말, 사용자 말]."""
    tables = '\n\n'.join(table_summary(p) for p in sorted(Path(data_folder).glob('*.csv')))
    questions = (Path(features_folder) / 'questions.md').read_text(encoding='utf-8')
    criteria = (Path(features_folder) / 'criteria.md').read_text(encoding='utf-8')
    system = '너는 표로 된 원자료와 질문을 받아 온톨로지 스키마 초안을 짜는 도우미다. 답은 정한 꼴의 JSON 하나로만 한다.'
    user = (f'아래 질문에 답할 수 있는 지식 그래프의 스키마 초안을 짜 줘.\n\n## 질문\n{questions}\n\n## 기준\n{criteria}\n\n'
            f'## 원자료 — 표마다 줄 수, 칸 이름, 앞 몇 줄(전체가 아니다)\n{tables}')
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]
