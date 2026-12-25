"""파트 복습 교재 세 편을 짓는 틀 — 편마다의 교재.py(장 목록)를 원고 MD · 그림 SVG · PPTX(노트 = 장마다 할 말의 뼈대)로 만든다.
쓰는 법: PYTHONUTF8=1 <py> workspace/강의제작/제작도구/온라인/decks/integrated/파트복습/<편>/교재.py <나갈 폴더>      글이 겹치거나 넘치면 걸린 곳을 찍고 종료 1

고칠 때 볼 것
- 장의 글 · 노트는 교재.py, 그림은 그림1.py · 그림2.py, 모든 장에 거는 색 · 글자 크기 · 선 굵기는 톤.py. 그림의 이름표는 그림 함수의 lab이 갖는다. 한 장의 글 요소는 17개까지다.
- 확정본(산출물/통합반/이론/파트복습/<편>_파트복습.pptx)을 새로 지은 것으로 덮지 않는다. 바뀐 장만 기존제작/tools/deck/장교체.py로 끼운다 — 같은 코드로 다시 지어도 화살표 끝의 둥근 모양이 몇 장에서 달라지고,
  프로세스 편은 9회차 교재의 BPMN 기호와 배달 주문 그림을 빌려 와서(조각.py 빌림) 그 회차 그림이 바뀌면 함께 바뀐다.
- 지은 뒤 진짜 파워포인트로 연다: 검사/파포검사.ps1 <PPTX> <그림 폴더>. 말도 바뀌면 대본과 영상을 함께 고친다(촬영/고치기_복습.md).
"""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import 조각  # noqa: E402,F401  (새꼴의 자리를 잡아 준다)
import 새꼴  # noqa: E402


class 책:
    """장(분, 제목, 유형, 앞, 노트, 근거, 요소)을 모은다. 노트 = (짚을 곳, [할 말 …], 다음). 유형이 figs의 이름이면 삽화 장."""
    def __init__(self, 이름, figs, 부제열쇠, 닫기):
        self.이름, self.figs, self.부제열쇠, self.닫기, self.장들 = 이름, figs, 부제열쇠, 닫기, []

    def 장(self, 분, 제목, 유형, 앞, 노트, 근거, 요소=None):
        self.장들.append((분, 제목, 유형, [앞] if isinstance(앞, str) else 앞, 노트, 근거, 요소))

    def 그(self, 분, 제목, 그림이름, 메시지, 짚, 말, 다음, 근거):
        self.장(분, 제목, 그림이름, f'- 메시지: {메시지}', (짚, 말, 다음), 근거)

    def 표지꾸밈(self, p):
        """표지 부제의 두 이름을 5회차 표지처럼(day05/짓기.py): 이름은 하늘색, 풀이는 흰색, 줄 간격 1.25."""
        from pptx.dml.color import RGBColor
        k = 0
        for sh in p.slides[0].shapes:
            if sh.has_text_frame and self.부제열쇠 in sh.text_frame.text:
                for q in sh.text_frame.paragraphs:
                    q.line_spacing = 1.25
                    for r in q.runs:
                        r.font.color.rgb = RGBColor.from_string('8FCFF8' if r.font.bold else 'FFFFFF')
                        k += 1
        assert k == 4, k

    def 짓기(self):
        if len(sys.argv) != 2: sys.exit(__doc__)
        나갈 = Path(sys.argv[1]).resolve()
        (나갈 / 'figures').mkdir(parents=True, exist_ok=True)
        out, 모양, 단원 = [], {}, []
        for n, (분, 제목, 유형, 앞, (짚, 말, 다음), 근거, 요소) in enumerate(self.장들, 1):
            삽화 = 유형 in self.figs
            b = [f'## SLIDE {n:02d} — {제목}', '### 화면 내용', f'- 유형: {"삽화" if 삽화 else 유형}'] + 앞
            구성 = '기본 배치'
            if 삽화:
                f = self.figs[유형]()
                f.write(나갈 / 'figures')
                모양[f.name] = f.styles
                b.append(f'- 그림: figures/{f.name}')
                요소, 구성 = f.items, re.sub(r'\s+', ' ', self.figs[유형].__doc__ or '위 종이는 물음, 아래는 거쳐 온 일 셋, 파란 칸이 답')
                assert len(요소) <= 17, (n, 제목, len(요소))
            if 요소:
                b += ['- 요소:'] + [f'  {k}. {t}' for k, t in enumerate(요소, 1)]
            노트 = f'[짚을 곳] {짚} / ' + ' / '.join('· ' + t for t in 말) + f' / [다음] {다음}'
            out.append('\n'.join(b + [f'- 노트: {노트}', '### 화면 구성', 구성, '### 제작 기준', 근거, '']))
            if 유형 == '간지' or n == 1 or 유형 == self.닫기:
                단원.append([('여는 장면' if n == 1 else '닫기' if 유형 != '간지' else 앞[0][-2:] + ' ' + 제목.replace(' / ', ' ')), 0])
            단원[-1][1] += 분
        md = 나갈 / f'{self.이름}.md'
        md.write_bytes((f'# {self.이름.replace("_", " ")}\n\n' + '\n'.join(out)).encode('utf-8'))
        걸림 = 새꼴.짓기(md, 나갈 / f'{self.이름}.pptx', 모양, 뒤=self.표지꾸밈)[1]
        print('장', len(out), '· 분', sum(x[0] for x in self.장들), 단원, '· 걸림', len(걸림))
        print('\n'.join(걸림))
        sys.exit(bool(걸림))
