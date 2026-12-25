"""통합_09_04_휴학신청그리기.mjs가 쓰는 창 사진 아홉 장을 찍는다. 쓰는 법(저장소 루트): PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/촬영/bpmn/사진_09_04.py [사진 이름 …]
휴학신청.bpmn은 녹화가 4절에서 받은 파일(작업/촬영/bpmn/받은파일/)을 쓴다 — 없으면 길뚫기 때 그린 같은 그림을 쓴다. 사진 속 자리(편 파일 맨 아래 값)는 여기 놓은 자리와 함께 바꾼다."""
import subprocess, sys
from pathlib import Path
여기 = Path(__file__).resolve().parent; sys.path.insert(0, str(여기 / '촬영도구'))
from 창찍기 import 크롬, 바탕, 붙이기, 저장
from 폴더사진 import 폴더창
뿌리 = 여기.parents[4]; 둘 = 뿌리 / '작업/촬영/bpmn/사진/통합_09_04'; 받은 = 뿌리 / '작업/촬영/bpmn/받은파일/휴학신청.bpmn'
그림 = 받은 if 받은.exists() else 뿌리 / '작업/2026-12-15_9-11회차-재구성준비/실습대본/길뚫기/화면/09/휴학신청.bpmn'
토큰 = 'bpmn-io.github.io/bpmn-js-token-simulation/modeler.html'; 때 = '2026-12-26 10:14'; 고른 = set(sys.argv[1:]); 할 = lambda *n: not 고른 or 고른 & set(n)


def 주소만(새탭, 온):      # 새 탭 화면의 주소창에 그 주소가 적힌 모습(엔터를 치기 바로 앞)
    im = 새탭.copy(); im.paste(온.crop((152, 56, 1640, 102)), (152, 56)); return im


if 할('크롬_새탭', '크롬_주소', '크롬_첫화면'):
    with 크롬('chrome://newtab') as w: 새탭 = w.찍기()
    with 크롬('demo.bpmn.io', 기다림=6) as w: 첫 = w.찍기()
    첫.paste(새탭.crop((1740, 52, 1920, 106)), (1740, 52))      # 오른쪽 끝 「조치 필요」 알림은 학생 화면에 없다
    저장(새탭, 둘 / '크롬_새탭.png'); 저장(주소만(새탭, 첫), 둘 / '크롬_주소.png'); 저장(첫, 둘 / '크롬_첫화면.png')
if 할('크롬_토큰주소', '크롬_토큰화면'):
    with 크롬('chrome://newtab') as w: 새탭 = w.찍기()
    with 크롬(토큰, 기다림=7) as w: 온 = w.찍기()
    온.paste(새탭.crop((1740, 52, 1920, 106)), (1740, 52)); 저장(주소만(새탭, 온), 둘 / '크롬_토큰주소.png'); 저장(온, 둘 / '크롬_토큰화면.png')
if 할('폴더_diagram', '폴더_휴학신청'):
    for 이름, 나갈 in (('diagram.bpmn', '폴더_diagram'), ('휴학신청.bpmn', '폴더_휴학신청')): 저장(붙이기(바탕(), 폴더창([(이름, 그림, 때)]), 410, 200), 둘 / f'{나갈}.png')
if 할('나란히_앞', '나란히_뒤'):
    창 = 폴더창([('휴학신청.bpmn', 그림, 때)], 폭=840)
    with 크롬(토큰, 폭=1020, 높이=1000, 기다림=7, 포트=9445) as w:
        앞 = w.찍기(); subprocess.run(['node', str(여기 / '촬영도구/파일놓기.mjs'), '9445', str(그림)], check=True); w.쉼(.6); 뒤 = w.찍기()
    for im, 이름 in ((앞, '나란히_앞'), (뒤, '나란히_뒤')): 저장(붙이기(붙이기(바탕(), im, 30, 40), 창, 1066, 200), 둘 / f'{이름}.png')
