"""안치윤 음성 생성(ARROWS voice.py를 옮김). 포털 · Neo4j · 웹 VS Code가 이 파일 하나를 쓴다.
사용: ELEVENLABS_API_KEY=… python3 voice.py <큐 파일> [구간 ...] [--도구 <이름>] [--음성 <폴더> --큐 <id,…>] [--견적]
큐 파일 = {"voice_id", "model_id", "cues": [{"id", "segment", "text"}]}. 구간을 주면 segment가 그 값인 큐만 산다(포털은 번호, VS Code는 모듈 이름 — 큐 파일에 없는 구간을 주면 멈춘다).
키는 환경변수에서만 읽고 출력 · 저장하지 않는다. 같은 문장의 음성이 이미 있으면 다시 만들지 않는다(바뀐 문장만 생성 — 큐 글이 같아도 음성에 보낼 글 said가 기록과 다르면 다시 산다).
--도구: 그 도구 촬영도구/config.json의 audio 폴더에 쓴다(기본 포털, 예: --도구 vscode — common.tool, 합성기 · 실측의 --도구와 같다).
--음성: 도구의 audio 폴더 대신 그 폴더에 쓴다(다른 영상의 큐, 예: 환경세팅/음성). 그때는 --큐가 있어야 한다 —
캐시가 비어 있는 폴더에서 큐 파일 전체를 사지 않게(녹화 원본 없이 말만 바꾸는 쉼넣기.py의 바꾼 큐만 산다). 없는 id를 주면 멈춘다. --도구와 함께 주지 않는다.
--견적: 사지 않는다(키 · ffmpeg가 없어도 된다). 지금 사면 새로 살 큐의 id와 음성에 보낼 글자 수만 찍는다. 크레딧은 이 글자 수에 영상 V-4의 단가를 곱해 어림한다.
요청마다 응답의 character-cost(깎인 크레딧)를 <큐id>.json의 credits에 남긴다 — 계정을 여럿이 쓰면 잔액 차이로는 지출을 잴 수 없다. 값이 없으면 멈춘다.
음성에 보내는 글(said)은 큐 글(대본 글자 · 화면 글자 그대로)을 공용 기존제작/tools/video/읽는소리.py의 said(글, "실습", read_as=큐 파일 read_as, comma_pause=큐 파일
  comma_pause_before_english)로 바꾼 것이다 — 왜 · 어떻게 바꾸는지는 그 파일 머리말, 낭독 규칙은 대본 S-7. 보낸 글은 <큐id>.json의 said에 남기고, 캐시는 큐 글과 said로 맞춘다.
음성 기록 <큐id>.json — 이 꼴의 정본은 여기다(읽는 쪽: 말시각.py · 문장바꾸기.py · 맞추기 · 합성). 산 음성은 글자 시각과 함께 산다(/with-timestamps, 이론 강의영상.py tts와 같은 주소).
  id · text(큐 글) · said(보낸 글) · duration_ms(mp3를 푼 길이) · credits(character-cost) — 그 앞부터 있던 칸.
  alignment = {characters, character_start_times_seconds, character_end_times_seconds}: ElevenLabs가 준 그대로(said 글자 기준). 말시각.py가 받아쓰기 없이 구절 시각을 내고
    문장바꾸기.py가 문장 경계를 고르는 데 쓴다. 받은 글자를 이으면 보낸 said와 같아야 하고 꼴(세 목록 길이 · 시각 차례 · 음성 길이 안 — 공용 문장끼우기.py와 같은 검사)이
    맞아야 한다 — 다르면 산 음성과 기록은 남기고(다시 사지 않게) 그 큐 id를 대며 멈춘다. 이 칸이 있는 기록이 「글자 시각과 함께 산 음성」이고, 읽는 쪽은 값이 틀리면 받아쓰기로
    넘어가지 않고 멈춘다. 2026-12-03 앞에 산 음성 기록에는 이 칸이 없다(말시각.py · 문장바꾸기.py가 받아쓰기 길로 다룬다).
  previous_text · next_text = 요청에 보낸 앞뒤 글 그대로(보내지 않은 쪽은 null — 아래 「앞뒤 글」).
  read_as · comma_pause = said를 만든 큐 파일 값({} · false 포함). 말시각.py가 said 글자를 큐 글 자리로 되돌릴 때 쓴다(큐 파일을 찾지 않게 기록이 스스로 갖는다).
  문장바꾸기.py가 끼운 기록에는 spliced(끼운 차례), 줄이기.py가 던 기록에는 cuts · before_cuts가 더 붙는다(쓰는 법은 그 파일 머리말).
앞뒤 글: previous_text는 큐 파일 차례에서 바로 앞 큐의 said 끝 400자, next_text는 바로 뒤 큐의 said 처음 400자다(구간이 달라도 — 한 큐 파일이 한 편의 말 차례다).
  첫 큐 · 끝 큐는 그쪽을 보내지 않고 기록에 null로 남긴다. 400자는 이론 강의영상.py tts와 같은 자름이다. 그래서 큐 파일의 차례는 말하는 차례여야 한다 —
  바뀐 문장만 사는 큐 파일은 그 문장의 앞뒤 문장도 차례대로 넣고(사지 않을 줄) --큐로 살 것만 고른다. 앞뒤 글은 억양을 잇는 참고일 뿐이라 캐시 이름에 넣지 않는다:
  앞뒤 큐가 바뀌어도 이 큐의 음성은 그대로 쓴다(바뀐 큐만 다시 산다 — 공통 C-6).
큐 파일 머리 칸: 새 목소리에서 대문자 낱말이 한 글자씩 끊겨 읽히면 그 큐 파일의 "read_as": {글자: 읽는 소리}에 더한다(Neo4j 2회차 04 큐의 {"DB": "디비"}).
  "comma_pause_before_english": true는 꾸밈말 뒤 영어 낱말을 떼어 들려야 하는 큐 파일에만 켠다(지금 Neo4j 2회차 04 — 보통 쉼표가 많은 포털 큐에는 켜지 않는다)."""
import base64, json, os, subprocess, sys, urllib.request, urllib.error
from pathlib import Path
from common import ffmpeg, tool
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / '기존제작' / 'tools' / 'video'))   # 이론 · 실습 공용 음성 부품
from 읽는소리 import said as said_of
import 문장끼우기
sys.stdout.reconfigure(encoding='utf-8')
if len(sys.argv) < 2 or sys.argv[1].startswith('--'):
    sys.exit('사용: voice.py <큐 파일> [구간 ...] [--도구 <이름>] [--음성 <폴더> --큐 <id,…>] [--견적]')
args = sys.argv[2:]
def opt(name):
    if name not in args:
        return None
    i = args.index(name)
    if i + 1 >= len(args):
        sys.exit(f'{name} 뒤에 값이 없다')
    v = args[i + 1]; del args[i:i + 2]; return v
folder, only, tool_name = opt('--음성'), opt('--큐'), opt('--도구')
estimate = '--견적' in args
if estimate:
    args.remove('--견적')
if folder and tool_name:
    sys.exit('--음성과 --도구를 함께 주지 않는다(음성을 쓸 폴더는 하나다)')
if folder and not only:
    sys.exit('--음성을 주면 --큐 <id,…>로 살 큐를 정한다(빈 폴더에서 큐 파일 전체를 사지 않게)')
if [a for a in args if a.startswith('--')]:
    sys.exit(f"모르는 옵션: {[a for a in args if a.startswith('--')]}")
if not estimate:
    key = os.environ.get('ELEVENLABS_API_KEY') or sys.exit('ELEVENLABS_API_KEY 없음: 실행할 때 환경변수로 넘긴다(키를 파일 · 로그에 남기지 않는다)')
    ff = ffmpeg()
cfg = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if not isinstance(cfg, dict) or not isinstance(cfg.get('cues'), list) or not cfg.get('voice_id') or not cfg.get('model_id'):
    sys.exit(f'{sys.argv[1]}: 큐 파일 꼴이 아니다 — {{"voice_id", "model_id", "cues": [{{"id", "segment", "text"}}]}} (촬영도구/voice.py)')
PAUSE = cfg.get('comma_pause_before_english') is True
READ_AS = cfg.get('read_as') or {}


def said(text):
    """음성에 보내는 글 — 이 큐 파일의 read_as · comma_pause로 읽는소리.said(…, "실습")를 부른다(머리말)."""
    return said_of(text, '실습', read_as=READ_AS, comma_pause=PAUSE)



segs = set(args)   # 구간은 글자로 견준다(포털 1 · 2 …, VS Code i305-01.mjs …)
if segs - {str(c['segment']) for c in cfg['cues']}:
    sys.exit(f"{sys.argv[1]}에 없는 구간: {sorted(segs - {str(c['segment']) for c in cfg['cues']})}")
only = set(only.split(',')) if only else None
if only and only - {c['id'] for c in cfg['cues']}:
    sys.exit(f"{sys.argv[1]}에 없는 큐: {sorted(only - {c['id'] for c in cfg['cues']})}")
AUDIO = Path(folder).resolve() if folder else tool(tool_name or '포털').audio
if AUDIO is None:
    sys.exit(f'도구 {tool_name}: config.json에 audio가 없다 (촬영도구/voice.py)')
if not estimate:
    AUDIO.mkdir(parents=True, exist_ok=True)
made = chars = credits = 0
new = []
order = cfg['cues']   # 앞뒤 글은 큐 파일 차례에서 고른다(구간 · --큐로 고르기 전 — 머리말 「앞뒤 글」)
for n, c in enumerate(order):
    if (segs and str(c['segment']) not in segs) or (only and c['id'] not in only):
        continue
    mp3, meta = AUDIO / (c['id'] + '.mp3'), AUDIO / (c['id'] + '.json')
    if meta.exists():
        old = json.loads(meta.read_text(encoding='utf-8'))
        # 같은 큐 글이라도 음성에 보낸 글(said)이 달라졌으면 다시 산다. said가 없는 옛 캐시는 큐 글로만 맞춘다.
        if old['text'] == c['text'] and ('said' not in old or old['said'] == said(c['text'])):
            continue
    if estimate:
        new.append((c['id'], len(said(c['text']))))
        continue
    send = said(c['text'])
    prev = said(order[n - 1]['text'])[-400:] if n else None
    nxt = said(order[n + 1]['text'])[:400] if n + 1 < len(order) else None
    body = {'text': send, 'model_id': cfg['model_id'], 'voice_settings': {'stability': 0.5, 'similarity_boost': 0.75}}
    body.update({k: v for k, v in (('previous_text', prev), ('next_text', nxt)) if v is not None})
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}/with-timestamps?output_format=mp3_44100_128",
                                 data=json.dumps(body).encode(), headers={'xi-api-key': key, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            got = json.loads(r.read())
            cost = r.headers.get('character-cost')   # 이 요청이 깎은 크레딧 — 한 계정을 여럿이 쓰면 잔액 차이로는 지출을 잴 수 없다
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{c['id']}: voice HTTP {e.code} {e.read()[:200]!r}") from None
    if not isinstance(got, dict) or not isinstance(got.get('audio_base64'), str):
        sys.exit(f"{c['id']}: 응답에 audio_base64가 없다(칸: {sorted(got) if isinstance(got, dict) else type(got).__name__}) — 크레딧이 깎였는지 계정에서 본 뒤 다시 산다(V-4)")
    mp3.write_bytes(base64.b64decode(got['audio_base64']))
    pcm = subprocess.check_output([ff, '-v', 'error', '-i', str(mp3), '-f', 's16le', '-ac', '1', '-ar', '44100', '-'])
    dur = round(len(pcm) / 2 / 44100 * 1000)
    al = got.get('alignment')   # 받은 그대로 둔다(said 글자 기준) — 아래 검사에 걸려도 기록에 남겨, 다시 사지 않고 무엇을 받았는지 본다
    meta.write_text(json.dumps({'id': c['id'], 'text': c['text'], 'said': send, 'duration_ms': dur, 'credits': int(cost) if cost else None,
                                'alignment': al, 'previous_text': prev, 'next_text': nxt, 'read_as': READ_AS, 'comma_pause': PAUSE}, ensure_ascii=False), encoding='utf-8')
    # 여기서부터 멈추는 것은 음성과 기록을 남기고(다시 사지 않게) 멈춘다
    if not cost:
        sys.exit(f"{c['id']}: 응답에 character-cost가 없어 지출을 잴 수 없다 — 멈춤")
    try:
        chs = 문장끼우기._시각_꼴(al, f"{c['id']} 받은 글자 시각", len(pcm) // 2)[0]
    except SystemExit as e:
        sys.exit(f"{c['id']}: {e} — 기록 {meta.name}의 alignment를 본다(다시 사지 않는다)")
    if ''.join(chs) != send:
        sys.exit(f"{c['id']}: 받은 글자를 이으면 보낸 said와 다르다(받은 {len(chs)}자 · 보낸 {len(send)}자, 처음 다른 자리 "
                 f"{next((i for i, (a, b) in enumerate(zip(chs, send)) if a != b), min(len(chs), len(send)))}) — 기록 {meta.name}의 alignment를 본다(다시 사지 않는다)")
    made += 1; chars += len(c['text']); credits += int(cost)
    print(c['id'], dur, cost, flush=True)
if estimate:
    print(f"견적(사지 않음): 음성 {cfg['voice_id']} · {cfg['model_id']} · 쓸 폴더 {AUDIO}")
    print('새로 살 큐', len(new), '보낼 글자', sum(n for _, n in new), '— 크레딧 어림은 글자 수 × 영상 V-4 단가')
    print(' '.join(i for i, _ in new))
    sys.exit(0)
print('generated', made, 'chars', chars, 'credits', credits)
