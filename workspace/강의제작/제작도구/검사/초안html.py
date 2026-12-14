"""언제: 실습 흐름 초안(md)을 사용자 확인용 HTML 한 장으로 만들 때(일하는방식 1의 흐름 HTML · 덱 차례안). 글은 바꾸지 않고 모양만 바꾼다.

    <py> workspace/강의제작/제작도구/검사/초안html.py <초안.md> <나갈.html> [--접기 5,6,7,8,9]

- `## N.` 절은 카드 하나가 된다. `--접기`에 적은 번호의 절은 접어 둔다(제목을 누르면 펼쳐진다).
- 카드마다 끝에 「좋음 · 다시」 단추와 메모 칸을 단다(일하는방식 5 — 확인 페이지는 판단할 것과 단추 · 메모 칸만). 고른 것과 메모는 그 브라우저에 남고, 맨 아래 「의견 모아 복사」가 절마다 한 줄로 모아 클립보드에 담는다.
- 읽는 꼴: `#` · `##` · `###` 제목, 문단, `- ` 목록(들여 쓴 `- `는 한 단 아래), `1. ` 번호 목록, 표(`|`), `> ` 인용 상자(학생이 보낼 요청문 · 물어볼 말을 글과 떼어 보이는 칸 — 잇단 `> ` 줄이 한 상자), `→ `로 여는 문단(결과 한 줄 — 무엇이 생기고 무엇을 보게 되나), `::: 접기 <제목>` 줄부터 `:::` 줄까지(그 자리에서 접는 긴 전문 — 닫는 `:::`이 없으면 멈춘다), **굵게**, `코드`.
- 이야기 꼴(일하는방식 「흐름 HTML에 싣는 것」): 실습은 오늘의 목표 문단으로 열고, 단계마다 `### N. 무엇을 하려고 — 굵은 한 줄` → (웹 VS Code만) `> 「학생이 실제로 보낼 부탁 글 하나」` → `→ 무엇이 생기고 무엇을 보게 되나`로 이어 쓴다. 포털 · 도구 실습은 상자 없이 무엇을 왜 하고 무엇을 보는지만 쉬운 말로 쓴다. 칸 이름을 단 표로 쓰지 않는다.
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

from 확인꼴 import 머리, 바탕  # noqa: E402 — 두 확인 HTML 도구가 함께 쓰는 글꼴과 바탕 모양

CSS = 바탕 + '''
.lead{color:var(--ink2);font-size:17px;margin:0 0 40px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:32px 38px 28px;margin:26px 0}
.card>h2,.card>summary{margin:0 0 16px;color:var(--ink);font-size:23px;line-height:1.4;font-weight:760;letter-spacing:-.022em}
details.card>summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:12px;margin:0}
details.card>summary::-webkit-details-marker{display:none}
details.card>summary::before{content:"";flex:none;width:9px;height:9px;border-right:2px solid var(--muted);border-bottom:2px solid var(--muted);transform:rotate(-45deg);transition:transform .18s}
details.card[open]>summary{margin-bottom:16px}
details.card[open]>summary::before{transform:rotate(45deg)}
h3{margin:36px 0 10px;padding-left:16px;position:relative;color:var(--ink)}
h3::before{content:"";position:absolute;left:0;top:.3em;bottom:.3em;width:4px;border-radius:4px;background:var(--accent)}
.card>h3:first-of-type{margin-top:26px}
ol>li{margin:8px 0}
blockquote{margin:14px 0 14px;padding:18px 22px;background:var(--accent-soft);border:1px solid var(--accent-line);border-radius:var(--radius-s);color:var(--accent-ink);box-shadow:0 1px 2px rgba(79,70,229,.06)}
blockquote p{margin:6px 0}
blockquote strong{color:var(--accent-ink)}
p.result{margin:12px 0 26px;padding:2px 0 2px 16px;border-left:3px solid #6ee7b7;color:var(--ok-ink)}
p.result strong{color:var(--ok-ink)}
details.fold{margin:16px 0;border:1px solid var(--line);border-radius:var(--radius-s);padding:2px 20px;background:#fafbfc}
details.fold>summary{cursor:pointer;color:var(--ink2);font-weight:650;padding:12px 0}
details.fold[open]{padding-bottom:12px}
.vote{border-top:1px solid var(--line);margin-top:28px;padding-top:20px;display:flex;gap:10px;align-items:flex-start;flex-wrap:wrap}
.vote button{font-size:14.5px;font-weight:650;padding:8px 20px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink2);cursor:pointer;transition:background .15s,border-color .15s}
.vote button:hover{background:#f8f9fb;border-color:#cfd3dc}
.vote button.on[data-v="좋음"]{background:var(--ok-soft);border-color:var(--ok);color:var(--ok)}
.vote button.on[data-v="다시"]{background:var(--bad-soft);border-color:var(--bad);color:var(--bad)}
.vote textarea{flex:1;min-width:260px;min-height:42px;font:inherit;font-size:15px;line-height:1.6;padding:9px 14px;border:1px solid var(--line);border-radius:var(--radius-s);resize:vertical;background:var(--card)}
.vote textarea:focus{outline:3px solid var(--accent-line);border-color:var(--accent)}
.collect{margin:44px 0 0;text-align:center}
.collect button{font-size:16px;font-weight:700;padding:14px 32px;border-radius:999px;border:0;background:var(--ink);color:#fff;cursor:pointer;box-shadow:var(--shadow)}
.collect button:hover{background:#000}
.collect span{display:block;margin-top:12px;color:var(--muted);font-size:14px}
@media (max-width:640px){body{padding:36px 16px 72px}h1{font-size:27px}.card{padding:24px 20px}}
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
  function where(box) {   // 카드 페이지는 카드 제목, 화면과 대본 페이지는 앞에 나온 편 · 절 제목과 구간 이름
    var card = box.closest('.card'), h2 = '', h3 = '';
    if (card) return card.querySelector('h2, summary').textContent.trim();
    document.querySelectorAll('h2, h3').forEach(function (h) {
      if (!(h.compareDocumentPosition(box) & Node.DOCUMENT_POSITION_FOLLOWING)) return;
      if (h.tagName === 'H2') { h2 = h.textContent.trim(); h3 = ''; } else h3 = h.textContent.trim();
    });
    return [h2, h3, box.dataset.card].filter(Boolean).join(' · ');
  }
  function show(text) {   // 복사가 막힌 화면에서는 글을 펼쳐 골라 둔다
    var t = document.getElementById('copytext') || document.createElement('textarea');
    t.id = 'copytext'; t.rows = 10; t.style.width = '100%'; t.value = text;
    document.querySelector('.collect').appendChild(t); t.select();
    document.getElementById('collected').textContent = '자동 복사가 막혀 있습니다 — 아래 글을 Ctrl+C로 복사해 주세요';
  }
  document.getElementById('collect').addEventListener('click', function () {
    var lines = [];
    document.querySelectorAll('.vote').forEach(function (box) {
      var s = saved[box.dataset.card] || {};
      if (s.v || s.memo) lines.push(where(box) + ' — ' + (s.v || '고르지 않음') + (s.memo ? ': ' + s.memo.trim() : ''));
    });
    var text = lines.length ? lines.join('\\n') : '아직 고른 절이 없습니다';
    var done = function () { document.getElementById('collected').textContent = lines.length + '개 절을 복사했습니다'; };
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, function () { show(text); });
    else show(text);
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
            f'{머리}<style>{CSS}</style></head><body>\n<h1>{inline(title)}</h1>\n<div class="lead">{lead}</div>\n'
            + '\n'.join(cards) + '\n' + SCRIPT + '\n</body></html>\n')
    with open(a.out, 'w', encoding='utf-8', newline='') as f:
        f.write(page)
    print(f'만듦 {a.out} — 절 {len(marks)} · 접음 {sorted(fold)}')


if __name__ == '__main__':
    main()
