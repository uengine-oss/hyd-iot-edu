"""엑셀(.xlsx)을 만든다. 숫자를 고치면 합계 · 평균 · 비교가 따라 바뀌게 모두 수식으로 넣는다."""
import re
from datetime import date

from common import HOME, Design, check_cells, load

DAY = re.compile(r'\d{4}-\d{2}-\d{2}')
NAME = re.compile(r'\[([^\]]+)\]')


# ───────────── 검사 ─────────────
def days(page):
    """첫 칸이 모두 날짜(2026-12-07 꼴)면 그 날짜들, 아니면 빈 목록."""
    first = [str(r[0]) for r in page.get('줄') or [] if isinstance(r, list) and r]
    return first if first and all(DAY.fullmatch(x) for x in first) else []


def check(content):
    book, out, pages = load(HOME / 'sheets.json'), [], content.get('시트') or []
    check_cells('맨 위', book['맨 위'], {k: v for k, v in content.items() if k not in ('틀', '시트', '비교')}, {}, out)
    if not isinstance(pages, list) or not pages:
        return out + ['「시트」 — 하나 이상 넣습니다.']
    names = [p.get('이름') for p in pages]
    if len(set(names)) != len(names):
        out.append('시트 이름이 겹칩니다.')
    for p in pages:
        where, head, rows = f'시트 「{p.get("이름")}」', p.get('머리') or [], p.get('줄') or []
        simple = {k: v for k, v in book['시트'].items() if not (set(v) & {'아무 줄', '짝', '이름 목록', '칸'}) or '개수' in v}
        check_cells(where, simple, {k: v for k, v in p.items() if k in simple}, {}, out)
        out += [f'{where} 「{k}」 — 이런 칸은 없습니다. 있는 칸: {" · ".join(book["시트"])}' for k in p if k not in book['시트']]
        if re.search(r'[\[\]:*?/\\]', str(p.get('이름'))):
            out.append(f'{where} — 시트 이름에 [ ] : * ? / \\ 는 쓸 수 없습니다.')
        if not rows or any(not isinstance(r, list) or len(r) != len(head) for r in rows):
            out.append(f'{where} 「줄」 — 줄마다 칸 수가 머리와 같아야 합니다({len(head)}칸).')
            continue
        if any(v is not None and not isinstance(v, (str, int, float)) for r in rows for v in r):
            out.append(f'{where} 「줄」 — 칸에는 글이나 숫자 하나씩 넣습니다.')
        out += [f'{where} 「{h}」 — 칸이 모두 비었습니다. 합계와 평균은 빈칸을 만들어 두지 말고 「합계」 · 「평균」에 숫자 칸의 이름을 적으면 코드가 수식을 넣습니다. 한 줄의 값끼리 셈하려면 「계산」에 식을 적습니다.' for i, h in enumerate(head) if all(r[i] in (None, '') for r in rows)]
        units = p.get('단위')
        if units and (not isinstance(units, dict) or any(not isinstance(u, str) for u in units.values())):
            out.append(f'{where} 「단위」 — {{"칸 이름": "단위"}} 꼴로 적습니다.')
        numeric = {h for i, h in enumerate(head) if any(isinstance(r[i], (int, float)) for r in rows)}
        for i, h in enumerate(head):
            bad = [r[i] for r in rows if h in numeric and r[i] is not None and not isinstance(r[i], (int, float))]
            if bad:
                out.append(f'{where} 「{h}」 — 숫자 칸에 글이 섞였습니다: {bad[0]!r}. 없으면 null로 둡니다.')
        made = [c.get('머리') for c in p.get('계산') or [] if isinstance(c, dict)]
        for c in p.get('계산') or []:
            for n in NAME.findall(str(c.get('식'))):
                if n not in head + made:
                    out.append(f'{where} 계산 「{c.get("머리")}」 — [{n}]이라는 칸이 없습니다.')
        for k in ('합계', '평균'):
            out += [f'{where} 「{k}」 — 「{n}」은 숫자 칸이 아닙니다.' for n in p.get(k) or [] if n not in numeric | set(made)]
        if days(p) and p.get('합계') and set(p['합계']) - set(p.get('평균') or []):
            out.append(f'{where} 「평균」 — 날짜별 숫자에는 합계와 평균을 함께 둡니다. 「평균」에도 적습니다: {" · ".join(p["합계"])}')
        g = p.get('그래프')
        if g:
            check_cells(f'{where} 그래프', book['시트']['그래프']['칸'], g, {}, out)
            if g.get('값') not in numeric | set(made):
                out.append(f'{where} 그래프 「값」 — 숫자 칸의 이름을 적습니다.')
    v = content.get('비교')
    if v:
        find = {p.get('이름'): p for p in pages}
        for side in ('앞', '뒤'):
            page = find.get(v.get(side))
            if not page:
                out.append(f'비교 「{side}」 — 「{v.get(side)}」이라는 시트가 없습니다.')
            else:
                out += [f'비교 — 시트 「{v[side]}」의 「{v.get("무엇으로")}」에 「{n}」이 없습니다.' for n in v.get('항목') or [] if n not in (page.get(v.get('무엇으로')) or [])]
        first = [days(find.get(v.get(side)) or {}) for side in ('앞', '뒤')]
        if all(first) and min(first[0]) > min(first[1]):
            out.append(f'비교 — 「앞」에는 먼저 있었던 기간을 적습니다. 지금은 거꾸로라 늘어난 것이 줄어든 것으로 나옵니다: 앞 「{v["뒤"]}」, 뒤 「{v["앞"]}」')
        if v.get('무엇으로') not in ('합계', '평균') or not v.get('항목'):
            out.append('비교 — 「무엇으로」는 합계나 평균, 「항목」은 비교할 칸 이름을 적습니다.')
    return out


# ───────────── 만들기 ─────────────
RULE = (205, 211, 219)                        # 가는 선의 색
WIDEST = 62                                   # 가장 넓은 칸(엑셀의 폭 단위). 넘으면 줄을 바꾼다


def wide(text):
    return sum(1.9 if ord(c) > 0x2E80 else 1.05 for c in str(text))


class Book:
    def __init__(self, content):
        from openpyxl import Workbook
        self.d, self.wb, self.content, self.where = Design(), Workbook(), content, {}
        self.wb.remove(self.wb.active)
        for p in content['시트']:
            self.page(p)
        if content.get('비교'):
            self.compare(content['비교'])
        self.wb.active = 0
        self.wb.properties.title = content['제목']

    def hexa(self, c):
        return '%02X%02X%02X' % tuple(c)

    def put(self, ws, at, value, size=10.5, color=None, bold=False, align=None, form=None, wrap=False):
        from openpyxl.styles import Alignment, Font
        c = ws[at]
        c.value = value
        c.font = Font(name=self.d.font, size=size, bold=bold, color=self.hexa(color or (31, 42, 58)))
        c.alignment = Alignment(horizontal=align, vertical='center', indent=1 if align in ('left', 'right') else 0, wrap_text=wrap)
        if form:
            c.number_format = form
        return c

    def line(self, ws, row, last, top=None, bottom=None):
        from openpyxl.styles import Border, Side
        from openpyxl.utils import get_column_letter as L
        side = lambda s: Side(style=s[1], color=self.hexa(s[0])) if s else None
        for i in range(2, last + 1):
            ws[f'{L(i)}{row}'].border = Border(top=side(top), bottom=side(bottom))

    def start(self, name, last, own=True):
        """제목과 바탕 — 눈금을 끄고 왼쪽과 위에 여백을 둔다."""
        ws = self.wb.create_sheet(name)
        ws.sheet_view.showGridLines = False
        ws.column_dimensions['A'].width = 2.5
        ws.row_dimensions[1].height = 9
        self.put(ws, 'B2', name if own else self.content['제목'], 16, self.d.dark, True, align='left')
        self.put(ws, 'B3', self.content['제목'] if own else self.content.get('덧붙임') or '', 10, self.d.muted, align='left')
        ws.row_dimensions[2].height, ws.row_dimensions[3].height, ws.row_dimensions[4].height = 27, 18, 8
        ws.page_setup.paperSize, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 9, 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = 'landscape' if last > 7 else 'portrait'
        ws.oddFooter.center.text = '&P / &N'
        ws.sheet_properties.tabColor = self.hexa(self.d.main)
        return ws

    def form(self, unit, values):
        if unit == '%':
            return '0.0%'
        whole = all(float(v).is_integer() for v in values if isinstance(v, (int, float)))
        return '#,##0' if whole else '#,##0.0#'

    def page(self, p):
        from openpyxl.utils import get_column_letter as L
        d, head, rows, units = self.d, list(p['머리']), p['줄'], p.get('단위') or {}
        sums = p.get('계산') or []
        every = head + [c['머리'] for c in sums]
        col = {h: L(i + 2) for i, h in enumerate(every)}
        last, top, first = len(every) + 1, 5, 6
        end = first + len(rows) - 1
        ws = self.start(p['이름'], last)
        numeric = {h for i, h in enumerate(head) if any(isinstance(r[i], (int, float)) for r in rows)} | {c['머리'] for c in sums}
        forms = {h: self.form(units.get(h), [r[i] for r in rows]) for i, h in enumerate(head)} | {c['머리']: self.form(units.get(c['머리']), [0.5] if '/' in c['식'] else [0]) for c in sums}
        for h in every:
            unit = units.get(h)
            self.put(ws, f'{col[h]}{top}', h + (f' ({unit})' if unit and unit != '%' else ''), 10.5, d.muted, True, 'right' if h in numeric else 'left')
        for k, row in enumerate(rows):
            r = first + k
            for h, v in zip(head, row):
                if isinstance(v, str) and DAY.fullmatch(v):
                    self.put(ws, f'{col[h]}{r}', date.fromisoformat(v), align='left', form='yyyy-mm-dd')
                else:
                    self.put(ws, f'{col[h]}{r}', v, align='right' if h in numeric else 'left', form=forms[h] if h in numeric else None, wrap=isinstance(v, str))
            for c in sums:
                cell = NAME.sub(lambda m: f'{col[m[1]]}{r}', c['식'])
                needs = [f'{col[n]}{r}' for n in dict.fromkeys(NAME.findall(c['식']))]
                self.put(ws, f'{col[c["머리"]]}{r}', f'=IF(COUNT({",".join(needs)})<{len(needs)},"",{cell})', align='right', form=forms[c['머리']])
            self.line(ws, r, last, bottom=(RULE, 'thin'))
            ws.row_dimensions[r].height = 20 * max(1, *(-(-wide(v) // (WIDEST - 3)) for v in row if isinstance(v, str)), 1)
        self.line(ws, top, last, top=(d.dark, 'medium'), bottom=(d.dark, 'thin'))
        ws.row_dimensions[top].height = 22
        r = end
        for word, func in (('합계', 'SUM'), ('평균', 'AVERAGE')):
            if p.get(word):
                r += 1
                for h in every:
                    self.put(ws, f'{col[h]}{r}', word if h == every[0] else f'={func}({col[h]}{first}:{col[h]}{end})' if h in p[word] else None,
                             10.5, d.dark, True, 'right' if h in numeric else 'left', self.average(forms[h]) if func == 'AVERAGE' else forms[h])
                    if h in p[word]:
                        self.where[p['이름'], word, h] = f"'{p['이름']}'!{col[h]}{r}"
                self.line(ws, r, last, top=(d.dark, 'thin') if r == end + 1 else None, bottom=(d.dark, 'thin') if word == '평균' or not p.get('평균') else None)
                ws.row_dimensions[r].height = 21
        for i, h in enumerate(every):
            texts = [h + f' ({units.get(h, "")})'] + [str(x[i]) for x in rows if i < len(head) and x[i] is not None]
            ws.column_dimensions[col[h]].width = min(WIDEST, max(14, max(map(wide, texts)) + 5))
        ws.freeze_panes = f'C{first}'
        ws.print_title_rows = f'{top}:{top}'
        if len(rows) > 12:
            ws.auto_filter.ref = f'B{top}:{L(last)}{end}'
        if p.get('그래프'):
            self.chart(ws, p['그래프'], col, first, end, top, r + 2, forms)

    def average(self, form):
        return '#,##0.0' if form == '#,##0' else form

    def dress(self, c, title, width):
        """그래프의 바탕 — 제목 글꼴, 얇은 테두리, 눈금 없음."""
        from openpyxl.chart.shapes import GraphicalProperties
        from openpyxl.drawing.line import LineProperties
        from openpyxl.drawing.text import CharacterProperties, Font, ParagraphProperties
        d = self.d
        c.title, c.legend, c.height, c.width = title, None, 8, width
        c.title.overlay, c.roundedCorners = False, False
        look = CharacterProperties(sz=1100, b=True, solidFill=self.hexa(d.dark), latin=Font(typeface=d.font), ea=Font(typeface=d.font))
        for x in c.title.tx.rich.p:
            x.pPr = ParagraphProperties(defRPr=look)
            for run in x.r or []:
                run.rPr = look
        c.graphical_properties = GraphicalProperties(ln=LineProperties(solidFill=self.hexa(d.grey)))
        c.y_axis.delete, c.x_axis.delete = True, False
        c.y_axis.majorGridlines = None

    def stroke(self, s, color, thick):
        """꺾은선 하나의 굵기와 점."""
        from openpyxl.chart.shapes import GraphicalProperties
        from openpyxl.drawing.line import LineProperties
        s.graphicalProperties.line.solidFill, s.graphicalProperties.line.width, s.smooth = color, thick, False
        s.marker.symbol, s.marker.size = 'circle', 6
        s.marker.graphicalProperties = GraphicalProperties(solidFill='FFFFFF', ln=LineProperties(solidFill=color, w=19050))

    def label(self, s, form, at, below=()):
        """그래프에 값을 적는다. below = 값을 점 아래에 적을 자리들."""
        from openpyxl.chart.label import DataLabel, DataLabelList
        s.dLbls = DataLabelList(dLbl=[DataLabel(idx=i, dLblPos='b', numFmt=form, showVal=True, showSerName=False, showCatName=False, showLegendKey=False, showPercent=False) for i in below])
        s.dLbls.showVal, s.dLbls.position = True, at
        s.dLbls.showSerName = s.dLbls.showCatName = s.dLbls.showLegendKey = s.dLbls.showPercent = False
        s.dLbls.numFmt = form

    def chart(self, ws, g, col, first, end, top, row, forms):
        from openpyxl.chart import BarChart, LineChart, Reference
        from openpyxl.chart.shapes import GraphicalProperties
        from openpyxl.utils import column_index_from_string as N
        d, bar, n = self.d, g['종류'] == '막대', N(col[g['값']])
        c = BarChart() if bar else LineChart()
        c.add_data(Reference(ws, min_col=n, min_row=top, max_row=end), titles_from_data=True)
        c.set_categories(Reference(ws, min_col=2, min_row=first, max_row=end))
        self.dress(c, g['제목'], 16.5)
        c.x_axis.number_format = 'm/d'
        s = c.series[0]
        if bar:
            c.gapWidth = 110
            c.y_axis.scaling.min = 0
            s.graphicalProperties = GraphicalProperties(solidFill=self.hexa(d.main))
        else:
            self.stroke(s, self.hexa(d.main), 25400)
        self.label(s, forms[g['값']], 'outEnd' if bar else 't')
        ws.add_chart(c, f'B{row}')

    def compare(self, v):
        d, word = self.d, v['무엇으로']
        ws = self.start('비교', 6, False)
        self.wb.move_sheet(ws, -(len(self.wb.sheetnames) - 1))
        units = next(p for p in self.content['시트'] if p['이름'] == v['뒤']).get('단위') or {}
        for at, x in zip('BCDEF', (word, v['앞'], v['뒤'], '증감', '증감률')):
            self.put(ws, f'{at}5', x, 10.5, d.muted, True, 'left' if at == 'B' else 'right')
        self.line(ws, 5, 6, top=(d.dark, 'medium'), bottom=(d.dark, 'thin'))
        ws.row_dimensions[5].height = 22
        for r, n in enumerate(v['항목'], 6):
            unit, form = units.get(n), '0.0%' if units.get(n) == '%' else '#,##0.0' if word == '평균' else '#,##0'
            self.put(ws, f'B{r}', n + (f' ({unit})' if unit and unit != '%' else ''), 10.5, d.dark, True, align='left')
            self.put(ws, f'C{r}', '=' + self.where[v['앞'], word, n], 10.5, align='right', form=form)
            self.put(ws, f'D{r}', '=' + self.where[v['뒤'], word, n], 10.5, d.dark, True, align='right', form=form)
            self.put(ws, f'E{r}', f'=D{r}-C{r}', 10.5, align='right', form=f'+{form};-{form};0')
            self.put(ws, f'F{r}', f'=IF(C{r}=0,"",E{r}/C{r})', 10.5, align='right', form='+0.0%;-0.0%;0.0%')
            self.line(ws, r, 6, bottom=(RULE, 'thin') if n != v['항목'][-1] else (d.dark, 'thin'))
            ws.row_dimensions[r].height = 22
        for at, w in zip('BCDEF', (22, 16, 16, 14, 14)):
            ws.column_dimensions[at].width = w
        self.put(ws, f'B{7 + len(v["항목"])}', f'{v["앞"]} · {v["뒤"]} 시트의 {"합계와" if word == "합계" else "평균과"} 이어진 수식입니다. 숫자는 그 시트에서 고칩니다.', 9.5, d.muted, align='left')
        self.pair(ws, v, 9 + len(v['항목']))

    def pair(self, ws, v, row):
        """두 시트의 첫 항목을 한 그래프에 겹쳐 그린다. 줄 수가 같을 때만."""
        from openpyxl.chart import LineChart, Reference
        from openpyxl.chart.legend import Legend
        from openpyxl.chart.series import SeriesLabel
        pages = {p['이름']: p for p in self.content['시트']}
        a, b, n = pages[v['앞']], pages[v['뒤']], v['항목'][0]
        count = len(b['줄'])
        if len(a['줄']) != count or not 3 <= count <= 31 or n not in a['머리'] or n not in b['머리']:
            return
        c = LineChart()
        for p in (a, b):
            c.add_data(Reference(self.wb[p['이름']], min_col=p['머리'].index(n) + 2, min_row=6, max_row=5 + count))
        c.set_categories(Reference(self.wb[b['이름']], min_col=2, min_row=6, max_row=5 + count))
        days = [[date.fromisoformat(str(r[0])) if DAY.fullmatch(str(r[0])) else None for r in p['줄']] for p in (a, b)]
        same = all(x and y and x.weekday() == y.weekday() for x, y in zip(*days)) and count <= 7
        self.dress(c, f'{n} 비교', 17.5)
        c.x_axis.number_format = '[$-412]aaa' if same else 'm/d'
        c.x_axis.numFmt.sourceLinked = False
        c.legend = Legend()
        c.legend.position, c.legend.overlay = 'b', False
        for s, p, color, wide_ in zip(c.series, (a, b), ('C3CCD8', self.hexa(self.d.main)), (22000, 28000)):
            s.tx = SeriesLabel(v=p['이름'])
            self.stroke(s, color, wide_)
        before, after = ([r[p['머리'].index(n)] for r in p['줄']] for p in (a, b))
        under = [i for i, (x, y) in enumerate(zip(before, after)) if isinstance(x, (int, float)) and isinstance(y, (int, float)) and y < x]      # 앞의 선이 위에 있는 날은 값을 아래에 — 두 선에 가려지지 않게
        self.label(c.series[1], self.form(None, after), 't', under)
        ws.add_chart(c, f'B{row}')


def build(content, target):
    errors = check(content)
    if not errors and target:
        Book(content).wb.save(target)
    return errors, f'시트 {len(content.get("시트") or []) + bool(content.get("비교"))}개'
