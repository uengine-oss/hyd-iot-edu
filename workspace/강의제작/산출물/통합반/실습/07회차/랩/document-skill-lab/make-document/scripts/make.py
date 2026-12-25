"""문서를 만드는 명령. 내용은 내용 파일(결과와 이름이 같은 .json)에 쓰고, 모양과 검사는 이 폴더의 코드가 맡는다.

    python make.py guide                         만들 수 있는 문서(틀)의 목록
    python make.py guide <틀>                    그 틀의 차례 · 규칙 · 칸, 넣어 둔 본보기의 차례와 말투
    python make.py make <내용>.json <결과>       검사하고, 걸린 곳이 없으면 만든다. 끝 이름이 종류를 정한다(.pptx .hwpx .docx .xlsx)
    python make.py set <내용>.json <자리> <새 글> …   칸만 고친다. 자리는 3.제목(3번째 장의 제목) · 3.묶음.2.설명 꼴. 여러 곳이면 이어서 적는다
    python make.py read <파일>                   양식이나 자료 파일에 무엇이 있는지 본다
    python make.py fill <양식> values.json <결과>  이미 있는 양식(.hwpx .docx)의 빈칸을 채운다
    python make.py pdf <파일>                    만든 문서를 PDF로도 저장한다(윈도우의 오피스 · 한글이 없는 형식은 안내만)

필요한 것: python -m pip install python-pptx python-docx openpyxl python-hwpx
"""
import json
import sys
from collections import Counter
from pathlib import Path

from common import HOME, Stop, beats, form_of, free, load, stray

ENDS = {'발표': ('.pptx',), '문서': ('.hwpx', '.docx'), '표': ('.xlsx',)}
SAMPLES = ('.pptx', '.docx', '.hwpx', '.xlsx')


# ───────────── 안내 ─────────────
def cell(name, rule):
    """칸 하나를 짧은 글로. (n자)는 위 끝, ?는 비워도 되는 칸."""
    if '개수' in rule:
        text = f'{name}[{rule["개수"][0]}~{rule["개수"][1]}개: {", ".join(cell(k, v) for k, v in rule["칸"].items())}]'
    elif '칸' in rule:
        text = f'{name}{{{", ".join(cell(k, v) for k, v in rule["칸"].items())}}}'
    elif '고르기' in rule:
        text = f'{name}({"/".join(rule["고르기"])})'
    elif '숫자 목록' in rule:
        text = f'{name}[숫자 {rule["숫자 목록"][0]}~{rule["숫자 목록"][1]}개]'
    elif '줄 목록' in rule:
        text = f'{name}[[칸마다 {rule["글자"]}자] {rule["줄 목록"][0]}~{rule["줄 목록"][1]}줄]'
    elif '아무 줄' in rule:
        text = f'{name}[[칸마다 값] ...]'
    elif '이름 목록' in rule:
        text = f'{name}[칸 이름 ...]'
    elif '짝' in rule:
        text = f'{name}{{칸 이름: 글}}'
    elif '목록' in rule:
        text = f'{name}[{rule["글자"]}자 {rule["목록"][0]}~{rule["목록"][1]}개]'
    elif rule.get('아이콘') or rule.get('번호') or rule.get('참거짓'):
        text = f'{name}({"아이콘" if rule.get("아이콘") else "번호" if rule.get("번호") else "true/false"})'
    else:
        text = f'{name}({rule["글자"]}자' + (f', 적지 않으면 「{rule["기본값"]}」' if rule.get('기본값') else '') + ')'
    return text + ('?' if rule.get('없어도 됨') else '')


def hints(where, cells):
    for k, v in cells.items():
        if isinstance(v, dict) and '쓰는 법' in v:
            print(f'- {where}「{k}」: {v["쓰는 법"]}')
        if isinstance(v, dict) and '칸' in v:
            hints(where, v['칸'])


def samples(ends):
    folder = HOME / 'samples'
    return [f.name for f in sorted(folder.iterdir()) if f.suffix.lower() in ends and not f.name.startswith('~$')] if folder.is_dir() else []      # ~$…는 파워포인트로 열어 둔 동안만 있는 파일


def guide(name=None):
    if not name:
        print('# 만들 수 있는 문서 — 「언제」를 보고 하나를 골라 guide <틀>을 돌린다')
        for f in sorted((HOME / 'forms').glob('*.json')):
            x = load(f)
            print(f'- {f.stem} ({x["이름"]}, {" · ".join(ENDS[x["종류"]])}): {x["언제"]}')
        print('- 이미 있는 양식 파일의 빈칸을 채우는 일이면 틀을 고르지 않고 read와 fill을 쓴다')
        return
    x = form_of(name)
    print(f'# {x["이름"]} — {x["언제"]}\n기본: {" · ".join(f"{k} {v}" for k, v in x["먼저 정할 것"].items())}')
    if '장 수' in x:
        print(f'{x["장 수"][0]}~{x["장 수"][1]}장, {x.get("시간에 맞는 장 수", "")}\n차례: {" → ".join(x["차례"])}')
        if beats(x):
            print(f'장마다 「대목」에 그 장이 맡은 대목의 이름을 적는다: {" · ".join(beats(x))}. 빠지는 대목 없이 이 차례로 둔다' + ''.join(f'. 「{k}」는 {v["몇 장까지"]}장까지' for k, v in x.get('차례 규칙', {}).items()))
        for k, r in x.get('맨 위 칸', {}).items():
            print(f'표지의 「{k}」는 늘 「{r.get("기본값", "")}」 — 코드가 채우니 적지 않아도 된다')
        for k in ('꼭 들어갈 모양', '쓰지 않을 모양'):
            if x.get(k):
                print(f'{k}: {" · ".join(x[k])}')
    if '절' in x:
        print(f'절: {" → ".join(x["절"])}' + (f' ({x["절 수"][0]}~{x["절 수"][1]}개, ...의 제목은 네가 짓는다)' if '절 수' in x else ' (이 제목 그대로)'))
        for k, v in x.get('절 규칙', {}).items():
            print(f'- 절 「{k}」에는 「{v["꼭"]}」가 꼭 들어간다' + (f'. 머리는 {" · ".join(v["머리"])}' if v.get('머리') else ''))
    print('규칙')
    for line in x['규칙'] + ([x['긴 글']] if x.get('긴 글') else []) + load(HOME / 'writing.json')['규칙']:
        print('-', line)
    if x['종류'] == '발표':
        book = load(HOME / 'shapes.json')
        print('\n# 장 모양과 칸 — (n자)는 위 끝, ?는 비워도 되는 칸')
        print('모든 장:', ', '.join(cell(k, v) for k, v in book['모든 장'].items()))
        for k, v in book['모양'].items():
            skip = f' / 쓰지 않는 칸: {" · ".join(v["쓰지 않는 칸"])}' if v.get('쓰지 않는 칸') else ''
            print(f'- {k}: {v["언제"]}\n    {", ".join(cell(a, b) for a, b in v["칸"].items())}{skip}')
        print('\n# 칸을 쓰는 법')
        hints('모든 장 ', book['모든 장'])
        for k, v in book['모양'].items():
            hints(f'{k} ', v['칸'])
        print('\n# 아이콘 이름\n' + ' '.join(load(HOME / 'icons/names.json')))
        shape = '{"틀": "%s", "장": [{"모양": "표지", "제목": "…", "한 줄": "…", "아이콘": "책", "말할 것": "…"}, {"모양": "나란히", "제목": "…", "묶음": [{"이름": "…", "설명": "…", "아이콘": "눈"}, …], "강조": 1}, …]}' % name
    elif x['종류'] == '문서':
        book = load(HOME / 'blocks.json')
        print('\n# 맨 위 — (n자)는 위 끝, ?는 비워도 되는 칸')
        print(', '.join(cell(k, v) for k, v in book['맨 위'].items()))
        print(f'알림{{{", ".join(cell(k, v) for k, v in x["맨 위 칸"].items())}}}')
        print('\n# 절 안에 넣는 글감')
        for k, v in book['내용'].items():
            rule = v['칸']
            print(f'- {k}: {v["언제"]}\n    {cell(k, rule if {"글자", "목록", "개수"} & set(rule) else {"칸": rule})}')
        print('\n# 칸을 쓰는 법')
        hints('', book['맨 위'])
        for k, v in book['내용'].items():
            hints(f'{k} ', v['칸'])
        print('\n# 아이콘 이름(흐름 그림에 쓴다)\n' + ' '.join(load(HOME / 'icons/names.json')))
        shape = '{"틀": "%s", "갈래": "…", "제목": "…", "말투": "…", "알림": {…}, "핵심 숫자": [{"값": "…", "이름": "…", "비교": "…"}, …], "요약": "…", "절": [{"제목": "…", "내용": [{"문단": "…"}, {"목록": ["…", "…"]}, {"표": {"이름": "…", "머리": ["…"], "줄": [["…"]]}}]}, …]}' % name
    else:
        book = load(HOME / 'sheets.json')
        print('\n# 칸 — ?는 비워도 되는 칸')
        print('맨 위:', ', '.join(cell(k, v) for k, v in book['맨 위'].items()))
        print('시트마다:', ', '.join(cell(k, v) for k, v in book['시트'].items()))
        print(cell('비교', book['비교']))
        print('\n# 칸을 쓰는 법')
        hints('', book['시트'])
        hints('', {'비교': {'쓰는 법': book['비교']['쓰는 법']}})
        shape = '{"틀": "%s", "제목": "…", "시트": [{"이름": "…", "머리": ["날짜", "…"], "줄": [["2026-12-07", 412], …], "단위": {"…": "개"}, "합계": ["…"], "평균": ["…"]}, …], "비교": {"앞": "…", "뒤": "…", "항목": ["…"], "무엇으로": "합계"}}' % name
    print('\n# 내용 파일의 꼴\n' + shape)
    have = samples(ENDS[x['종류']])
    if not have:
        print('\n# 본보기\n없음 — 틀만 보고 만든다')
    else:
        print('\n# 본보기 — 이야기를 풀어 가는 차례, 장 제목을 짓는 꼴, 끝맺는 말을 먼저 보고 그대로 따른다. 위 규칙과 다르면 본보기가 앞선다. 내용과 문장은 옮기지 않는다')
        for f in have:
            print(f'\n## samples/{f}')
            read(HOME / 'samples' / f, voice=True)


# ───────────── 읽기 ─────────────
def read_slides(path, voice=False):
    """본보기 발표 자료의 차례와 말투, 많이 쓴 색과 글꼴. voice면 차례와 말투만."""
    from pptx import Presentation
    prs = Presentation(path)
    colors, fonts = Counter(), Counter()
    for i, s in enumerate(prs.slides, 1):
        lines = []
        for sh in s.shapes:
            for el in sh._element.iter():
                tag = el.tag.rsplit('}', 1)[-1]
                if tag == 'srgbClr':
                    colors['#' + el.get('val').upper()] += 1
                if tag in ('latin', 'ea') and el.get('typeface'):
                    fonts[el.get('typeface')] += 1
            if sh.has_text_frame and sh.text_frame.text.strip():
                lines.append((sh.top or 0, sh.text_frame.text.strip().replace('\n', ' / ')))
        print(f'[{i}] ' + ' | '.join(t for _, t in sorted(lines)[:12]))
        if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip():
            print('    메모:', s.notes_slide.notes_text_frame.text.strip().replace('\n', ' ')[:200])
    if voice:
        return
    print('많이 쓴 색:', ' '.join(c for c, _ in colors.most_common(6)) or '(테마 색만 씀)')
    print('글꼴:', ' · '.join(f for f, _ in fonts.most_common(3)) or '(테마 글꼴)')


def read(path, voice=False):
    """파일에 든 것을 글로 보인다. voice면 본보기로 — 차례와 말투만 보이고 양식의 빈칸은 보이지 않는다."""
    kind = Path(path).suffix.lower()
    if not Path(path).is_file():
        raise Stop(f'{path} 파일이 없습니다.')
    if kind == '.pptx':
        return read_slides(path, voice)
    if kind == '.xlsx':
        from openpyxl import load_workbook
        for ws in load_workbook(path):
            print(f'\n[{ws.title}] {ws.dimensions}')
            for row in ws.iter_rows(max_row=min(ws.max_row, 40), values_only=True):
                if any(v is not None for v in row):
                    print('  ' + ' | '.join('' if v is None else str(v) for v in row))
        return
    import fill
    form = fill.open_form(path)
    lines = [p.text.strip() for p in form.doc.paragraphs if (p.text or '').strip()]
    print('[글]\n  ' + '\n  '.join(x[:120] for x in lines[:60]))
    if not voice:
        fill.look(path)


# ───────────── 고치기 ─────────────
def put(source, pairs):
    """내용 파일의 칸만 바꾼다. 윈도우의 PowerShell 5.1은 한국어가 든 파이썬 코드를 파이프로 넘기면 글자를 「?」로 바꾼다(2026-12-24 시험에서 그래서 문서를 못 만듦) — 명령 뒤에 적은 글은 깨지지 않는다."""
    content = load(source)
    for place, new in zip(pairs[::2], pairs[1::2]):
        steps = place.split('.')
        if steps[0].isdigit() and isinstance(content.get('장'), list):
            steps = ['장'] + steps
        spot = content
        for i, step in enumerate(steps):
            last = i == len(steps) - 1
            if isinstance(spot, list):
                if not step.isdigit() or not 1 <= int(step) <= len(spot):
                    raise Stop(f'「{place}」 — {".".join(steps[:i])}에는 1부터 {len(spot)}까지 있습니다.')
                step = int(step) - 1
            elif not isinstance(spot, dict) or not last and step not in spot:
                raise Stop(f'「{place}」 — 「{step}」 칸이 없습니다.' + (f' 있는 칸: {" · ".join(spot)}' if isinstance(spot, dict) else ''))
            if last:
                old = spot[step] if isinstance(spot, list) else spot.get(step)
                try:
                    spot[step] = json.loads(new) if new[:1] in '[{' or isinstance(old, (int, float)) else new
                except ValueError:
                    raise Stop(f'「{place}」 — 숫자나 목록이 들어갈 자리입니다. 지금 적은 글: {new[:40]}')
            else:
                spot = spot[step]
    Path(source).write_text(json.dumps(content, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'고쳤습니다: {" · ".join(pairs[::2])}')


# ───────────── 만들기 ─────────────
def make(source, target):
    content = load(source)
    form = form_of(content.get('틀'))
    end = Path(target).suffix.lower()
    if end not in ENDS[form['종류']]:
        raise Stop(f'「{form["이름"]}」 틀로는 {" · ".join(ENDS[form["종류"]])} 파일을 만듭니다. 지금 이름: {Path(target).name}')
    if form['종류'] == '발표':
        import slides as maker
    elif form['종류'] == '문서':
        import paper as maker
    else:
        import sheet as maker
    errors = stray(content)
    if errors:
        return errors, ''
    try:
        maker.check(content)
    except (TypeError, AttributeError, KeyError) as e:
        raise Stop(f'내용 파일의 꼴이 안내와 다릅니다({e}). guide {content["틀"]}의 「내용 파일의 꼴」과 맞춰 봅니다.')
    return maker.build(content, target)


def pdf(path):
    """윈도우에 깔린 오피스로 저장한다. 없으면 손으로 하는 길을 알린다."""
    import subprocess
    src = Path(path).resolve()
    out, kind = src.with_suffix('.pdf'), src.suffix.lower()
    if not src.is_file():
        raise Stop(f'{path} 파일이 없습니다.')
    if kind == '.hwpx':
        raise Stop('한글 파일은 바로 바꾸지 못합니다. 같은 내용 파일로 .docx를 만들어 그 파일을 바꾸거나, 한글에서 파일 › PDF로 저장하기를 누릅니다.')
    by_hand = f'{src.name} 파일을 열고 파일 › 다른 이름으로 저장에서 PDF를 고릅니다.'
    if sys.platform != 'win32' or kind not in ('.docx', '.pptx', '.xlsx'):
        raise Stop(by_hand)
    act = {'.docx': ('Word.Application', "$d=$a.Documents.Open($i,$false,$true);$d.ExportAsFixedFormat($o,17);$d.Close(0)"),
           '.pptx': ('PowerPoint.Application', "$d=$a.Presentations.Open($i,-1,0,0);$d.SaveAs($o,32);$d.Close()"),
           '.xlsx': ('Excel.Application', "$d=$a.Workbooks.Open($i,0,$true);$d.ExportAsFixedFormat(0,$o);$d.Close($false)")}[kind]
    process = {'.docx': 'WINWORD', '.pptx': 'POWERPNT', '.xlsx': 'EXCEL'}[kind]
    script = (f"$i='{str(src).replace(chr(39), chr(39) * 2)}';$o='{str(out).replace(chr(39), chr(39) * 2)}';$was=[bool](Get-Process {process} -EA SilentlyContinue);"
              f"$a=New-Object -ComObject {act[0]};try{{{act[1]}}}finally{{if(-not $was){{$a.Quit()}}}}")
    done = subprocess.run(['powershell', '-NoProfile', '-Command', script], capture_output=True, timeout=120)
    if done.returncode or not out.is_file():
        raise Stop('PDF로 바꾸지 못했습니다. ' + by_hand)
    return out


def main(args):
    sys.stdout.reconfigure(encoding='utf-8')
    counts = {'guide': (0, 1), 'make': (2,), 'set': range(3, 99, 2), 'read': (1,), 'fill': (3,), 'pdf': (1,)}
    if not args or len(args) - 1 not in counts.get(args[0], ()):
        print(__doc__)
        return 2
    try:
        if args[0] == 'guide':
            guide(*args[1:])
        elif args[0] == 'read':
            read(args[1])
        elif args[0] == 'set':
            put(args[1], args[2:])
        elif args[0] == 'pdf':
            print(f'만들었습니다: {pdf(args[1])}')
        elif args[0] == 'make':
            print('만드는 중 …', flush=True)
            target = free(args[2])
            errors, note = make(args[1], target)
            if errors:
                print(f'고칠 곳 {len(errors)}개 — 파일은 만들지 않았습니다')
                print('\n'.join(f'- {e}' for e in errors))
                print(f'칸만 고칠 때: python make.py set "{args[1]}" 3.제목 "새 글" 5.묶음.2.설명 "새 글" (3번째 장의 제목, 5번째 장 묶음 2번째의 설명)')
                return 1
            print(f'만들었습니다: {target} ({note})', flush=True)
        else:
            import fill
            values = load(args[2])
            errors, left, target = stray(values) + fill.crowded(values), [], free(args[3])
            if not errors:
                errors, left = fill.fill(args[1], values, target)
            if errors:
                print(f'고칠 곳 {len(errors)}개 — 파일은 만들지 않았습니다')
                print('\n'.join(f'- {e}' for e in errors))
                return 1
            print(f'채웠습니다: {target}')
            print(f'아직 빈 곳 {len(left)}개\n' + '\n'.join(f'- {x}' for x in left) if left else '빈 곳이 없습니다.')
        return 0
    except Stop as e:
        print('멈춤 —', e)
    except ModuleNotFoundError as e:
        print(f'멈춤 — {e.name}이 없습니다. 터미널에서 이 명령을 한 번 칩니다: python -m pip install python-pptx python-docx openpyxl python-hwpx')
    except PermissionError:
        print(f'멈춤 — {args[-1]}을 쓰지 못했습니다. 그 파일이 열려 있으면 닫고 다시 합니다.')
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
