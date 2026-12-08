"""언제: 실습 흐름 초안(md)을 사용자 확인용 HTML 한 장으로 만들 때(코딩랩 길 3의 흐름 HTML · 도구 실습의 장면 차례). 글은 바꾸지 않고 모양만 바꾼다.

    <py> workspace/강의제작/제작도구/검사/초안html.py <초안.md> <나갈.html> [--접기 5,6,7,8,9]

- `## N.` 절은 카드 하나가 된다. `--접기`에 적은 번호의 절은 접어 둔다(제목을 누르면 펼쳐진다).
- 카드마다 끝에 「좋음 · 다시」 단추와 메모 칸을 단다(공통 C-5 — 확인 페이지는 판단할 것과 단추 · 메모 칸만). 고른 것과 메모는 그 브라우저에 남고, 맨 아래 「의견 모아 복사」가 절마다 한 줄로 모아 클립보드에 담는다.
- 읽는 꼴: `#` · `##` · `###` 제목, 문단, `- ` 목록(들여 쓴 `- `는 한 단 아래), `1. ` 번호 목록, 표(`|`), `> ` 인용 상자(학생이 보낼 요청문 · 물어볼 말을 글과 떼어 보이는 칸 — 잇단 `> ` 줄이 한 상자), `→ `로 여는 문단(결과 한 줄 — 무엇이 생기고 무엇을 보게 되나), `::: 접기 <제목>` 줄부터 `:::` 줄까지(그 자리에서 접는 긴 전문 — 닫는 `:::`이 없으면 멈춘다), **굵게**, `코드`.
- 이야기 꼴(코딩랩 길 3 · 영상_실습 길 13): 실습은 오늘의 목표 문단으로 열고, 단계마다 `### N. 무엇을 하려고 — 굵은 한 줄` → `> 「학생이 보낼 요청문」`(포털은 「이렇게 눌러 · 물어 · 바꿔 본다」) → `→ 무엇이 생기고 무엇을 보게 되나`로 이어 쓴다. 칸 이름을 단 표로 쓰지 않는다.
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
blockquote{margin:8px 0 10px;padding:9px 14px;background:#f1f6ff;border-left:4px solid #4a7bd0;border-radius:6px;color:#1f2328}
blockquote p{margin:4px 0}
p.result{margin:6px 0 16px;padding:6px 12px;background:#f0fbf3;border-left:4px solid #1a7f37;border-radius:6px}
details.fold{margin:10px 0;border:1px solid #d0d7de;border-radius:8px;padding:2px 12px;background:#fafbfc}
details.fold>summary{cursor:pointer;color:#57606a;font-weight:600;padding:6px 0}
.vote{border-top:1px dashed #d0d7de;margin-top:14px;padding-top:10px;display:flex;gap:8px;align-items:flex-start;flex-wrap:wrap}
.vote button{font:inherit;font-size:14px;padding:4px 14px;border:1px solid #8c959f;border-radius:6px;background:#fff;cursor:pointer}
.vote button.on[data-v="좋음"]{background:#dafbe1;border-color:#1a7f37;color:#1a7f37;font-weight:700}
.vote button.on[data-v="다시"]{background:#ffebe9;border-color:#cf222e;color:#cf222e;font-weight:700}
.vote textarea{flex:1;min-width:260px;min-height:38px;font:inherit;font-size:14px;padding:6px 8px;border:1px solid #d0d7de;border-radius:6px}
.collect{margin:24px 0 40px;text-align:center}
.collect button{font:inherit;font-size:15px;padding:8px 22px;border-radius:8px;border:1px solid #0b3d91;background:#0b3d91;color:#fff;cursor:pointer}
.collect span{display:block;margin-top:8px;color:#57606a;font-size:14px}
'''

VOTE = ('<div class="vote" data-card="{n}"><button type="button" data-v="좋음">좋음</button>'
        '<button type="button" data-v="다시">다시</button>'
        '<textarea placeholder="이 절에 남길 말(다시라면 무엇을)"></textarea></div>')

SCRIPT = '''<div class="collect"><button type="button" id="collect">의견 모아 복사</button><span id="collected"></span></div>
<script>
(function () {
  var key = 'draft-vote:' + document.title, store = null, saved = {};
  try { store = window.localStorage; saved = JSON.parse(store.getItem(key) || '{}'); }
  catch (e) { store = null; document.getElementById('collected').textContent = '이 화면에서는 고른 것이 저장되지 않습니다 — 닫기 전에 「의견 모아 복사」를 눌러 주세요'; }
  function save() { if (store) store.setItem(key, JSON.stringify(saved)); }
  document.querySelectorAll('.vote').forEach(function (box) {
    var n = box.dataset.card, state = saved[n] || {v: '', memo: ''};
    var memo = box.querySelector('textarea');
    memo.value = state.memo;
    box.querySelectorAll('button').forEach(function (b) {
      if (b.dataset.v === state.v) b.classList.add('on');
      b.addEventListener('click', function () {
        state.v = state.v === b.dataset.v ? '' : b.dataset.v;
        box.querySelectorAll('button').forEach(function (x) { x.classList.toggle('on', x.dataset.v === state.v); });
        saved[n] = state; save();
      });
    });
    memo.addEventListener('input', function () { state.memo = memo.value; saved[n] = state; save(); });
  });
  document.getElementById('collect').addEventListener('click', function () {
    var lines = [];
    document.querySelectorAll('.card').forEach(function (card) {
      var box = card.querySelector('.vote'), head = card.querySelector('h2, summary');
      var s = saved[box.dataset.card] || {};
      if (s.v || s.memo) lines.push(head.textContent.trim() + ' — ' + (s.v || '고르지 않음') + (s.memo ? ': ' + s.memo.trim() : ''));
    });
    var text = lines.length ? lines.join('\\n') : '아직 고른 절이 없습니다';
    var done = function () { document.getElementById('collected').textContent = lines.length + '개 절을 복사했습니다'; };
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, function () { window.prompt('복사해 주세요', text); });
    else window.prompt('복사해 주세요', text);
  });
})();
</script>'''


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
        elif line.startswith('::: 접기'):
            title, body, i = line[len('::: 접기'):].strip() or '전문 펼치기', [], i + 1
            while i < len(lines) and lines[i].strip() != ':::':
                body.append(lines[i])
                i += 1
            if i == len(lines):
                sys.exit(f'{path}:{no}: 「::: 접기」를 닫는 「:::」 줄이 없다')
            out.append(f'<details class="fold"><summary>{inline(title)}</summary>\n{blocks(body, path, no + 1)}\n</details>')
            i += 1
        elif line.startswith('>'):
            paras = [[]]   # 빈 `>` 줄은 상자 안 문단 나눔
            while i < len(lines) and lines[i].startswith('>'):
                text = lines[i][1:].strip()
                if text: paras[-1].append(text)
                elif paras[-1]: paras.append([])
                i += 1
            out.append('<blockquote>' + ''.join(f'<p>{inline(" ".join(x))}</p>' for x in paras if x) + '</blockquote>')
        elif line.startswith('#'):
            sys.exit(f'{path}:{no}: 절 안에 다른 단의 제목이 있다 — {line[:40]}')
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r'^(#|\||>|- |  - |\d+\.\s|::: )', lines[i]):
                para.append(lines[i].strip())
                i += 1
            text = ' '.join(para)
            cls = ' class="result"' if text.startswith('→ ') else ''   # 결과 한 줄
            out.append(f'<p{cls}>{inline(text)}</p>')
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
        body = blocks(lines[k + 1:end], path, k + 2) + '\n' + VOTE.format(n=n + 1)
        m = SECTION.match(lines[k])
        if m and m.group(1) in fold:
            cards.append(f'<details class="card"><summary>{inline(head)}</summary>\n{body}\n</details>')
        else:
            cards.append(f'<section class="card"><h2>{inline(head)}</h2>\n{body}\n</section>')
    page = (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<style>{CSS}</style></head><body>\n<h1>{inline(title)}</h1>\n<div class="lead">{lead}</div>\n'
            + '\n'.join(cards) + '\n' + SCRIPT + '\n</body></html>\n')
    with open(a.out, 'w', encoding='utf-8', newline='') as f:
        f.write(page)
    print(f'만듦 {a.out} — 절 {len(marks)} · 접음 {sorted(fold)}')


if __name__ == '__main__':
    main()
