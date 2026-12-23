"""코딩 랩 가이드를 학생 가이드의 새 틀(제작도구/가이드/가이드틀.py — 사용자 확정 2026-12-14 「좋아」)로 그린다. 랩 생성기가 단계를 step()으로 적고 page()로 HTML 한 쪽을 받는다.

새 틀의 단계는 모두 같은 자리 · 같은 차례다 — 왼쪽은 번호와 제목 → 설명(say) → 할 일(do, 색 줄 하나) → 정답 보기 → 조심(care) · 확인(tip), 오른쪽은 명령 창 · 파일 · 표.
코딩 랩에서 그 자리에 놓는 것(코딩랩 「랩 가이드」):
- say: 이 단계에서 무엇을 왜 하는지와, 학생이 자기 말로 부탁을 짤 재료(정할 것 · 내가 정해 줄 것). 그대로 보내면 끝나는 글은 쓰지 않는다 — 그 글은 정답 보기에만.
- do: 지금 할 일 하나 — 대개 Codex에게 부탁하기나 명령 실행. [('창 이름', '할 일') …]로 적으면 지금 어느 창인지가 단계 맨 앞에 보인다(가이드틀 「창 이름」).
- paste: 학생이 옮겨 칠 말(에이전트에게 하는 말) — 복사 칸으로 준다. 터미널 그림 속 글자만으로는 복사할 수 없다.
- asks: 강사가 영상에서 보내는 부탁 글(session2_requests.ask) — 정답 보기에 글 그대로 접어 둔다. 부탁 글 속 구절의 까닭(why)은 영상 · 강의가 풀어 여기 싣지 않는다.
- run: (명령, 나온 결과) — 결과는 시험이나 녹화에서 본 글이다(가이드 「모든 가이드에 걸리는 것」). 명령 앞에 볼 사진은 side에, 명령을 돌린 뒤 보이는 화면은 seen에 shot으로 둔다(할 일과 같은 차례가 된다).
- tip: 다 했는지 보는 「확인」과, 마지막 단계의 「내 말로 되짚기」 · 보관.
- take: 녹화 단계표가 이 단계의 부탁 글 · 쿼리를 부르는 절 번호(「08」). 녹화한 뒤 가이드 단계를 나누거나 합쳐 번호가 달라졌을 때만 적는다 — 적지 않으면 가이드의 단계 번호다. 같은 절 번호의 부탁은 단계를 넘어 이어 센다(08-1 · 08-2, 단계실행.mjs 가이드읽기).
단계 이름은 랩 정의의 그 단계 이름이고(verify_packages가 package-index의 guide_steps와 견준다 — headings), 실전반 추가 단계 가이드는 start로 번호를 잇는다.
"""
from pathlib import Path
import html
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '가이드'))
import 가이드틀 as T  # noqa: E402

term, table, file, shot, later = T.term, T.table, T.file, T.shot, T.later      # 오른쪽 칸 — 생성기가 이 이름으로 쓴다

SCENES = Path(__file__).resolve().parents[1] / '가이드/장면'
# 어느 랩에서나 같은 화면 — 실제 Windows PC에서 찍은 것(1-4는 1회차 설치 가이드, 첫화면은 2회차 첫 랩의 폴더 열기). 이름: (사진, 자르기, [테두리 …], 무슨 화면)
SCREENS = {'폴더 열기': ('1-4/23-open-folder.webp', (0, 0, 440, 266), [(46, 6, 112, 40), (72, 204, 420, 238)], 'VS Code의 파일 메뉴에 있는 폴더 열기'),
           '제한 모드': ('첫화면/제한모드.webp', None, [(511, 3, 566, 27)], 'VS Code 맨 위의 제한 모드 줄과 Manage'),
           '신뢰': ('첫화면/신뢰.webp', (0, 250, 470, 455), [(180, 398, 278, 433)], '신뢰 화면의 Trust 단추'),
           '새 대화': ('1-4/29-reply.webp', (1338, 36, 1916, 186), [(1398, 48, 1468, 82), (1868, 88, 1904, 122)], 'Codex 탭과 새 대화를 여는 연필 모양 단추'),
           '도커': ('1-4/31-engine.webp', (0, 800, 480, 898), [(4, 858, 176, 898)], 'Docker Desktop 왼쪽 아래의 Engine running'),
           '새 터미널': ('1-4/24-terminal.webp', (430, 0, 1136, 206), [(446, 70, 716, 104), (722, 70, 1128, 104)], '터미널 메뉴의 새 터미널')}


def screen(name):
    """어느 랩에서나 같은 화면 한 장(SCREENS)."""
    path, crop, boxes, alt = SCREENS[name]
    return shot(SCENES / path, crop, boxes, alt)


def row(name, text):
    """table(…)에 든 줄 하나의 HTML — 실전반 판에만 있는 폴더 표 줄(project_layout.Share의 가이드 조각)을 통합반 판에서 뺄 때 쓴다."""
    whole = table((name, text))
    return whole.removeprefix('<table>').removesuffix('</table>')


def step(name, say, do='', *, run=(), browser=(), side=(), seen=(), asks=(), paste='', care='', tip='', ai=0, group='', part='', take=''):
    """단계 하나. run = [(명령, 나온 결과) …] → 오른쪽 명령 창(차례대로), side = 그 밖의 오른쪽(표 · 파일 · 사진 — 명령 창보다 위),
    browser = [(Neo4j Browser 쿼리, 나온 결과) …] → 명령 창 뒤의 쿼리 창(녹화 도구가 Browser 글로 읽는다), asks = 부탁(session2_requests.ask) → 정답 보기, ai = 이 단계에서 Codex에게 보내는 부탁 수(사람 환산 셈), group = 이 단계부터 묶을 목차 이름,
    part = 이 단계부터 다른 영상일 때 본문과 목차에 두는 가르는 줄(「7-3 오후」), seen = 명령 · 쿼리를 돌린 뒤 보이는 화면(오른쪽 맨 아래), take = 녹화 단계표가 부르는 절 번호(위 머리말)."""
    right = [*side, *(term(cmd, out) for cmd, out in run), *(term(q, out, 'Browser') for q, out in browser), *seen]
    if not right:
        raise ValueError(f'「{name}」: 오른쪽이 빈 단계입니다 — 명령 창 · 파일 · 표 가운데 하나를 둡니다(새 틀은 모든 단계에 오른쪽이 있다).')
    return dict(name=name, say=say, do=do, side=right, answer=[a['text'] for a in asks], paste=paste, care=care, tip=tip, ai=ai, group=group, part=part, take=take)


def page(no, title, lead, ready, steps, start=1, done=(), goal=''):
    """가이드 한 쪽 HTML. no = 영상 번호(「3-5」 — 학생이 클래스룸 · 노션에서 보는 번호와 이름이 같다), start = 첫 단계 번호, done · goal = 첫머리의 완성 기준과 완성된 화면(가이드틀)."""
    g = T.Guide(no, title, lead, ready, start=start, done=done, goal=goal)
    for s in steps:
        if s['part']:
            g.part(s['part'])
        if s['group']:
            g.group(s['group'])
        g.step(s['name'], s['say'], s['do'], s['side'], paste=s['paste'], answer=s['answer'], care=s['care'], tip=s['tip'])
        if s['take']:
            g.body[-1] = g.body[-1].replace(f' id="s{g.n}">', f' id="s{g.n}" data-take="{s["take"]}">', 1)
    return g.html()


HEADING = re.compile(r'<section class="step" id="s(\d+)"[^>]*><div class="txt">(?:<span class="at">.*?</span>)?<h2><span class="num">\d+</span><span>(.*?)</span></h2>')


def headings(text):
    """새 틀 가이드의 단계 이름 차례(글 안 표시 태그를 걷고 풀어 쓴 글) — verify_packages · 강사 참조 시험이 랩 정의의 단계와 견준다."""
    return [html.unescape(re.sub(r'<[^>]+>', '', name)) for _, name in HEADING.findall(text)]


def first_number(text):
    """첫 단계 번호 — 실전반 추가 단계 가이드가 실습 가이드 다음 번호부터 세는지 본다."""
    m = HEADING.search(text)
    return int(m[1]) if m else None
