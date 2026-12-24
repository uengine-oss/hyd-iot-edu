"""한 벌(이 폴더 아래 `실전반_현장2회/` 같은 폴더)의 글과 그림을 읽는다. 벌마다 `원고.json`(화면 글과 노트의 정본) · `그림.py`(장마다의 그림 함수) · `윤문.json`(윤문에 붙일 맥락)이 있다."""
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace
HERE = Path(__file__).resolve().parent


def 벌들():
    return sorted(p.parent.name for p in HERE.glob('*/원고.json'))


def 자리(벌):
    p = HERE / 벌
    if not (p / '원고.json').is_file():
        raise SystemExit(f'멈춤: {p}에 원고.json이 없다 — 있는 벌: {", ".join(벌들()) or "없음"}')
    return p


def 읽기(벌):
    return SimpleNamespace(**json.loads((자리(벌) / '원고.json').read_text(encoding='utf-8')))


def 그림(벌):
    이름 = f'그림_{벌}'
    if 이름 not in sys.modules:
        s = importlib.util.spec_from_file_location(이름, 자리(벌) / '그림.py')
        sys.modules[이름] = m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
    return sys.modules[이름]
