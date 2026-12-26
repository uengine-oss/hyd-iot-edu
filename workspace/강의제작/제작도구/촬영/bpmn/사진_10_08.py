"""통합_10_08_바뀐규칙넣기.mjs의 4절이 쓰는 창 사진을 찍는다. 쓰는 법(저장소 루트): PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/촬영/bpmn/사진_10_08.py [폴더 | 나란히]
- 폴더: 폴더_숫자 = 고친 그림을 받은 바로 뒤(예비품구매 (1)), 폴더_2 = 「예비품구매 2」로 이름을 바꾼 뒤. 10_06에서 받은 앞부분 파일도 함께 있다
- 나란히: 나란히_앞 · 나란히_뒤 = 왼쪽 토큰 페이지, 오른쪽 다운로드 폴더. 파일을 끌어다 놓기 앞 · 뒤
4절 준비가 받는 받은파일/예비품구매_2.bpmn이 있어야 한다(3절까지 리허설한 뒤 4절을 한 번 돌리면 받는다). 그림을 다시 그렸으면 다시 찍는다. 사진 속 자리는 사진 옆 자리.json에 적는다(프레임 px)."""
import json, subprocess, sys
from pathlib import Path
여기 = Path(__file__).resolve().parent; sys.path.insert(0, str(여기 / '촬영도구'))
from 창찍기 import 크롬, 바탕, 붙이기, 저장, 알림지우기
from 폴더사진 import 폴더창
일터 = 여기.parents[4] / '작업/촬영/bpmn'; 둘 = 일터 / '사진/통합_10_08'; 받은 = 일터 / '받은파일'; 자리길 = 둘 / '자리.json'; 고른 = set(sys.argv[1:]); 할 = lambda n: not 고른 or n in 고른
토큰 = 'bpmn-io.github.io/bpmn-js-token-simulation/modeler.html'; 고친, 구매 = 받은 / '예비품구매_2.bpmn', 받은 / '예비품구매.bpmn'; 자리 = json.loads(자리길.read_text(encoding='utf-8')) if 자리길.exists() else {}
if not 고친.exists(): raise SystemExit(f'{고친}이 없다 — 3절까지 리허설하고 4절을 한 번 돌려 받는다')
쿨러 = next(f for f in (받은 / '쿨러경보 2.bpmn', 받은 / '쿨러경보_2.bpmn', 받은 / '쿨러경보.bpmn') if f.exists())
줄 = lambda 새이름: sorted([(새이름, 고친, '2026-12-27 15:20'), ('예비품구매 앞부분.bpmn', 받은 / '예비품구매 앞부분.bpmn', '2026-12-27 13:12'), ('예비품구매.bpmn', 구매, '2026-12-27 13:40'), ('정기정비.bpmn', 받은 / '정기정비.bpmn', '2026-12-27 10:52'), ('쿨러경보 2.bpmn', 쿨러, '2026-12-26 16:21')], key=lambda z: z[0])      # 탐색기의 이름 차례: 빈칸이 점보다 앞이라 「예비품구매 (1).bpmn」이 「예비품구매.bpmn」 위에 온다


def 적기(머리, L, x, 폭):
    for i, (f, _, _) in enumerate(L): 자리[f'{머리} {f[:-5]}'] = [x, 408 + 37 * i, 폭, 36]


if 할('폴더'):
    for 이름, 나갈, 머리 in (('예비품구매 (1).bpmn', '폴더_숫자', '숫자'), ('예비품구매 2.bpmn', '폴더_2', '이름바꿈')): 저장(붙이기(바탕(), 폴더창(줄(이름)), 410, 200), 둘 / f'{나갈}.png'); 적기(머리, 줄(이름), 452, 752)
if 할('나란히'):
    창 = 폴더창(줄('예비품구매 2.bpmn'), 폭=840); 적기('나란히', 줄('예비품구매 2.bpmn'), 1108, 750)
    with 크롬(토큰, 폭=1020, 높이=1000, 기다림=7, 포트=9474) as w:
        앞 = 알림지우기(w.찍기()); subprocess.run(['node', str(여기 / '촬영도구/파일놓기.mjs'), '9474', str(고친)], check=True); w.쉼(.6); 뒤 = 알림지우기(w.찍기())
    for im, 이름 in ((앞, '나란히_앞'), (뒤, '나란히_뒤')): 저장(붙이기(붙이기(바탕(), im, 30, 40), 창, 1066, 200), 둘 / f'{이름}.png')
자리길.parent.mkdir(parents=True, exist_ok=True); 자리길.write_text(json.dumps(자리, ensure_ascii=False, indent=1), encoding='utf-8'); print('자리', len(자리))
