"""산 음성을 합치기 앞에서 큐마다 받아써(ElevenLabs scribe) 글과 다르게 난 곳을 찍는다 — 다 구운 뒤 listen.py로 찾으면 그 장을 다시 굽는다.
사용: ELEVENLABS_KEY_FILE=<파일> <py> ../../../기존제작/tools/video/음성키.py 실행 <py> 큐듣기.py <음성 폴더> <큐 파일 …> [--큐 <id,…>] [--낱말 <낱말>]
- 이론은 <음성 폴더>에 기존제작/tools/video/음성_저장, <큐 파일>에 음성사기.py가 남긴 음성기록.json을 준다(구획마다 듣는다. --큐에는 장 번호. 글을 고쳐 다시 산 장의 앞 기록은 소리가 없으니 건너뛴다).
- 그냥 부르면 큐를 통째로 받아써 글과 다른 자리만 「앞뒤[글] → 들린 말」로 찍는다. 대부분은 적는 법만 다른 것(고 → 구, 1 → 일)이라 줄을 읽어 가른다.
- --낱말 경보: 그 낱말이 나오는 자리마다 앞 1.2초 · 뒤 1.7초만 잘라 두 모델로 받아써, 그 낱말로 들리지 않은 자리를 찍는다(✗✗ 둘 다 · ✗ 한쪽). 통째로 받아쓰면 앞뒤 뜻으로 고쳐 적어
  잘못 난 소리가 숨는다 — 5회차는 「경보」 131자리 가운데 다섯이 「경고」로 났는데 통째로는 하나도 분명하지 않았다. 과정이 내내 쓰는 이름 하나둘만 이렇게 본다. ✗ 하나는 자르는 자리에 따라 바뀌니 고칠 까닭이 못 된다.
  소리대로 적힌 것도 ✗✗로 나온다 — 「값 도구」 → 갑도구, 「8호기」 → 파로기, 「팬」 → 펜, 「납기」 → 낫기는 우리말 소리 규칙대로 바르게 난 것이라 다시 살 까닭이 없다(5회차 스물한 낱말 가운데 그런 것뿐이었다). 「무엇을 받나요」 → 봤나요는 받아쓰기가 앞뒤 뜻으로 지레짐작한 것이다(다시 사도 늘 그렇게 적혔는데, 공명 주파수를 재 보니 「받」으로 났다).
받아쓴 글은 작업/검사/큐듣기/<큐>.<음성 sha>.txt에 두어 음성이 그대로면 다시 묻지 않는다. 받아쓰기에도 크레딧이 든다 — 통째로는 소리 1분에 약 28, --낱말은 자리마다 2(잔액에는 늦게 빠지니 계정 사용 기록 /v1/usage/character-stats로 잰다)."""
import concurrent.futures as F, difflib, hashlib, json, os, re, subprocess, sys, tempfile, uuid
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
from common import ffmpeg
KEEP = Path(__file__).resolve().parents[6] / '작업/검사/큐듣기'
SAME = {('고', '구'), ('세', '3'), ('리터', 'l'), ('잰', '젠'), ('팬', '펜'), ('code', '코드'), ('codex', '코덱스'), ('8호', '파로'), ('8', '팔'), ('걸음', '거름'), ('을', '를'), ('data', '데이터'), ('extra', '엑스트라'), ('browser', '브라우저'), ('run', '런')}      # 소리는 같고 받아쓰기가 적는 법만 다른 것


def 받아쓰기(파일, 모델='scribe_v1'):
    for _ in range(3):
        r = subprocess.run(['curl', '-s', '-m', '120', '-X', 'POST', 'https://api.elevenlabs.io/v1/speech-to-text', '-H', 'xi-api-key: ' + os.environ['ELEVENLABS_API_KEY'], '-F', 'model_id=' + 모델, '-F', 'language_code=kor', '-F', f'file=@{파일}'], capture_output=True)
        try: d = json.loads(r.stdout.decode('utf-8'))
        except ValueError: continue
        if 'text' in d: return d['text']
    raise SystemExit(f'{Path(파일).name}: 받아쓰지 못했다 — {r.stdout.decode("utf-8", "replace")[:200]}')


def 고르기(s):
    return re.sub(r'[\s.,?!·\-—「」()"\'“”‘’:/_]', '', s.lower().replace('%', '퍼센트').replace('℃', '도').replace('°c', '도'))


def 읽기(A, q):   # 음성 하나의 (글, 글자 시각). 이론 음성(음성_저장)은 글자 시각만 맨 위에 있다
    d = json.loads((A / f'{q}.json').read_text(encoding='utf-8')); al = d.get('alignment', d)
    return d.get('text') or ''.join(al['characters']), al


def 통째(A, q):
    m = A / f'{q}.mp3'; t = KEEP / f'{q}.{hashlib.sha256(m.read_bytes()).hexdigest()[:12]}.txt'
    if not t.exists(): t.write_text(받아쓰기(m), encoding='utf-8')
    a, b = 고르기(읽기(A, q)[0]), 고르기(t.read_text(encoding='utf-8'))
    return q, [(a[max(0, i - 6):i], a[i:j], a[j:j + 5], b[m0:n]) for op, i, j, m0, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != 'equal' and (a[i:j], b[m0:n]) not in SAME]


def 둘레(A, 낱말, x):
    q, k, t, i, s = x; f = Path(tempfile.gettempdir()) / f'w_{uuid.uuid4().hex}.mp3'
    subprocess.run([ffmpeg(), '-v', 'error', '-y', '-ss', f'{max(0, s - 1.2)}', '-t', '2.9', '-i', str(A / f'{q}.mp3'), str(f)], check=True)
    try: return x, [받아쓰기(f, m) for m in ('scribe_v1', 'scribe_v2')]
    finally: f.unlink()


def main(argv):
    def 칸(이름):
        if 이름 not in argv: return None
        k = argv.index(이름); v = argv[k + 1]; del argv[k:k + 2]; return v
    골, 낱말 = 칸('--큐'), 칸('--낱말'); A = Path(argv[0]); KEEP.mkdir(parents=True, exist_ok=True)
    os.environ.get('ELEVENLABS_API_KEY') or sys.exit('ELEVENLABS_API_KEY 없음 — 음성키.py 실행으로 감싼다')
    이름 = {}   # 음성 파일 이름 → 찍을 이름(실습은 큐 id, 이론은 「1편 11장」)
    for f in argv[1:]:
        d = json.loads(Path(f).read_text(encoding='utf-8'))
        for q, n, k in ([(q, f"{v['편'].split('_')[2]}편 {v['장']}장", v['장']) for q, v in d['completed'].items() if (A / f'{q}.mp3').exists()] if 'completed' in d else [(c['id'],) * 3 for c in d['cues']]):
            if not 골 or k in 골.split(','): 이름[q] = n
    Q = list(이름)
    if 없 := [q for q in Q if not (A / f'{q}.mp3').exists()]: sys.exit(f'음성이 없는 큐: {없}')
    if not 낱말:
        with F.ThreadPoolExecutor(4) as X: R = [r for r in X.map(lambda q: 통째(A, q), Q) if r[1]]
        for q, d in R: print(f'{이름[q]}: ' + ' · '.join(f'{a}[{b}]{c} → {y or "(없음)"}' for a, b, c, y in d))
        print(f'{len(Q)}큐 · 다르게 적힌 큐 {len(R)}'); return
    할 = []
    for q in Q:
        al = 읽기(A, q)[1]; t = ''.join(al['characters']); i = t.find(낱말); k = 0
        while i >= 0: k += 1; 할.append((q, k, t, i, al['character_start_times_seconds'][i])); i = t.find(낱말, i + 1)
    with F.ThreadPoolExecutor(5) as X: R = list(X.map(lambda x: 둘레(A, 낱말, x), 할))
    들 = lambda s: 고르기(낱말) in 고르기(s); 나 = [(x, o) for x, o in R if not all(map(들, o))]
    for (q, k, t, i, s), o in 나: print('✗ ' if any(map(들, o)) else '✗✗', 이름[q], k, '글「' + t[max(0, i - 10):i + 14].replace('\n', ' ') + '」', ' / '.join(o))
    print(f'「{낱말}」 {len(할)}자리 · 둘 다 다르게 들은 곳 {sum(not any(map(들, o)) for _, o in 나)} · 한쪽만 {sum(any(map(들, o)) for _, o in 나)}')


if __name__ == '__main__': main(sys.argv[1:])
