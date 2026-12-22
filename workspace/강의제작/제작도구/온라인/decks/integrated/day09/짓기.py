"""통합반 9회차 이론 덱 68장을 짓는다: 그림(figures/그림1~3.py) → 원고(통합반_09일차.md) → 산출물/통합반/이론/09회차/통합반_09일차.pptx.

장 제목은 확정 대본(구성.json의 units), 제목 아래 한 줄 · 표 · 노트 · 근거는 원고.py, 그림과 그림 위의 글은 figures/그림1~3.py(함께 쓰는 조각은 조각.py)가 갖는다. 통합반_09일차.md 는 여기서 나오니 손으로 고치지 않는다.
공용 빌더로 원고를 바로 지으면 그림 위 글의 크기와 정렬, 48 · 50~53장 오른쪽 위 네 칸이 달라진다. 이 파일로 짓는다.
사용: PYTHONUTF8=1 <py> 짓기.py      종료 코드 0 = 겹침 0. 지은 뒤 구성표.py 와 판본검사.py 통합9 를 돌린다
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[4]            # workspace/강의제작
구성 = W / '제작도구/구성/통합반/09회차/구성.json'
sys.path[:0] = [str(HERE), str(HERE / 'figures'), str(HERE.parents[2] / 'tools/deck')]
import 그림1, 그림2, 그림3      # noqa: E401,E402
import 새꼴        # noqa: E402
import 원고        # noqa: E402

장수 = 68
FIGS = {int(k[1:]): v for m in (그림1, 그림2, 그림3) for k, v in vars(m).items() if re.fullmatch(r's\d\d', k)}
지금자리 = {48: (0,), 50: (1,), 51: (1,), 52: (1,), 53: (2, 3)}     # 장 → 네 칸(진단 · 승인 · 명령 · 보고) 가운데 켜는 칸


def 제목들():
    """대본의 장 제목에 줄바꿈 자리와 실습 설명 장의 제목을 더한다. 실습 소개는 간지와 설명 장이 대본 한 묶음이라 제목이 간지의 것이다."""
    대본 = ''.join((구성.parent / u['file']).read_text(encoding='utf-8') for u in json.loads(구성.read_text(encoding='utf-8'))['units'])
    제목 = {int(a): b.strip() for a, b in re.findall(r'(?m)^## \[SLIDE (\d+)(?:~\d+)?\] (.+)$', 대본)}
    for n, t in 원고.제목바꿈.items():
        assert t.replace(' / ', ' ') == 제목[n], (n, t, 제목[n])      # 줄바꿈 자리만 더한 것인지 본다
        제목[n] = t
    assert not set(제목) & set(원고.설명장), sorted(set(제목) & set(원고.설명장))
    return 제목 | 원고.설명장


def 목차(제목):
    간지 = [제목[n].replace(' / ', ' ') for n in sorted(원고.제목바꿈) if n != 1]
    return ['- 유형: 목차', '- 요소:'] + [f'  {i}. {t.removeprefix("실습: ")} | {"실습" if t.startswith("실습: ") else "이론"}' for i, t in enumerate(간지, 1)]


def 꾸밈(p):
    """표지 부제의 두 이름은 하늘색 · 풀이는 흰색(줄 간격 1.25). 경보 한 건을 따라가는 장에는 지금 그림의 어디인지 보이는 네 칸을 제목 오른쪽에 둔다."""
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Inches, Pt
    색 = RGBColor.from_string
    k = 0
    for sh in p.slides[0].shapes:
        if sh.has_text_frame and 'BPMN:' in sh.text_frame.text:
            for q in sh.text_frame.paragraphs:
                q.line_spacing = 1.25
                for r in q.runs:
                    r.font.color.rgb = 색('8FCFF8' if r.font.bold else 'FFFFFF')
                    k += 1
    assert k == 4, k
    for n, 켬 in 지금자리.items():
        for i, t in enumerate(('진단', '승인', '명령', '보고')):
            on = i in 켬
            sh = p.slides[n - 1].shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.93 + i * .72), Inches(.52), Inches(.64), Inches(.32))
            sh.name, sh.adjustments[0] = f'지금 자리 {t}', .5
            sh.fill.solid()
            sh.fill.fore_color.rgb = 색('1A6DC4' if on else 'E9EEF4')
            sh.line.fill.background()
            for e in sh._element.findall(qn('p:style')):
                sh._element.remove(e)
            tf = sh.text_frame
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            q = tf.paragraphs[0]
            q.alignment = PP_ALIGN.CENTER
            r = q.add_run()
            r.text, r.font.size, r.font.bold = t, Pt(12), on
            r.font.color.rgb = 색('FFFFFF' if on else '556175')


if __name__ == '__main__':
    모두, 제목 = set(range(1, 장수 + 1)), 제목들()
    글 = 원고.글 | {3: 목차(제목)}
    for 이름, 있는 in (('제목', 제목), ('노트', 원고.노트), ('근거', 원고.근거), ('화면', set(FIGS) | set(글))):
        assert set(있는) == 모두, (이름, sorted(모두 ^ set(있는)))
    assert set(FIGS) == set(원고.메시지) and not set(FIGS) & set(글), '삽화 장과 그림이 다름'
    out, 모양 = [], {}
    for n in range(1, 장수 + 1):
        if n in FIGS:
            f = FIGS[n]()
            f.write(HERE / 'figures')
            모양[f.name] = f.styles
            화면 = ['- 유형: 삽화', f'- 메시지: {원고.메시지[n]}', f'- 그림: figures/{f.name}'] + ([f'- 참고: {원고.참고[n]}'] if n in 원고.참고 else []) + ['- 요소:'] + [f'  {k}. {t}' for k, t in enumerate(f.items, 1)]
            배치 = re.sub(r'\s+', ' ', FIGS[n].__doc__.strip())
        else:
            화면, 배치 = 글[n], '기본 배치'
        out.append('\n'.join([f'## SLIDE {n:02d} — {제목[n]}', '### 화면 내용', *화면, f'- 노트: {원고.노트[n]}', '### 화면 구성', 배치, '### 제작 기준', 원고.근거[n], '']))
    md = HERE / '통합반_09일차.md'
    md.write_bytes((f'# {제목[1].replace(" / ", " ")}\n\n{원고.머리}\n' + '\n'.join(out)).encode('utf-8'))
    걸림 = 새꼴.짓기(md, W / '산출물/통합반/이론/09회차/통합반_09일차.pptx', 모양, 뒤=꾸밈)[1]
    print('장', len(out), '걸림', len(걸림))
    print('\n'.join(걸림))
    sys.exit(bool(걸림))
