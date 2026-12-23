"""이 스킬을 내 Codex에 넣는다. 고친 뒤에 다시 치면 고친 판으로 바뀐다.

    python make-document/scripts/install.py      (맥은 python3)

1. 문서를 만드는 데 쓰는 파이썬 묶음이 없으면 깐다.
2. 이 폴더를 홈 폴더의 .agents/skills/make-document로 복사한다. 앞서 넣은 것이 있으면 .agents/make-document_이전/에 날짜를 붙여 남긴다.
"""
import filecmp
import importlib.util
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
NEEDS = {'pptx': 'python-pptx', 'docx': 'python-docx', 'openpyxl': 'openpyxl', 'hwpx': 'python-hwpx', 'PIL': 'pillow'}
SKIP = shutil.ignore_patterns('__pycache__')


def same(a, b):
    """두 폴더의 파일과 내용이 같은가."""
    files = lambda root: {p.relative_to(root) for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    return files(a) == files(b) and all(filecmp.cmp(a / f, b / f, shallow=False) for f in files(a))


def main(home=None):
    sys.stdout.reconfigure(encoding='utf-8')
    missing = [pip for name, pip in NEEDS.items() if not importlib.util.find_spec(name)]
    if missing:
        print(f'파이썬 묶음을 깝니다: {" ".join(missing)}', flush=True)
        if subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet', *missing]).returncode:
            print('멈춤 — 묶음을 깔지 못했습니다. 위에 나온 까닭을 보고 인터넷 연결을 확인한 뒤 다시 칩니다.')
            return 1
    base = Path(home or Path.home()) / '.agents'
    target = base / 'skills' / HERE.name
    if HERE == target.resolve():
        print(f'멈춤 — 여기는 이미 넣어 둔 자리입니다({target}). 고치려면 이 폴더를 내 폴더로 복사해 거기서 고친 뒤 다시 칩니다.')
        return 1
    if target.exists():
        if same(HERE, target):
            print(f'이미 같은 판이 들어 있습니다: {target}')
            return 0
        old = base / f'{HERE.name}_이전' / datetime.now().strftime('%Y-%m-%d_%H%M%S')
        old.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(target, old)
        print(f'앞서 넣은 것은 여기에 남겼습니다: {old}')
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(HERE, target, ignore=SKIP)
    print(f'넣었습니다: {target}\nVS Code의 Codex에서 새 대화를 열면 어느 폴더에서나 씁니다.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
