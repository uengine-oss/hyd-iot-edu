"""산 음성에서 한 낱말이 잘못 난 문장만 몇 벌 사서, 그 큐에 끼워 이어 들어도 바로 들리는 벌을 고른다(글은 그대로일 때). 큐를 통째로 다시 사면 멀쩡하던 다른 문장이 새로 틀어질 수 있고, 문장만 따로 들으면 바로 들리던 벌이
앞말에 이으면 다르게 들리기도 한다 — 5회차 「경보를 전부 다시」는 따로는 맞고 이으면 「정보를」이었다.
사용(Git Bash, 이 폴더에서): FFMPEG=<ffmpeg> ELEVENLABS_KEY_FILE=<파일> <py> ../../../기존제작/tools/video/음성키.py 실행 <py> 문장사기.py <큐 파일> <큐>:<몇째 문장, 1부터>[,…] --낱말 <낱말> --자리 <작업 폴더 안 새 폴더> [--벌 3]
하는 일: 앞뒤 문장을 함께 둔 작은 큐 파일로 그 문장만 산다(voice.py — 같은 자리로 다시 부르면 산 것은 다시 사지 않는다) → 벌마다 원래 음성의 사본에 끼워(문장바꾸기.py) 그 낱말 둘레를 두 모델로 듣는다(../../포털/촬영도구/큐듣기.py)
→ 가장 바로 들리는 벌로 <자리>/일감.json을 쓴다. 음성 폴더는 바꾸지 않는다: 끼우려면 찍힌 명령(문장바꾸기.py … 일감.json)을 돌리고, 그 큐의 말시각.py와 셈을 다시 한다."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8'); HERE = Path(__file__).resolve().parent; P = HERE.parents[1] / '포털/촬영도구'; A = HERE.parent / '음성'; sys.path.insert(0, str(P))
import 큐듣기  # noqa: E402


def main(argv):
    def 칸(이름, 없으면=None):
        if 이름 not in argv: return 없으면
        k = argv.index(이름); v = argv[k + 1]; del argv[k:k + 2]; return v
    낱말, D, 벌 = 칸('--낱말'), Path(칸('--자리')).resolve(), int(칸('--벌', 3)); f = Path(argv[0]).resolve(); J = json.loads(f.read_text(encoding='utf-8')); 큐 = {c['id']: c for c in J['cues']}; D.mkdir(parents=True, exist_ok=True); 일 = []; C = []; 할 = []
    for x in argv[1].split(','):
        q, n = x.split(':'); S = re.split(r'(?<=[.?!])\s+', 큐[q]['text']); i = int(n) - 1
        if 낱말 not in S[i]: sys.exit(f'{q} {n}째 문장 「{S[i][:40]}」에 「{낱말}」이 없다')
        할.append((q, i, S))
        for v in range(1, 벌 + 1): C += [{'id': f'z{q}{k}{v}', 'text': S[j], 'segment': 'z.mjs'} for k, j in (('p', i - 1), ('v', i), ('n', i + 1)) if 0 <= j < len(S)]
    작 = D / '문장_큐.json'; 작.write_text(json.dumps({**{k: v for k, v in J.items() if k in ('voice_id', 'model_id', 'read_as', 'comma_pause')}, 'cues': C}, ensure_ascii=False, indent=1), encoding='utf-8')
    살 = ','.join(f'z{q}v{v}' for q, _, _ in 할 for v in range(1, 벌 + 1)); r = subprocess.run([sys.executable, 'voice.py', str(작), '--음성', str(D), '--큐', 살], cwd=P, capture_output=True, text=True, encoding='utf-8'); print(r.stdout.strip().split('\n')[-1])
    if r.returncode: sys.exit(r.stderr[-400:])
    for q, i, S in 할:
        점 = []
        for v in range(1, 벌 + 1):
            T = D / f'이어듣기_{q}_{v}'; shutil.rmtree(T, ignore_errors=True); (T / '보관').mkdir(parents=True); [shutil.copy2(A / f'{q}.{e}', T) for e in ('mp3', 'json')]; al = lambda p: ''.join(json.loads(p.read_text(encoding='utf-8'))['alignment']['characters'])
            할일 = {'cue': q, 'old': json.loads((D / f'z{q}v{v}.json').read_text(encoding='utf-8'))['said'], 'new': f'z{q}v{v}', 'to_end': i + 1 == len(S)}; (T / '일감.json').write_text(json.dumps([할일], ensure_ascii=False), encoding='utf-8')
            r = subprocess.run([sys.executable, '문장바꾸기.py', str(T), str(D), str(f), str(T / '보관'), os.environ['FFMPEG'], str(T / '일감.json')], cwd=HERE, capture_output=True, text=True, encoding='utf-8')
            if r.returncode: print(q, v, '끼우지 못함', (r.stdout + r.stderr)[-200:]); continue
            t = al(T / f'{q}.json'); s0 = t.index(할일['old']); s = t.index(낱말, s0); st = json.loads((T / f'{q}.json').read_text(encoding='utf-8'))['alignment']['character_start_times_seconds'][s]
            _, o = 큐듣기.둘레(T, 낱말, (q, 0, t, s, st)); 점.append((sum(큐듣기.고르기(낱말) in 큐듣기.고르기(y) for y in o), -v, 할일)); print(f'{q} 벌{v} 바로 들은 모델 {점[-1][0]}/2 —', ' / '.join(o))
        if 점: 일.append(max(점, key=lambda p: p[:2])[2])
    (D / '일감.json').write_text(json.dumps(일, ensure_ascii=False, indent=1), encoding='utf-8'); 관 = D / '보관'; 관.mkdir(exist_ok=True)
    print('끼우기:', f'<py> 문장바꾸기.py ../음성 "{D}" "{f}" "{관}" <ffmpeg> "{D / "일감.json"}"', [x['new'] for x in 일])


if __name__ == '__main__': main(sys.argv[1:])
