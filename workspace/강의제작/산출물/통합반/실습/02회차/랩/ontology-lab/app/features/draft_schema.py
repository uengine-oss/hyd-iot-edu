"""스키마 초안을 내는 기능 — 초안을 그릴 LLM에 보낼 글을 만든다. python run.py draft가 make_request를 불러, 돌려준 글을 LLM에 보낸다.

make_request(data_folder, features_folder)
    data_folder      받은 원자료 폴더(data/)
    features_folder  이 폴더(app/features/) — questions.md(질문 목록)와 criteria.md(기준)가 있다
    돌려주는 것       LLM에 보낼 글 — 문자열 하나, 또는 [{"role": "system" 또는 "user", "content": "…"}] 목록
LLM에게 받을 답의 꼴(JSON)은 미리 들어 있는 코드가 이 글 끝에 그대로 붙여 보낸다 — 여기서는 보낼 것만 모은다.
"""


def make_request(data_folder, features_folder):
    raise NotImplementedError('아직 만들지 않았어요 — 무엇을 모아 LLM에 보낼지 정해 이 함수를 채웁니다.')
