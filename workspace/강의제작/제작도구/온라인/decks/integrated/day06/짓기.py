"""통합반 6회차 이론 덱 45장을 짓는다: 그림(figures/새_*.svg) + 원고(통합반_06일차.md) → 산출물/통합반/이론/06회차/통합반_06일차.pptx.

제목 · 메시지 · 노트 · 근거와 그림 없는 장은 통합반_06일차.md 에서 고친다. 그림과 그림 위의 글은 figures/만들기_새디자인.py 가 갖고, 원고의 그 장 「그림 · 요소 · 화면 구성」 칸은 지을 때마다 거기서 다시 채운다.
공용 빌더로 원고를 바로 지으면 그림 위 글의 크기와 정렬이 달라진다. 이 파일로 짓는다.
사용: PYTHONUTF8=1 <py> 짓기.py      종료 코드 0 = 걸림 0. 지은 뒤 구성.json 의 pptx_sha256 을 고치고 구성표.py 와 판본검사.py 통합6 을 돌린다
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[4]            # workspace/강의제작
sys.path[:0] = [str(HERE / 'figures'), str(HERE.parents[2] / 'tools/deck')]
import 만들기_새디자인 as 그림  # noqa: E402
import 새꼴        # noqa: E402


def 표지꾸밈(p):
    """표지 부제의 두 이름은 하늘색, 풀이는 흰색, 줄 간격 1.25(앞 회차 표지와 같다)."""
    from pptx.dml.color import RGBColor
    k = 0
    for sh in p.slides[0].shapes:
        if sh.has_text_frame and '폴더 하나에 묶어 둔 것' in sh.text_frame.text:
            for q in sh.text_frame.paragraphs:
                q.line_spacing = 1.25
                for r in q.runs:
                    r.font.color.rgb = RGBColor.from_string('8FCFF8' if r.font.bold else 'FFFFFF')
                    k += 1
    assert k == 4, k


if __name__ == '__main__':
    md = HERE / '통합반_06일차.md'
    머리, *장들 = re.split(r'(?m)^(?=## SLIDE \d\d — )', md.read_text(encoding='utf-8'))
    assert [int(b[9:11]) for b in 장들] == list(range(1, 46)), len(장들)
    assert {int(b[9:11]) for b in 장들 if '\n- 유형: 삽화\n' in b} == set(그림.FIGS), '삽화 장과 그림이 다름'
    모양 = {}
    for i, b in enumerate(장들):
        n = int(b[9:11])
        if n in 그림.FIGS:
            f = 그림.FIGS[n]()
            f.write(HERE / 'figures')
            모양[f.name] = f.styles
            칸 = '\n'.join([f'- 그림: figures/{f.name}', '- 요소:'] + [f'  {k}. {t}' for k, t in enumerate(f.items, 1)] + ['- 노트: '])
            b, k1 = re.subn(r'(?ms)^- 그림: .*?^- 노트: ', lambda _: 칸, b, count=1)
            구성 = re.sub(r'\s+', ' ', 그림.FIGS[n].__doc__.strip())
            장들[i], k2 = re.subn(r'(?ms)(^### 화면 구성\n).*?(?=^### 제작 기준$)', lambda m: m[1] + 구성 + '\n', b, count=1)
            assert k1 == k2 == 1, n
    md.write_bytes((머리 + ''.join(장들)).encode('utf-8'))
    걸림 = 새꼴.짓기(md, W / '산출물/통합반/이론/06회차/통합반_06일차.pptx', 모양, 뒤=표지꾸밈)[1]
    print('장 45 · 그림', len(모양), '· 걸림', len(걸림))
    print(*걸림, sep='\n')
    sys.exit(bool(걸림))
