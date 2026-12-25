"""통합 7-4의 창 사진 — 워드 · 파워포인트 · 한글 · 엑셀 · 윈도우 탐색기. 웹 VS Code로 찍지 못하는 자리(단계표 「사진」 줄)다.
사용(저장소 루트): PYTHONUTF8=1 <py> workspace/강의제작/제작도구/촬영/vscode/합성/통합_07_04/창사진_07_04.py [장면 …]     장면 = 보고서 발표 나란히 양식 결재 엑셀(안 주면 모두)
녹화(r7_04-*)를 마친 실습 폴더의 파일을 연다. 도구는 촬영도구/창사진.py(머리말). 7-5를 찍고 나면 폴더에 파일이 더 생기니, 탐색기 사진은 7-4를 찍은 바로 뒤에 찍는다."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '촬영도구'))
from 창사진 import *
L = Path('D:/HYD-Practice/skp-3756c37a/document-skill-lab')
주간, 벼락, 결재, 실적 = L / '주간 보고.pptx', L / '벼락치기를 하면 왜 금방 잊어버리는지.pptx', L / '주간 보고 결재.hwpx', L / '이번 주 지난주 실적.xlsx'


def 보고서(s):                                          # sk0401
    with 탐색기(L / 'data', 'weekly_report.docx') as e:
        s.찍기('a1_탐색기', e)
    with 워드(L / 'data/weekly_report.docx') as w:
        print('  합계', w.자리('합계 2,060', False), '· 3호기', w.자리('3호기 압력', False)); s.찍기('a2_워드', w)


def 발표(s):                                            # sk0403
    with 탐색기(L, 주간.name) as e:
        s.찍기('b1_탐색기', e)
    with 파워포인트(주간) as w:
        for n, 이름 in ((1, 'b2_표지'), (2, 'b3_실적'), (4, 'b4_3호기')):
            w.장(n); s.찍기(이름, w)
        w.노트칸(62); s.찍기('b5_노트', w)


def 두개(s):                                            # sk0405
    with 나란히(주간, 벼락) as w:
        for i, (a, b) in enumerate(((1, 1), (2, 4), (4, 3)), 1):
            w.장(a, b); s.찍기(f'c{i}_나란히', w)


def 양식(s):                                            # sk0501
    with 한글(L / 'data/approval_form.hwpx') as w:
        s.찍기('d1_양식위', w); w.굴리기(s, -8); s.찍기('d2_양식아래', w)


def 채움(s):                                            # sk0503
    with 한글(결재) as w:
        s.찍기('e1_결재위', w); w.굴리기(s, -8); s.찍기('e2_결재아래', w)


def 엑셀장면(s):                                        # sk0505
    with 엑셀(실적) as w:
        b = w.doc; 앞, 주 = b.Sheets(1), b.Sheets('이번 주')
        for x in (주, 앞):                               # 학생이 처음 열었을 때의 모습 — 시트마다 맨 위 왼쪽 칸
            x.Activate(); x.Range('A1').Select(); w.app.ActiveWindow.Zoom = 130
        s.찍기('f1_비교', w)
        주.Activate(); s.찍기('f2_이번주', w)
        주.Range('C11').Select(); print('  합계 칸', 주.Range('C11').Formula, 주.Range('C11').Text); s.찍기('f3_합계칸', w)
        주.Range('C6').Select(); s.찍기('f4_첫칸', w)
        주.Range('C6').Value = 500; 주.Range('C7').Select(); print('  바꾼 뒤', 주.Range('C11').Text, 주.Range('C12').Text); s.찍기('f5_500', w)
        앞.Activate(); print('  비교', 앞.Range('D6').Text, 앞.Range('F6').Text); s.찍기('f6_비교바뀜', w)
        주.Activate(); 주.Range('C6').Value = 412; 주.Range('C6').Select(); s.찍기('f7_되돌림', w)      # Ctrl+Z는 바꾼 칸으로 돌아가 그 칸을 고른다


def 편집기(s):                                          # 사진 장면이 시작하고 돌아오는 웹 VS Code 화면(화살표 없이)
    for 이름, 앞, 뒤 in (('v0_첫화면', '00', '01a'), ('v1_보고서', '03a', '03b'), ('v2_발표', '03c', '03d'), ('v3_링크', '03d', '04a'), ('v4_결재', '04b', '04c'), ('v5_엑셀', '04c', '04d')):
        s.녹화화면(이름, 'r7_04-sk-' + 앞, 'r7_04-sk-' + 뒤)


장면 = {'보고서': 보고서, '발표': 발표, '나란히': 두개, '양식': 양식, '결재': 채움, '엑셀': 엑셀장면, '편집기': 편집기}

if __name__ == '__main__':
    with 사진(Path(__file__).resolve().parents[7] / '작업/촬영/vscode/사진/통합_07_04') as s:
        for n in sys.argv[1:] or 장면:
            장면[n](s)
