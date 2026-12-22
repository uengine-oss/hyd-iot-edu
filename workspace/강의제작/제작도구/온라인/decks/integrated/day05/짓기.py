"""통합반 5회차 이론 덱 49장을 짓는다: 그림(figures/새_*.svg) → 원고(통합반_05일차.md) → 산출물/통합반/이론/05회차/통합반_05일차.pptx.

장 제목은 정본 대본, 메시지 · 노트 · 근거는 원고.py, 그림과 그림 위의 글은 figures/만들기_새디자인.py 가 갖는다. 통합반_05일차.md 는 여기서 나오니 손으로 고치지 않는다.
공용 빌더로 원고를 바로 지으면 그림 위 글의 크기와 정렬이 달라진다. 이 파일로 짓는다.
사용: PYTHONUTF8=1 <py> 짓기.py      종료 코드 0 = 겹침 0. 지은 뒤 구성표.py 와 판본검사.py 통합5 를 돌린다
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[4]            # workspace/강의제작
sys.path[:0] = [str(HERE), str(HERE / 'figures'), str(HERE.parents[2] / 'tools/deck')]
import 만들기_새디자인 as 그림  # noqa: E402
import 새꼴        # noqa: E402
import 원고        # noqa: E402

대본 = ''.join(p.read_text(encoding='utf-8') for p in sorted((W / '산출물/통합반/이론/05회차/대본').glob('*.md')))
제목 = {int(a): b.strip() for a, b in re.findall(r'(?m)^## \[SLIDE (\d+)(?:~\d+)?\] (.+)$', 대본)}
for n, t in 원고.제목바꿈.items():
    if n in 제목:                 # 줄바꿈 자리만 더한 것인지(글자는 대본과 같은지) 본다
        assert t.replace(' / ', ' ') == 제목[n], (n, t, 제목[n])
    제목[n] = t


def 표지꾸밈(p):
    """표지 부제의 두 이름을 6회차 표지처럼: 이름은 하늘색, 풀이는 흰색, 줄 간격 1.25."""
    from pptx.dml.color import RGBColor
    k = 0
    for sh in p.slides[0].shapes:
        if sh.has_text_frame and '끝까지 하는 AI' in sh.text_frame.text:
            for q in sh.text_frame.paragraphs:
                q.line_spacing = 1.25
                for r in q.runs:
                    r.font.color.rgb = RGBColor.from_string('8FCFF8' if r.font.bold else 'FFFFFF')
                    k += 1
    assert k == 4, k


if __name__ == '__main__':
    (HERE / 'figures').mkdir(exist_ok=True)
    assert sorted(원고.S) == list(range(1, 50)) == sorted(제목), sorted(set(range(1, 50)) ^ set(원고.S))
    assert {n for n, v in 원고.S.items() if v[0] == '삽화'} == set(그림.FIGS), '삽화 장과 그림이 다름'
    out, 모양 = [], {}
    for n in range(1, 50):
        유형, 앞, 요소, 노트, 구성, 근거 = 원고.S[n]
        b = [f'## SLIDE {n:02d} — {제목[n]}', '### 화면 내용', f'- 유형: {유형}'] + 앞
        if 유형 == '삽화':
            f = 그림.FIGS[n]()
            f.write(HERE / 'figures')
            모양[f.name] = f.styles
            b.append(f'- 그림: figures/{f.name}')
            요소, 구성 = f.items, re.sub(r'\s+', ' ', 그림.FIGS[n].__doc__.strip())
        if 요소 is not None:
            b += ['- 요소:'] + [f'  {k}. {t}' for k, t in enumerate(요소, 1)]
        out.append('\n'.join(b + [f'- 노트: {노트}', '### 화면 구성', 구성, '### 제작 기준', 근거, '']))
    md = HERE / '통합반_05일차.md'
    md.write_bytes((f'# {제목[1].replace(" / ", " ")}\n\n{원고.머리}\n' + '\n'.join(out)).encode('utf-8'))
    걸림 = 새꼴.짓기(md, W / '산출물/통합반/이론/05회차/통합반_05일차.pptx', 모양, 뒤=표지꾸밈)[1]
    print('장', len(out), '걸림', len(걸림))
    print('\n'.join(걸림))
    sys.exit(bool(걸림))
