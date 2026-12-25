"""여러 문서가 함께 쓰는 것: 파일 읽기, 색 맞추기, 글 폭 재기, 칸 검사."""
import colorsys
import json
import re
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
LINE = 1.32                   # 한 줄 높이(글자 크기의 배수)


class Stop(Exception):
    """사람이 읽을 까닭을 들고 멈춘다."""


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        raise Stop(f'{path} 파일이 없습니다.')
    except json.JSONDecodeError as e:
        raise Stop(f'{path} {e.lineno}번째 줄을 읽지 못했습니다. 쉼표나 따옴표가 빠졌는지 봅니다. ({e.msg})')


# ───────────── 색: 중심색 하나에서 나머지를 맞춘다 ─────────────
def rgb(code):
    code = str(code).lstrip('#')
    if len(code) != 6 or any(c not in '0123456789abcdefABCDEF' for c in code):
        raise Stop(f'design.json의 색 「{code}」을 알 수 없습니다. #1A6FC4처럼 여섯 자리로 적습니다.')
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, light, sat=None):
    h, _, s = colorsys.rgb_to_hls(*[x / 255 for x in c])
    return tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, light, s if sat is None else min(s, sat)))


def bright(c):
    part = [x / 255 / 12.92 if x / 255 <= 0.03928 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * part[0] + 0.7152 * part[1] + 0.0722 * part[2]


def contrast(a, b):
    x, y = sorted((bright(a), bright(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


WHITE, INK = (255, 255, 255), (31, 42, 58)


class Design:
    def __init__(self):
        d = load(HOME / 'design.json')
        color = d['색']
        self.main = rgb(color['중심색'])

        def pick(name, auto):
            return auto if color.get(name, '자동') == '자동' else rgb(color[name])
        self.dark = pick('짙은색', shade(self.main, 0.17, 0.6))
        self.light = pick('밝은색', shade(self.main, 0.66, 0.85))
        self.pale = pick('바탕색', shade(self.main, 0.95, 0.85))
        self.text = self.main                       # 흰 바탕에 쓰는 중심색 글자. 흐리면 읽힐 때까지 짙게 한다
        light = colorsys.rgb_to_hls(*[x / 255 for x in self.main])[1]
        while contrast(self.text, self.pale) < 4.5 and light > 0.05:
            light -= 0.02
            self.text = shade(self.main, light)
        self.grey, self.panel, self.muted = (211, 217, 225), (243, 246, 249), (85, 97, 117)
        self.font, self.size = d['글꼴'], d['글자 크기']
        self.foot, self.page = d.get('맨 아래 글', ''), d.get('쪽 번호', True)

    def on(self, back):
        """그 바탕 위에서 읽히는 글자 색."""
        return WHITE if contrast(WHITE, back) >= 3 else INK


# ───────────── 글: 칸에 들어가는지 잰다 ─────────────
_FONTS = {}


def ruler(size, bold):
    from PIL import ImageFont
    key = (round(size * 4), bold)
    if key not in _FONTS:
        _FONTS[key] = None
        for p in ([Path('C:/Windows/Fonts/malgunbd.ttf' if bold else 'C:/Windows/Fonts/malgun.ttf')]
                  + [Path('/System/Library/Fonts/AppleSDGothicNeo.ttc')]):
            if p.is_file():
                _FONTS[key] = ImageFont.truetype(str(p), key[0] * 4)     # 크게 재서 나눈다
                break
    return _FONTS[key]


def width(text, size, bold=False):
    f = ruler(size, bold)
    if f:
        return f.getlength(text) / f.size * size / 72 * 1.02
    return sum(0.3 if c == ' ' else 1.0 if ord(c) > 0x2E80 else 0.58 for c in text) * size / 72


def wrap(text, size, w, bold=False):
    """띄어쓰기에서만 줄을 바꿨을 때의 줄들."""
    out = []
    for para in str(text).split('\n'):
        now = ''
        for word in para.split(' '):
            nxt = f'{now} {word}' if now else word
            if not now or width(nxt, size, bold) <= w:
                now = nxt
            else:
                out.append(now)
                now = word
        out.append(now)
    return out


# ───────────── 칸 검사 ─────────────
MIXED = re.compile(r'\S*[가-힣][\u0400-\u052F\u0590-\u06FF\u0900-\u0E7F\u3040-\u30FF\u4E00-\u9FFF]+\S*')      # 한국어 낱말에 바로 붙은 다른 나라 글자


def stray(x, where=''):
    """잘못 섞인 글자가 있는 곳. 셸로 파일을 쓰다 `n이나 \\n이 그대로 들어가면 문서에 찍히고, LLM은 가끔 조사 하나를 다른 나라 글자로 적는다(「네 요일で」 — 2026-12-24 시험)."""
    if isinstance(x, dict):
        return [e for k, v in x.items() for e in stray(v, f'{where} {k}'.strip())]
    if isinstance(x, list):
        return [e for i, v in enumerate(x, 1) for e in stray(v, f'{where} {i}번째')]
    if not isinstance(x, str):
        return []
    return [f'{where} — 줄바꿈이 {m} 글자로 적혀 있습니다. 진짜 줄바꿈으로 고칩니다.' for m in ('`n', '\\n') if m in x][:1] + [
        f'{where} — 「{m[0]}」에 다른 나라 글자가 섞였습니다. 한국어로 고쳐 적습니다.' for m in MIXED.finditer(x)]


def check_value(where, name, rule, val, icons, out):
    here = f'{where} 「{name}」'
    if rule.get('아이콘'):
        if val not in icons:
            out.append(f'{here} — 「{val}」이라는 아이콘이 없습니다. guide에 나온 아이콘 이름에서 고릅니다.')
    elif rule.get('참거짓'):
        if not isinstance(val, bool):
            out.append(f'{here} — true나 false를 적습니다.')
    elif rule.get('번호'):
        if not isinstance(val, int) or isinstance(val, bool) or val < 1:
            out.append(f'{here} — 1부터 세는 번호를 적습니다.')
    elif '고르기' in rule:
        if val not in rule['고르기']:
            out.append(f'{here} — {" · ".join(rule["고르기"])} 가운데 하나를 적습니다.')
    elif '개수' in rule:
        low, high = rule['개수']
        if not isinstance(val, list) or not low <= len(val) <= high:
            out.append(f'{here} — {low}개에서 {high}개까지 넣습니다. 지금 {len(val) if isinstance(val, list) else "목록이 아님"}.')
            return
        for i, one in enumerate(val, 1):
            check_cells(f'{here} {i}번째', rule['칸'], one, icons, out)
    elif '칸' in rule:
        check_cells(here, rule['칸'], val, icons, out)
    elif '숫자 목록' in rule:
        low, high = rule['숫자 목록']
        if not isinstance(val, list) or not low <= len(val) <= high or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in val):
            out.append(f'{here} — 숫자만 {low}개에서 {high}개까지 넣습니다. 단위는 「단위」 칸에 적습니다.')
    elif '목록' in rule or '줄 목록' in rule:
        low, high = rule.get('목록') or rule['줄 목록']
        if not isinstance(val, list) or not low <= len(val) <= high:
            out.append(f'{here} — {low}개에서 {high}개까지 넣습니다.')
            return
        flat = val if '목록' in rule else [v for r in val for v in (r if isinstance(r, list) else [r])]
        for v in flat:
            if isinstance(v, bool) or not isinstance(v, (str, int, float)) or '목록' in rule and not str(v).strip():
                out.append(f'{here} — 하나하나 글로 적습니다. 지금: {str(v)[:30]}' + (' (빈칸은 ""로 둡니다)' if v is None else ''))
            elif len(str(v).replace('**', '')) > rule['글자']:
                out.append(f'{here} — 「{str(v)[:16]}」이 {len(str(v))}글자입니다. {rule["글자"]}글자까지입니다.')
    else:
        if not isinstance(val, str) or not val.strip():
            out.append(f'{here} — 비어 있습니다.')
        elif len(val.replace('**', '')) > rule['글자']:
            out.append(f'{here} — {len(val)}글자입니다. {rule["글자"]}글자까지입니다. 「{val[:20]}」')


def check_cells(where, rules, val, icons, out):
    if not isinstance(val, dict):
        out.append(f'{where} — 칸 이름과 값으로 적습니다.')
        return
    for name, rule in rules.items():
        if name in val and val[name] not in ('', None):
            check_value(where, name, rule, val[name], icons, out)
        elif not rule.get('없어도 됨'):
            out.append(f'{where} 「{name}」 — 비어 있습니다.')
    for name in val:
        if name not in rules and name != '모양':
            out.append(f'{where} 「{name}」 — 이런 칸은 없습니다. 있는 칸: {" · ".join(rules)}')


FORM = {                                      # 틀에 쓸 수 있는 이름. 여기 없는 이름은 코드가 모르니 조용히 넘기지 않고 알린다
    '틀': {'이름', '종류', '언제', '먼저 정할 것', '규칙', '긴 글', '장 수', '시간에 맞는 장 수', '차례', '차례 규칙', '꼭 들어갈 모양', '쓰지 않을 모양', '맨 위 칸', '절', '절 수', '절 규칙'},
    '맨 위 칸': {'글자', '없어도 됨', '쓰는 법', '기본값'},
    '절 규칙': {'꼭', '머리'},
    '차례 규칙': {'몇 장까지'},
}
STAGE = ('표지', '목차', '나눔', '정리')         # 이야기의 대목이 아니라 자료를 여닫는 장 — 「차례」에 적지 않아도 넣을 수 있다


def form_errors(form):
    found = [('틀', '', form)] + [(k, f' 「{n}」', v) for k in ('맨 위 칸', '절 규칙', '차례 규칙') for n, v in form.get(k, {}).items()]
    return [f'{part}{where} — 「{k}」는 쓸 수 없는 이름입니다. 쓸 수 있는 이름: {" · ".join(sorted(FORM[part]))}' for part, where, one in found for k in one if k not in FORM[part]] + [
        f'절 규칙 「{n}」 — 「절」에 그 제목이 없습니다.' for n in form.get('절 규칙', {}) if n not in form.get('절', [])] + (talk_errors(form) if form.get('종류') == '발표' else [])


def beats(form):
    """발표 틀의 「차례」에서 이야기 대목의 이름만(여닫는 장과 ...는 뺀다)."""
    return [x for x in form['차례'] if x != '...' and x not in STAGE]


def talk_errors(form):
    """발표 틀이 지킬 수 있는 틀인지 — 문서를 만들 때가 아니라 틀을 고친 바로 그때(guide) 걸리게 한다."""
    lack = [k for k in ('차례', '장 수') if not isinstance(form.get(k), list) or not form[k]]
    if lack:
        return [f'발표 틀에는 「{k}」가 있어야 합니다.' for k in lack]
    kinds, names = load(HOME / 'shapes.json')['모양'], beats(form)
    out = [f'{k} 「{x}」 — 그런 장 모양이 없습니다. 있는 모양: {" · ".join(kinds)}' for k in ('꼭 들어갈 모양', '쓰지 않을 모양') for x in form.get(k, []) if x not in kinds]
    out += [f'맨 위 칸 「{x}」 — 표지에 그런 칸이 없습니다. 있는 칸: {" · ".join(kinds["표지"]["칸"])}' for x in form.get('맨 위 칸', {}) if x not in kinds['표지']['칸']]
    out += [f'차례 규칙 「{x}」 — 「차례」에 그 대목이 없습니다. 있는 대목: {" · ".join(names)}' for x in form.get('차례 규칙', {}) if x not in names]
    out += [f'차례 「{x}」 — 두 번 나옵니다. 대목마다 이름을 다르게 짓습니다.' for x in dict.fromkeys(names) if names.count(x) > 1]
    if len(names) > form['장 수'][-1]:
        out.append(f'「장 수」는 {form["장 수"][-1]}장까지인데 「차례」의 대목이 {len(names)}개입니다.')
    return out


def beat_errors(form, pages):
    """장마다 적은 「대목」이 틀의 차례대로인지, 빠진 대목은 없는지, 정한 장 수를 넘지 않는지."""
    names, order, out, now = beats(form), form['차례'], [], []
    for i, page in enumerate(pages, 1):
        mine, kind = page.get('대목'), page.get('모양')
        if mine and mine not in names:
            out.append(f'{i}번째 장 「대목」 — 「{mine}」은 틀의 차례에 없습니다.' + (f' 있는 대목: {" · ".join(names)}' if names else ' 이 틀에서는 「대목」을 적지 않습니다.'))
        elif names and '...' not in order and not mine and kind not in STAGE:
            out.append(f'{i}번째 장 — 「대목」에 이 장이 어느 대목인지 적습니다: {" · ".join(names)}')
        here = mine or kind
        if (here in names or here in order or here not in STAGE) and (not now or now[-1] != here):
            now.append(here)
    if out:
        return out
    count = {x: sum(p.get('대목') == x for p in pages) for x in names}
    return order_errors('이야기', order, now) + [f'대목 「{x}」 — {count[x]}장입니다. 틀에서 {r["몇 장까지"]}장까지로 정했습니다. 한 장으로 합칩니다.' for x, r in form.get('차례 규칙', {}).items() if count[x] > r['몇 장까지']]


def free(target):
    """같은 이름의 파일이 있으면 덮지 않고 이름 뒤에 번호를 붙인다 — 사용자가 고쳐 두었거나 열어 둔 파일일 수 있다."""
    path, n = Path(target), 2
    while path.exists():
        path, n = Path(target).with_name(f'{Path(target).stem} ({n}){Path(target).suffix}'), n + 1
    return str(path)


def form_of(name):
    """틀 하나를 읽는다. 없는 이름이면 있는 틀을 알려 주며 멈춘다."""
    path = HOME / 'forms' / f'{name}.json'
    if not path.is_file():
        raise Stop(f'「{name}」이라는 틀이 없습니다. 있는 틀: {" · ".join(sorted(p.stem for p in (HOME / "forms").glob("*.json")))}')
    form = load(path)
    wrong = form_errors(form)
    if wrong:
        raise Stop(f'forms/{name}.json을 고쳐야 합니다.\n- ' + '\n- '.join(wrong))
    return form


def order_errors(what, order, now):
    """틀의 차례(...는 자유롭게 채우는 자리)와 지금 차례를 비교한다."""
    if '...' not in order:
        return [] if now == order else [f'{what}의 차례가 틀과 다릅니다. 틀: {" → ".join(order)}, 지금: {" → ".join(map(str, now))}']
    cut = order.index('...')
    front, back, out = order[:cut], order[cut + 1:], []
    if now[:len(front)] != front:
        out.append(f'앞의 차례가 틀과 다릅니다. 틀: {" → ".join(front)}, 지금: {" → ".join(map(str, now[:len(front)]))}')
    if back and now[-len(back):] != back:
        out.append(f'끝의 차례가 틀과 다릅니다. 틀: {" → ".join(back)}, 지금: {" → ".join(map(str, now[-len(back):]))}')
    return out
