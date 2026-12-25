"""3편 「가져가는 스킬」 랩(document-skill-lab)의 자료 가운데 글 파일이 아닌 것을 만든다 — data/ 아래 넷을 여기에 쓴다. 학생 ZIP에는 들어가지 않는다.

    <py> session7_skill/make_data.py          (개발용 파이썬 — python-docx · python-hwpx · python-pptx · pillow)

- weekly_report.docx  2편에서 구글 독스에 쓴 주간 보고서를 워드로 받은 꼴. 숫자와 한 일은 2편의 실적 표 · 업무 메모(data_session7)에서 센다.
- approval_form.hwpx  회사 결재 양식. 스킬의 양식 채우기로 빈칸만 채운다.
- sample_deck.pptx    연습용 본보기. 제목이 모두 물음이라, 본보기를 넣은 앞뒤를 견줘 보기 쉽다. 디자인은 일부러 스킬과 다르게 둔다(본보기에서 따라 하는 것은 차례와 말투다).
- book_memo.md        독후감 틀을 만들어 볼 책 메모. 책을 떠올리지 못하는 학생이 쓴다. 읽으면서 적은 차례라 발표 차례와 다르다 — 차례대로 적혀 있으면 틀이 일했는지 알 수 없다.
- book_memo_2.md      만든 틀을 새 대화에서 다시 써 볼 다른 책의 메모.
다시 만들면 파일 안의 때가 달라져 바이트가 바뀐다. 그래서 만든 것을 저장소에 두고, 랩을 지을 때는 check()가 보고서의 글이 2편 자료와 같은지만 본다.
"""
from pathlib import Path
import io
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE / 'data'
sys.path[:0] = [str(HERE.parent), str(HERE / 'make-document/scripts')]
import data_session7 as D      # noqa: E402

FONT = '맑은 고딕'


def report():
    """[(꼴, 글이나 줄들)] — 2편의 보고서 스킬이 쓰는 네 칸 그대로."""
    now, then = D.WEEKS['this_week'][2], D.WEEKS['last_week'][2]
    t, more = D.truth(now), D.against(now, D.WEEKS['last_week'][2])
    one = lambda name: f'{name}: 합계 {t[name]["합계"]:,} · 하루 평균 {t[name]["평균"]:g} (지난주보다 하루 평균 {abs(more[name])}% {"늘었습니다" if more[name] > 0 else "줄었습니다"})'
    parts, key = {}, None
    for line in D.MEMOS['this_week'][3]:
        if line.startswith('- '):
            parts.setdefault(key, []).append(line[2:])
        elif line:
            key = line
    days = '월화수목금'
    return [('제목', '주간 보고 — 12/7~12/11'), ('작은 글', '생산팀 1라인'),
            ('절', '이번 주 실적'), ('목록', [one('생산량'), one('점검 건수')]),
            ('표', [['생산량', *days], ['지난주', *(str(r[1]) for r in then)], ['이번 주', *(str(r[1]) for r in now)]]),
            ('절', '한 일'), ('목록', parts['한 일']), ('절', '문제와 조치'), ('목록', parts['문제와 조치'] + [D.LEAD_ANSWER]),
            ('절', '다음 주 할 일'), ('목록', parts['다음 주'])]


def report_docx(target):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor
    d = Document()
    for name, size in (('Normal', 11), ('Title', 20), ('Heading 2', 14), ('List Bullet', 11)):
        s = d.styles[name]
        s.font.name, s.font.size, s.font.color.rgb = FONT, Pt(size), RGBColor(0x20, 0x20, 0x20)
        fonts = s.element.get_or_add_rPr().get_or_add_rFonts()
        for k in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
            fonts.attrib.pop(qn(k), None)
        fonts.set(qn('w:ascii'), FONT), fonts.set(qn('w:hAnsi'), FONT), fonts.set(qn('w:eastAsia'), FONT)
    line = d.styles['Title'].element.pPr.find(qn('w:pBdr'))
    if line is not None:
        line.getparent().remove(line)
    for kind, what in report():
        if kind == '목록':
            for x in what:
                d.add_paragraph(x, style='List Bullet')
        elif kind == '표':
            t = d.add_table(len(what), len(what[0]), style='Table Grid')
            for r, row in enumerate(what):
                for c, x in enumerate(row):
                    p = t.cell(r, c).paragraphs[0]
                    p.add_run(x)
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c else WD_ALIGN_PARAGRAPH.LEFT
        else:
            d.add_paragraph(what, style={'제목': 'Title', '절': 'Heading 2'}.get(kind, 'Normal'))
    d.core_properties.author, d.core_properties.title, d.core_properties.comments = '', '주간 보고', ''
    d.save(target)


def approval_hwpx(target):
    """결재 칸은 오른쪽 위에 작게, 본문 표는 이름표 칸을 좁게. 흑백이고 색은 이름표의 옅은 회색뿐이다."""
    import paper
    h = paper.Hangul()
    h.d.font = '맑은 고딕'
    ink, mm = (30, 30, 30), h.MM
    box, label = {k: (ink, 0.35) for k in ('left', 'right', 'top', 'bottom')}, '#F0F0F0'

    def table(rows, widths, heights, right=False):
        t = h.doc.add_table(len(rows), len(widths), width=round(sum(widths) * mm))
        t.set_column_widths([round(w * mm) for w in widths])
        t.set_row_heights([round(x * mm) for x in heights])
        t.set_in_margins(left=round(2.4 * mm), right=round(2.4 * mm), top=round(1.2 * mm), bottom=round(1.2 * mm))
        if right:
            t.paragraph.alignment = 'RIGHT'
        for r, row in enumerate(rows):
            for c, (x, name) in enumerate(row):
                h.edge(t, r, c, **box)
                h.cell(t, r, c, x, size=10.5, color=ink, bold=name, align='center' if name else 'left', line=160)
                if name:
                    t.set_cell_shading(r, c, label)
        return t
    N, _ = (lambda x: (x, True)), ('', False)
    h.put(h.new(), '업 무 보 고 서', 22, ink, True, after=10, align='center')
    a = table([[N('결 재'), N('담 당'), N('팀 장'), N('공장장')], [N(''), _, _, _]], [14, 24, 24, 24], [7, 17], right=True)
    a.merge_cells(0, 0, 1, 0)
    h.put(h.new(), '', 6, ink, after=0)
    rows = [[N('문서 번호'), _, N('작성일'), _], [N('부 서'), _, N('작성자'), _]] + [[N(x), _, _, _] for x in ('제 목', '추진 배경', '주요 내용', '요청 사항')]
    t = table(rows, [26, 54, 26, 54], [10, 10, 11, 26, 62, 30])
    for r in range(2, 6):
        t.merge_cells(r, 1, r, 3)
    h.put(h.new(), '위와 같이 보고합니다.', 11, ink, before=16, align='center')
    h.save(str(target), '업무 보고서')


QUESTIONS = [('커피를 마시면 왜 잠이 안 올까?', '궁금해서 찾아봤습니다', 'coffee'),
             ('졸음은 어디서 올까?', '낮 동안 머리에 졸음을 부르는 물질이 쌓입니다', 'brain'),
             ('커피는 무엇을 막을까?', '카페인이 그 물질의 자리를 대신 차지합니다', 'ban'),
             ('그럼 언제까지 마셔도 될까?', '잠들기 한참 전에 마시는 게 좋습니다', 'clock'),
             ('오늘부터 무엇을 해 볼까?', '오후에는 커피 대신 물을 마셔 봅시다', 'droplet')]


def sample_pptx(target):
    from PIL import Image
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR
    from pptx.util import Inches, Pt
    from slides import korean
    back, ink, soft, warm = RGBColor(0xF8, 0xF2, 0xE7), RGBColor(0x3A, 0x2A, 0x1E), RGBColor(0x7A, 0x5C, 0x45), (0xC2, 0x6B, 0x2C)
    p = Presentation()
    p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)
    for title, answer, icon in QUESTIONS:
        s = p.slides.add_slide(p.slide_layouts[5])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = back
        t = s.shapes.title
        t.left, t.top, t.width, t.height = Inches(0.9), Inches(2.0), Inches(8.2), Inches(1.9)
        b = s.shapes.add_textbox(Inches(0.9), Inches(4.05), Inches(8.2), Inches(1.4))
        for box, text, size, color, anchor in ((t, title, 40, ink, MSO_ANCHOR.BOTTOM), (b, answer, 22, soft, MSO_ANCHOR.TOP)):
            f = box.text_frame
            f.word_wrap, f.vertical_anchor = True, anchor
            f.text = text
            f.paragraphs[0].alignment = 1
            r = f.paragraphs[0].runs[0]
            r.font.size, r.font.bold, r.font.color.rgb = Pt(size), size > 30, color
            korean(r, FONT)
        mask = Image.open(HERE / f'make-document/icons/{icon}.png').convert('L')
        png = Image.new('RGBA', mask.size, warm + (0,))
        png.putalpha(mask)
        data = io.BytesIO()
        png.save(data, 'PNG')
        data.seek(0)
        s.shapes.add_picture(data, Inches(9.3), Inches(2.35), Inches(2.8), Inches(2.8))
    p.core_properties.author, p.core_properties.last_modified_by, p.core_properties.title = '', '', QUESTIONS[0][0]
    p.save(target)


BOOK_MEMOS = {
    'book_memo.md': '''김유정 「동백꽃」 (1936) — 읽으면서 적은 메모

- 감자 세 개를 내미는 데서 한참 웃음. 좋아한다는 말을 못 하고 감자로 보인 게 귀여움
- 짧아서 책을 안 읽는 친구도 금방 읽을 것 같음
- 산골 마을 얘기. "나"는 소작인 아들이고 점순이는 마름 딸
- 감자를 안 먹는다고 했더니 점순이가 토라짐. 그 뒤로 닭싸움을 붙이며 괴롭힘
- 나도 관심 있는 사람한테 괜히 장난친 적이 있음. 솔직하게 말하는 게 낫겠다
- "나"가 화나서 점순이네 닭을 때려 죽이고 울음을 터뜨림. 점순이가 달래 줌. 둘이 동백꽃 속으로 넘어짐
''',
    'book_memo_2.md': '''현진건 「운수 좋은 날」 (1924) — 읽으면서 적은 메모

- 제목은 운수 좋은 날인데 다 읽고 나니 정반대였음. 한동안 멍했음
- 김첨지는 인력거꾼. 비 오는 날인데 아침부터 손님이 계속 탐
- 아픈 아내가 오늘은 나가지 말라고 했는데 그냥 나옴
- 설렁탕을 사 들고 왔는데 아내가 대답이 없는 데서 마음이 철렁함
- 돈은 많이 벌었는데 집에 가기가 무서워서 친구 치삼이하고 술을 마심
- 나도 일이 너무 잘 풀리면 괜히 불안할 때가 있음. 걱정되는 게 있으면 미루지 말고 바로 확인해야겠다
- 집에 가 보니 아내는 이미 죽어 있었음
''',
}


def docx_text(path):
    from docx import Document
    d = Document(path)
    return [p.text for p in d.paragraphs], [[c.text for c in r.cells] for t in d.tables for r in t.rows]


def check():
    """받은 보고서의 글이 지금 2편 자료에서 센 것과 같은가 — 다르면 까닭을 들고 멈춘다."""
    want = report()
    lines = [x for kind, what in want if kind != '표' for x in (what if isinstance(what, list) else [what])]
    rows = next(what for kind, what in want if kind == '표')
    if docx_text(OUT / 'weekly_report.docx') != (lines, rows):
        raise ValueError('session7_skill/data/weekly_report.docx의 글이 2편 자료(data_session7)와 다릅니다 — session7_skill/make_data.py를 다시 돌립니다.')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    OUT.mkdir(exist_ok=True)
    report_docx(OUT / 'weekly_report.docx')
    approval_hwpx(OUT / 'approval_form.hwpx')
    sample_pptx(OUT / 'sample_deck.pptx')
    for name, text in BOOK_MEMOS.items():
        (OUT / name).write_text(text, encoding='utf-8-sig', newline='\n')
    check()
    print('\n'.join(f'{p.name}  {p.stat().st_size:,}' for p in sorted(OUT.iterdir())))
