"""드라이브에 올릴 파일을 산출물에서 모아 학생이 볼 이름으로 놓는다(이름과 자리는 배포 「무엇을 어디에」).
언제: 회차의 이론 교재 · 실습자료 · 완성본을 드라이브에 처음 올리거나 새 판으로 바꿀 때. 만든 파일은 작업자가 드라이브 자리에 올리고, 이미 있는 파일의 새 판은 그 파일에 새 버전으로 올린다.
명령: <py> workspace/강의제작/제작도구/배포/드라이브정리.py <출력 폴더> [<반> [<NN> 또는 복습 · 현장]]
  → <출력>/<반>/<NN>회차/{1 이론 교재, 2 실습 자료}/<이름>, 파트 복습 교재는 <출력>/<반>/복습/<이름>, 현장 교재는 <출력>/<반>/현장 수업/<이름>. 파일마다 이름 · 크기 · sha256을 찍는다(올린 뒤 받은 것과 견줄 값).
계획: 이 폴더의 정리판원본.json {"<반>": {"<NN>": {"<드라이브 이름>": "<산출물 폴더 기준 원본>", …}}} — 적은 이름이 그대로 드라이브와 클래스룸 카드에 보이고, 적은 차례가 붙이는 차례다. 파트 복습은 <NN> 자리에 「복습」, 현장 교재는 「현장」을 적는다.
  저장소에 올릴 수 없는 값이 든 학생 ZIP(지침 「배포」 「틀리기 쉬운 곳」 끝 줄)은 원본을 저장소 루트 기준 `작업/_로컬/배포/…`로 적는다 — 그 파일은 이 PC에만 있다.
멈추는 때(아무것도 만들지 않는다): 이름이 아래 꼴이 아님, 원본이 없음, 실습자료 · 완성본 ZIP 안에 가이드가 들어 있음(가이드는 웹 하나다 — 지침 「가이드」),
  실습자료의 가이드가 아직 웹에 없음(학생이 ZIP만 받고 가이드를 열지 못한다).
"""
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / '산출물'
ROOT = HERE.parents[3]
sys.path.append(str(HERE.parent / '가이드'))
from 웹쪽만들기 import listed  # noqa: E402
REVIEW, ONSITE = '복습', '현장'
KINDS = ((re.compile(r'(\d\d)회차 이론 교재\.pptx'), '1 이론 교재'),
         (re.compile(r'(?:실습자료|완성본) · (\d{1,2})-\d 실습 · [^\[\]]+\.\w+'), '2 실습 자료'),      # 대괄호가 든 이름은 푼 폴더에서 PowerShell이 길을 잃는다
         (re.compile(r'(?:온톨로지|에이전트|프로세스) (복습) 교재\.pptx'), ''),      # 회차가 없는 파트 복습은 「복습」 폴더에 바로 둔다
         (re.compile(r'(현장) \d{1,2}회 \(온라인 \d{1,2}(?:, \d{1,2})*회차\)\.pptx'), ''))      # 현장 교재는 반마다 「현장 수업」 폴더에 바로 둔다


def folder(nn):
    return {REVIEW: REVIEW, ONSITE: '현장 수업'}.get(nn, f'{nn}회차')


def place(name, nn, src):
    """그 파일이 놓일 드라이브 폴더. 이름이나 원본이 틀렸으면 까닭 글을 돌려준다."""
    hit = next(((m, where) for rule, where in KINDS if (m := rule.fullmatch(name))), None)
    if not hit or hit[0][1].zfill(2) != nn:
        return None, f'이름이 「NN회차 이론 교재.pptx」 · 「실습자료 · N-M 실습 · ….zip」 · 「온톨로지 복습 교재.pptx」 · 「현장 2회 (온라인 2, 3회차).pptx」 꼴이 아니거나 {folder(nn)} 자리가 아니다'
    if not src.is_file():
        return None, f'원본이 없다: {src}'
    if src.suffix == '.zip':
        with zipfile.ZipFile(src) as z:
            guides = [n for n in z.namelist() if n.endswith('_guide.html') or n.rsplit('/', 1)[-1] in ('guide.html', '안내.html', '가이드.html')]
        if guides:
            return None, f'ZIP 안에 가이드가 있다: {guides} — 실습시작/lab_package.py <랩 폴더> --web <N-M> --version <새 판>'
    if name.startswith('실습자료'):
        web = name.split(' · ')[1].split()[0] + ('-plus' if src.suffix and name.removesuffix(src.suffix).endswith('(실전반)') else '')
        if web not in listed():
            return None, f'가이드 {web}가 아직 웹에 없다 — 가이드/웹에낼것.txt에 먼저 낸다'
    return hit[1], ''


def main(argv):
    if not 1 <= len(argv) <= 3:
        sys.exit(__doc__)
    dst, only = Path(argv[0]), argv[1:]
    plan = json.loads((HERE / '정리판원본.json').read_text(encoding='utf-8'))
    todo = [(course, nn, name, (ROOT if src.startswith('작업/') else OUT) / src) for course, sessions in plan.items() for nn, files in sessions.items() for name, src in files.items() if [course, nn][:len(only)] == only]
    if not todo:
        sys.exit(f'정리판원본.json에 {" ".join(only)}가 없다 — 그 회차 줄을 더한다')
    placed = [(*t, *place(t[2], t[1], t[3])) for t in todo]
    bad = [f'  {course} {nn} | {name}: {why}' for course, nn, name, _, _, why in placed if why]
    if bad:
        sys.exit('멈춤 — 아무것도 만들지 않았다\n' + '\n'.join(bad))
    for course, nn in dict.fromkeys(t[:2] for t in todo):
        shutil.rmtree(dst / course / folder(nn), ignore_errors=True)
        print(f'== {course} {folder(nn)}')
        for c, n, name, src, where, _ in placed:
            if (c, n) == (course, nn):
                f = dst / course / folder(nn) / where / name
                f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, f)
                print(f'   {where} | {name} · {f.stat().st_size / 1e6:.2f}MB · sha256 {hashlib.sha256(f.read_bytes()).hexdigest()[:12]}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])
