"""통합_10_07_온건과늦은건.mjs의 6절이 화면 맨 위에 얹는 브라우저 탭 줄을 찍는다(녹화기는 페이지 안만 찍어, 탭 두 개를 오가는 모습이 없다). 진짜 크롬을 화면 밖에 띄워 포털을 열고 창 맨 위의 탭 줄만 잘라 낸다 — 주소창은 녹화용 주소(18088)가 보여 넣지 않는다.
쓰는 법(저장소 루트, 포털이 켜져 있을 때): PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/촬영/bpmn/사진_10_07.py
    탭_하나         결함 시뮬레이션 하나                     탭_둘_둘째 · 탭_둘_첫째   복제한 바로 뒤(새 탭이 앞) · 원래 보던 탭으로 돌아온 뒤
    탭_건_첫째 · 탭_건_둘째   첫 탭은 처리 건, 둘째 탭은 결함 시뮬레이션. 앞에 온 탭이 첫째 · 둘째
화면을 보기만 하고 아무 단추도 누르지 않는다. 탭마다의 자리는 사진 옆 자리.json에 적는다(프레임 px) — 앞에 온 탭은 도구 줄과 색이 같아, 그 색이 이어진 폭으로 잰다. 다 찍은 뒤 탭 줄 사진과 자리를 눈으로 한 번 맞대 본다."""
import json, os, subprocess, sys
from pathlib import Path
여기 = Path(__file__).resolve().parent; sys.path.insert(0, str(여기 / '촬영도구'))
from 창찍기 import 크롬, 저장
둘 = 여기.parents[4] / '작업/촬영/bpmn/사진/통합_10_07'; 포털 = os.environ.get('HYD_PORTAL', 'http://127.0.0.1:18088/'); 시뮬, 건 = 포털 + '#/scenario', 포털 + '#/instances'; 줄높이 = 52; 포트들 = iter(range(9472, 9480))      # 창마다 다른 포트를 준다 — 막 닫은 창의 포트로 바로 띄우면 크롬이 답하지 않는다
자리 = {}


def 앞탭(im):
    """앞에 온 탭의 [x, y, w, h]: 탭 줄 위쪽(글자 위)에서 도구 줄과 같은 색이 가장 길게 이어진 데."""
    색 = im.getpixel((6, 줄높이 + 6))[:3]; 같 = [max(abs(a - b) for a, b in zip(im.getpixel((x, 14))[:3], 색)) < 4 for x in range(im.width)]; 앞, 가장 = None, (0, 0)
    for x, t in enumerate(같 + [False]):
        if t and 앞 is None: 앞 = x
        if not t and 앞 is not None: 가장 = max(가장, (x - 앞, 앞)); 앞 = None
    if not 100 < 가장[0] < 460: raise SystemExit(f'앞에 온 탭의 폭이 이상하다 {가장} — 크롬의 탭 줄 모양이 바뀌었는지 사진을 본다')
    return [가장[1], 8, 가장[0], 줄높이 - 12]


def 찍기(w, 이름): w.쉼(1); im = w.찍기(); 저장(im.crop((0, 0, im.width, 줄높이)), 둘 / f'탭_{이름}.png'); return 앞탭(im)


for 머리, 첫주소 in (('둘', 시뮬), ('건', 건)):
    포트 = next(포트들)
    with 크롬(첫주소, 기다림=7, 포트=포트) as w:
        if 머리 == '둘': 자리['하나'] = [찍기(w, '하나')]
        subprocess.run(['node', str(여기 / '촬영도구/탭열기.mjs'), str(포트), 시뮬, '뒤에'], check=True); w.쉼(3); 첫 = 찍기(w, 머리 + '_첫째')
    포트 = next(포트들)
    with 크롬(첫주소, 기다림=7, 포트=포트) as w:
        subprocess.run(['node', str(여기 / '촬영도구/탭열기.mjs'), str(포트), 시뮬], check=True); w.쉼(3); 둘째 = 찍기(w, 머리 + '_둘째')
    if 둘째[0] <= 첫[0]: raise SystemExit(f'둘째 탭이 첫 탭보다 왼쪽에 있다 {첫} {둘째}')
    자리[머리 + '_첫째'] = 자리[머리 + '_둘째'] = [첫, 둘째]
(둘 / '자리.json').write_text(json.dumps(자리, ensure_ascii=False, indent=1), encoding='utf-8'); print(자리)
