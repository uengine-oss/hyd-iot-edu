"""촬영도구 공통 설정: config.json의 근거 폴더 · 음성 캐시, 환경변수의 ffmpeg 위치, 편 폴더의 take 목록 읽기. 값이 없으면 어디가 비었는지 알리고 멈춘다.
음성 캐시는 환경변수 HYD_AUDIO(이 폴더 기준 상대 경로 또는 절대 경로)로 다른 도구의 캐시를 고른다(예: 포털 지식 지도 큐는 HYD_AUDIO=../../포털/음성). run.sh · encode.py가 이 값을 쓴다.
음성은 포털 촬영도구 voice.py가 --도구 vscode로 이 도구 config.json의 audio에 산다(촬영준비 길 5)."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]   # 저장소 루트 — 이 폴더는 workspace/강의제작/제작도구/촬영/vscode/촬영도구다. 장면 · 엮기 · 편 json의 경로는 이 루트 기준이다
CFG = json.loads((HERE / 'config.json').read_text(encoding='utf-8'))
WORK = (HERE / CFG['work']).resolve()
AUDIO = (HERE / (os.environ.get('HYD_AUDIO') or CFG['audio'])).resolve()
if not AUDIO.is_dir():
    raise SystemExit(f'음성 캐시 폴더 없음: {AUDIO} — config.json의 audio 또는 환경변수 HYD_AUDIO를 고친다 (촬영도구/common.py)')


def ffmpeg():
    ff = os.environ.get('FFMPEG') or shutil.which('ffmpeg')
    if not ff:
        raise SystemExit('ffmpeg 없음: 환경변수 FFMPEG에 ffmpeg.exe 경로를 넣거나 PATH에 추가한다 (촬영도구/common.py)')
    return ff


def read_takes(path):
    """편 폴더의 take 목록(takes.txt)을 읽는다 — 합성.py · 이음새보기.py가 쓴다. 한 줄에 하나:
    `<take>[:<쓸 끝 ms>]`(take = config.json work 아래 폴더), `=<엮기 json>`(데스크톱엮기.py로 엮을 장면 — 목록 파일의 폴더 기준),
    `?…`(아직 찍지 않은 자리), `#` 줄 · 빈 줄(설명). 돌려주는 것: [(줄 번호, 'take' | '엮기' | '빈자리', 값)]. 한 줄에 둘 이상 적었으면 그 줄을 대며 멈춘다."""
    path, out = Path(path), []
    for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        if s.startswith('?'):
            out.append((n, '빈자리', s)); continue
        if len(s.split()) != 1:
            raise SystemExit(f'{path}:{n}: 한 줄에 take 하나만 적는다: {s}')
        out.append((n, '엮기', path.parent / s[1:]) if s.startswith('=') else (n, 'take', s))
    return out


# 이 PC의 무료 받아쓰기(스킬 meeting-minutes와 같은 환경 · 모델) — 줄이기.py · 말시각.py가 쓴다
STT_PY = Path('D:/work/claude-skills/.venv-stt/Scripts/python.exe')
STT_MODEL = Path('D:/work/claude-skills/.stt-models/fw-large-v3-turbo')
bare = lambda s: re.sub(r'[\s.,?!·…"\'“”‘’()\-—:;]', '', s)   # 받아 적은 글과 견줄 때 빈칸 · 문장부호를 뺀다


def transcribe(files):
    """받아쓰기: 파일마다 낱말 [(글, 시작초, 끝초)] — faster-whisper large-v3-turbo(int8, CPU)."""
    if not STT_PY.exists() or not (STT_MODEL / 'model.bin').exists():
        sys.exit(f'받아쓰기 환경이 없다: {STT_PY} · {STT_MODEL} (스킬 meeting-minutes의 .venv-stt · .stt-models)')
    code = r'''
import json, sys, subprocess
import numpy as np
from faster_whisper import WhisperModel
ff, model_dir, files = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
m = WhisperModel(model_dir, device="cpu", compute_type="int8")
out = {}
for f in files:
    b = subprocess.run([ff, "-v", "error", "-i", f, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(b, np.int16).astype(np.float32) / 32768.0
    segs, _ = m.transcribe(x, language="ko", word_timestamps=True, beam_size=5, vad_filter=False, condition_on_previous_text=False)
    out[f] = [(w.word, w.start, w.end) for s in segs for w in (s.words or [])]
print(json.dumps(out, ensure_ascii=False))
'''
    r = subprocess.run([str(STT_PY), '-I', '-X', 'utf8', '-c', code, ffmpeg(), str(STT_MODEL), json.dumps([str(f) for f in files])], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        sys.exit('받아쓰기 실패: ' + r.stderr[-1500:])
    return {k: v for k, v in json.loads(r.stdout.strip().splitlines()[-1]).items()}
