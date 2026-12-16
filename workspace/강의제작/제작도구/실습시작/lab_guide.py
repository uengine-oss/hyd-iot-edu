"""코딩 랩 가이드를 학생 가이드의 새 틀(제작도구/가이드/가이드틀.py — 사용자 확정 2026-12-14 「좋아」)로 그린다. 랩 생성기가 단계를 step()으로 적고 page()로 HTML 한 쪽을 받는다.

새 틀의 단계는 모두 같은 자리 · 같은 차례다 — 왼쪽은 번호와 제목 → 설명(say) → 할 일(do, 색 줄 하나) → 정답 보기 → 조심(care) · 확인(tip), 오른쪽은 명령 창 · 파일 · 표.
코딩 랩에서 그 자리에 놓는 것(코딩랩 「랩 가이드」):
- say: 이 단계에서 무엇을 왜 하는지와, 학생이 자기 말로 부탁을 짤 재료(정할 것 · 내가 정해 줄 것). 그대로 보내면 끝나는 글은 쓰지 않는다 — 그 글은 정답 보기에만.
- do: 지금 할 일 하나 — 대개 Codex에게 부탁하기나 명령 실행.
- asks: 강사가 영상에서 보내는 부탁 글(session2_requests.ask) — 정답 보기에 글 그대로 접어 둔다. 부탁 글 속 구절의 까닭(why)은 영상 · 강의가 풀어 여기 싣지 않는다.
- run: (명령, 나온 결과) — 결과는 시험이나 녹화에서 본 글이다(가이드 「모든 가이드에 걸리는 것」). 녹화 뒤 결과 화면 사진은 side에 shot으로 더한다.
- tip: 다 했는지 보는 「확인」과, 마지막 단계의 「내 말로 되짚기」 · 보관.
단계 이름은 랩 정의의 그 단계 이름이고(verify_packages가 package-index의 guide_steps와 견준다 — headings), 실전반 추가 단계 가이드는 start로 번호를 잇는다.
"""
from pathlib import Path
import html
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '가이드'))
import 가이드틀 as T  # noqa: E402

term, table, file = T.term, T.table, T.file      # 오른쪽 칸 — 생성기가 이 이름으로 쓴다


def row(name, text):
    """table(…)에 든 줄 하나의 HTML — 실전반 판에만 있는 폴더 표 줄(project_layout.Share의 가이드 조각)을 통합반 판에서 뺄 때 쓴다."""
    whole = table((name, text))
    return whole.removeprefix('<table>').removesuffix('</table>')


def step(name, say, do='', *, run=(), browser=(), side=(), asks=(), care='', tip='', ai=0, group=''):
    """단계 하나. run = [(명령, 나온 결과) …] → 오른쪽 명령 창(차례대로), side = 그 밖의 오른쪽(표 · 파일 · 사진 — 명령 창보다 위),
    browser = [(Neo4j Browser 쿼리, 나온 결과) …] → 명령 창 뒤의 쿼리 창(녹화 도구가 Browser 글로 읽는다), asks = 부탁(session2_requests.ask) → 정답 보기, ai = 이 단계에서 Codex에게 보내는 부탁 수(사람 환산 셈), group = 이 단계부터 묶을 목차 이름."""
    right = [*side, *(term(cmd, out) for cmd, out in run), *(term(q, out, 'Browser') for q, out in browser)]
    if not right:
        raise ValueError(f'「{name}」: 오른쪽이 빈 단계입니다 — 명령 창 · 파일 · 표 가운데 하나를 둡니다(새 틀은 모든 단계에 오른쪽이 있다).')
    return dict(name=name, say=say, do=do, side=right, answer=[a['text'] for a in asks], care=care, tip=tip, ai=ai, group=group)


def page(no, title, lead, ready, steps, start=1):
    """가이드 한 쪽 HTML. no = 영상 번호(「3-5」 — 학생이 클래스룸 · 노션에서 보는 번호와 이름이 같다), start = 첫 단계 번호."""
    g = T.Guide(no, title, lead, ready, start=start)
    for s in steps:
        if s['group']:
            g.group(s['group'])
        g.step(s['name'], s['say'], s['do'], s['side'], answer=s['answer'], care=s['care'], tip=s['tip'])
    return g.html()


HEADING = re.compile(r'<section class="step" id="s(\d+)"><div class="txt"><h2><span class="num">\d+</span><span>(.*?)</span></h2>')


def headings(text):
    """새 틀 가이드의 단계 이름 차례(글 안 표시 태그를 걷고 풀어 쓴 글) — verify_packages · 강사 참조 시험이 랩 정의의 단계와 견준다."""
    return [html.unescape(re.sub(r'<[^>]+>', '', name)) for _, name in HEADING.findall(text)]


def first_number(text):
    """첫 단계 번호 — 실전반 추가 단계 가이드가 실습 가이드 다음 번호부터 세는지 본다."""
    m = HEADING.search(text)
    return int(m[1]) if m else None
