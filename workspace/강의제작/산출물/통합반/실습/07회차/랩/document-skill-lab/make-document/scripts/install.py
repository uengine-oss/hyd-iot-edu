"""이 스킬을 내 Codex에 넣는다. 고친 뒤에 다시 치면 고친 판으로 바뀐다.

    python make-document/scripts/install.py      (맥은 python3)

1. 고친 파일이 깨지지 않았는지 본다. 깨졌으면 넣지 않고 어디가 왜 그런지 알린다.
2. 문서를 만드는 데 쓰는 파이썬 묶음이 없으면 깐다.
3. 이 폴더를 홈 폴더의 .agents/skills/make-document로 복사한다. 앞서 넣은 것이 있으면 .agents/make-document_이전/에 날짜를 붙여 남긴다.
"""
import filecmp
import importlib.util
import json
import re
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


def broken():
    """넣으면 안 되는 까닭의 목록. 스킬 글 맨 앞의 보이지 않는 표시(BOM)는 여기서 뗀다 — 있으면 Codex가 스킬을 읽지 못한다(2026-12-24 시험에서 겪음)."""
    sys.path.insert(0, str(HERE / 'scripts'))
    from common import form_errors
    skill = HERE / 'SKILL.md'
    text = skill.read_bytes().decode('utf-8-sig')
    if skill.read_bytes() != text.encode('utf-8'):
        skill.write_bytes(text.encode('utf-8'))
    head = re.match(r'---\r?\n(.*?)\r?\n---\r?\n', text, re.S)
    out = [] if head and re.search(rf'(?m)^name: {re.escape(HERE.name)}\s*$', head[1]) and re.search(r'(?m)^description: \S', head[1]) else ['SKILL.md — 맨 위의 이름과 설명이 깨졌습니다.']
    for path in sorted([*HERE.glob('*.json'), *HERE.glob('forms/*.json')]):
        name = path.relative_to(HERE).as_posix()
        try:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
        except ValueError as e:
            out.append(f'{name} {getattr(e, "lineno", "?")}번째 줄 근처 — 따옴표나 쉼표가 빠졌거나 더 들어갔습니다.')
            continue
        if path.parent.name == 'forms':
            out += [f'{name} — {x}' for x in form_errors(data)]
        elif path.name == 'design.json':
            out += [f'{name} 「{k}」 — 색 번호는 #과 숫자나 A~F 여섯 자리입니다(예: #2E7D5B). 지금: {v}' for k, v in data['색'].items() if v != '자동' and not re.fullmatch(r'#[0-9A-Fa-f]{6}', str(v))]
    return out


def main(home=None):
    sys.stdout.reconfigure(encoding='utf-8')
    wrong = broken()
    if wrong:
        print('멈춤 — 고친 파일에 잘못된 곳이 있어 넣지 않았습니다. 직접 고치거나, 아래 글을 Codex에 붙여 고쳐 달라고 합니다.\n- ' + '\n- '.join(wrong))
        return 1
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
