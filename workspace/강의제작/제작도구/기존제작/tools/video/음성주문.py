"""언제: 이론(강의영상.py tts → 음성사기.py)과 실습(포털 촬영도구 voice.py — 포털 · Neo4j · 웹 VS Code)이 ElevenLabs에 음성 하나를 글자 시각과 함께 살 때 — 주문을 보내는 곳은 여기 한 곳이다.
주문(voice_id, body, key, timeout, who) → (mp3 바이트, alignment, credits)
- 주소는 /v1/text-to-speech/<voice_id>/with-timestamps?output_format=mp3_44100_128 하나다(영상 V-4 · 촬영 README 「음성」). body(보낼 글 · 모델 · 설정 · 앞뒤 글)는 부르는 쪽이 정한다 —
  여기서 고치지 않으므로 같은 body는 같은 음성이고, 캐시 이름도 부르는 쪽이 정한다(이론 cache_key, 실습 큐 id · said — 바꾸면 이미 산 음성을 못 찾고 다시 산다).
- 요청을 다 보내기 전에 끊긴 연결(urllib가 URLError로 감싼 것 — 서버에 닿지 않아 과금이 없다)만 20 · 40 · 60초 뒤 세 번까지 다시 보낸다
  (2026-11-17 이 PC에서 세 번에 한 번꼴로 연결이 끊겼고 끊긴 요청의 크레딧이 차감되지 않은 것을 잔액으로 확인했다). 응답을 기다리다 끊긴 것(TimeoutError 등)과
  HTTP 오류는 크레딧이 깎였을 수 있어 다시 보내지 않고 멈춘다(영상 V-4 — 차감을 확인하기 전에는 다시 보내지 않는다).
- 응답에 audio_base64가 없으면 멈춘다. credits는 응답 머리 character-cost(이 요청이 깎은 크레딧)이고, 없으면 None을 돌려준다 — 부르는 쪽이 받은 음성과 기록을 먼저 남긴 뒤
  (다시 사지 않게) 「지출을 잴 수 없다」로 멈춘다. 0으로 치지 않는다(계정을 여럿이 쓰면 잔액 차이로는 지출을 잴 수 없다).
- alignment는 받은 그대로 돌려준다(보낸 글 글자 기준 — 검사와 대본 글자로 되돌리기는 부르는 쪽 몫).
자가시험(돈 · 키 · 네트워크 없음 — urlopen을 흉내 낸다): PYTHONUTF8=1 <py> 음성주문.py --자가시험"""
import base64, json, sys, time, urllib.error, urllib.request

URL = 'https://api.elevenlabs.io/v1/text-to-speech/{}/with-timestamps?output_format=mp3_44100_128'
WAITS = (20, 40, 60)


class 주문오류(RuntimeError):
    """보낸 주문이 실패했다 — 크레딧이 깎였는지 계정에서 본 뒤에 다시 산다(영상 V-4)."""


def 주문(voice_id, body, key, timeout, who):
    if not key: raise 주문오류(f'{who}: ELEVENLABS_API_KEY가 없다')
    data = json.dumps(body).encode()
    for n in range(len(WAITS) + 1):
        req = urllib.request.Request(URL.format(voice_id), data=data, headers={'xi-api-key': key, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                cost, got = r.headers.get('character-cost'), json.loads(r.read())
            break
        except urllib.error.HTTPError as e:   # URLError의 갈래라 먼저 잡는다 — 서버가 받은 요청이다
            raise 주문오류(f'{who}: 음성 HTTP {e.code} {e.read()[:300]!r} — 크레딧이 깎였는지 계정에서 본 뒤 다시 산다(V-4)') from None
        except urllib.error.URLError as e:   # 요청을 다 보내기 전에 끊겼다 — 서버가 받지 않았다
            if n == len(WAITS): raise 주문오류(f'{who}: 연결이 {n + 1}번 모두 보내기 전에 끊겼다({e.reason})') from None
            print(f'{who}: 연결 실패({e.reason}) — 요청이 서버에 닿지 않아 {WAITS[n]}초 뒤 다시 보낸다({n + 1}/{len(WAITS)})', flush=True)
            time.sleep(WAITS[n])
    if not isinstance(got, dict) or not isinstance(got.get('audio_base64'), str):
        raise 주문오류(f"{who}: 응답에 audio_base64가 없다(칸: {sorted(got) if isinstance(got, dict) else type(got).__name__}) — 크레딧이 깎였는지 계정에서 본 뒤 다시 산다(V-4)")
    return base64.b64decode(got['audio_base64']), got.get('alignment'), int(cost) if cost else None


def _자가시험():
    import io
    global WAITS
    WAITS = (0, 0, 0)
    class 응답:
        def __init__(s, body, cost): s.headers = {'character-cost': cost} if cost is not None else {}; s._b = json.dumps(body).encode()
        def read(s): return s._b
        def __enter__(s): return s
        def __exit__(s, *a): return False
    ok = {'audio_base64': base64.b64encode(b'MP3').decode(), 'alignment': {'characters': ['가']}}
    sent = []
    def 흉내(차례):
        it = iter(차례)
        def urlopen(req, timeout):
            sent.append(json.loads(req.data)); x = next(it)
            if isinstance(x, BaseException): raise x
            return x
        return urlopen
    http = lambda code: urllib.error.HTTPError('u', code, 'm', {}, io.BytesIO(b'{"detail":"x"}'))
    cases = [
        ('정상', [응답(ok, '7')], (b'MP3', {'characters': ['가']}, 7), 1),
        ('보내기 전 끊김 두 번 뒤 성공', [urllib.error.URLError('끊김'), urllib.error.URLError('끊김'), 응답(ok, '3')], (b'MP3', {'characters': ['가']}, 3), 3),
        ('보내기 전 끊김 네 번', [urllib.error.URLError('끊김')] * 4, '연결이 4번', 4),
        ('HTTP 오류는 다시 보내지 않음', [http(500), 응답(ok, '1')], 'HTTP 500', 1),
        ('응답 기다리다 끊김은 다시 보내지 않음', [TimeoutError('읽기'), 응답(ok, '1')], TimeoutError, 1),
        ('audio_base64 없음', [응답({'detail': 'x'}, '5')], 'audio_base64가 없다', 1),
        ('character-cost 없음 → None(0으로 치지 않음)', [응답(ok, None)], (b'MP3', {'characters': ['가']}, None), 1),
        ('키 없음', [], '키없음', 0),
    ]
    bad = 0
    for name, 차례, want, n in cases:
        sent.clear(); urllib.request.urlopen = 흉내(차례)
        try:
            got = 주문('V', {'text': '가'}, None if want == '키없음' else 'k', 5, name)
            res = got == want
        except 주문오류 as e:
            res = isinstance(want, str) and (want in str(e) or (want == '키없음' and 'API_KEY' in str(e)))
        except BaseException as e:
            res = isinstance(want, type) and isinstance(e, want)
        res = res and len(sent) == n and all(s == {'text': '가'} for s in sent)
        bad += not res
        print(('통과 ' if res else '실패 ') + name + f' — 보낸 요청 {len(sent)}')
    print(f'통과 {len(cases) - bad} / {len(cases)}'); return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--자가시험']: sys.exit(_자가시험())
    sys.exit('부품이다 — 이론은 음성사기.py, 실습은 포털 촬영도구 voice.py가 부른다(자가시험: --자가시험)')
