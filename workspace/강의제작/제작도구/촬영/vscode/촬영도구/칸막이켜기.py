"""칸막이켜기.py — 7-2 · 7-3을 회사 구글 계정으로 찍는 동안(사용자 2026-12-25 「내 회사계정 … 그걸로」), 녹화 터미널의 에이전트에게 연습 메일 · 연습 일정 · 실습 노션 페이지만 보이게 한다.

하는 일은 실제 계정 시험(2026-12-24)과 같다 — `실습시작/reference/session7_guard.py`를 녹화용 홈(<sk 폴더 옆>/haneul)의 `칸막이/`에 두고, `segs/personal7.mjs`가 녹화 터미널의 환경에 그 자리를 얹는다.
회사 계정은 구글이 메일 내용을 빼고 주므로(omittedContent) 메일 읽기 셋만 실습 폴더의 연습 메일 원본이 답한다. 지메일 화면에 보이는 메일과 글자까지 같다. 초안 · 일정 · 드라이브 · 노션은 실물이다.
Codex는 실습 명령을 돌리지 않고 코드를 읽기만 하므로(2026-12-24 대화 서른 남짓) 터미널에만 끼운다.

  <py> 칸막이켜기.py 켜기     br-reset 앞. 칸막이를 두고, 학생 파이썬에 정말 끼는지 본다(메일 원본은 아직 없다)
  <py> 칸막이켜기.py 메일     `python run.py setup`이 끝난 바로 뒤, 7-3을 다 찍을 때까지 켜 둔다(백그라운드). 온 때를 setup과 같은 날 · 같은 시각으로 적으므로 그 앞에 켜면 안 된다
  <py> 칸막이켜기.py 보기     막은 것과 메일 원본이 살아 있는지 본다 — br-05a 앞에 한 번
  <py> 칸막이켜기.py 끄기     s7-end 앞. 메일 원본을 멈추고 guard.json을 지운다(기록 칸막이.log는 둔다)
"""
import json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'workspace').is_dir() and (p / '작업').is_dir())
REF = ROOT / 'workspace/강의제작/제작도구/실습시작/reference'
sys.path[:0] = [str(REF), str(REF.parent)]
import session7_guard as G      # noqa: E402

LAB, HOME = Path('D:/HYD-Practice/brp-619297af/office-agent-lab'), Path('D:/HYD-Practice/skp-3756c37a/haneul')      # segs/lab-common.mjs LABS br · sk와 같다
AT = HOME / '칸막이'; CONF, STOP = AT / 'guard.json', AT / '멈춤'


def 환경(mailbox=''):
    return G.env(AT, HOME, mailbox=mailbox)


def 물음(주소, 도구, 값):
    몸 = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': 도구, 'arguments': 값}}).encode('utf-8')
    with urllib.request.urlopen(urllib.request.Request(주소, data=몸, headers={'Content-Type': 'application/json'}, method='POST'), timeout=10) as r:
        return json.loads(r.read().decode('utf-8'))['result']


def 끼나():
    파이썬 = shutil.which('python') or sys.exit('학생 파이썬(python)이 PATH에 없음 (칸막이켜기.py)')
    r = subprocess.run([파이썬, '-c', 'import builtins; print(getattr(builtins, "HYD_GUARD", False))'], capture_output=True, env={**os.environ, 'PYTHONPATH': str(AT / 'site'), 'TRIAL_GUARD': str(CONF)})
    답 = r.stdout.decode('utf-8', 'replace').strip()
    if 답 != 'True': sys.exit(f'칸막이가 끼지 않음 — 답 「{답}」 {r.stderr.decode("utf-8", "replace")[-300:]} (칸막이켜기.py)')
    print('칸막이가 끼었음 —', 파이썬)


def main(일):
    if not LAB.is_dir(): sys.exit(f'{LAB} 없음 — lab-common.mjs LABS br과 맞춘다 (칸막이켜기.py)')
    if 일 == '켜기':
        AT.mkdir(parents=True, exist_ok=True); STOP.unlink(missing_ok=True); 환경(); 끼나()
        print('둔 곳', AT, '· 메일 원본은 setup이 끝난 뒤 「메일」로 켠다')
    elif 일 == '메일':
        기억 = HOME / '.hyd-course/practice.json'
        있음 = json.loads(기억.read_text(encoding='utf-8')) if 기억.is_file() else {}
        if 있음.get('날짜') != time.strftime('%Y-%m-%d') or len(있음.get('메일', [])) != 5: sys.exit(f'오늘 넣은 연습 메일 다섯 통이 아직 없음({기억.name}: 날짜 {있음.get("날짜")} · 메일 {len(있음.get("메일", []))}통) — python run.py setup이 끝난 뒤 켠다 (칸막이켜기.py)')
        web, 주소 = G.mailbox(LAB); STOP.unlink(missing_ok=True); 환경(주소); 끼나()
        print('메일 원본을 켬', 주소, flush=True)
        try:
            while not STOP.exists(): time.sleep(1)
        finally:
            web.shutdown(); 환경(); STOP.unlink(missing_ok=True); print('메일 원본을 끔', flush=True)
    elif 일 == '보기':
        if not CONF.is_file(): sys.exit('칸막이가 없음 — 「켜기」부터 (칸막이켜기.py)')
        끼나(); 주소 = json.loads(CONF.read_text(encoding='utf-8'))['mailbox']
        if 주소: print('메일 원본', 주소, '· 답한 글자', len(물음(주소, 'search_threads', {'query': ''})['content'][0]['text']))
        else: print('메일 원본은 꺼져 있음')
        log = AT / '칸막이.log'; print(log.read_text(encoding='utf-8')[-1500:] if log.is_file() else '기록 없음')
    elif 일 == '끄기':
        if CONF.is_file() and json.loads(CONF.read_text(encoding='utf-8'))['mailbox']:
            STOP.write_text('', encoding='utf-8')
            for _ in range(10):
                time.sleep(1)
                if not STOP.exists(): break
            else: sys.exit('메일 원본이 10초 안에 꺼지지 않음 — 그 프로세스가 이미 죽었으면 guard.json을 손으로 지운다 (칸막이켜기.py)')
        CONF.unlink(missing_ok=True); print('거둠 —', AT)
    else: sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) == 2 else '')
