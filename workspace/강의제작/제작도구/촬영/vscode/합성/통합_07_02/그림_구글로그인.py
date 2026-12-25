"""7-2의 구글 로그인 화면을 1920×1080 그림으로 그린다 — 사진엮기.py의 재료(사진 폴더 작업/촬영/vscode/사진/통합_07_02/).
왜 그림인가: 녹화는 회사 구글 계정으로 하는데(사용자 2026-12-25), 회사 계정에는 「Google에서 인증하지 않은 앱」 경고와 줄마다 고르는 칸이 뜨지 않는다. 학생은 개인 지메일로 로그인해 이 화면들을 보니, 학생 화면대로 그려 보인다.
글자의 근거: 경고 화면은 2026-12-11 개인 지메일로 잰 글, 권한 줄은 2026-12-24 실제 동의 화면, 고르는 칸 · 「모두 선택」 · 「계속」은 구글 문서(세분화된 권한)의 그림이다.
이메일 · 이름 · 구글 로고는 넣지 않고, 오른쪽 위에 그림이라고 적는다.

쓰는 법(저장소 루트): <py> workspace/강의제작/제작도구/촬영/vscode/합성/통합_07_02/그림_구글로그인.py
내는 것: g1_계정 · g2_경고 · g3_고급 · g4_세줄 · g5_세줄고름 · g6_네줄 · g7_네줄고름(.png). 누를 자리는 아래 자리 표(사진 px) — 장면 json의 move에 쓴다."""
import shutil, subprocess, sys, tempfile, time
from pathlib import Path
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'workspace').is_dir() and (p / '작업').is_dir())
OUT = ROOT / '작업/촬영/vscode/사진/통합_07_02'
자리 = {'내 계정': (1180, 262), '고급': (506, 668), '앱으로 이동': (760, 806), '모두 선택': (1052, 290), '계속 — 세 줄': (1648, 832), '계속 — 네 줄': (1648, 936)}

메일 = '<svg viewBox="0 0 48 48"><rect x="5" y="10" width="38" height="28" rx="4" fill="#fff" stroke="#c5221f" stroke-width="3.5"/><path d="M7 13l17 14 17-14" fill="none" stroke="#c5221f" stroke-width="3.5"/></svg>'
달력 = '<svg viewBox="0 0 48 48"><rect x="7" y="9" width="34" height="32" rx="4" fill="#fff" stroke="#1a56b0" stroke-width="3.5"/><path d="M7 18h34M16 5v8M32 5v8" stroke="#1a56b0" stroke-width="3.5"/></svg>'
폴더 = '<svg viewBox="0 0 48 48"><path d="M5 13a3 3 0 013-3h11l5 5h16a3 3 0 013 3v17a3 3 0 01-3 3H8a3 3 0 01-3-3z" fill="#fff" stroke="#1e7d4a" stroke-width="3.5"/></svg>'
세줄 = [(달력, '보조 Google Calendar 생성 및 해당 캘린더의<br>일정 조회, 생성, 변경 및 삭제'), (메일, '이메일 라벨 확인 및 수정'), (메일, 'Gmail 편지함에 이메일 추가')]
네줄 = [(메일, '이메일 메시지 및 설정 보기'), (메일, '새 이메일 초안 작성'), (폴더, '앱에서 사용하는 특정 Google Drive 파일에 한해<br>확인, 수정, 생성, 삭제'), (달력, '모든 캘린더의 일정 보기')]

CSS = '''*{box-sizing:border-box} body{margin:0;width:1920px;font-family:"Noto Sans KR","Malgun Gothic",sans-serif;color:#1f1f1f;-webkit-font-smoothing:antialiased}
.s{position:relative;width:1920px;height:1080px;background:#fff;overflow:hidden} .s>*{position:absolute}
.bar{left:0;top:0;width:1920px;height:84px;border-bottom:2px solid #dadce0;padding:22px 64px;font-size:27px;color:#3c4043}
.tag{right:56px;top:19px;padding:7px 22px 8px;border-radius:24px;background:#eef1f6;color:#475467;font-size:23px}
h1{margin:0;font-weight:500;font-size:58px;line-height:1.32;letter-spacing:-.5px;left:64px;top:176px;width:800px} b{font-weight:500;color:#0b57d0}
.sub{left:64px;font-size:31px;color:#3c4043} .r{left:1000px;width:856px}
.who{height:122px;border-bottom:2px solid #dadce0} .who i{position:absolute;left:8px;top:28px;width:64px;height:64px;border-radius:50%;background:#d5dfef;color:#33507a;font:500 30px/64px "Noto Sans KR","Malgun Gothic";text-align:center}
.who p{position:absolute;margin:0;left:100px;top:22px;font-size:31px;font-weight:500} .who span{position:absolute;left:100px;top:66px;font-size:26px;color:#5f6368}
.warn{left:480px;top:150px;width:92px;height:84px} .t{left:480px;top:262px;font-size:54px;font-weight:500} .p{left:480px;top:360px;width:980px;font-size:31px;line-height:1.62;color:#3c4043}
.btn{height:72px;border-radius:36px;font-size:29px;font-weight:500;line-height:70px;text-align:center} .fill{background:#0b57d0;color:#fff} .line{border:2px solid #747775;color:#0b57d0}
.link{font-size:31px;font-weight:500;color:#0b57d0} .all{top:244px;height:92px;border-radius:46px;background:#edf2fa;font-size:30px;line-height:90px;padding-left:92px}
.box{width:36px;height:36px;border:4px solid #444746;border-radius:5px;background:#fff} .on{background:#0b57d0;border-color:#0b57d0} .on:after{content:"";position:absolute;left:8px;top:0;width:9px;height:18px;border:solid #fff;border-width:0 5px 5px 0;transform:rotate(42deg)}
.row{border-bottom:2px solid #e3e5e8} .row svg{position:absolute;left:8px;width:46px;height:46px} .row p{position:absolute;margin:0;left:88px;font-size:29px;line-height:1.42}'''


def 틀(태그, 안): return f'<div class="s"><div class="bar">Google 계정으로 로그인</div><div class="tag">{태그}</div>{안}</div>'


def 고르기(줄, 켬):
    안 = '<h1>HYD 수업 실습에서<br>Google 계정에 대한<br>액세스를 요청합니다.</h1><div class="sub" style="top:440px">내 지메일 주소</div>'
    안 += '<div class="r" style="top:160px;font-size:32px;font-weight:500"><b>HYD 수업 실습</b>에서 액세스할 수 있는 항목을 선택하세요.</div>'
    안 += f'<div class="r all">모두 선택</div><div class="box{" on" if 켬 else ""}" style="left:1034px;top:272px"></div>'
    y = 356
    for 그림, 글 in 줄:
        두줄 = '<br>' in 글; h = 128 if 두줄 else 104
        안 += f'<div class="r row" style="top:{y}px;height:{h}px">{그림.replace("<svg", f"""<svg style="top:{h // 2 - 23}px" """)}<p style="top:{h // 2 - (42 if 두줄 else 21)}px">{글}</p></div><div class="box{" on" if 켬 else ""}" style="left:1804px;top:{y + h // 2 - 18}px"></div>'
        y += h
    y += 140
    return 안 + f'<div class="btn line" style="left:1000px;top:{y - 36}px;width:416px">취소</div><div class="btn line" style="left:1440px;top:{y - 36}px;width:416px">계속</div>', y


def 화면들():
    개인 = '그림 · 개인 지메일로 로그인할 때 나오는 화면'
    계정 = '<h1>계정을 선택하세요</h1><div class="sub" style="top:286px"><b>HYD 수업 실습</b>(으)로 이동</div>'
    for i, (글자, 이름, 밑) in enumerate((('나', '내 개인 계정', '…@gmail.com'), ('학', '학교나 회사에서 받은 계정', '학교 · 회사 주소'), ('+', '다른 계정 사용', ''))):
        계정 += f'<div class="r who" style="top:{200 + 122 * i}px"><i>{글자}</i><p{"" if 밑 else " style=top:38px"}>{이름}</p><span>{밑}</span></div>'
    경고 = ('<svg class="warn" viewBox="0 0 92 84"><path d="M46 7L86 78H6z" fill="none" stroke="#c5221f" stroke-width="8" stroke-linejoin="round"/><path d="M46 32v22M46 62v7" stroke="#c5221f" stroke-width="8"/></svg>'
           '<div class="t">Google에서 인증하지 않은 앱</div><div class="p">앱에서 Google 계정의 일부 민감한 정보에 대한 액세스를 요청합니다.<br>개발자(앱을 만든 사람의 이메일)의 앱이 Google에서 인증을 받기 전에는<br>앱을 사용하지 마세요.</div>'
           '<div class="link" style="left:480px;top:646px">고급</div><div class="btn fill" style="left:1060px;top:632px;width:400px">안전한 환경으로 돌아가기</div>')
    펼침 = 경고 + '<div style="left:480px;top:736px;width:980px;border-top:2px solid #dadce0"></div><div class="link" style="left:480px;top:782px;text-decoration:underline;text-underline-offset:7px">HYD 수업 실습(안전하지 않음) 앱으로 이동</div>'
    셋, y3 = 고르기(세줄, False); 넷, y4 = 고르기(네줄, False)
    for 이름, y in (('계속 — 세 줄', y3), ('계속 — 네 줄', y4)):
        if 자리[이름][1] != y: sys.exit(f'자리 표가 그림과 다름: {이름} 표 {자리[이름][1]} · 그림 {y} (그림_구글로그인.py)')
    return [('g1_계정', 계정), ('g2_경고', 경고), ('g3_고급', 펼침), ('g4_세줄', 셋), ('g5_세줄고름', 고르기(세줄, True)[0]), ('g6_네줄', 넷), ('g7_네줄고름', 고르기(네줄, True)[0])], 개인


def main():
    크롬 = next((p for p in (r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe') if Path(p).exists()), None) or sys.exit('크롬도 엣지도 없음 (그림_구글로그인.py)')
    판, 태그 = 화면들(); OUT.mkdir(parents=True, exist_ok=True); 임시 = Path(tempfile.mkdtemp(prefix='gfig_'))
    try:
        (임시 / 'a.html').write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body>' + ''.join(틀(태그, 안) for _, 안 in 판), encoding='utf-8')
        긴, t = 임시 / 'a.png', time.time()      # 한 번만 띄워 일곱 장을 길게 찍고 자른다
        p = subprocess.Popen([크롬, '--headless=new', '--disable-gpu', '--no-first-run', '--hide-scrollbars', '--force-device-scale-factor=1', f'--user-data-dir={임시 / "prof"}', f'--window-size=1920,{1080 * len(판)}', f'--screenshot={긴}', (임시 / 'a.html').as_uri()],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        while time.time() - t < 50 and not (긴.exists() and 긴.stat().st_size and p.poll() is not None): time.sleep(.3)
        if p.poll() is None: subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not 긴.exists(): sys.exit('그림을 찍지 못함 — 크롬이 50초 안에 끝나지 않음 (그림_구글로그인.py)')
        im = Image.open(긴).convert('RGB')
        if im.size != (1920, 1080 * len(판)): sys.exit(f'그림 크기가 다름: {im.size} (그림_구글로그인.py)')
        for i, (이름, _) in enumerate(판): im.crop((0, 1080 * i, 1920, 1080 * (i + 1))).save(OUT / f'{이름}.png')
        print(f'{len(판)}장 → {OUT} · {time.time() - t:.1f}초')
    finally:
        shutil.rmtree(임시, ignore_errors=True)


if __name__ == '__main__':
    main()
