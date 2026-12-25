"""산 음성 한 큐의 말과 말 사이에 고요를 더한다(다시 사지 않는다) — 토큰이 다음 네모에 닿는 시간처럼, 화면보다 말이 먼저 가는 자리에 쓴다(시간재기.mjs가 「늦은 구절」로 낸다).
쓰는 법: <py> 음성쉼넣기.py <큐 id> "<이 구절 앞에서 쉰다>" <더할 초> [--보기]
  · 원래 음성은 작업/촬영/bpmn/쉼전/<큐>.mp3 · .json에 한 번만 남기고, 늘 거기서 새로 만든다(여러 번 불러도 쉼이 쌓이지 않는다. 0초를 주면 원래대로 돌아간다)
  · json의 duration_ms와 글자 시각을 옮기고 「더한쉼」에 자리와 초를 적는다. 글(text)은 그대로라 큐 파일과 리허설 통과 기록은 바뀌지 않는다."""
import json, shutil, subprocess, sys
from pathlib import Path
import numpy as np
여기 = Path(__file__).resolve().parent; sys.path.insert(0, str(여기.parents[1] / '포털/촬영도구'))
from common import ffmpeg, tool
sys.stdout.reconfigure(encoding='utf-8'); SR = 44100
큐, 구절, 초 = sys.argv[1], sys.argv[2], float(sys.argv[3]); T = tool('bpmn'); 소리 = Path(T.audio); 둠 = Path(T.work) / '쉼전'; 둠.mkdir(parents=True, exist_ok=True)
for 꼬리 in ('.mp3', '.json'):
    if not (둠 / (큐 + 꼬리)).exists(): shutil.copy2(소리 / (큐 + 꼬리), 둠 / (큐 + 꼬리))
원 = json.loads((둠 / f'{큐}.json').read_text(encoding='utf-8')); 지금 = json.loads((소리 / f'{큐}.json').read_text(encoding='utf-8'))
if 원['text'] != 지금['text']: raise SystemExit(f'{큐}: 음성을 새로 샀다 — {둠 / 큐}.mp3 · .json을 지우고 다시 부른다')
al = 원['alignment']; 글 = ''.join(al['characters'])
if 글.count(구절) != 1: raise SystemExit(f'{큐}: 「{구절}」이 산 글에 {글.count(구절)}번 있다')
k = 글.index(구절); 앞 = k - 1
while 앞 >= 0 and 글[앞].isspace(): 앞 -= 1
s, e = al['character_end_times_seconds'][앞], al['character_start_times_seconds'][k]
pcm = np.frombuffer(subprocess.check_output([ffmpeg(), '-v', 'error', '-i', str(둠 / f'{큐}.mp3'), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-']), np.int16)
# 앞말의 끝과 뒷말의 시작 사이(양쪽으로 조금 넓혀)에서 가장 조용한 0.04초의 가운데를 자른다
n = int(.04 * SR); a, b = max(0, int((s - .12) * SR)), min(len(pcm), int((e + .06) * SR)); 힘 = np.convolve(np.abs(pcm[a:b].astype(float)), np.ones(n) / n, 'valid'); 자리 = a + int(힘.argmin()) + n // 2; 크기 = float(힘.min())
print(f'{큐} 앞말 끝 {s:.2f}초 · 뒷말 시작 {e:.2f}초 → {자리 / SR:.2f}초에 {초}초를 더함(그 자리 소리 크기 {크기:.0f}, 말소리 가운데값 {np.median(np.abs(pcm[np.abs(pcm) > 400])):.0f})')
if 크기 > 250: raise SystemExit('조용한 자리가 없다 — 이어 읽은 말이라 자르면 티가 난다')
if '--보기' in sys.argv: raise SystemExit(0)
if 초 <= 0:
    for 꼬리 in ('.mp3', '.json'): shutil.copy2(둠 / (큐 + 꼬리), 소리 / (큐 + 꼬리))
    raise SystemExit('원래 음성으로 돌림')
녹 = np.linspace(1, 0, int(.012 * SR)); 왼, 오 = pcm[:자리].astype(float), pcm[자리:].astype(float); 왼[-len(녹):] *= 녹; 오[:len(녹)] *= 녹[::-1]
새 = np.concatenate([왼, np.zeros(int(초 * SR)), 오]).astype(np.int16)
subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '128k', str(소리 / f'{큐}.mp3')], input=새.tobytes(), check=True)
옮김 = lambda L: [round(t + 초, 3) if t >= 자리 / SR - .02 else t for t in L]
d = dict(원); d['alignment'] = {**al, 'character_start_times_seconds': 옮김(al['character_start_times_seconds']), 'character_end_times_seconds': 옮김(al['character_end_times_seconds'])}; d['duration_ms'] = round(len(새) * 1000 / SR); d['더한쉼'] = [{'앞': 구절, '초': 초, '자리초': round(자리 / SR, 2)}]
(소리 / f'{큐}.json').write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); print('길이', 원['duration_ms'], '→', d['duration_ms'], 'ms')
