"""통합 7-5의 창 사진 — 파워포인트 · 윈도우 탐색기. 웹 VS Code로 찍지 못하는 자리(단계표 「사진」 줄)다.
사용(저장소 루트): PYTHONUTF8=1 <py> workspace/강의제작/제작도구/촬영/vscode/합성/통합_07_05/창사진_07_05.py [장면 …]     안 주면 모두
녹화(r7_05-*)를 마친 실습 폴더의 파일을 연다. 도구는 촬영도구/창사진.py(머리말). Codex 설정 화면(g*)은 녹화 브라우저에서, 노션 허락 화면(g11)은 앱 안 브라우저에서 찍었다(웹사진.py). config.toml을 연 석 장(g5 ~ g7)은 편집기 위 길에 보이는 이 PC의 폴더 이름을 바탕색으로 덮었다."""
import shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '촬영도구'))
from 창사진 import *
L = Path('D:/HYD-Practice/skp-3756c37a/document-skill-lab'); 본보기 = L / 'make-document/samples'
주간, 주간2 = L / '주간 보고.pptx', L / '주간 보고 (2).pptx'
벼락, 벼락2 = L / '벼락치기를 하면 왜 금방 잊어버리는지.pptx', L / '벼락치기를 하면 왜 금방 잊어버리는지 (2).pptx'
동백, 운수 = L / '동백꽃 독후감.pptx', L / '운수 좋은 날 독후감 발표.pptx'


def 짝(s, 머리, 왼쪽, 오른쪽, 장들):
    with 나란히(왼쪽, 오른쪽) as w:
        for i, (a, b) in enumerate(장들, 1):
            w.장(a, b); s.찍기(f'{머리}{i}_나란히', w)


def 색(s):                                              # my0204
    짝(s, 'a', 주간, 주간2, ((1, 1), (2, 2), (4, 4)))


def 커피(s):                                            # my0301
    with 파워포인트(L / 'data/sample_deck.pptx') as w:
        for n in range(1, 6):
            w.장(n); s.찍기(f'b{n}_본보기', w)


def 넣기(s):                                            # my0302 — 복사할 파일 → 비어 있는 samples → 붙여 넣은 뒤
    with 탐색기(L / 'data', 'sample_deck.pptx') as e:
        s.찍기('c1_복사', e)
    assert not (본보기 / 'sample_deck.pptx').exists()
    with 탐색기(본보기) as e:
        s.찍기('c2_samples', e)
    shutil.copyfile(L / 'data/sample_deck.pptx', 본보기 / 'sample_deck.pptx')
    try:
        with 탐색기(본보기, 'sample_deck.pptx') as e:
            s.찍기('c3_붙임', e)
    finally:
        (본보기 / 'sample_deck.pptx').unlink()


def 가는길(s):                                          # my0302 — 복사한 뒤 한 칸 위로(data가 골라진 채) → make-document → samples. 이 장면보다 뒤에 생긴 파일은 찍는 동안만 옆 폴더로 옮긴다
    뒤 = [f for f in L.iterdir() if f.is_file() and f.stat().st_mtime > 주간2.stat().st_mtime]; 옆 = L.parent / '_사진동안'
    assert not (본보기 / 'sample_deck.pptx').exists() and not 옆.exists()
    옆.mkdir()
    try:
        for f in 뒤:
            f.rename(옆 / f.name)
        with 탐색기(L, 'data') as e:
            s.찍기('c4_실습폴더', e)
    finally:
        for f in list(옆.iterdir()):
            f.rename(L / f.name)
        옆.rmdir()
    with 탐색기(L / 'make-document') as e:
        s.찍기('c5_스킬폴더', e)


def 제목(s):                                            # my0303
    짝(s, 'd', 벼락, 벼락2, ((2, 2), (3, 3), (4, 4), (7, 7)))


def 독후감(s):                                          # my0405
    with 파워포인트(동백) as w:
        w.노트칸(100)
        for i, n in enumerate((1, 2, 3, 5)):                # e0 표지(책 소개가 한 줄로 든 장) · e1 줄거리 · e2 장면 · e3 물어볼 것
            w.장(n); s.찍기(f'e{i}_동백꽃', w)


def 두책(s):                                            # my0406 · my0407
    짝(s, 'f', 동백, 운수, ((2, 3), (5, 6), (1, 1), (1, 2)))   # f4 = 책 소개가 표지에 든 자료와 따로 한 장인 자료


def 노션(s):                                            # my0514 — 노션의 내 글로 만든 자료
    # 2026-12-25 밤에 찍은 판은 제목 줄 뒤에 「(사용 허가되지 않은 제품)」이 붙어, 찍은 뒤 [971, 5, 1153, 35]를 그 줄의 바탕색으로 덮었다(이 PC의 오피스 인증이 풀린 때)
    with 파워포인트(L / '스킬 3분 발표.pptx') as w:
        for n in range(1, 6):
            w.장(n); s.찍기(f'h{n}_스킬', w)


def 압축(s):                                            # my0601 — 고른 폴더 → 압축한 뒤(찍고 나면 지운다)
    zip_ = L / 'make-document.zip'
    assert not zip_.exists()
    with 탐색기(L, 'make-document') as e:
        s.찍기('z1_폴더', e)
    shutil.make_archive(str(L / 'make-document'), 'zip', L, 'make-document')
    try:
        with 탐색기(L, 'make-document.zip') as e:
            s.찍기('z2_압축됨', e)
    finally:
        zip_.unlink()


def 편집기(s):                                          # 사진 장면이 시작하는 웹 VS Code 화면(화살표 없이)
    for 이름, 앞, 뒤 in (('v1_색', '05d', '06a'), ('v2_본보기', '06a', '06b'), ('v3_제목', '06c', '06d'), ('v4_독후감', '07d', '07e'), ('v5_두책', '07f', '07g')):
        s.녹화화면(이름, 'r7_05-my-' + 앞, 'r7_05-my-' + 뒤, 앞바탕=앞 == '06c')      # 06c와 06d 사이에 본보기 파일을 지웠다
    s.빈바탕화면('v6_노트자료', 'r7_05-my-08a')


장면 = {'색': 색, '커피': 커피, '넣기': 넣기, '가는길': 가는길, '제목': 제목, '독후감': 독후감, '두책': 두책, '노션': 노션, '압축': 압축, '편집기': 편집기}

if __name__ == '__main__':
    with 사진(Path(__file__).resolve().parents[7] / '작업/촬영/vscode/사진/통합_07_05') as s:
        for n in sys.argv[1:] or 장면:
            장면[n](s)
