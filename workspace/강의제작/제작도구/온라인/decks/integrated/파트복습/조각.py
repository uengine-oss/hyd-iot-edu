"""파트 복습 세 편이 함께 쓰는 그림 조각. 새꼴.py의 조각에 번호 · 표시 같은 작은 모양과, 다른 회차 교재의 그림을 빌리는 길을 더했다. 직접 실행하지 않는다."""
import importlib.util
import math  # noqa: F401  (그림들이 * 로 받는다)
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / '.claude/skills/hyd-course-deck').is_dir())
sys.path.insert(0, str(ROOT / 'workspace/강의제작/제작도구/온라인/tools/deck'))
from 새꼴 import *   # noqa: E402,F401,F403
import 새꼴 as _새꼴  # noqa: E402


class Fig(_새꼴.Fig):
    """조각을 겹친 목록으로 넣어도 되게 한 것."""
    def add(self, *xs):
        for x in xs:
            if isinstance(x, (list, tuple)):
                self.add(*x)
            else:
                self.body.append(x)
        return self


옅은글 = '#DCEBFA'


def 빌림(날, *모듈):
    """그 회차 교재의 그림 모듈을 부른다 → (그 회차의 조각, 모듈 …). 그 모듈들이 부르는 「조각」은 그 회차의 것이라 잠깐 바꿔 끼운다. 그 폴더에 아무것도 남기지 않는다."""
    자리 = ROOT / 'workspace/강의제작/제작도구/온라인/decks/integrated' / 날 / 'figures'

    def 불러(n):
        s = importlib.util.spec_from_file_location(f'{날}_{n}', 자리 / f'{n}.py')
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        return m
    내, 전 = sys.modules['조각'], sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        sys.modules['조각'] = 구 = 불러('조각')
        return 구, *map(불러, 모듈)
    finally:
        sys.modules['조각'], sys.dont_write_bytecode = 내, 전


def 번호(cx, cy, n, f, r=21, fill=BLUE, t=16):
    f.add(circle(cx, cy, r, fill=fill, stroke='none', sw=0))
    f.lab(str(n), '', cx, cy, 60, t=t, tc=WHITE, mid=True)


def 판(x, y, w, h, fill=WHITE, r=14):
    return rect(x, y, w, h, r, fill=fill, stroke='none', sw=0)


def 빈칸(x, y, w, h, r=14):
    return rect(x, y, w, h, r, fill='none', stroke=MUTED, sw=2.2, stroke_dasharray='7 6')


def 표시(cx, cy, r=15, 맞음=True):
    return [circle(cx, cy, r, fill=BLUE if 맞음 else NAVY, stroke='none', sw=0), 아이콘('check' if 맞음 else 'x', cx, cy, r * 1.35, WHITE, 2.8)]


def 둥근(그림이름, cx, cy, r=38):
    return [테두리원(cx, cy, r), 사람(cx, cy - r * .12, r / 56) if 그림이름 == '사람' else 로봇(cx, cy + r * .12, r / 54) if 그림이름 == '로봇' else 아이콘(그림이름, cx, cy, r * 1.15, BLUE, 1.7)]


def 곧은(x1, y1, x2, y2, **k):
    return 흐름선([(x1, y1), (x2, y2)], **({'sw': 5, 'size': 16} | k))
