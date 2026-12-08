"""언제: 실습 흐름 초안(md)을 사용자 확인용 HTML 한 장으로 만들 때(코딩랩 길 3의 흐름 HTML · 도구 실습의 장면 차례표). 글은 바꾸지 않고 모양만 바꾼다.

    <py> workspace/강의제작/제작도구/검사/초안html.py <초안.md> <나갈.html> [--접기 5,6,7,8,9]

- `## N.` 절은 카드 하나가 된다. `--접기`에 적은 번호의 절은 접어 둔다(제목을 누르면 펼쳐진다).
- 읽는 꼴: `#` · `##` · `###` 제목, 문단, `- ` 목록(들여 쓴 `- `는 한 단 아래), `1. ` 번호 목록, 표(`|`), **굵게**, `코드`.
- 모르는 꼴의 줄을 만나면 조용히 버리지 않고 파일:줄을 들고 멈춘다.
"""
import argparse
import html
import re
import sys
from pathlib import Path

INLINE_CODE = re.compile(r'`([^`]+)`')
BOLD = re.compile(r'\*\*(.+?)\*\*')
SECTION = re.compile(r'^##\s+(\d+)\.')

CSS = '''
body{font-family:"Malgun Gothic","Apple SD Gothic Neo",sans-serif;max-width:1100px;margin:28px auto;padding:0 18px;color:#1f2328;line-height:1.7;background:#f6f8fa}
h1{font-size:26px;margin:0 0 6px}
.lead{color:#57606a;margin-bottom:22px}
.card{background:#fff;border:1px solid #d0d7de;border-radius:10px;padding:6px 22px 14px;margin:18px 0;box-shadow:0 1px 2px rgba(0,0,0,.04)}
.card>h2,.card>summary{font-size:20px;font-weight:700;margin:14px 0 8px;color:#0b3d91;cursor:default}
details.card>summary{cursor:pointer;list-style:none}
details.card>summary::before{content:"▶ ";font-size:14px;color:#57606a}
details.card[open]>summary::before{content:"▼ "}
h3{font-size:17px;margin:20px 0 6px;color:#24292f;border-left:4px solid #4a7bd0;padding-left:8px}
table{border-collapse:collapse;width:100%;margin:10px 0 16px;font-size:14px;background:#fff}
th,td{border:1px solid #d0d7de;padding:7px 9px;vertical-align:top}
th{background:#eef3fa;text-align:left}
tr:nth-child(even) td{background:#fafbfc}
code{background:#eff1f3;padding:1px 4px;border-radius:4px;font-size:90%}
ol>li{margin:6px 0}
ul>li{margin:3px 0}
strong{color:#0b3d91}
'''


def inline(text):
    out = html.escape(text, quote=False)
    out = INLINE_CODE.sub(lambda m: f'<code>{m.group(1)}</code>', out)
    return BOLD.sub(lambda m: f'<strong>{m.group(1)}</strong>', out)


def table(rows):
    cells = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
    if len(cells) < 2 or not all(re.fullmatch(r':?-{3,}:?', c) for c in cells[1]):
        raise ValueError('표의 둘째 줄이 구분 줄(---)이 아니다')
    head = ''.join(f'<th>{inline(c)}</th>' for c in cells[0])
    body = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in cells[2:])
    return f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def blocks(lines, path, start):
    """한 절의 줄들을 HTML 조각으로. start는 첫 줄의 줄 번호(오류 좌표용)."""
    out, i = [], 0
    while i < len(lines):
        line, no = lines[i], start + i
        if not line.strip():
            i += 1
            continue
        if line.startswith('### '):
            out.append(f'<h3>{inline(line[4:])}</h3>')
            i += 1
        elif line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append(lines[i])
                i += 1
            try:
                out.append(table(rows))
            except ValueError as e:
                sys.exit(f'{path}:{no}: {e}')
        elif re.match(r'^\d+\.\s', line):
            items = []
            while i < len(lines) and (re.match(r'^\d+\.\s', lines[i]) or lines[i].startswith('   ')):
                if re.match(r'^\d+\.\s', lines[i]):
                    items.append([re.sub(r'^\d+\.\s+', '', lines[i])])
                else:
                    items[-1].append(lines[i].strip())
                i += 1
            out.append('<ol>' + ''.join(f'<li>{inline(" ".join(it))}</li>' for it in items) + '</ol>')
        elif line.startswith('- ') or line.startswith('  - '):
            html_list, depth = [], 0
            while i < len(lines) and (lines[i].startswith('- ') or lines[i].startswith('  - ')):
                level = 1 if lines[i].startswith('  - ') else 0
                while depth < level:
                    html_list.append('<ul>')
                    depth += 1
                while depth > level:
                    html_list.append('</ul>')
                    depth -= 1
                html_list.append(f'<li>{inline(lines[i].strip()[2:])}</li>')
                i += 1
            html_list.extend('</ul>' for _ in range(depth))
            out.append('<ul>' + ''.join(html_list) + '</ul>')
        elif line.startswith('#'):
            sys.exit(f'{path}:{no}: 절 안에 다른 단의 제목이 있다 — {line[:40]}')
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r'^(#|\||- |  - |\d+\.\s)', lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append(f'<p>{inline(" ".join(para))}</p>')
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--접기', default='', help='접어 둘 절 번호(쉼표로)')
    a = ap.parse_args()
    fold = {s.strip() for s in a.접기.split(',') if s.strip()}
    path = Path(a.src)
    lines = path.read_text(encoding='utf-8').splitlines()
    if not lines or not lines[0].startswith('# '):
        sys.exit(f'{path}:1: 첫 줄이 「# 제목」이 아니다')
    title = lines[0][2:].strip()
    marks = [k for k, l in enumerate(lines) if l.startswith('## ')]
    lead = blocks(lines[1:marks[0] if marks else len(lines)], path, 2)
    cards = []
    for n, k in enumerate(marks):
        end = marks[n + 1] if n + 1 < len(marks) else len(lines)
        head = lines[k][3:].strip()
        body = blocks(lines[k + 1:end], path, k + 2)
        m = SECTION.match(lines[k])
        if m and m.group(1) in fold:
            cards.append(f'<details class="card"><summary>{inline(head)}</summary>\n{body}\n</details>')
        else:
            cards.append(f'<section class="card"><h2>{inline(head)}</h2>\n{body}\n</section>')
    page = (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<style>{CSS}</style></head><body>\n<h1>{inline(title)}</h1>\n<div class="lead">{lead}</div>\n'
            + '\n'.join(cards) + '\n</body></html>\n')
    with open(a.out, 'w', encoding='utf-8', newline='') as f:
        f.write(page)
    print(f'만듦 {a.out} — 절 {len(marks)} · 접음 {sorted(fold)}')


if __name__ == '__main__':
    main()
