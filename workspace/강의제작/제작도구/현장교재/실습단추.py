"""확정한 현장 교재의 실습 장에 그 반의 가이드를 열고 실습자료를 바로 받는 단추를 얹어, 학생에게 내는 판을 만든다. 다른 장과 노트는 그대로다.
쓰는 법: <py> 실습단추.py <확정.pptx> <나갈.pptx> <벌> <통합반|실전반>
두 반이 같이 쓰는 벌도 반마다 가이드와 실습자료가 달라 반마다 하나씩 만든다. 나온 파일은 저장소에 두지 않고 `작업/_로컬/배포/현장교재/`에 둔다."""
import sys
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import 원고 as 원고틀  # noqa: E402
from 강사용 import 단추들  # noqa: E402
파랑, 흰 = RGBColor(0x1A, 0x6F, 0xC4), RGBColor(0xFF, 0xFF, 0xFF)
칸폭, 칸높이, 칸위, 사이 = 196, 42, 448, 30          # pt. 네 칸이면 위의 카드 네 장과 줄이 맞는다


def 단추(sl, x, 글, 주소, 채움):
    s = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x), Pt(칸위), Pt(칸폭), Pt(칸높이))
    s.name, s.adjustments[0], s.shadow.inherit = f'단추: {글}', 0.2, False
    s.fill.solid()
    s.fill.fore_color.rgb = 파랑 if 채움 else 흰
    s.line.color.rgb, s.line.width = 파랑, Pt(1.5)
    t = s.text_frame
    t.margin_left = t.margin_right = Pt(4)
    t.margin_top = t.margin_bottom = 0
    t.word_wrap, t.vertical_anchor = False, MSO_ANCHOR.MIDDLE
    p = t.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text, r.font.size, r.font.bold, r.font.name = 글, Pt(16), True, '맑은 고딕'
    r.font.color.rgb = 흰 if 채움 else 파랑
    r._r.rPr.append(r._r.rPr.makeelement(qn('a:ea'), {'typeface': '맑은 고딕'}))
    s.click_action.hyperlink.address = 주소          # 글이 아니라 칸 전체에 건다 — 글에 걸면 밑줄이 생기고 색이 바뀐다


def main(argv):
    if len(argv) != 4 or argv[3] not in ('통합반', '실전반'):
        raise SystemExit(__doc__)
    원본, 나갈, 벌, 반 = Path(argv[0]), Path(argv[1]), argv[2], argv[3]
    장들 = 원고틀.읽기(벌).장들
    prs = Presentation(원본)
    if len(prs.slides) != len(장들):
        raise SystemExit(f'멈춤: {원본.name}은 {len(prs.slides)}장인데 {벌} 원고는 {len(장들)}장이다')
    한 = []
    for n, (sl, 장) in enumerate(zip(prs.slides, 장들), 1):
        if 장.get('구분') != '실습':
            continue
        옛 = [x for x in sl.shapes if x.name == '가이드 칸' or (x.has_text_frame and x.text_frame.text == f'가이드 {장["가이드"]}')]
        if len(옛) != 2:
            raise SystemExit(f'멈춤: {n}장에서 오른쪽 위 가이드 번호를 찾지 못했다({len(옛)}개)')
        for x in 옛:          # 오른쪽 위의 번호는 단추가 대신한다
            x._element.getparent().remove(x._element)
        바닥 = max(x.top + x.height for x in sl.shapes if x.top < Pt(칸위))
        if 바닥 > Pt(칸위 - 8):
            raise SystemExit(f'멈춤: {n}장은 카드가 {바닥 / 12700:.0f}pt까지 내려와 단추 자리({칸위}pt)와 붙는다')
        줄 = 단추들(장, 반)
        x = (960 - len(줄) * 칸폭 - (len(줄) - 1) * 사이) / 2
        for 글, 주소, 채움 in 줄:
            단추(sl, x, 글, 주소, 채움)
            x += 칸폭 + 사이
        한.append(f'{n}장({", ".join(x[0] for x in 줄)})')
    if not 한:
        raise SystemExit(f'멈춤: {벌}에 실습 장이 없다')
    나갈.parent.mkdir(parents=True, exist_ok=True)
    prs.save(나갈)
    print(나갈.name, len(장들), '장 — 단추:', ' · '.join(한))


if __name__ == '__main__':
    main(sys.argv[1:])
