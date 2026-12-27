"""2회차 기능 랩(설계 랩 ontology-lab · 그래프 랩 graph-lab)의 강사 참조 시험 — 코딩랩 길 5 표 ①. 학생 ZIP을 새 폴더에 풀어 학생 조건으로 돌린다.

수업 모델은 부르지 않는다. 설계 랩의 draft를 키 없이 돌려 보낼 부탁 글을 남기게 한 뒤, 그 부탁의 답으로 강사가 쓴 JSON을 llm_client.paste(학생이 키 없이
채팅에서 받은 답을 남기는 길과 같은 함수)로 응답 기록에 남기고 다시 돌린다 — 받은 답을 표로 옮기고 질문마다 답할 길을 보이는 제공 코드를 재는 시험이다.
수업 모델이 실제로 그런 답을 내는지는 유료 시험(가이드 부탁 그대로 · 리허설)이 잰다.

반마다 실습 ZIP을 받는다 — 통합반 ZIP은 실전반 ZIP에서 실전반 몫(extra/ · 규칙 파일의 extra 줄 · 가이드 폴더 표의 extra 줄 · 그래프 랩의 add)을 뺀 판이다
(build_session2_projects 머리). 실전반 ZIP으로 한 번에 공통 단계와 실전반이 랩 끝에 더 하는 단계(extra/의 자료를 쓰는 단계)까지 보고, 공통 단계의 두 자리(설계 4 · 그래프 3)에서
통합반 ZIP의 받은 파일로 바꾼 사본이 같은 명령에 같은 화면 · 같은 파일을 내는지 본다(as_integrated).
 0. 실전반: 받은 폴더 맨 위 extra/가 생성기가 정한 그대로이고, extra/ 밖(받은 원자료 · 앱 · 규칙 · 가이드)에 새 설비 코드 · 새 질문 글이 없다(build_session2_projects.extra_errors).
    통합반: 받은 폴더 · 가이드에 실전반 몫이 하나도 없고(project_layout.integrated_errors), 실전반 ZIP에서 실전반 몫을 뺀 것과 바이트까지 같다(project_layout.same_zip).
설계 랩(ontology-lab.zip):
 1. 받은 그대로 python run.py가 원자료 표를 보이고(짧은 표는 모두, 긴 표는 앞의 몇 줄), python run.py draft가 빈 기능의 그 파일:줄을 짚고 멈춘다. 출력 글자표 줄을 지운 사본은
    학생 조건이 잡는다. LLM을 부르는 줄은 낸 영상 · 가이드 사진이 짚는 그 줄(ASK_LINE)에 하나만 있다.
 2. 강사 기능 · 기준 · 질문 셋 · 맞는 답을 넣고 키 없이 draft → 키를 넣으라는 말로 멈추고 보낼 부탁 글을 남긴다.
 3. 질문 셋 몫 강사 답(```json 울타리 안) → 질문 셋 모두 답할 길 있음, 스키마 표가 답과 같다.
 4. 질문 4를 더하고 설치일이 없는 답 → 질문 4에 답할 길이 없다고 짚는다. 그 부탁에는 직전 초안의 표 셋이 실렸다(처음 부탁에는 없다). 기준에 한 줄을 더해
    부탁을 바꾸고 설치일까지 든 답 → 네 질문 모두 길 있음, 「직전 초안과 달라진 곳」에 설치일이 보인다. 아무것도 고치지 않고 다시 돌리면 직전에 보낸 부탁을
    그대로 보내 받아 둔 답을 쓴다(새로 묻지 않는다). 통합반 판 사본에서 python run.py와 draft를 돌려도 화면과 보낸 부탁 글이 같다(제공 코드는 extra/를 읽지 않는다).
 5. 꼴이 깨진 답(JSON으로 읽히지 않음 · 「관계」 묶음 빠짐) → 그 까닭과 받은 답의 자리를 짚고 멈춘다. 꼴을 어긴 맞는 답 표는 보내기 전에 멈춘다.
    답 길이 한도에서 잘린 답(finish_reason length)은 표로 옮기려 하지 않고 잘렸다고 멈춘다.
 6. 다른 맞는 판(설비 모델을 클래스 대신 설비의 속성으로) → 네 질문 모두 길 있음.
 7. 같은 꼴의 처음 보는 자료(다른 공장의 기계 · 공구 표와 질문) → 강사 기능을 고치지 않고 그 자료로 부탁을 짓고(부탁에 이 공장의 이름이 없다), 그 답으로 길이 선다.
 실전반 8. 09 · 10절의 부탁이 만들 질문 목록 · 답안지(질문 5와 extra/new_unit/의 새 설비 몫)와 그 답 → 다섯 질문 모두 길 있음 · 계통 속성(system).
 9. 쓸 수 없는 초안을 받은 뒤 같은 명령(reask) — 이 PC의 가짜 LLM 서버(fake_llm)로, 학생처럼 키가 든 .env에서 실제로 보내고 받는다. 자료형을 읽을 수 없는 답 · JSON이 깨진 답 ·
    답할 길이 없는 질문이 있는 답 · 길이 한도에서 잘린 답 · 빈 답 뒤에는 같은 명령이 새로 묻고(서버에 닿지 못했으면 그다음 실행이), 멀쩡한 답 뒤에는 다시 보내지 않는다. 두 번 다 쓸 수
    없으면 더 보내지 않고 글을 고치라고 알리며, 글을 고치면 다시 받는다. 읽을 수 없는 표는 output/schema/와 다음 부탁의 「직전 초안」에 들지 않는다. 앞 판의 코드로 만들다 만 폴더에서도 새로 묻는다.
    새로 묻게 하는 줄을 지운 사본에서는 틀린 답이 되풀이되는 것을 이 확인이 잡는다.
10. 반 전체가 한꺼번에 보내 거절당할 때(같은 가짜 서버, 쉬는 시간만 짧게 바꾼 사본) — 자리가 없다는 거절(429)과 잠깐 못 받은 것(5xx) 뒤에는 저절로 쉬었다 다시 보내 명령 하나로 초안까지
    가고, 끝내 풀리지 않으면 정한 횟수에서 까닭을 알리고 멈춘다. 돈 한도 · 키 · 접속 주소는 바로 멈춘다. 거절은 「같은 글 두 번」에 세지 않는다. 쉬는 시간은 모두 더해 1분에서 2분 사이이고
    사람마다 다르다. 답 없이 연결을 끊는 서버에도 파이썬 오류 글이 아니라 까닭이 보인다.
그래프 랩(graph-lab.zip) — 실제 랩 DB를 띄운다:
 1. python run.py가 받은 스키마(data/model/)를 밝히고, 빈 매핑 표로 load하면 넣지 않고 매핑 표가 비었다고 알린다.
 2. 강사 매핑 표로 load → 원자료에서 따로 센 수만큼 들어가고, 다시 load해도 늘지 않는다. 가이드의 Browser 쿼리(넣은 그래프 보기 단계)가 가이드가 말한 대로 나온다.
 3. 강사 질문 쿼리로 ask → 물을 값마다 랩 DB의 답이 참값과 뜻이 같다. 학교 · 회사망 PC처럼 프록시만 걸리고 NO_PROXY가 없어도(가짜 프록시) db · load · ask가
    프록시를 거치지 않고 랩 DB(127.0.0.1)에 닿고, 쿼리 보내기를 urlopen으로 되돌린 사본은 같은 조건에서 프록시로 새어 멈춘다(확인이 결함을 잡는다).
    약한 모델의 Codex가 실제로 쓴 꼴(쿼리 끝의 ;를 빠뜨림 · 질문 목록을 쿼리 앞에 옮겨 적음)로 바꿔도 네 질문이 모두 같은 답이고, 번호 줄이 없으면 무엇을 부탁할지 알린다.
    통합반 판 사본에서 python run.py · load · ask를 돌려도 화면과 만든 쿼리가 같고(제공 코드는 extra/를 읽지 않는다), 그 사본에는 add 명령이 없다(실전반 몫).
 4. 매핑을 망가뜨리면(구성 요소 식별자를 이름만으로 → 카디널리티 · 관계 줄의 식별자 꼴이 클래스와 다름 · 이을 대상 없음 · 필수 속성 줄 빠짐 · 없는 열)
    넣지 않고 까닭을 짚는다 — 랩 DB의 수는 그대로다.
 5. 매핑 한 줄을 바꾸면(한계 줄 빼기 → clear → load) 질문 4의 답이 따라 바뀐다.
 6. 이 폴더에서 draft로 받은 초안의 표를 읽을 수 없으면 look은 그대로 받은 스키마(data/model/)를 쓴다. 다시 뽑으면 look · load가 output/schema/를 넣는다고 밝히고,
    같은 스키마면 다시 넣어도 늘지 않는다.
 실전반 7. 09절 부탁이 하는 대로 extra/의 넓힌 판(스키마 표 넷 · 질문 목록 · 답안지)을 제자리(data/model/ · app/features/)에 넣으면 매핑 표를 고치기 전
    load는 계통 줄이 없다고 넣지 않고 멈춘다. 매핑 표에 계통 줄 · 질문 5 쿼리를 더해 load → 노드 · 관계는 늘지 않고 계통 속성(system)만 붙는다.
    add(extra/new_unit/) → 새 설비만큼 늘고 함께 쓰는 Model · Part는 그대로, 다섯 질문 모두 참값과 같다.
 8. 같은 꼴의 처음 보는 자료(다른 공장의 표 · 스키마 · 매핑 · 쿼리)로 틀을 고치지 않고 넣고 묻는다.
가이드(새 틀 — lab_guide): 두 랩 모두, 가이드 명령 창의 결과(session2_design_lab · session2_graph_lab의 SHOWN — 「…」는 줄인 자리)가 위 차례에서 같은 명령의
실제 출력에 그 차례로 있고 학생이 받는 가이드(ZIP 안 · 실전반 가이드)에 그 글 그대로 실렸는지 본다(guide_shown). 명령 창의 값 하나를 일부러 틀리게 바꾼 글을
그 대조가 잡는지도 본다(guide_selftest — 못 잡으면 대조가 없는 것과 같다).
끝나면 이 시험이 띄운 랩 DB 컨테이너를 익명 볼륨째 지운다. 기록: <out>/result.json(확인마다 통과 · 본 것) · <out>/화면.md(학생 명령마다 터미널 화면).

python reference/session2_feature_trials.py <실전반 ontology-lab.zip | graph-lab.zip> --integrated <통합반 같은 랩 ZIP> --out 작업/<작업 폴더>/검사/<새 이름>
"""
from pathlib import Path
import argparse
import collections
import contextlib
import csv
import html
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import types
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_session2_projects as B      # noqa: E402 — extra 검사(extra_errors) · 표식(MARKS)과 랩 정의(LABS)
from project_layout import integrated_errors, same_zip      # noqa: E402 — 통합반 판 검사(실전반 몫이 남지 않았나 · 실전반에서 몫을 뺀 것과 같은가)
import lab_frame as F      # noqa: E402
import session2_feature_answers as A      # noqa: E402
from session2_project_trials import command      # noqa: E402 — 학생 조건(UTF-8 모드 꺼짐 · cp949 파이프)으로 랩 명령을 돌린다

UTF8 = {'PYTHONUTF8': '1', 'PYTHONDONTWRITEBYTECODE': '1'}      # 시험이 랩 안에서 돌리는 제 코드(붙여 넣기 · DB 묻기) — 학생 명령이 아니다
NO_KEY = '키가 없어 LLM에 보내지 않았어요'
ALL_PATHS = '모두 스키마에 답할 길이 있어요'
AGAIN = '같은 명령을 한 번 더 실행하면 LLM에게 새로 받습니다'      # 쓸 수 없는 초안을 처음 받았을 때 · 두 번 다 받았을 때 화면이 알리는 말(draft.py RETRY · USED_UP)
USED_UP = '같은 글로 두 번 받았는데 제대로 된 초안이 오지 않았어요'
# LLM을 부르는 줄 — 낸 영상(06-2 「draft.py의 218번째 줄이래요 … 바로 이 한 줄이에요」)과 웹 가이드 2-5 6번 사진 · 현장 대본이 이 줄을 짚는다. 줄이 밀리거나 부르는 줄이 둘이 되면
# 학생의 Codex가 다른 자리를 댄다
ASK_LINE = (218, '        reply = llm_client.ask(request)')


# ───────────── 공통 ─────────────
SCREENS = []      # 학생 명령의 터미널 화면 (폴더, 명령, 출력) — 차례대로, main이 화면.md로 남긴다(멈춤 · 검토가 실행기 화면을 읽는 자리)


def run(folder, *args, ok=True):
    output = command(folder, *args, ok=ok)
    SCREENS.append((folder.name, 'python ' + ' '.join(a for a in args if a != '--no-open'), output))
    return output


EXTRA = A.DD.EXTRA_FOLDER


def extra_kept(book, base, kind):
    """0 — 받은 폴더(ZIP을 푼 그대로, 옆에 가이드)의 extra/가 생성기 그대로이고 extra/ 밖에 새지 않았나."""
    found = B.extra_errors(base, B.LABS[kind])
    listed = sorted(p.relative_to(base).as_posix() for p in (base / EXTRA).rglob('*') if p.is_file())
    book.check(f'0 받은 폴더 맨 위 {EXTRA}/가 생성기 그대로 · {EXTRA}/ 밖(원자료 · 앱 · 규칙 · 가이드)에 새 설비 · 새 질문 없음', not found and listed, found or listed)


def integrated_kept(book, practical, integrated, kind, out):
    """0 — 통합반 ZIP을 푼 폴더 · 가이드에 실전반 몫이 하나도 없고, 실전반 ZIP에서 실전반 몫을 뺀 것과 바이트까지 같은가."""
    base = unzip(integrated, out)
    found = integrated_errors(base, B.LABS[kind].share(), B.MARKS)
    try:
        same_zip(practical, integrated, base.name, B.LABS[kind].share())
        differ = ''
    except ValueError as why:
        differ = str(why)
    book.check(f'0 통합반 ZIP — 실전반 몫({EXTRA}/ · extra 줄 · 추가 단계 명령) 없음 · 실전반 ZIP에서 실전반 몫을 뺀 것과 같음', not found and not differ, found or differ)


def as_integrated(folder, book, label, commands, practical, integrated, files=()):
    """통합반 판 사본에서 같은 학생 명령을 돌려 화면과 남긴 파일이 같은지 — 공통 단계의 제공 코드가 실전반 몫(extra/ · 추가 단계 명령)에 기대지 않는지 잰다.
    사본 = 지금 폴더(학생 파일 · 결과 · 랩 DB 연결 그대로)에서 실전반 ZIP에만 있는 파일을 지우고, 받은 파일(app/features/ 밖)을 통합반 ZIP의 것으로 바꾼 것.
    사본은 같은 랩 DB 연결(.lab_connection.json)을 쓴다. → 사본 폴더(부른 쪽이 더 쓰고 지운다)."""
    twin = folder.with_name(folder.name + '-integrated')
    shutil.copytree(folder, twin, ignore=shutil.ignore_patterns('__pycache__'))
    with zipfile.ZipFile(practical) as a, zipfile.ZipFile(integrated) as b:
        root = a.namelist()[0].split('/')[0]
        mine = {n[len(root) + 1:] for n in a.namelist() if n.startswith(root + '/') and not n.endswith('/')}
        theirs = {n[len(root) + 1:]: b.read(n) for n in b.namelist() if n.startswith(root + '/') and not n.endswith('/')}
    for rel in sorted(mine - set(theirs)):
        (twin / rel).unlink(missing_ok=True)
    if (twin / EXTRA).exists():
        shutil.rmtree(twin / EXTRA)
    for rel, data in theirs.items():
        if not rel.startswith('app/features/'):
            (twin / rel).write_bytes(data)
    def plain(text, where):      # 화면에 그 폴더의 절대 경로가 찍히면 같은 자리로 본다
        for form in (str(where.resolve()), where.resolve().as_posix()):
            text = text.replace(form, '<랩>')
        return text
    seen, ok = {}, True
    for args in commands:
        mine_out, theirs_out = run(folder, *args), run(twin, *args)
        same_screen = plain(mine_out, folder) == plain(theirs_out, twin)
        ok &= same_screen
        seen[' '.join(a for a in args if a != '--no-open')] = '같음' if same_screen else {'실전반 판': mine_out[-400:], '통합반 판': theirs_out[-400:]}
    for name in files:
        same_file = (folder / name).read_bytes() == (twin / name).read_bytes()
        ok &= same_file
        seen[name] = '같음' if same_file else '다름'
    book.check(f'{label} 통합반 판 사본에서도 화면 · 남긴 파일이 같음(공통 단계의 제공 코드는 실전반 몫에 기대지 않음)', ok and not (twin / EXTRA).exists(), seen)
    return twin


def put_in_place(folder):
    """07 이어서의 부탁이 Codex에게 시키는 일을 그대로 — extra/의 넓힌 판(스키마 표 · 질문 목록 · 답안지)을 지금 쓰는 자리에 넣는다. → 넣은 자리 목록."""
    placed = {}
    for path in sorted((folder / EXTRA).rglob('*')):
        inner = path.relative_to(folder / EXTRA).as_posix()
        if path.is_file() and not inner.startswith(A.DD.NEW_FOLDER + '/'):
            target = f'data/{inner}' if inner.startswith('model/') else f'app/features/{inner}'
            (folder / target).write_bytes(path.read_bytes())
            placed[target] = inner
    return placed


def unzip(archive, out):
    with zipfile.ZipFile(archive) as z:
        z.extractall(out)
    folders = [p for p in out.iterdir() if p.is_dir()]
    if len(folders) != 1:
        raise SystemExit(f'{archive}: 랩 폴더 하나가 아닙니다 — {folders}')
    return folders[0]


def write(folder, files):
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')


def empty_data(folder):
    for path in list((folder / 'data').iterdir()):
        shutil.rmtree(path) if path.is_dir() else path.unlink()


def own(folder, code, stdin='', *args):
    """시험의 제 코드를 그 랩 폴더에서 돌린다(랩의 app 꾸러미를 쓴다) → 표준 출력."""
    r = subprocess.run([sys.executable, '-c', code, *args], cwd=folder, input=stdin.encode('utf-8'), capture_output=True, env=os.environ | UTF8)
    if r.returncode:
        raise AssertionError((str(folder), code[:80], r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace')))
    return r.stdout.decode('utf-8')


class Book:
    """시험 기록 — 확인마다 (이름, 통과, 본 것)."""

    def __init__(self):
        self.items = []

    def check(self, name, ok, seen):
        self.items.append({'확인': name, '통과': bool(ok), '본 것': seen})
        print(f'{"통과" if ok else "불일치"} — {name}' + ('' if ok else f'\n    {json.dumps(seen, ensure_ascii=False)[:600]}'))
        return ok


def shown_in(shown, text):
    """가이드 명령 창의 결과(「…」는 줄인 자리)가 실제 출력에 그 차례로 있는가 → 실제 출력에서 찾지 못한 첫 줄(다 있으면 None).
    「…」 밖의 줄을 실제 출력 줄에서 차례대로 찾는다(3회차 reference/session3_trials.shown_in과 같은 셈)."""
    lines, i = text.splitlines(), 0
    for want in (line for line in shown.split('\n') if line != '…'):
        while i < len(lines) and lines[i] != want:
            i += 1
        if i == len(lines):
            return want
        i += 1
    return None


def guide_shown(book, kind, key, text, page):
    """가이드 명령 창 하나(랩 정의의 SHOWN[key] — 강사 판을 단계 차례대로 넣어 돌린 출력에서 옮긴 글)가 이 시험의 실제 출력에 그 차례로 있고,
    학생이 받는 가이드(page — HTML)에 그 글 그대로 실렸는가. 표 읽기 · 화면 글이 바뀌어 가이드에 옛 출력이 남으면 여기서 걸린다."""
    shown = B.LABS[kind].SHOWN[key]
    missing = shown_in(shown, text)
    in_page = html.escape(shown, quote=False) in page
    book.check(f'가이드 {key} 명령 창 = 실제 출력(「…」 밖의 줄이 그 차례로) · 가이드에 그 글 그대로', missing is None and in_page,
               {'실제 출력에 없는 줄': missing, '가이드에 실림': in_page})


def guide_selftest(book, kind, key, text, old, new):
    """자가시험 — 명령 창의 값 하나를 일부러 틀리게 바꾸면 위 대조(shown_in)가 잡는가. 못 잡으면 이 대조는 명령 창을 재지 못하는 것이다."""
    shown = B.LABS[kind].SHOWN[key]
    assert shown.count(old) == 1, (kind, key, old)
    book.check(f'가이드 대조 자가시험 — 명령 창 {key}의 「{old}」를 「{new}」로 바꾸면 실제 출력과 다르다고 잡음', shown_in(shown.replace(old, new), text) is not None,
               f'{old} → {new}')


def lines_with(output, *marks):
    return [line.strip() for line in output.splitlines() if any(m in line for m in marks)]


PROXY_ENV = ('HTTP_PROXY', 'http_proxy', 'HTTPS_PROXY', 'https_proxy')
NO_PROXY_ENV = ('NO_PROXY', 'no_proxy')


@contextlib.contextmanager
def proxied():
    """학교 · 회사망 PC처럼 프록시만 걸리고 NO_PROXY는 없는 조건(2026-12-11 실측 — 파이썬은 이때 127.0.0.1 · localhost 요청까지 프록시로 보낸다).
    가짜 프록시가 받은 요청을 적고 502로 답한다 → 그 목록. 학생 명령(command)은 부를 때의 os.environ을 물려받으므로 이 안에서 부른 명령이 이 조건으로 돈다."""
    seen = []

    class Proxy(http.server.BaseHTTPRequestHandler):
        def answer(self):
            seen.append(self.requestline)
            self.send_response(502)
            self.send_header('Content-Length', '0')
            self.end_headers()
        do_GET = do_POST = do_PUT = do_DELETE = do_CONNECT = answer

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Proxy)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    kept = {k: os.environ.get(k) for k in PROXY_ENV + NO_PROXY_ENV}
    os.environ.update({k: f'http://127.0.0.1:{server.server_port}' for k in PROXY_ENV})
    for k in NO_PROXY_ENV:
        os.environ.pop(k, None)
    try:
        yield seen
    finally:
        for k, v in kept.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        server.shutdown()
        server.server_close()


def tried(folder, *args):
    """학생 명령 하나 → (출력, 성공했나). 실패해도 시험을 멈추지 않고 그 화면을 돌려준다(프록시 확인 · 되돌린 사본이 쓴다)."""
    try:
        return run(folder, *args), True
    except AssertionError as e:
        return json.dumps(e.args[0], ensure_ascii=False)[-600:], False


FAKE_KEY = 'trial-key-0000'
Refuse = collections.namedtuple('Refuse', 'code message kind', defaults=('None',))      # fake_llm이 답 대신 돌려줄 거절 — HTTP 번호 · 서버가 적는 설명 · 종류
CROWDED = Refuse(429, 'litellm.RateLimitError: AnthropicException - Number of concurrent requests has exceeded your rate limit', 'throttling_error')


@contextlib.contextmanager
def fake_llm():
    """이 PC의 가짜 LLM 서버(OpenAI 호환) → llm. llm.replies에 넣어 둔 답(글 · (글, 끝난 까닭) · 거절 Refuse · 답 없이 연결을 끊는 None)을 차례로 돌려주고 마지막 답은 되풀이한다.
    받은 요청은 llm.got에 쌓이고, llm.env는 그 서버에 닿는 .env 글이다. 돈이 들지 않는다."""
    llm = types.SimpleNamespace(replies=[], got=[], env='')

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            llm.got.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            reply = llm.replies.pop(0) if len(llm.replies) > 1 else llm.replies[0]
            if reply is None:
                self.close_connection = True
                return
            if isinstance(reply, Refuse):
                body = json.dumps({'error': {'type': reply.kind, 'message': reply.message, 'code': str(reply.code)}}).encode('utf-8')
            else:
                text, finish = reply if isinstance(reply, tuple) else (reply, 'stop')
                body = json.dumps({'model': 'fake', 'choices': [{'finish_reason': finish, 'message': {'content': text}}]}).encode('utf-8')
            self.send_response(reply.code if isinstance(reply, Refuse) else 200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    llm.env = f'OPENAI_BASE_URL=http://127.0.0.1:{server.server_port}/v1\nLLM_API_KEY={FAKE_KEY}\nLLM_MODEL=coding\n'
    try:
        yield llm
    finally:
        server.shutdown()
        server.server_close()


def either(folder, *args):
    """학생 명령 하나 → 화면 글. 끝 코드를 가리지 않는다(화면과 보낸 횟수로 재는 확인이 쓴다). 글자표 문제는 그대로 멈춘다."""
    try:
        return run(folder, *args)
    except AssertionError as e:
        if not isinstance(e.args[0][2], int):
            raise
        SCREENS.append((folder.name, 'python ' + ' '.join(args), e.args[0][3]))
        return e.args[0][3]


# ───────────── 설계 랩 ─────────────
def reply_of(texts, fence=True):
    """스키마 표 넷 {파일 이름: 글} → 수업 모델이 낼 답(run.py 맨 위 설명의 JSON 꼴). fence면 앞 말과 ```json 울타리를 붙인다(모델이 흔히 그렇게 답한다)."""
    rows = {name: list(csv.DictReader(io.StringIO(text))) for name, text in texts.items()}
    split = lambda text, sep: [x.strip() for x in text.split(sep) if x.strip()]
    data = {'클래스': [{'이름': r['클래스'], '의미': r['의미'], '식별자': r['식별자'], '까닭': r['까닭']} for r in rows['classes.csv']],
            '속성': [{'클래스': r['클래스'], '이름': r['속성'], '자료형': r['자료형'], '필수': r['필수'], '까닭': r['까닭']} for r in rows['properties.csv']],
            '관계': [{'이름': r['관계'], '시작': r['시작'], '종료': r['종료'], '카디널리티': r['카디널리티'], '까닭': r['까닭']} for r in rows['relations.csv']],
            '질문': [{'번호': int(r['번호']), '출발': r['출발'], '따라갈_관계': split(r['따라갈_관계'], '→'), '조건': split(r['조건'], ';'),
                     '볼_것': split(r['볼_것'], '|')} for r in rows['paths.csv']]}
    body = json.dumps(data, ensure_ascii=False, indent=2)
    return f'질문마다 답할 길까지 적은 스키마 초안입니다.\n```json\n{body}\n```' if fence else body


def drop(texts, file, starts):
    """스키마 표 하나에서 그 머리로 시작하는 줄을 뺀 사본."""
    out = dict(texts)
    out[file] = ''.join(line for line in texts[file].splitlines(True) if not any(line.startswith(s) for s in starts))
    return out


def only_numbers(csv_text, numbers):
    """맞는 답 표에서 그 질문 번호의 줄만(맨 위 # 안내 줄들과 머리 줄은 둔다)."""
    lines = csv_text.splitlines(True)
    top = next(i for i, line in enumerate(lines) if not line.startswith('#')) + 1      # 안내 줄들 + 머리 줄
    return ''.join(lines[:top] + [line for line in lines[top:] if int(line.split(',', 1)[0]) in numbers])


def questions_of(numbers):
    return A.QUESTIONS_HEAD + '\n' + ''.join(f'{n}. {A.QUESTIONS[n]}\n' for n in numbers)


def draft_with(folder, reply, ok=True):
    """키 없이 draft → 부탁 글이 남음 → 그 부탁의 답으로 reply를 붙여 넣음 → 다시 draft. (첫 출력, 둘째 출력, 요청 해시)."""
    first = run(folder, 'run.py', 'draft', '--no-open', ok=False)
    waiting = sorted((folder / 'output/model_requests').glob('*.md'), key=lambda p: p.stat().st_mtime_ns)
    digest = waiting[-1].stem
    own(folder, "import sys; sys.path.insert(0, '.'); from app.utils import llm_client as L; L.configure('.', project=True); L.paste(sys.argv[1], 'trial-instructor')",
        reply, digest)
    return first, run(folder, 'run.py', 'draft', '--no-open', ok=ok), digest


def table_rows(text):
    return sorted(tuple(c.strip() for c in row) for row in list(csv.reader(io.StringIO(text)))[1:])


def schema_now(folder):
    return {name: table_rows((folder / 'output/schema' / name).read_text(encoding='utf-8')) for name in A.SCHEMA}


# 같은 꼴의 처음 보는 자료 — 다른 공장의 기계 · 공구(이 공장의 이름 · 칸이 하나도 없다)
NEW_DATA = {
    'data/machines.csv': '기계번호,라인,도입일\nM-1,가공1,2019-03-01\nM-2,가공1,2021-06-15\nM-3,가공2,2018-11-20\n',
    'data/tools.csv': '기계번호,공구,공구코드\nM-1,주축 공구,T-10\nM-1,보조 공구,T-20\nM-2,주축 공구,T-10\nM-2,보조 공구,T-30\nM-3,주축 공구,T-20\n',
    'data/tool_types.csv': '공구코드,공구명\nT-10,엔드밀 10mm\nT-20,드릴 6mm\nT-30,탭 M8\n',
}
NEW_QUESTIONS = (A.QUESTIONS_HEAD + '\n1. 기계마다 어떤 공구가 달려 있는가.\n2. 어느 공구 종류를 어느 기계의 어느 공구 자리가 쓰는가.\n'
                 '3. 어느 날보다 먼저 들인 기계는 어떤 공구 종류를 쓰는가.\n')
NEW_EXPECTED = (A.EXPECTED_HEAD + '\n번호,물을_값,답,근거\n'
                '1,M-1,주축 공구,tools.csv 기계번호 M-1 · 공구 주축 공구\n1,M-1,보조 공구,tools.csv 기계번호 M-1 · 공구 보조 공구\n'
                '1,M-2,주축 공구,tools.csv 기계번호 M-2 · 공구 주축 공구\n1,M-2,보조 공구,tools.csv 기계번호 M-2 · 공구 보조 공구\n'
                '2,드릴 6mm,M-1 | 보조 공구,tools.csv 공구코드 T-20\n2,드릴 6mm,M-3 | 주축 공구,tools.csv 공구코드 T-20\n'
                '3,2020-01-01,M-1 | 엔드밀 10mm,machines.csv 기계번호 M-1\n3,2020-01-01,M-1 | 드릴 6mm,machines.csv 기계번호 M-1\n'
                '3,2020-01-01,M-3 | 드릴 6mm,machines.csv 기계번호 M-3\n')
NEW_SCHEMA = {
    'classes.csv': '클래스,의미,식별자,까닭\nMachine,한 대씩 관리하는 기계,기계번호,기계마다 번호가 하나다\n'
                   'Tool,기계에 달린 공구 자리,기계번호 + 공구,같은 공구 자리 이름이 기계마다 있다\nToolType,공구의 종류,공구코드,질문 2가 공구 종류에서 출발한다\n',
    'properties.csv': '클래스,속성,자료형,필수,까닭\nMachine,no,글자,예,질문 1의 출발\nMachine,since,날짜,예,질문 3이 도입일의 앞뒤를 견준다\n'
                      'Tool,name,글자,예,질문 1의 답\nToolType,code,글자,예,공구 종류의 번호\nToolType,name,글자,예,질문 2가 공구명으로 묻는다\n',
    'relations.csv': '관계,시작,종료,카디널리티,까닭\nHAS_TOOL,Machine,Tool,1:N,기계가 공구 자리를 가진다\nOF_TYPE,Tool,ToolType,N:1,공구 자리는 공구 종류 하나를 쓴다\n',
    'paths.csv': '번호,출발,따라갈_관계,조건,볼_것\n1,Machine.no,HAS_TOOL,,Tool.name\n2,ToolType.name,OF_TYPE → HAS_TOOL,,Machine.no | Tool.name\n'
                 '3,Machine.since <,HAS_TOOL → OF_TYPE,,Machine.no | ToolType.name\n'}
NEW_MAPPING = (A.MAPPING_HEAD + '\n대상,원자료_표,원자료_열,까닭\nMachine.id,machines.csv,기계번호,\nMachine.no,machines.csv,기계번호,\nMachine.since,machines.csv,도입일,\n'
               'Tool.id,tools.csv,기계번호 + 공구,\nTool.name,tools.csv,공구,\nToolType.id,tool_types.csv,공구코드,\nToolType.code,tool_types.csv,공구코드,\n'
               'ToolType.name,tool_types.csv,공구명,\nHAS_TOOL,tools.csv,기계번호 → 기계번호 + 공구,\nOF_TYPE,tools.csv,기계번호 + 공구 → 공구코드,\n')
NEW_QUERIES = (A.QUERIES_HEAD + '\n\n// 질문 1\nMATCH (m:Machine {no: $value})-[:HAS_TOOL]->(t:Tool) RETURN t.name;\n\n'
               '// 질문 2\nMATCH (k:ToolType {name: $value})<-[:OF_TYPE]-(t:Tool)<-[:HAS_TOOL]-(m:Machine) RETURN m.no, t.name;\n\n'
               '// 질문 3\nMATCH (m:Machine)-[:HAS_TOOL]->(:Tool)-[:OF_TYPE]->(k:ToolType) WHERE m.since < date($value) RETURN m.no, k.name;\n')
NEW_VALUES = {1: ('M-1', 'M-2'), 2: ('드릴 6mm',), 3: ('2020-01-01',)}
NEW_COUNTS = {'Machine': 3, 'Tool': 5, 'ToolType': 3, 'HAS_TOOL': 5, 'OF_TYPE': 5}


def new_truth():
    """처음 보는 자료의 참값 — 맞는 답 표에서(그 표는 원자료에서 손으로 셌다)."""
    out = {}
    for row in csv.DictReader(io.StringIO(''.join(l for l in NEW_EXPECTED.splitlines(True) if not l.startswith('#')))):
        out.setdefault((int(row['번호']), row['물을_값']), []).append(tuple(sorted(A.norm(v) for v in row['답'].split('|'))))
    return {k: sorted(v) for k, v in out.items()}


def variant_model_as_property():
    """다른 맞는 판 — 설비 모델을 클래스로 두지 않고 설비의 속성(Asset.model)으로."""
    texts = drop(A.schema(), 'classes.csv', ('Model,',))
    texts = drop(texts, 'properties.csv', ('Model,',))
    texts['properties.csv'] += 'Asset,model,글자,예,질문 2가 설비 모델과 함께 견준다 — 모델에서 출발하는 질문이 없어 설비의 값으로 둔다\n'
    texts = drop(texts, 'relations.csv', ('HAS_MODEL,',))
    lines = drop(texts, 'paths.csv', ('2,',))['paths.csv'].splitlines(True)
    lines.insert(2, '2,Sensor.measures,MONITORED_BY → HAS_COMPONENT,,Asset.code | Asset.model | Sensor.tag | Sensor.normal | Sensor.limit | Sensor.limitType\n')
    texts['paths.csv'] = ''.join(lines)
    return texts


def design(archive, integrated, out, book):
    practical = False      # 공통 단계의 강사 답은 통합반 판(질문 넷) — 실전반 몫은 끝의 extra/ 단계에서야 쓴다
    base = unzip(archive, out / 'zip')
    extra_kept(book, base, 'ontology')
    integrated_kept(book, archive, integrated, 'ontology', out / 'zip-integrated')
    folder = out / 'lab'
    shutil.copytree(base, folder)
    page = Path(archive).with_name(base.name + '_guide.html').read_text(encoding='utf-8')      # ZIP 옆의 옛 꼴 가이드(녹화용) — 가이드 명령 창이 이 시험의 실제 출력인지 함께 본다
    extra_page = B.LABS['ontology'].extra_guide()[0]

    look = run(folder, 'run.py', '--no-open')
    book.check('1 받은 그대로 원자료 표 보기', '받은 원자료 표' in look.splitlines()[0], look.splitlines()[:1])
    guide_shown(book, 'ontology', '01', look, page)
    parts = {name: look.split(f'[{name} — ', 1)[1].split('\n[', 1)[0].splitlines()[1:] for name in A.DD.SIZE}      # 표마다 제목 줄 아래 — 값 줄과 안내
    seen = {name: (sum('│' in line for line in lines), any('앞의 3줄만 보입니다' in line for line in lines)) for name, lines in parts.items()}
    book.check('1 짧은 표(다섯 줄까지)는 다 보이고 긴 표만 「앞의 3줄만」', seen == {name: (size, False) if size <= 5 else (3, True) for name, size in A.DD.SIZE.items()}, seen)
    source = (folder / 'app/utils/draft.py').read_text(encoding='utf-8')
    calls = [(n, line) for n, line in enumerate(source.splitlines(), 1) if 'llm_client.ask(' in line]
    book.check('1 LLM을 부르는 줄이 낸 영상 · 사진이 짚는 그 줄에 하나', calls == [ASK_LINE], calls)
    stub = run(folder, 'run.py', 'draft', '--no-open', ok=False)
    book.check('1 빈 기능으로 draft → 그 파일:줄', 'app/features/draft_schema.py:' in stub and 'NotImplementedError' in stub, lines_with(stub, 'draft_schema.py'))
    broken = out / 'utf8-selftest'
    shutil.copytree(base, broken)
    text = (broken / 'run.py').read_text(encoding='utf-8')
    assert text.count(F.UTF8_OUT) == 1, 'run.py에 출력 글자표 줄이 한 번 있어야 합니다'
    (broken / 'run.py').write_text(text.replace(F.UTF8_OUT, ''), encoding='utf-8', newline='\n')
    try:
        command(broken, 'run.py', '--no-open')
        caught = False
    except AssertionError:
        caught = True
    book.check('1 출력 글자표 줄을 지운 사본을 학생 조건이 잡음(자가시험)', caught, 'run.py에서 lab_frame.UTF8_OUT을 지운 사본')

    shutil.copy(folder / '.env.example', folder / '.env')      # 키 줄만 빈 .env — 학생이 키를 받기 전과 같다
    write(folder, {'app/features/draft_schema.py': A.DRAFT_SCHEMA, 'app/features/criteria.md': A.CRITERIA,
                   'app/features/questions.md': questions_of((1, 2, 3)), 'app/features/expected.csv': only_numbers(A.expected_csv(practical), (1, 2, 3))})
    three = drop(drop(A.schema(), 'properties.csv', ('Asset,installed,',)), 'paths.csv', ('4,',))
    first, second, digest = draft_with(folder, reply_of(three))
    request = (folder / 'output/draft_request.md').read_text(encoding='utf-8')
    book.check('2 키 없이 draft → 키 넣으라는 말 · 부탁 글 남김', NO_KEY in first and (folder / f'output/model_requests/{digest}.md').is_file(),
               lines_with(first, NO_KEY)[:1] + [f'부탁 {len(request):,}글자'])
    book.check('3 질문 셋 몫 답 → 질문 셋 모두 길 있음', f'질문 3개 {ALL_PATHS}' in second, second.splitlines()[:1])
    guide_shown(book, 'ontology', '06', second, page)
    guide_selftest(book, 'ontology', '06', second, '질문 3개', '질문 9개')
    book.check('3 스키마 표가 받은 답과 같음', schema_now(folder) == {n: table_rows(t) for n, t in three.items()}, sorted(schema_now(folder)))
    shown = lines_with(second, '    답안지 — ')
    book.check('3 길마다 물을 값별 답안지 첫 줄을 나란히 보임', len(shown) == 6, shown[:2])

    write(folder, {'app/features/questions.md': questions_of((1, 2, 3, 4)), 'app/features/expected.csv': only_numbers(A.expected_csv(practical), (1, 2, 3, 4))})
    _, blocked, _ = draft_with(folder, reply_of(drop(A.schema(), 'properties.csv', ('Asset,installed,',))), ok=False)
    book.check('4 설치일 없는 답 → 질문 4에 답할 길이 없다고 짚음', '질문 4에 답할 길이 없어요' in blocked and any('installed' in l for l in lines_with(blocked, '따라갈 수 없어요')),
               lines_with(blocked, '답할 길이 없어요', '따라갈 수 없어요'))
    # 다시 그릴 때는 직전 초안의 표 셋을 부탁에 함께 실어 이름이 흔들리지 않게 한다(v115 — 첫 초안은 한글 칸 이름, 둘째는 영어로 지어 달라진 곳이 이름 바뀜으로 가득 참).
    # 처음 부탁에는 직전 초안이 없다
    again = (folder / 'output/draft_request.md').read_text(encoding='utf-8')
    kept = again.split('## 직전 초안', 1)[-1].split('## 답의 꼴', 1)[0] if '## 직전 초안' in again else ''
    names = [r[0] for r in table_rows(three['classes.csv'])]
    book.check('4 다시 그릴 때 직전 초안의 표를 부탁에 실음(처음 부탁에는 없음) · 실었다고 알림', '## 직전 초안' not in request and '## 답의 꼴' in again
               and all(f'### {n}' in kept for n in ('classes.csv', 'properties.csv', 'relations.csv')) and all(n in kept for n in names)
               and '직전 초안을 함께 실어' in blocked,
               [f'처음 부탁에 직전 초안 {"## 직전 초안" in request}', f'다시 그린 부탁의 직전 초안 {len(kept):,}글자 · 클래스 {names}'] + lines_with(blocked, '직전 초안을 부탁에')[:1])
    write(folder, {'app/features/criteria.md': A.CRITERIA + '- 질문이 앞뒤를 견주는 값(날짜 같은)도 그 대상의 속성으로 둔다.\n'})      # 같은 부탁은 받아 둔 답을 쓰므로, 기준을 고쳐 부탁을 바꾼다
    _, full, _ = draft_with(folder, reply_of(A.schema()))
    after = full.split('직전 초안과 달라진 곳', 1)
    book.check('4 설치일까지 든 답 → 네 질문 모두 길 있음 · 달라진 곳에 설치일', f'질문 4개 {ALL_PATHS}' in full and len(after) == 2
               and any('installed' in l for l in after[1].splitlines()[:8]), full.splitlines()[:1] + (after[1].splitlines()[:6] if len(after) == 2 else []))
    guide_shown(book, 'ontology', '08', full, page)
    # 아무것도 고치지 않고 다시 돌리면 직전에 보낸 부탁을 그대로 보내 받아 둔 답을 쓴다 — 직전 초안이 바뀌었어도 새로 묻지 않는다
    sent_before = sorted(p.name for p in (folder / 'output/model_requests').glob('*.md'))
    same = run(folder, 'run.py', 'draft', '--no-open')
    sent_after = sorted(p.name for p in (folder / 'output/model_requests').glob('*.md'))
    book.check('4 고치지 않고 다시 draft → 같은 부탁 · 받아 둔 답(새로 묻지 않음)', sent_before == sent_after and f'질문 4개 {ALL_PATHS}' in same and '직전 초안과 같아요' in same,
               same.splitlines()[:1] + [f'부탁 기록 {len(sent_before)} → {len(sent_after)}'])
    shutil.rmtree(as_integrated(folder, book, '4', [('run.py', '--no-open'), ('run.py', 'draft', '--no-open')], archive, integrated, files=('output/draft_request.md',)))

    bad = out / 'bad-reply'
    shutil.copytree(folder, bad, ignore=shutil.ignore_patterns('output'))
    write(bad, {'app/features/questions.md': questions_of((1, 2)), 'app/features/expected.csv': only_numbers(A.expected_csv(practical), (1, 2))})
    _, not_json, _ = draft_with(bad, '```json\n{"클래스": [{"이름": "Asset",}]\n```', ok=False)
    book.check('5 JSON으로 읽히지 않는 답 → 까닭과 받은 답의 자리', 'JSON으로 읽지 못했어요' in not_json and 'output/model_responses/' in not_json, lines_with(not_json, 'JSON')[:2])
    write(bad, {'app/features/questions.md': questions_of((1,)), 'app/features/expected.csv': only_numbers(A.expected_csv(practical), (1,))})
    missing = json.loads(reply_of(A.schema(), fence=False))
    del missing['관계']
    _, no_group, _ = draft_with(bad, json.dumps(missing, ensure_ascii=False), ok=False)
    book.check('5 「관계」 묶음 빠진 답 → 그 묶음을 짚음', '「관계」 묶음이 없어요' in no_group, lines_with(no_group, '묶음')[:2])
    # 맞는 답 표가 꼴을 어기면 수업 모델에 보내기 전에 멈춘다 — 시험 ③에서 Codex가 쓴 세 꼴(물을_값에 답의 값을 붙임 · 물을_값과 답 사이 쉼표를 뺌 — v110,
    # 물을_값에 「- 」 줄 글 전체 — v111)
    full_expected = A.expected_csv(practical)
    tagged = re.sub(r'^1,(HYD-\d+),([^|,]+)', lambda m: f'1,{m.group(1)} {m.group(2).strip()},{m.group(2)}', full_expected, flags=re.M)
    joined = re.sub(r'^2,([^,]+),', r'2,\1|', full_expected, count=1, flags=re.M)
    first_ask = A.DD.ASK_LINES[3][0]      # 「커플링 탄성체는 어느 설비의 …」 — 물을 값 「커플링 탄성체」 자리에 줄 글 전체
    whole = re.sub(rf'^3,{re.escape(A.VALUES[3][0])},', lambda m: f'3,"{first_ask}",', full_expected, flags=re.M)
    sent_before = sorted((bad / 'output/model_requests').glob('*.md'))
    write(bad, {'app/features/questions.md': A.questions_md(practical), 'app/features/expected.csv': tagged})
    keys = run(bad, 'run.py', 'draft', '--no-open', ok=False)
    write(bad, {'app/features/expected.csv': joined})
    comma = run(bad, 'run.py', 'draft', '--no-open', ok=False)
    write(bad, {'app/features/expected.csv': whole})
    sentence = run(bad, 'run.py', 'draft', '--no-open', ok=False)
    book.check('5 꼴을 어긴 맞는 답 표(물을_값에 답의 값 · 칸 사이 쉼표 빠짐 · 물을_값에 물을 말 전체) → 보내기 전에 그 자리를 짚음',
               all('보내기 전에 고칠 곳' in o for o in (keys, comma, sentence)) and '질문 1 — 물어볼 말 2줄' in keys and '칸 사이 쉼표가 빠져' in comma
               and '물어볼 말 전체를 적었어요' in sentence and sorted((bad / 'output/model_requests').glob('*.md')) == sent_before,
               lines_with(keys, '질문 1 —') + lines_with(comma, '머리 줄은')[:1] + lines_with(sentence, '질문 3 ·')[:1])
    # 답 길이 한도에서 잘린 답(finish_reason length — 수업 모델은 생각하는 몫까지 한도에 센다)은 표로 옮기려 하지 않고 잘렸다고 멈춘다
    write(bad, {'app/features/questions.md': questions_of((1,)), 'app/features/expected.csv': only_numbers(A.expected_csv(practical), (1,)),
                'app/features/criteria.md': A.CRITERIA + '- 잘린 답 시험 줄\n'})
    _, _, cut_digest = draft_with(bad, reply_of(A.schema(), fence=False))
    record = next(p for p in (bad / 'output/model_responses').glob('*.json')
                  if json.loads(p.read_text(encoding='utf-8')).get('request_hash') == cut_digest)
    data = json.loads(record.read_text(encoding='utf-8'))
    record.write_text(json.dumps(dict(data, finish_reason='length'), ensure_ascii=False, indent=2), encoding='utf-8')
    cut = run(bad, 'run.py', 'draft', '--no-open', ok=False)
    book.check('5 길이 한도에서 잘린 답 → 표로 옮기지 않고 잘렸다고 멈춤', '길이 한도에서 잘려' in cut and '꼴이 아니에요' not in cut, lines_with(cut, '잘려')[:2])

    other = out / 'variant'
    shutil.copytree(folder, other, ignore=shutil.ignore_patterns('output'))
    _, variant, _ = draft_with(other, reply_of(variant_model_as_property()))
    book.check('6 다른 맞는 판(모델을 설비의 속성으로) → 네 질문 모두 길 있음', f'질문 4개 {ALL_PATHS}' in variant, variant.splitlines()[:1])

    fresh = out / 'new-data'
    shutil.copytree(folder, fresh, ignore=shutil.ignore_patterns('output'))
    empty_data(fresh)
    write(fresh, {**NEW_DATA, 'app/features/questions.md': NEW_QUESTIONS, 'app/features/expected.csv': NEW_EXPECTED})
    _, new_out, _ = draft_with(fresh, reply_of(NEW_SCHEMA))
    sent = (fresh / 'output/draft_request.md').read_text(encoding='utf-8')
    ours = [w for w in ('설비코드', 'HYD-', 'sensors.csv', '유온') if w in sent]
    book.check('7 처음 보는 자료 → 기능을 고치지 않고 그 자료로 부탁 · 길이 섬', not ours and all(n in sent for n in ('machines.csv', 'tool_types.csv', '공구코드'))
               and f'질문 3개 {ALL_PATHS}' in new_out, {'부탁에 남은 이 공장의 말': ours, '첫 줄': new_out.splitlines()[:1]})

    # 실전반이 랩 끝에 더 하는 단계 — 09 · 10절 부탁이 만들 질문 목록 · 답안지(8호기 몫은 extra/new_unit/의 표에서 센 참값)로 같은 기능을 다시 돌린다
    write(folder, {'app/features/questions.md': A.questions_md(True), 'app/features/expected.csv': A.expected_csv(True)})
    _, five, _ = draft_with(folder, reply_of(A.schema(True)))
    book.check(f'8 실전반 질문 5 → 다섯 질문 모두 길 있음 · 계통 속성 {A.SYSTEM}', f'질문 5개 {ALL_PATHS}' in five and A.SYSTEM in five, five.splitlines()[:1])
    guide_shown(book, 'ontology', '10', five, extra_page)
    reask(base, out, book)


def reask(base, out, book):
    """9 — 쓸 수 없는 초안을 받은 뒤 같은 명령을 다시 치면 새로 묻는가, 멀쩡한 초안 뒤에는 묻지 않는가. base = ZIP을 푼 그대로의 랩 폴더."""
    three = drop(drop(A.schema(), 'properties.csv', ('Asset,installed,',)), 'paths.csv', ('4,',))
    good = reply_of(three)
    kinds = lambda word: reply_of(three | {'properties.csv': three['properties.csv'].replace(',글자,', f',{word},')})
    unread, broken = kinds('문장'), '```json\n{"클래스": [{"이름": "Asset",}]\n```'
    done = f'질문 3개 {ALL_PATHS}'
    schema = lambda folder: {p.name: p.read_bytes() for p in (folder / 'output/schema').glob('*.csv')}

    def start(name, llm, numbers=(1, 2, 3)):
        folder = out / name
        shutil.copytree(base, folder)
        write(folder, {'app/features/draft_schema.py': A.DRAFT_SCHEMA, 'app/features/criteria.md': A.CRITERIA, '.env': llm.env})
        ask(folder, numbers)
        llm.got.clear()
        return folder

    def ask(folder, numbers):
        write(folder, {'app/features/questions.md': questions_of(numbers), 'app/features/expected.csv': only_numbers(A.expected_csv(False), numbers)})

    def draft(folder, llm):
        text = either(folder, 'run.py', 'draft', '--no-open')
        return text, len(llm.got)

    with fake_llm() as llm:
        for where, name, bad, mark in (('kind', '자료형을 읽을 수 없는 답', unread, '읽을 수 없는 줄'), ('json', 'JSON이 깨진 답', broken, '스키마 표로 옮기지 못했어요'),
                                       ('path', '답할 길이 없는 질문이 있는 답', reply_of(drop(three, 'properties.csv', ('Part,name,',))), '질문 3에 답할 길이 없어요'),
                                       ('cut', '길이 한도에서 잘린 답', (good[:500], 'length'), '길이 한도에서 잘려'),
                                       ('empty', '서버가 걸러 내 빈 답', ('', 'content_filter'), '스키마 표로 옮기지 못했어요')):
            folder = start(f'reask-{where}', llm)
            llm.replies = [bad, good]
            (first, one), kept = draft(folder, llm), schema(folder)
            (second, two), (third, still) = draft(folder, llm), draft(folder, llm)
            readable = '답할 길' in mark      # 표를 다 읽을 수 있는 초안은 output/schema/에 두고, 새 초안을 그것과 견준다
            book.check(f'9 {name} → 까닭과 「한 번 더 실행하면 새로 받는다」 · 같은 명령이 새로 묻고 · 그 뒤로는 받아 둔 답',
                       mark in first and AGAIN in first and done in second and done in third and (one, two, still) == (1, 2, 2)
                       and bool(kept) == readable and ('직전 초안' in second) == readable, {'보낸 횟수': (one, two, still), '첫 화면': first.splitlines()[:6], '둘째 화면': second.splitlines()[:4]})

        folder = start('reask-twice', llm)
        llm.replies = [unread, unread, good]
        (first, one), (second, two), (third, still) = draft(folder, llm), draft(folder, llm), draft(folder, llm)
        book.check('9 두 번 다 쓸 수 없는 답 → 글을 고치라고 알리고, 같은 명령은 더 보내지 않고 그 까닭을 다시 보임', AGAIN in first and USED_UP in second and USED_UP in third
                   and AGAIN not in second + third and all('자료형을 읽지 못했어요: `문장`' in t and 'criteria.md' in t for t in (second, third)) and (one, two, still) == (1, 2, 2),
                   {'보낸 횟수': (one, two, still), '셋째 화면': third.splitlines()[:6]})
        write(folder, {'app/features/criteria.md': A.CRITERIA + '- 자료형은 글자 · 수 · 날짜 가운데 하나로만 적는다.\n'})
        fourth, last = draft(folder, llm)
        carried = '## 직전 초안' in json.dumps(llm.got[-1], ensure_ascii=False)
        book.check('9 그 뒤 기준을 고치면 새로 받음 · 읽을 수 없던 초안을 「직전 초안」으로 싣지 않음', done in fourth and last == 3 and not carried and '직전 초안' not in fourth,
                   {'보낸 횟수': last, '직전 초안을 실음': carried, '첫 줄': fourth.splitlines()[:3]})

        folder = start('reask-empty-twice', llm)
        llm.replies = [('', 'content_filter')]
        draft(folder, llm)
        draft(folder, llm)
        third, still = draft(folder, llm)
        book.check('9 두 번 다 빈 답 → 더 보내지 않고 같은 말로 글을 고치라고 알림', 'LLM에 보내지 못했어요' in third and USED_UP in third and still == 2, {'보낸 횟수': still, '화면': third.splitlines()[:4]})

        # 새로 묻기로 하고 보내는 데 실패해도(서버에 닿지 못함) 다음 실행이 새로 묻는다
        folder = start('reask-server-down', llm)
        llm.replies = [unread, good]
        draft(folder, llm)
        write(folder, {'.env': re.sub(r'127\.0\.0\.1:\d+', '127.0.0.1:9', llm.env)})
        down, _ = draft(folder, llm)
        write(folder, {'.env': llm.env})
        up, sent = draft(folder, llm)
        book.check('9 새로 묻다가 서버에 닿지 못함 → 까닭을 알리고, 다음 실행이 새로 받음', '모델 서버에 닿지 못했습니다' in down and done in up and sent == 2,
                   {'보낸 횟수': sent, '닿지 못한 화면': down.splitlines()[:4]})

        folder = start('reask-after-good', llm)
        llm.replies = [good, reply_of({n: t.replace(',글자,', ',문장,') if n == 'properties.csv' else t for n, t in A.schema().items()}), reply_of(A.schema())]
        (first, one), (same, reused), kept = draft(folder, llm), draft(folder, llm), schema(folder)
        book.check('9 멀쩡한 답 → 다시 쳐도 보내지 않음', done in first and done in same and (one, reused) == (1, 1), {'보낸 횟수': (one, reused)})
        ask(folder, (1, 2, 3, 4))
        (bad, two), left, (full, three_sent) = draft(folder, llm), schema(folder), draft(folder, llm)
        after = full.split('직전 초안과 달라진 곳', 1)[-1].splitlines()[:4]
        book.check('9 앞 초안이 있을 때 읽을 수 없는 답 → output/schema/는 앞 초안 그대로 · 새로 받은 초안은 그것과 견줌', '읽을 수 없는 줄' in bad and left == kept
                   and f'질문 4개 {ALL_PATHS}' in full and (two, three_sent) == (2, 3) and [line for line in after if '없음' in line] == [line for line in after if 'installed' in line] != [],
                   {'보낸 횟수': (two, three_sent), '달라진 곳': after})

        # 앞 판(v108까지)의 코드로 만들다 만 폴더 — 읽을 수 없는 표가 output/schema/와 draft_sent.json에 남아 있고 그 답의 기록은 usable이다
        folder = start('reask-old-folder', llm)
        llm.replies = [unread, good]
        draft(folder, llm)
        side = next((folder / 'output/model_responses').glob('*/'), None)      # 새 판이 그 답의 기록 옆에 둔 표(앞 판의 코드로 돌리면 없다)
        if side:
            shutil.move(side, folder / 'output/schema')
            own(folder, "import sys, json; sys.path.insert(0, '.'); from app.utils import draft as D; r = D.make_request(); "
                        "D.SENT_FILE.write_text(json.dumps({'own': D.to_send(r, None)[2], 'kept': False, 'request': D.with_format(r)}, ensure_ascii=False), encoding='utf-8')")
        old, sent = draft(folder, llm)
        book.check('9 앞 판의 코드로 만들다 만 폴더(읽을 수 없는 표 · 보낸 글 기록) → 멈추지 않고 새로 받음', done in old and sent == 2 and '달라진 곳은 견주지 않았어요' in old and '문장' not in old,
                   {'보낸 횟수': sent, '화면': old.splitlines()[:6]})

        folder = start('reask-word', llm)
        llm.replies = [kinds('글')]
        word, _ = draft(folder, llm)
        book.check('9 자료형을 「글」로 적은 답 → 글자로 읽음', done in word, word.splitlines()[:4])

        # 자가시험 — 새로 묻게 하는 줄을 지운 사본에서는 같은 명령이 틀린 답을 되풀이한다. 위 확인이 그것을 잡아야 한다
        folder = start('reask-selftest', llm)
        code = (folder / 'app/utils/draft.py').read_text(encoding='utf-8')
        line = '    forget_bad_answer(request, questions)\n'
        (folder / 'app/utils/draft.py').write_text(code.replace(line, ''), encoding='utf-8', newline='\n')
        llm.replies = [unread, good]
        draft(folder, llm)
        repeated, sent = draft(folder, llm)
        book.check('9 자가시험 — 새로 묻게 하는 줄을 지운 사본은 틀린 답을 되풀이함(위 확인이 결함을 잡음)', code.count(line) == 1 and done not in repeated and sent == 1,
                   {'그 줄': code.count(line), '보낸 횟수': sent})

        # 10 — 반 전체가 한꺼번에 보내 거절당할 때. 쉬는 시간만 시험에서 짧게 바꾸고 횟수는 받은 그대로 둔다
        def crowded(name, waits=None):
            folder = start(name, llm)
            path = folder / 'app/utils/llm_client.py'
            code = path.read_text(encoding='utf-8')
            (line,) = re.findall(r'(?m)^WAITS = \(.*\)$', code)
            path.write_text(code.replace(line, f'WAITS = {waits if waits is not None else (0.02,) * times}'), encoding='utf-8', newline='\n')
            return folder

        times = len(re.search(r'(?m)^WAITS = \((.*)\)$', (base / 'app/utils/llm_client.py').read_text(encoding='utf-8'))[1].split(','))
        waited = lambda text: text.count('초 뒤에 저절로 다시 보냅니다(다시 보내기 ')
        kept = lambda folder: len(list((folder / 'output/model_responses').glob('*.json')))
        busy = '서버가 지금 이 키의 요청을 받지 않습니다'

        folder = crowded('crowd-then-good')
        llm.replies = [CROWDED, CROWDED, good]
        text, sent = draft(folder, llm)
        book.check('10 자리가 없다는 거절(429) 두 번 뒤 답 → 명령 하나로 초안까지 · 쉬는 동안 알림 두 줄 · 기록은 답을 받은 것 하나', done in text and waited(text) == 2 and '한꺼번에 몰려' in text
                   and (sent, kept(folder)) == (3, 1), {'보낸 횟수': sent, '기록': kept(folder), '화면': text.splitlines()[:5]})

        folder = crowded('crowd-server-busy')
        llm.replies = [Refuse(code, 'temporarily unavailable') for code in (500, 502, 503, 504, 529)] + [good]
        text, sent = draft(folder, llm)
        book.check('10 서버가 잠깐 못 받은 것(500 · 502 · 503 · 504 · 529) 뒤 답 → 저절로 다시 보내 초안까지', done in text and waited(text) == 5 and '잠깐 요청을 받지 못해' in text and sent == 6,
                   {'보낸 횟수': sent, '화면': text.splitlines()[:3]})

        folder = crowded('crowd-always')
        llm.replies = [CROWDED]
        text, sent = draft(folder, llm)
        none = kept(folder)
        llm.replies = [good]
        later, _ = draft(folder, llm)
        book.check('10 거절이 끝내 풀리지 않음 → 정한 횟수만 다시 보내고 까닭을 알리며 멈춤 · 나중에 같은 명령을 치면 받음', busy in text and '1분 뒤 다시 실행' in text and waited(text) == times
                   and (sent, none) == (times + 1, 0) and done in later, {'보낸 횟수': sent, '기록': none, '끝 화면': text.splitlines()[-4:]})

        now = {}
        for name, refuse, say in (('돈 한도(429)', Refuse(429, 'Budget has been exceeded! Current cost: 3.0, Max budget: 3.0', 'budget_exceeded'), busy),
                                  ('돈 한도(422 — 지금 중계)', Refuse(422, 'ExceededBudget: over budget', 'budget_exceeded'), busy),
                                  ('다른 서비스의 요금 한도', Refuse(429, 'You exceeded your current quota, please check your plan', 'insufficient_quota'), busy),
                                  ('틀린 키', Refuse(401, 'Authentication Error, Invalid proxy server token passed', 'auth_error'), '받은 키와 다릅니다'),
                                  ('틀린 주소', Refuse(404, 'Not Found'), '서버 주소와 다릅니다')):
            folder = crowded(f'crowd-stop-{refuse.code}-{len(now)}')
            llm.replies = [refuse, good]
            text, sent = draft(folder, llm)
            now[name] = say in text and waited(text) == 0 and sent == 1
        book.check('10 기다려도 풀리지 않는 거절(돈 한도 · 키 · 접속 주소) → 쉬지 않고 바로 까닭을 알리고 멈춤', all(now.values()), now)

        folder = crowded('crowd-not-counted')
        llm.replies = [CROWDED, unread, CROWDED, CROWDED, good]
        (first, one), (second, two) = draft(folder, llm), draft(folder, llm)
        book.check('10 거절은 「같은 글 두 번」에 세지 않음 — 거절 · 쓸 수 없는 답 · 거절 두 번 · 멀쩡한 답', AGAIN in first and done in second and (one, two, kept(folder)) == (2, 5, 2),
                   {'보낸 횟수': (one, two), '기록': kept(folder)})

        folder = crowded('crowd-cut-off')
        llm.replies = [None]
        text, sent = draft(folder, llm)
        book.check('10 답 없이 연결을 끊는 서버 → 까닭을 알리고 멈춤(파이썬 오류 글이 아님)', '모델 서버에 닿지 못했습니다' in text and 'Traceback' not in text, text.splitlines()[:4])

        rests = json.loads(own(start('crowd-rests', llm), RESTS).strip().splitlines()[-1])
        sums = [sum(r) for r in rests]
        book.check('10 받은 그대로의 쉬는 시간 — 모두 더해 1분에서 2분 사이 · 서른 사람이 저마다 다름', all(len(r) == times for r in rests) and 55 <= min(sums) and max(sums) <= 120
                   and len({round(r[0], 2) for r in rests}) >= 20, {'횟수': times, '모두 더한 초': (round(min(sums)), round(max(sums))), '첫 쉼(초)': sorted(round(r[0], 1) for r in rests)[::6]})

        # 자가시험 — 다시 보내지 않게 한 사본은 거절 한 번에 멈춘다. 위 확인이 그것을 잡아야 한다
        folder = crowded('crowd-selftest', waits=())
        llm.replies = [CROWDED, CROWDED, good]
        text, sent = draft(folder, llm)
        book.check('10 자가시험 — 다시 보내지 않게 한 사본은 거절 한 번에 멈춤(위 확인이 결함을 잡음)', done not in text and busy in text and sent == 1, {'보낸 횟수': sent})


# 받은 그대로의 WAITS로 서른 사람이 끝까지 거절당할 때 저마다 쉬는 시간 — 실제로 쉬지는 않는다
RESTS = '''import io, json, sys, urllib.error
sys.path.insert(0, '.')
from app.utils import llm_client as L
rests = []
def refused(request, timeout):
    raise urllib.error.HTTPError('http://x', 429, 'Too Many Requests', {}, io.BytesIO(b'{}'))
L.open_url, L.time.sleep = refused, lambda seconds: rests[-1].append(seconds)
for _ in range(30):
    rests.append([])
    try:
        L.send({}, {'OPENAI_BASE_URL': 'http://x', 'LLM_API_KEY': 'k'})
    except SystemExit:
        pass
print(json.dumps(rests))
'''


# ───────────── 그래프 랩 ─────────────
PROBE = '''import json, sys
sys.path.insert(0, '.')
from app.utils import graphlab as G
url = G.endpoint()
out = []
for query, params in json.loads(sys.stdin.read()):
    result, error = G.send(url, query, params)
    out.append({'rows': None if error else [item['row'] for item in result.get('data') or []], 'error': error and error.get('code')})
print(json.dumps(out, ensure_ascii=False))
'''
COUNT = '''import json, sys
sys.path.insert(0, '.')
from app.utils import graphlab as G
nodes, links = G.counts(G.endpoint())
print(json.dumps({**nodes, **links}, ensure_ascii=False))
'''


def probe(folder, pairs):
    return json.loads(own(folder, PROBE, json.dumps(pairs, ensure_ascii=False)).strip().splitlines()[-1])


def counts(folder):
    return json.loads(own(folder, COUNT).strip().splitlines()[-1])


def sections(text):
    """질문 쿼리 글 → {번호: 쿼리}."""
    out, number = {}, None
    for line in text.splitlines():
        if line.startswith('// 질문 '):
            number = int(line.split()[2])
            out[number] = ''
        elif number is not None and line.strip():
            out[number] += line + '\n'
    return {n: q.strip().rstrip(';') for n, q in out.items()}


def answers(folder, queries, values):
    """{(번호, 물을 값): 정렬한 답 줄들(값마다 norm) 또는 오류 코드}."""
    keys = [(n, v) for n in sorted(values) for v in values[n] if n in queries]
    found = probe(folder, [(queries[n], {'value': v}) for n, v in keys])
    return {k: (sorted(tuple(sorted(A.norm('' if x is None else x) for x in row)) for row in f['rows']) if f['rows'] is not None else f['error'])
            for k, f in zip(keys, found)}


def same(got, truth):
    return {f'{k[0]} · {k[1]}': {'참값 줄': len(truth[k]), '꺼낸 줄': len(got[k]) if isinstance(got[k], list) else got[k], '같음': got[k] == truth[k]}
            for k in sorted(truth) if k in got}


def expected_counts():
    t = A.tables(False)
    eq, comp, sen, part = t['equipment.csv'], t['components.csv'], t['sensors.csv'], t['spare_parts.csv']
    return {'Asset': len(eq), 'Component': len(comp), 'Sensor': len(sen), 'Model': len({e['모델'] for e in eq}), 'Part': len(part),
            'HAS_COMPONENT': len(comp), 'MONITORED_BY': len(sen), 'HAS_MODEL': len(eq), 'USES_PART': sum(1 for c in comp if c['교체부품'])}


def mapping_with(text, replace=None, remove=()):
    out = []
    for line in text.splitlines(True):
        key = line.split(',', 1)[0]
        if key not in remove:
            out.append((replace or {}).get(key, line))
    return ''.join(out)


def container_of(folder):
    state = folder / '.lab_connection.json'
    return json.loads(state.read_text(encoding='utf-8')).get('container') if state.is_file() else None


def graph(archive, integrated, out, book):
    folder = unzip(archive, out / 'zip')
    extra_kept(book, folder, 'graph')
    integrated_kept(book, archive, integrated, 'graph', out / 'zip-integrated')
    try:
        graph_steps(folder, book, archive, integrated)
    finally:
        name = container_of(folder)
        if name:
            subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True)
            left = subprocess.run(['docker', 'ps', '-a', '--filter', f'name=^{name}$', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip()
            book.check('끝 랩 DB 컨테이너 지움(익명 볼륨째)', not left, name)


def graph_steps(folder, book, archive, integrated):
    practical = False      # 공통 단계의 강사 답은 통합반 판(질문 넷) — 실전반 몫은 끝의 extra/ 단계에서야 쓴다
    page = Path(archive).with_name('graph-lab_guide.html').read_text(encoding='utf-8')      # ZIP 옆의 옛 꼴 가이드(녹화용)
    extra_page = B.LABS['graph'].extra_guide()[0]
    look = run(folder, 'run.py', '--no-open')
    book.check('1 받은 스키마를 밝히고 보임', look.splitlines()[0].startswith('[넣는 스키마] data/model/'), look.splitlines()[:1])
    guide_shown(book, 'graph', '01', look, page)
    db = run(folder, 'run.py', 'db', '--no-open')
    book.check('1 랩 DB 준비', container_of(folder) is not None, db.strip().splitlines()[-1:])
    guide_shown(book, 'graph', '02', db, page)
    empty = run(folder, 'run.py', 'load', '--no-open', ok=False)
    book.check('1 빈 매핑 표로 load → 넣지 않고 매핑 표가 비었다고 알림', '매핑 표가 비었어요' in empty and counts(folder) == {}, lines_with(empty, '매핑 표')[:2])

    answer = A.answers_07(practical)
    write(folder, {f'app/features/{n}': t for n, t in answer.items()})
    loaded = run(folder, 'run.py', 'load', '--no-open')
    first = counts(folder)
    want = expected_counts()
    book.check('2 강사 매핑으로 load → 원자료에서 센 수만큼', first == want, {'랩 DB': first, '원자료에서 센 수': want})
    guide_shown(book, 'graph', '05', loaded, page)
    guide_selftest(book, 'graph', '05', loaded, '노드 90개', '노드 91개')
    book.check('2 만든 쿼리에 유일 제약과 MERGE', 'CREATE CONSTRAINT' in loaded and 'MERGE' in loaded and (folder / 'output/load.cypher').is_file(),
               lines_with(loaded, 'CREATE CONSTRAINT')[:1])
    again = run(folder, 'run.py', 'load', '--no-open')
    book.check('2 다시 load해도 늘지 않음', counts(folder) == first, lines_with(again, '늘어난 것'))
    guide_shown(book, 'graph', '08', again, page)
    queries = sections(answer['questions.cypher'])
    # 가이드가 Browser에서 이미 넣은 설비를 CREATE · MERGE로 한 번 더 만들고 세던 과정은 07 최종 대본에서 빠져 가이드에도 없다 — 남은 쿼리만 본다
    browser = probe(folder, [(q, {}) for q in B.LABS['graph'].BROWSER] + [('MATCH (a:Asset) RETURN DISTINCT valueType(a.installed)', {})])      # 가이드 6단계의 쿼리 셋 그대로 + 설치일 값의 자료형
    limited = sum(1 for s in A.tables(False)['sensors.csv'] if s['한계'])
    truth = A.truth(False)
    seen = {'HYD-01 길 줄': len(browser[0]['rows'] or []), '한계 센서': len(browser[1]['rows'] or []), '거꾸로': browser[2]['rows'], '설치일 값': browser[3]['rows']}
    book.check('2 가이드의 Browser 쿼리(길 · WHERE · 거꾸로 · 날짜)',
               len(browser[0]['rows'] or []) == len(truth[(1, 'HYD-01')]) and len(browser[1]['rows'] or []) == limited and browser[2]['rows'] == []
               and browser[3]['rows'] == [['DATE NOT NULL']] and counts(folder) == first, seen)

    asked = run(folder, 'run.py', 'ask', '--no-open')
    result = same(answers(folder, queries, {n: A.VALUES[n] for n in (1, 2, 3, 4)}), truth)
    shown = asked.count('랩 DB가 돌려준 줄')
    book.check('3 ask → 물을 값마다 보이고, 랩 DB의 답이 참값과 같음', all(v['같음'] for v in result.values()) and len(result) == len(truth)
               and shown == sum(len(A.VALUES[n]) for n in A.numbers(practical)), {'보인 물을 값 수': shown, '질문': result})
    guide_shown(book, 'graph', '07', asked, page)

    # 약한 모델의 Codex가 실제로 쓴 쿼리 파일 꼴 셋(가이드 부탁 글 그대로, 2026-12-28) — 하나를 빠뜨린 것으로 나머지 질문까지 막히지 않아야 한다
    written = answer['questions.cypher']
    at = re.search(r'(?m)^// 질문 1\b', written).start()
    listed = (folder / 'app/features/questions.md').read_text(encoding='utf-8')
    shape = lambda text: [re.sub(r'(questions\.cypher):\d+(~\d+)?', r'\1', line) for line in text.splitlines() if line.strip()]
    looks = {}
    for name, form in (('쿼리 끝의 ;를 모두 빠뜨림', written.replace(';\n', '\n')), ('질문 목록을 쿼리 앞에 옮겨 적음', f'{written[:at]}{listed}\n{written[at:]}')):
        write(folder, {'app/features/questions.cypher': form})
        looks[name] = shape(run(folder, 'run.py', 'ask', '--no-open'))
    above = [line for line in looks['질문 목록을 쿼리 앞에 옮겨 적음'] if '줄보다 위에 적은 글은 보내지 않았어요' in line]
    book.check('3 쿼리 끝의 ;를 모두 빠뜨려도 · 질문 목록이 쿼리 앞에 섞여도 네 질문의 답이 그대로(섞인 글은 보내지 않았다고 알림)', written.count(';\n') == 4 and len(above) == 1
               and looks['쿼리 끝의 ;를 모두 빠뜨림'] == shape(asked) and [x for x in looks['질문 목록을 쿼리 앞에 옮겨 적음'] if x not in above] == shape(asked), above)
    write(folder, {'app/features/questions.cypher': re.sub(r'(?m)^// 질문 \d+.*\n', '', written)})
    unnamed = run(folder, 'run.py', 'ask', '--no-open', ok=False)
    book.check('3 번호 줄 없이 쿼리만 적음 → 어느 질문의 것인지 적은 줄이 없다고, Codex에게 무엇을 부탁할지 알림', '쿼리는 4개 있는데' in unnamed and '「// 질문 1」처럼 질문 번호를 적은 줄' in unnamed,
               unnamed.splitlines()[:3])
    # 자가시험 — 다음 번호 줄에서 끝내지 않는 사본은 ;를 빠뜨린 파일에서 뒤의 질문을 잃는다
    write(folder, {'app/features/questions.cypher': written.replace(';\n', '\n')})
    waiting = folder.with_name(folder.name + '-semicolon')
    shutil.copytree(folder, waiting, ignore=shutil.ignore_patterns('__pycache__', 'output'))
    code = (waiting / 'app/utils/graphlab.py').read_text(encoding='utf-8')
    line = '        if QUESTION_HEAD.match(raw):\n            close()\n'
    (waiting / 'app/utils/graphlab.py').write_text(code.replace(line, ''), encoding='utf-8', newline='\n')
    lost = run(waiting, 'run.py', 'ask', '--no-open')
    shutil.rmtree(waiting)
    book.check('3 자가시험 — ;만 기다리는 사본은 ;를 빠뜨린 파일에서 뒤의 질문을 잃음(위 확인이 결함을 잡음)', code.count(line) == 1 and '쿼리가 없는 질문: 2, 3, 4' in lost, lines_with(lost, '쿼리가 없는')[:1])
    write(folder, {'app/features/questions.cypher': written})

    # 학교 · 회사망 프록시 — 이 PC 안 랩 DB(127.0.0.1)로 가는 요청(db 준비 확인 · load · ask의 쿼리)은 프록시를 거치지 않아야 닿는다
    with proxied() as seen:
        steps = {args[1]: tried(folder, *args) for args in (('run.py', 'db', '--no-open'), ('run.py', 'load', '--no-open'), ('run.py', 'ask', '--no-open'))}
    book.check('3 학교 · 회사망 프록시(HTTP_PROXY, NO_PROXY 없음)에서도 db · load · ask가 프록시를 거치지 않고 랩 DB에 닿음',
               all(ok for _, ok in steps.values()) and not seen and counts(folder) == first and steps['ask'][0].count('랩 DB가 돌려준 줄') == shown,
               {'프록시가 받은 요청': seen[:3], **{k: lines_with(out, '늘어난 것', '랩 DB')[:2] if ok else out for k, (out, ok) in steps.items()}})
    # 고침을 일부러 되돌린 사본(쿼리 보내기가 프록시 설정을 따르는 urlopen) — 같은 조건에서 프록시로 새어 멈춰야 이 확인이 결함을 잡는다는 뜻이다
    reverted = folder.with_name(folder.name + '-urlopen')
    shutil.copytree(folder, reverted, ignore=shutil.ignore_patterns('__pycache__', 'output'))
    code = (reverted / 'app/utils/graphlab.py').read_text(encoding='utf-8')
    good = 'with local_db.open_url(request, timeout=120) as response:'
    assert code.count(good) == 1, 'graphlab.send의 open_url 자리를 찾지 못함 — 되돌린 사본을 만들 수 없다'
    (reverted / 'app/utils/graphlab.py').write_text(code.replace(good, 'with urllib.request.urlopen(request, timeout=120) as response:'), encoding='utf-8', newline='\n')
    with proxied() as leaked:
        out, ok = tried(reverted, 'run.py', 'ask', '--no-open')
    shutil.rmtree(reverted)      # 같은 랩 DB를 가리키는 사본이라 컨테이너는 그대로 둔다(끝에 graph가 지운다)
    book.check('3 되돌린 사본(send가 urlopen)은 같은 프록시 조건에서 프록시로 새어 멈춤 — 위 확인이 결함을 잡음', not ok and leaked and '랩 DB에 닿지 못했어요' in out,
               {'프록시가 받은 요청': leaked[:2], '화면': out[-300:]})
    # 공통 단계의 제공 코드가 실전반 몫에 기대지 않는가 — 같은 랩 DB에 다시 넣고 묻는 화면 · 만든 쿼리가 통합반 판 사본과 같아야 한다. 통합반 판에는 add가 없다
    # (추가 단계에서만 치는 명령 — 실전반 몫). 사본이 같은 랩 DB를 쓰므로 컨테이너는 끝에 graph가 지운다
    twin = as_integrated(folder, book, '3', [('run.py', '--no-open'), ('run.py', 'load', '--no-open'), ('run.py', 'ask', '--no-open')], archive, integrated,
                         files=('output/load.cypher',))
    none = run(twin, 'run.py', 'add', ok=False)
    listed = 'python run.py add' in (twin / 'run.py').read_text(encoding='utf-8')
    shutil.rmtree(twin)
    book.check('3 통합반 판에는 add가 없음(맨 위 설명에 없고, python run.py add → 없는 명령) · 랩 DB 그대로', "invalid choice: 'add'" in none and not listed
               and counts(folder) == first, none.strip().splitlines()[-1:])

    mapping = answer['mapping.csv']
    by_name = {'Component.id': 'Component.id,components.csv,구성요소,\n', 'HAS_COMPONENT': 'HAS_COMPONENT,components.csv,설비코드 → 구성요소,\n',
               'MONITORED_BY': 'MONITORED_BY,sensors.csv,설치위치 → 설비코드 + 태그,\n', 'USES_PART': 'USES_PART,components.csv,구성요소 → 교체부품,\n'}
    broken = {'구성 요소 식별자를 이름만으로(관계 줄도 그 꼴로)': (mapping_with(mapping, by_name), '카디널리티를 어겼어요'),
              '관계 줄의 식별자 꼴이 클래스와 다름(센서 끝을 태그만으로)': (mapping_with(mapping, {'MONITORED_BY': 'MONITORED_BY,sensors.csv,설비코드 + 설치위치 → 태그,\n'}),
                                                       '같은 꼴로 만들어야 이어집니다'),
              '이을 대상 없음(센서의 시작 쪽을 태그 열로)': (mapping_with(mapping, {'MONITORED_BY': 'MONITORED_BY,sensors.csv,설비코드 + 태그 → 설비코드 + 태그,\n'}), '이을 대상이 없어요'),
              '필수 속성 줄 빠짐(Sensor.measures)': (mapping_with(mapping, remove=('Sensor.measures',)), 'measures'),
              # 원자료에 없는 열 — 센서 표의 옛 열 이름(2026-12-14 「재는것」 → 「측정항목」으로 바뀌어, 그 앞 판의 이 사례가 쓰던 「측정항목」은 이제 있는 열이다)
              '없는 열(재는것)': (mapping_with(mapping, {'Sensor.measures': 'Sensor.measures,sensors.csv,재는것,\n'}), '재는것')}
    for name, (text, mark) in broken.items():
        write(folder, {'app/features/mapping.csv': text})
        stopped = run(folder, 'run.py', 'load', '--no-open', ok=False)
        book.check(f'4 망가뜨린 매핑 — {name} → 넣지 않고 짚음', mark in stopped and '넣지 않았어요' in stopped and counts(folder) == first,
                   lines_with(stopped, mark, '넣지 않았어요')[:4])
        if name.startswith('구성 요소 식별자를 이름만으로'):      # 가이드 4단계(식별자 한 줄 바꿔 넣어 보기)가 넣는 매핑 — 넣기 전에 막히니 랩 DB에 든 것과 상관없이 같은 출력
            guide_shown(book, 'graph', '04', stopped, page)
    write(folder, {'app/features/mapping.csv': mapping_with(mapping, remove=('Sensor.limit',))})
    run(folder, 'run.py', 'clear', '--no-open')
    run(folder, 'run.py', 'load', '--no-open')
    changed = answers(folder, queries, {4: A.VALUES[4]})
    book.check('5 매핑 한 줄(한계) 빼고 clear → load → 질문 4의 답이 따라 바뀜', all(changed[k] == [] and truth[k] for k in changed),
               {f'4 · {k[1]}': {'참값 줄': len(truth[k]), '꺼낸 줄': len(changed[k])} for k in changed})
    write(folder, {'app/features/mapping.csv': mapping})
    run(folder, 'run.py', 'clear', '--no-open')
    run(folder, 'run.py', 'load', '--no-open')
    book.check('5 원래 매핑으로 clear → load → 처음 수로', counts(folder) == first, counts(folder))

    with fake_llm() as llm:      # 읽을 수 없는 초안은 output/schema/에 들지 않아, 넣는 스키마가 받은 것 그대로다
        llm.replies = [reply_of({n: t.replace(',글자,', ',문장,') for n, t in A.schema(practical).items()})]
        write(folder, {'.env': llm.env})
        unread = either(folder, 'run.py', 'draft', '--no-open')
        still = either(folder, 'run.py', '--no-open')
    book.check('6 이 폴더에서 받은 초안의 표를 읽을 수 없으면 → 넣는 스키마는 받은 것(data/model/) 그대로', '읽을 수 없는 줄' in unread and AGAIN in unread
               and still.splitlines()[0].startswith('[넣는 스키마] data/model/'), unread.splitlines()[2:4] + still.splitlines()[:1])
    shutil.copy(folder / '.env.example', folder / '.env')
    draft_with(folder, reply_of(A.schema(practical)))
    look2 = run(folder, 'run.py', '--no-open')
    reload_ = run(folder, 'run.py', 'load', '--no-open')
    book.check('6 이 폴더에서 draft → look · load가 output/schema/를 밝힘 · 늘지 않음', look2.splitlines()[0].startswith('[넣는 스키마] output/schema/')
               and reload_.splitlines()[0].startswith('[넣는 스키마] output/schema/') and counts(folder) == first, look2.splitlines()[:1] + lines_with(reload_, '늘어난 것'))

    # 실전반이 랩 끝에 더 하는 단계 — 09절 부탁이 Codex에게 시키는 대로 extra/의 넓힌 판을 제자리에 넣는다(6이 이 폴더에서 다시 뽑은 스키마는 지운다 —
    # 넣는 스키마는 output/schema/가 먼저라, 남겨 두면 넓힌 판을 넣어도 쓰이지 않는다)
    shutil.rmtree(folder / 'output/schema')
    placed = put_in_place(folder)
    wider = {k: v for k, v in A.shipped_06_2(True).items() if k.startswith('data/model/') or A.shipped_06_2(False).get(k) != v}
    book.check(f'7 실전반 — {EXTRA}/의 넓힌 판을 제자리에 넣으면 06-2 이어서 강사 판(스키마 넷 · 질문 목록 · 답안지)과 같음',
               set(placed) == set(wider) and all((folder / k).read_text(encoding='utf-8') == v for k, v in wider.items()), placed)
    stale = run(folder, 'run.py', 'load', ok=False)
    book.check('7 실전반 — 매핑 표에 계통 줄이 없으면 load가 넣지 않고 멈춤', '넣기 전 검증 — 넣지 않았어요' in stale and f'Component.{A.SYSTEM}' in stale and counts(folder) == first,
               lines_with(stale, A.SYSTEM)[:2])
    write(folder, {f'app/features/{n}': t for n, t in A.answers_07(True).items()})
    grouped = run(folder, 'run.py', 'load')
    guide_shown(book, 'graph', '09a', grouped, extra_page)
    book.check(f'7 실전반 — 계통 줄을 더해 load → 노드 · 관계는 늘지 않고 만든 쿼리에 {A.SYSTEM}', counts(folder) == first
               and A.SYSTEM in (folder / 'output/load.cypher').read_text(encoding='utf-8'), lines_with(grouped, '늘어난 것') + lines_with(grouped, A.SYSTEM)[:2])
    added = run(folder, 'run.py', 'add')
    guide_shown(book, 'graph', '09b', added, extra_page)
    after = counts(folder)
    grown = {k: after.get(k, 0) - first.get(k, 0) for k in sorted(set(after) | set(first))}
    size = A.DD.NEW_SIZE
    book.check(f'7 실전반 add({EXTRA}/{A.DD.NEW_FOLDER}/) → 새 설비만큼 늘고 Model · Part 그대로', grown.get('Model') == 0 and grown.get('Part') == 0
               and (grown.get('Asset'), grown.get('Component'), grown.get('Sensor')) == (size['equipment.csv'], size['components.csv'], size['sensors.csv']), grown)
    result = same(answers(folder, sections(A.answers_07(True)['questions.cypher']), {n: A.VALUES[n] for n in A.numbers(True)}), A.truth(True))
    book.check('7 실전반 다섯 질문 모두 참값과 같음', all(v['같음'] for v in result.values()) and len(result) == len(A.truth(True)), result)
    guide_shown(book, 'graph', '09c', run(folder, 'run.py', 'ask'), extra_page)

    run(folder, 'run.py', 'clear', '--no-open')
    empty_data(folder)
    write(folder, {**NEW_DATA, **{f'data/model/{n}': t for n, t in NEW_SCHEMA.items()}, 'app/features/mapping.csv': NEW_MAPPING,
                   'app/features/questions.cypher': NEW_QUERIES, 'app/features/questions.md': NEW_QUESTIONS, 'app/features/expected.csv': NEW_EXPECTED})
    run(folder, 'run.py', '--no-open')
    run(folder, 'run.py', 'load', '--no-open')
    now = {k: v for k, v in counts(folder).items() if k in NEW_COUNTS}
    asked = run(folder, 'run.py', 'ask', '--no-open')
    result = same(answers(folder, sections(NEW_QUERIES), NEW_VALUES), new_truth())
    book.check('8 처음 보는 자료 → 틀을 고치지 않고 넣고 묻기', now == NEW_COUNTS and all(v['같음'] for v in result.values()) and len(result) == len(new_truth())
               and '랩 DB가 돌려준 줄' in asked, {'수': now, '질문': result})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('archive', type=Path, help='실전반 학생 ZIP — ontology-lab.zip 또는 graph-lab.zip')
    parser.add_argument('--integrated', type=Path, required=True, help='통합반 학생 ZIP — 같은 랩')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}: 이미 있습니다.')
    out.mkdir(parents=True)
    names = zipfile.ZipFile(args.archive).namelist()
    kind = names[0].split('/')[0]
    book = Book()
    try:
        {'ontology-lab': design, 'graph-lab': graph}[kind](args.archive.resolve(), args.integrated.resolve(), out, book)
    finally:
        (out / 'result.json').write_text(json.dumps(book.items, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        (out / '화면.md').write_text(''.join(f'## {n}. {folder} — {cmd}\n\n```\n{text.rstrip()}\n```\n\n' for n, (folder, cmd, text) in enumerate(SCREENS, 1)),
                                    encoding='utf-8', newline='\n')
        print(f'{sum(i["통과"] for i in book.items)}/{len(book.items)} 통과 — {out / "result.json"}')
    if not all(i['통과'] for i in book.items):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
