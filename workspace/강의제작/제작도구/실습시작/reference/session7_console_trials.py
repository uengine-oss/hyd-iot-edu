"""7회차 퀴즈 랩 — 진짜 콘솔(Windows ConPTY)에 사람처럼 글쇠를 넣어 보는 시험. 시험 ①(session7_trials)은 답을 파이프로 넣어, 기다리는 동안 친 글쇠가 어디로 가는지 보지 못한다.

보는 것:
  1. 채점을 기다리며 Enter를 한 번 더 눌러도 채점 글을 지나치지 않고(다 읽고 누르기를 기다린다), 마지막 문제 뒤에도 대화가 끝나지 않아 이어서 물을 수 있다.
  2. 시간이 지난 뒤 Enter를 두 번 눌러도 채점 글을 지나치지 않는다.
  3. 문제를 보고 빈 Enter를 누르면 넘기지 않고 답을 다시 받는다.
  4. LLM이 답하는 중에 Ctrl+C를 누르면 파이썬 오류 없이 끝나고, 앞에서 주고받은 말은 실행 기록과 결과 화면에 남는다.
돈 · 계정 · 노션이 들지 않는다(느린 가짜 LLM, 노션 서버는 이번 실행에서 빼고 돈다).

쓰는 법(저장소 루트에서, PYTHONUTF8=1): <py> 이 파일 --built <지은 폴더> --out <새 폴더>
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import ctypes as C
from ctypes import wintypes as W
import json
import os
import re
import subprocess
import sys
import threading
import time
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_session7_projects as B      # noqa: E402
from session6_skill_trials import Checks  # noqa: E402

THINK = 2.5          # 가짜 LLM이 한 번 답하는 데 걸리는 초 — 그 사이에 글쇠를 넣는다
LIMIT = 6            # 문제마다의 초(사람에게는 60초)
PAUSE = '다 읽었으면 Enter'      # 채점 글 뒤에서 기다리는 줄(app/utils/quiz_clock.py)
ANSI = re.compile(r'\x1b\][^\x07]*\x07|\x1b\[[0-9;?]*[ -/]*[@-~]')


class Slow(BaseHTTPRequestHandler):
    """문제 셋을 ask_quiz로 내고 받은 답을 그대로 되읊는 느린 LLM. 다른 말에는 한 줄로 답한다."""
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        turn = body['messages'][max(i for i, m in enumerate(body['messages']) if m['role'] == 'user'):]
        got, said = [m['content'] for m in turn if m['role'] == 'tool'], turn[0]['content']
        got = [x.rpartition('\n학생 답: ')[2] for x in got]                # 도구는 문제와 답을 짝지어 돌려준다
        time.sleep(THINK)
        if '복습' in said and len(got) < 3:
            n = len(got) + 1
            values = {'question': f'{n}번 문제', 'feedback': f'받은 답은 「{got[-1]}」' if got else '', 'number': n, 'total': 3, 'seconds': LIMIT}
            message, why = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'c{len(body["messages"])}', 'type': 'function', 'function': {
                'name': 'ask_quiz', 'arguments': json.dumps(values, ensure_ascii=False)}}]}, 'tool_calls'
        else:
            message, why = {'role': 'assistant', 'content': f'받은 답 {got}' if '복습' in said else f'「{said}」의 답입니다.'}, 'stop'
        raw = json.dumps({'id': 'x', 'model': 'coding', 'choices': [{'index': 0, 'message': message, 'finish_reason': why}],
                          'usage': {'prompt_tokens': 1, 'completion_tokens': 1}}, ensure_ascii=False).encode('utf-8')
        try:
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        except OSError:                              # 대화가 먼저 끝났다(Ctrl+C)
            pass


# ───────────── 진짜 콘솔 ─────────────
class Coord(C.Structure):
    _fields_ = [('X', C.c_short), ('Y', C.c_short)]


class Startup(C.Structure):
    _fields_ = [('cb', W.DWORD), ('r1', W.LPWSTR), ('desk', W.LPWSTR), ('title', W.LPWSTR), *((x, W.DWORD) for x in ('x', 'y', 'xs', 'ys', 'xc', 'yc', 'fill', 'flags')),
                ('show', W.WORD), ('cb2', W.WORD), ('r2', C.c_void_p), ('i', W.HANDLE), ('o', W.HANDLE), ('e', W.HANDLE), ('attributes', C.c_void_p)]


class Process(C.Structure):
    _fields_ = [('p', W.HANDLE), ('t', W.HANDLE), ('pid', W.DWORD), ('tid', W.DWORD)]


class Console:
    """의사 콘솔 하나에서 명령을 띄우고, 화면에 나온 글을 모으고, 글쇠를 넣는다."""
    def __init__(self, command, cwd, env):
        k = self.k = C.WinDLL('kernel32', use_last_error=True)
        k.CreatePseudoConsole.argtypes = [Coord, W.HANDLE, W.HANDLE, W.DWORD, C.POINTER(C.c_void_p)]
        k.CreatePseudoConsole.restype = C.c_long
        k.InitializeProcThreadAttributeList.argtypes = [C.c_void_p, W.DWORD, W.DWORD, C.POINTER(C.c_size_t)]
        k.UpdateProcThreadAttribute.argtypes = [C.c_void_p, W.DWORD, C.c_size_t, C.c_void_p, C.c_size_t, C.c_void_p, C.c_void_p]
        k.CreateProcessW.argtypes = [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL, W.DWORD, C.c_void_p, W.LPCWSTR, C.c_void_p, C.POINTER(Process)]
        k.ClosePseudoConsole.argtypes = [C.c_void_p]
        k.SetConsoleCtrlHandler(None, False)         # Git Bash가 띄운 프로그램은 Ctrl+C를 무시하는 상태를 물려준다 — 풀어야 학생 터미널과 같다
        give, self.put, self.out, take = W.HANDLE(), W.HANDLE(), W.HANDLE(), W.HANDLE()
        k.CreatePipe(C.byref(give), C.byref(self.put), None, 0)
        k.CreatePipe(C.byref(self.out), C.byref(take), None, 0)
        self.screen = C.c_void_p()
        if k.CreatePseudoConsole(Coord(160, 60), give, take, 0, C.byref(self.screen)):
            raise SystemExit('의사 콘솔을 만들지 못했습니다(Windows 10 1809 이상에서 돕니다).')
        size = C.c_size_t()
        k.InitializeProcThreadAttributeList(None, 1, 0, C.byref(size))
        self.attributes = C.create_string_buffer(size.value)
        k.InitializeProcThreadAttributeList(self.attributes, 1, 0, C.byref(size))
        k.UpdateProcThreadAttribute(self.attributes, 0, 0x20016, self.screen, C.sizeof(self.screen), None, None)
        start, self.process = Startup(), Process()
        start.cb, start.flags, start.attributes = C.sizeof(Startup), 0x100, C.cast(self.attributes, C.c_void_p).value
        block = C.create_unicode_buffer(''.join(f'{a}={b}\0' for a, b in sorted(env.items(), key=lambda x: x[0].upper())) + '\0')
        if not k.CreateProcessW(None, C.create_unicode_buffer(subprocess.list2cmdline(command)), None, None, False, 0x80000 | 0x400, block, str(cwd), C.byref(start), C.byref(self.process)):
            raise SystemExit(f'명령을 띄우지 못했습니다({C.get_last_error()}).')
        k.CloseHandle(give)
        k.CloseHandle(take)
        self.data = bytearray()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        buffer, n = C.create_string_buffer(4096), W.DWORD()
        while self.k.ReadFile(self.out, buffer, 4096, C.byref(n), None) and n.value:
            self.data.extend(buffer.raw[:n.value])

    @property
    def text(self):
        return ANSI.sub('', self.data.decode('utf-8', 'replace')).replace('\r', '')

    def until(self, word, count=1, seconds=40):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self.text.count(word) >= count:
                time.sleep(0.3)
                return True
            time.sleep(0.05)
        return False

    def keys(self, text):
        raw, n = text.encode('utf-8'), W.DWORD()
        self.k.WriteFile(self.put, raw, len(raw), C.byref(n), None)

    def close(self, seconds=20):
        self.k.WaitForSingleObject(self.process.p, int(seconds * 1000))
        code = W.DWORD()
        self.k.GetExitCodeProcess(self.process.p, C.byref(code))
        if code.value == 259:                        # 아직 돈다
            self.k.TerminateProcess(self.process.p, 9)
        time.sleep(0.3)
        self.k.ClosePseudoConsole(self.screen)
        return code.value


# ───────────── 시험 ─────────────
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--built', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}: 새 폴더를 줍니다.')
    name = B.LABS['quiz']['name']
    with zipfile.ZipFile(a.built / f'{name}.zip') as z:
        z.extractall(out)
    lab = out / name
    for rel, text in B.quiz_reference().items():
        if not rel.startswith(B.SKILLS):
            (lab / rel).write_text(text, encoding='utf-8', newline='\n')
    relay = ThreadingHTTPServer(('127.0.0.1', 0), Slow)
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    (lab / '.env').write_text(f'OPENAI_BASE_URL=http://127.0.0.1:{relay.server_address[1]}/v1\nLLM_API_KEY=sk-console-trial\nLLM_MODEL=coding\n', encoding='utf-8', newline='\n')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')} | {'USERPROFILE': str(out / 'home'), 'HOME': str(out / 'home')}
    command = [sys.executable, 'run.py', 'chat', '--without-server', 'notion', '--no-open']
    trace = lab / 'output/trace/chat--quiz_agent.json'
    c = Checks()

    def keep(console, label, code):
        (out / f'{label}.txt').write_text(console.text + f'\n종료 코드 {code}\n', encoding='utf-8', newline='\n')

    # 1 · 3 — 채점을 기다리며 Enter를 더 누른다
    s = Console(command, lab, env)
    s.until('나 > ')
    s.keys('복습하자\r')
    s.until('1번 문제')
    s.keys('답 하나\r')
    time.sleep(THINK / 2)
    s.keys('\r')
    s.until(PAUSE)
    time.sleep(1.5)
    waiting = '[문제 2/3' not in s.text
    s.keys('\r')
    s.until('[문제 2/3')
    time.sleep(0.5)
    waiting = waiting and '[문제 3/3' not in s.text and s.text.count('빈 줄입니다') == 0
    s.keys('\r')
    again = s.until('빈 줄입니다')
    s.keys('답 둘\r')
    s.until(PAUSE, 2)
    s.keys('\r')
    s.until('[문제 3/3')
    s.keys('답 셋\r')
    time.sleep(THINK / 2)
    s.keys('\r')
    s.until("'답 셋'")
    time.sleep(1.0)
    s.keys('하나 더 물을게\r')
    alive = s.until('「하나 더 물을게」의 답입니다')
    time.sleep(0.5)
    s.keys('\r')
    code = s.close()
    keep(s, '1_한번더누른Enter', code)
    c('채점을 기다리며 Enter를 한 번 더 눌러도 — 채점 글을 지나치지 않고 다 읽고 누르기를 기다림', waiting and "['답 하나', '답 둘', '답 셋']" in s.text, s.text[-1500:])
    c('문제를 보고 빈 Enter를 누르면 — 넘기지 않고 답을 다시 받음', again, s.text[-1500:])
    c('마지막 채점을 기다리며 Enter를 한 번 더 눌러도 — 대화가 끝나지 않아 이어서 물을 수 있음', alive and code == 0, (code, s.text[-900:]))

    # 2 — 시간이 지난 뒤 Enter 두 번
    s = Console(command, lab, env)
    s.until('나 > ')
    s.keys('복습하자\r')
    s.until('1번 문제')
    s.until('시간 초과 — ', seconds=LIMIT + 5)
    s.keys('\r')
    time.sleep(0.3)
    s.keys('\r')
    s.until(PAUSE)
    time.sleep(1.5)
    waiting = '[문제 2/3' not in s.text
    s.keys('\r')
    s.until('[문제 2/3')
    time.sleep(0.5)
    waiting = waiting and '[문제 3/3' not in s.text and '빈 줄입니다' not in s.text
    s.keys('답 둘\r')
    s.until(PAUSE, 2)
    s.keys('\r')
    s.until('[문제 3/3')
    s.keys('답 셋\r')
    s.until("'답 셋'")
    time.sleep(0.5)
    s.keys('\r')
    code = s.close()
    keep(s, '2_시간초과뒤두번', code)
    c('시간이 지난 뒤 Enter를 두 번 눌러도 — 채점 글을 지나치지 않음', waiting and "['시간 초과', '답 둘', '답 셋']" in s.text and code == 0, (code, s.text[-1500:]))

    # 4 — 답을 받는 중에 Ctrl+C
    s = Console(command, lab, env)
    s.until('나 > ')
    s.keys('첫 번째 말\r')
    s.until('「첫 번째 말」의 답입니다')
    s.until('나 > ', 2)
    s.keys('두 번째 말\r')
    time.sleep(THINK / 2)
    s.keys('\x03')
    code = s.close()
    keep(s, '4_답받는중CtrlC', code)
    kept = json.loads(trace.read_text(encoding='utf-8')) if trace.is_file() else {}
    c('답을 받는 중에 Ctrl+C를 누르면 — 파이썬 오류 없이 끝나고 앞말의 기록과 결과 화면이 남음', 'Traceback' not in s.text and 'Ctrl+C로 멈췄습니다' in s.text
      and [t['said'] for t in kept.get('turns', [])] == ['첫 번째 말'] and '첫 번째 말' in (lab / 'output/result.html').read_text(encoding='utf-8'), (code, s.text[-1500:]))
    relay.shutdown()
    (lab / '.env').unlink()
    failed = [x for x in c.items if not x['ok']]
    (out / '결과.json').write_text(json.dumps({'통과': not failed, 'checks': c.items}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'콘솔 시험: {len(c.items) - len(failed)}/{len(c.items)} 통과 — {out / "결과.json"}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
