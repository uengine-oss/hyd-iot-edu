"""학생 · 학교가 받는 실라버스 엑셀 — 앞에 반마다 「한눈에 보기」 · 「회차별」(활동마다 한 줄), 뒤에 정본 네 시트를 그대로 붙인다.
언제: 정본 엑셀이나 학생 노션의 회차 이름 · 한 줄 글을 바꾼 뒤, 클래스룸 「과정 안내」에 붙은 드라이브 파일에 새 버전을 올리기 전.
사용: <py> workspace/강의제작/제작도구/notion-design/실라버스학생용.py <출력.xlsx>                          모든 회차를 지금 정본과 학생 글로 다시 짓는다
      <py> … 실라버스학생용.py <출력.xlsx> --만 <회차> <행.json>      지금 학생이 받는 엑셀에서 그 회차 줄만 새 글로 바꾼다(다른 회차가 아직 덜 고쳐졌을 때 — 6 · 8회차를 낸 날 이렇게 했다)
      행.json은 정본을 고칠 때 `검사/실라버스회차.py`에 준 그 파일이다. 올리기 전에 지금 판과 견주어 그 회차 말고 달라진 줄이 없는지 본다
- 이름 · 한 줄 글 · 날짜는 같은 폴더 `학생글.json`(노션 회차 쪽과 같은 글), 분 · 구분 · 합계는 정본 엑셀에서 온다. 활동 수나 구분이 서로 다르면 멈춘다.
- 모양은 사용자가 확정한 견본(2026-12-14)이다: 메인 파랑, 번호 주황, 활동마다 한 줄.
"""
import json, re, sys, tempfile
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.pagebreak import Break
H = Path(__file__).resolve().parent; XLSX = H.parents[1] / '산출물/실라버스/피지컬AI_실라버스_최종본.xlsx'; 학생판 = XLSX.with_name('피지컬AI_실라버스_학생용.xlsx')
F = '맑은 고딕'; INK, SUB, LINE, BLUE, SOFT, NUM = '1A212C', '66707F', 'DFE5ED', '1D55C4', 'EAF1FE', 'C77700'
def font(sz=11, b=False, c=INK): return Font(name=F, size=sz, bold=b, color=c)
under, head = Border(bottom=Side(style='thin', color=LINE)), Border(bottom=Side(style='medium', color=INK)); MID = Alignment(horizontal='center', vertical='center')
def put(ws, ref, v, f=None, al=None, fill=None, bd=None):
    c = ws[ref]; c.value = v; c.font = f or font(); c.alignment = al or Alignment(vertical='center', wrap_text=True, indent=1)
    if fill: c.fill = PatternFill('solid', fgColor=fill)
    if bd: c.border = bd
def page(ws, widths, one=False):
    ws.sheet_view.showGridLines = False
    for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.page_setup.orientation = 'landscape'; ws.page_setup.paperSize = 9; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 1 if one else 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
    for k in ('left', 'right', 'top', 'bottom'): setattr(ws.page_margins, k, .4)
def minutes(ws):      # 정본 온라인 시트 {회차: [(구분, 분)]}
    out, cur = {}, None
    for r in ws.iter_rows(values_only=True):
        a = str(r[0] or '').strip(); m = re.match(r'^(\d+)회차', a)
        if m: cur = out.setdefault(int(m[1]), []); continue
        if cur is None or not a or a == '구분': continue
        if '합계' in a: cur = None; continue
        cur.append((a, int(r[3])))
    return out
def 학생글(): return json.loads((H / '학생글.json').read_text(encoding='utf-8'))
def 되읽기(wb):       # 학생이 받는 엑셀의 앞 네 시트를 학생글.json의 꼴로 되돌린다
    T = {}
    for c in ('통합반', '실전반'):
        ws, D, part = wb[f'{c} 한눈에 보기'], [], None
        for no, name, learn, _, day in ws.iter_rows(min_row=5, max_col=5, values_only=True):
            if no and re.fullmatch(r'\d\d', str(no)): D.append({'n': int(no), '제목': name, '파트': part, '배우는 것': learn, '현장': day, '날짜': '2000-01-01', '활동': []})
            elif no: part = no
        x = None
        for a, b, text, _ in wb[f'{c} 회차별'].iter_rows(max_col=4, values_only=True):
            if m := re.match(r'(\d\d)  ', str(a or '')): x = next(y for y in D if y['n'] == int(m[1])); x.pop('소개', None)
            elif a and '소개' not in x: x['소개'] = a
            elif a and a != '구분': x['활동'].append({'구분': a, '이름': b, '내용': text})
        T[c] = {'시간': re.search(r'현장 수업은 (.+?)입니다', ws['A2'].value)[1], '회차': D}
    return T
def 한회차(out, n, job):
    sys.path.insert(0, str(H.parent / '검사')); import 실라버스회차 as 회
    wb = openpyxl.load_workbook(학생판); T, new = 되읽기(wb), 학생글()
    for c in T: T[c]['회차'] = [next(y for y in new[c]['회차'] if y['n'] == n) if x['n'] == n else x for x in T[c]['회차']]
    for s in wb.sheetnames[:4]: del wb[s]
    with tempfile.TemporaryDirectory() as d:
        회.BOOK = Path(d) / '정본.xlsx'; wb.save(회.BOOK); sys.argv = [회.__file__, job, '--실행']; 회.main(); build(out, 회.BOOK, T)
def build(out, book=XLSX, T=None):
    wb = openpyxl.load_workbook(book); src = list(wb.sheetnames); T = T or 학생글(); n = 0
    for c in ('통합반', '실전반'):
        mins = minutes(next(wb[s] for s in src if s.startswith(f'{c} 온라인'))); D = T[c]
        ws = wb.create_sheet(f'{c} 한눈에 보기', n); n += 1; page(ws, [8, 36, 48, 64, 19], one=True)
        ws.merge_cells('A1:E1'); put(ws, 'A1', f'HYD 제조 AI · {c}', font(20, True, 'FFFFFF'), fill=BLUE); ws.row_dimensions[1].height = 46
        ws.merge_cells('A2:E2'); put(ws, 'A2', f"11회, 회차마다 4시간입니다. 현장 수업은 {D['시간']}입니다.", font(11, c=SUB)); ws.row_dimensions[2].height = 28
        for i, h in enumerate(['회차', '주제', '배우는 것', '실습', '현장 수업'], 1): put(ws, f'{get_column_letter(i)}4', h, font(10, True, SUB), MID if i == 1 else None, bd=head)
        r, last = 5, None
        for x in D['회차']:
            if x['파트'] != last: last = x['파트']; ws.merge_cells(f'A{r}:E{r}'); put(ws, f'A{r}', last, font(11, True, BLUE), fill=SOFT); ws.row_dimensions[r].height = 24; r += 1
            y, m, d = map(int, x['날짜'].split('-')); day = x.get('현장') or f'{y}년 {m}월 {d}일'
            labs = ', '.join(a['이름'] for a in x['활동'] if '이론' not in a['구분'])
            for k, (v, f) in enumerate([(f"{x['n']:02d}", font(14, True, NUM)), (x['제목'], font(12, True)), (x['배우는 것'], None), (labs, None), (day, None)]): put(ws, f'{"ABCDE"[k]}{r}', v, f, MID if k == 0 else None, bd=under)
            ws.row_dimensions[r].height = 36; r += 1
        ws.freeze_panes = 'A5'
        ws = wb.create_sheet(f'{c} 회차별', n); n += 1; page(ws, [22, 30, 84, 9]); r = 1
        for x in D['회차']:
            a = mins[x['n']]
            if len(a) != len(x['활동']): sys.exit(f"{c} {x['n']}회차 활동 수가 다르다: 정본 {len(a)} · 학생글 {len(x['활동'])}")
            ws.merge_cells(f'A{r}:C{r}'); put(ws, f'A{r}', f"{x['n']:02d}  {x['제목']}", font(15, True, 'FFFFFF'), fill=BLUE); put(ws, f'D{r}', '4시간', font(11, True, 'FFFFFF'), MID, BLUE); ws.row_dimensions[r].height = 34; r += 1
            ws.merge_cells(f'A{r}:D{r}'); put(ws, f'A{r}', x['소개'], font(11, c=SUB)); ws.row_dimensions[r].height = 30; r += 1
            for i, h in enumerate(['구분', '이름', '내용', '분'], 1): put(ws, f'{"ABCD"[i-1]}{r}', h, font(10, True, SUB), MID if i == 4 else None, bd=head)
            ws.row_dimensions[r].height = 22; r += 1
            for act, (kind, mi) in zip(x['활동'], a):
                lab = '이론' not in act['구분']
                if lab != ('이론' not in kind): sys.exit(f"{c} {x['n']}회차 {act['이름']}: 구분이 다르다 — 정본 {kind} · 학생글 {act['구분']}")
                for k, (v, f) in enumerate([(act['구분'], font(11, lab, BLUE if lab else SUB)), (act['이름'], font(12, True)), (act['내용'], None), (mi, None)]): put(ws, f'{"ABCD"[k]}{r}', v, f, MID if k == 3 else None, bd=under)
                ws.row_dimensions[r].height = 28; r += 1
            ws.row_breaks.append(Break(id=r)); r += 1
        assert all(sum(m for _, m in v) == 240 for v in mins.values())
    for s in src:      # 정본 시트는 글을 그대로 두고, 인쇄할 때 상세 칸이 옆 장으로 넘어가지 않게만 한다
        ws = wb[s]; ws.page_setup.orientation = 'landscape'; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
    wb.active = 0
    for ws in wb: ws.sheet_view.tabSelected = ws.title == wb.sheetnames[0]
    wb.save(out); print(wb.sheetnames)
if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[2] == '--만': 한회차(sys.argv[1], int(sys.argv[3]), sys.argv[4])
    elif len(sys.argv) == 2: build(sys.argv[1])
    else: sys.exit(__doc__)
