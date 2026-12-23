"""산 음성의 큐를 다시 사지 않고 잇거나 나눈다 — 말은 한 글자도 바꾸지 않고 큐의 경계만 옮긴다.
언제: 음성을 산 뒤 단계표에 묶으려니 큐 경계가 조작과 맞지 않을 때. 한 부탁은 한 큐의 말 안에서 쓰고 보내야 하는데(「촬영_웹VSCode」 「쓰면서 말하기」) 대본이 그 말을 이어진 큐 여럿에 나눠 두었거나(잇기),
  찍은 표의 「(말 끝)」 뒤에 같은 큐의 조작이 더 있을 때(나누기). 대본의 큐 줄도 같게 잇거나 나눈 뒤 큐만들기.py로 큐 파일을 다시 만들고, voice.py --견적이 「새로 살 큐 0」인지 본다(글이 어긋나면 여기서 드러난다).
사용: FFMPEG=<ffmpeg> <py> 큐다시묶기.py <음성 폴더> <보관 폴더> <일감.json> [--시험]
일감.json = [{"잇기": ["ie0502", "ie0503", …], "쉼_ms": 900}, {"나누기": "ib0916", "뒤": "ib0920", "앞끝": "앞 큐의 마지막 문장(음성 기록 said 꼴)"}]
- 잇기: 차례대로 이어 첫 큐의 이름으로 쓴다. 이음새의 조용함(앞 큐 끝 + 뒤 큐 머리)을 쉼_ms(기본 900)로 맞춘다 — 두 큐로 두었으면 합칠 때 1.3초를 쉬었을 자리다. 뒤 큐들은 음성 폴더에서 빠진다.
- 나누기: 「앞끝」 문장 뒤 조용한 곳(문장끼우기.자리와 같은 셈) 가운데에서 나눠, 앞은 원래 이름 · 뒤는 새 이름으로 쓴다.
- 원래 mp3 · json은 모두 보관 폴더로 옮긴다(보관 폴더에 같은 이름이 있으면 멈춘다). 글자 시각은 표본 자리대로 옮기고, credits는 합하거나 글자 수대로 나눈다.
- 모든 일감을 메모리에서 셈하고 꼴을 검사한 뒤에만 파일을 바꾼다. 멈추면 아무 파일도 바꾸지 않는다. --시험은 셈만 하고 찍는다."""
import json, sys
from array import array
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / '기존제작' / 'tools' / 'video'))
import 문장끼우기 as K
SR = K.SR; C, S, E_ = K.KEYS


def 멈춤(m):
    raise SystemExit('큐다시묶기 멈춤: ' + m)


def 소리난데(x, cid):
    곳 = K._조용한_곳들(x); a, b = 0, len(x)
    for p, q in 곳:
        if p == 0: a = q
        if q >= len(x) - K.WIN: b = p
    if b <= a: 멈춤(f'{cid}: 소리 난 데가 없다')
    return a, b


def 기록(D, cid):
    j, m = D / f'{cid}.json', D / f'{cid}.mp3'
    if not j.exists() or not m.exists(): 멈춤(f'{cid}: 음성이 없다({D})')
    r = json.loads(j.read_text(encoding='utf-8'))
    if 'alignment' not in r: 멈춤(f'{cid}: 글자 시각이 없는 음성이다')
    if ''.join(r['alignment'][C]) != r['said']: 멈춤(f'{cid}: 글자 시각의 글이 said와 다르다')
    if r.get('cuts') or r.get('spliced') or r.get('이은'): 멈춤(f'{cid}: 이미 손본 음성이다')
    return r, K.읽기(m)


def 잇기(D, ids, 쉼):
    out, ch, st, en, 이은, first = array('h'), [], [], [], [], None
    texts, saids, cred, last = [], [], 0, None
    for n, cid in enumerate(ids):
        r, x = 기록(D, cid); a, b = 소리난데(x, cid); al = r['alignment']
        if first is None: first = r; lo = 0
        else:
            if (r['read_as'], r['comma_pause']) != (first['read_as'], first['comma_pause']): 멈춤(f'{cid}: read_as · comma_pause가 앞 큐와 다르다')
            lo = max(0, a - K.PAD); 끝 = len(out) / SR
            out.extend(array('h', bytes(2 * max(0, 쉼 * SR // 1000 - 2 * K.PAD)))); ch.append(' '); st.append(끝); en.append(len(out) / SR)
        hi = len(x) if n == len(ids) - 1 else min(len(x), b + K.PAD); off = len(out) / SR - lo / SR
        이은.append({'id': cid, 'from_ms': round(len(out) / SR * 1000), 'duration_ms': r['duration_ms'], 'credits': r['credits']})
        끝초 = (len(out) + hi - lo) / SR
        ch += al[C]; st += [min(끝초, max(len(out) / SR, t + off)) for t in al[S]]; en += [min(끝초, max(len(out) / SR, t + off)) for t in al[E_]]
        out.extend(x[lo:hi]); texts.append(r['text']); saids.append(r['said']); cred += r['credits']; last = r
    rec = {**first, 'text': ' '.join(texts), 'said': ' '.join(saids), 'duration_ms': round(len(out) / SR * 1000), 'credits': cred, 'alignment': {C: ch, S: [round(t, 3) for t in st], E_: [round(t, 3) for t in en]}, 'next_text': last['next_text'], '이은': 이은}
    rec.pop('끝소리', None)
    if last.get('끝소리'): rec['끝소리_끝큐'] = last['끝소리']
    return [(ids[0], rec, out)]


def 나누기(D, cid, 뒤, 앞끝):
    r, x = 기록(D, cid); al = r['alignment']; said = r['said']
    if said.count(앞끝) != 1: 멈춤(f'{cid}: 「{앞끝}」이 said에 한 번이 아니다')
    i = said.index(앞끝) + len(앞끝)
    if said[i:i + 1] != ' ' or r['text'].count(앞끝) != 1: 멈춤(f'{cid}: 「{앞끝}」 뒤에서 나눌 수 없다(문장 뒤 빈칸이 없거나 큐 글에 그 글이 없다)')
    곳 = [(p, q) for p, q in K._조용한_곳들(x) if q / SR > al[E_][i - 2] - 0.05 and p / SR < al[S][i + 1] + 0.05]
    if not 곳: 멈춤(f'{cid}: 나눌 자리에 조용한 곳이 없다')
    p, q = max(곳, key=lambda k: k[1] - k[0]); mid = (p + q) // 2; t = mid / SR; k = r['text'].index(앞끝) + len(앞끝); n1 = i / len(said)
    둘 = []
    for 이름, sa, tx, xx, a, off, cr, pv, nx in ((cid, said[:i], r['text'][:k], x[:mid], 0, 0.0, round(r['credits'] * n1), r['previous_text'], said[i + 1:][:400]), (뒤, said[i + 1:], r['text'][k + 1:], x[mid:], i + 1, t, r['credits'] - round(r['credits'] * n1), said[:i][-400:], r['next_text'])):
        L = len(xx) / SR; cut = lambda v: [round(min(L, max(0.0, w - off)), 3) for w in v[a:a + len(sa)]]
        둘.append((이름, {**{k2: v for k2, v in r.items() if k2 != '끝소리'}, 'id': 이름, 'text': tx, 'said': sa, 'duration_ms': round(L * 1000), 'credits': cr, 'alignment': {C: al[C][a:a + len(sa)], S: cut(al[S]), E_: cut(al[E_])}, 'previous_text': pv, 'next_text': nx, '나눈': {'id': cid, 'at_ms': round(t * 1000)}}, xx))
    if r.get('끝소리'): 둘[1][1]['끝소리_나누기전'] = r['끝소리']
    return 둘


def main(argv):
    시험 = '--시험' in argv; D, 보관, 일 = [Path(a) for a in argv if a != '--시험']; out, 쓴 = [], []
    for j in json.loads(일.read_text(encoding='utf-8')):
        ids = j['잇기'] if '잇기' in j else [j['나누기']]
        if set(ids) & set(쓴): 멈춤(f'같은 큐를 두 일감이 쓴다: {ids}')
        쓴 += ids
        if '나누기' in j and (D / f"{j['뒤']}.json").exists(): 멈춤(f"새 이름 {j['뒤']}의 음성이 이미 있다")
        out += 잇기(D, ids, j.get('쉼_ms', 900)) if '잇기' in j else 나누기(D, j['나누기'], j['뒤'], j['앞끝'])
    for cid, rec, x in out:
        ch = K._시각_꼴(rec['alignment'], cid, len(x))[0]
        if ''.join(ch) != rec['said']: 멈춤(f'{cid}: 이은 글자 시각의 글이 said와 다르다')
        print(cid, round(len(x) / SR, 1), '초', len(rec['said']), '자', rec['credits'], '크레딧', ' + '.join(p['id'] for p in rec.get('이은', [])) or f"나눔 {rec['나눈']['at_ms']}ms")
    if 시험: return
    보관.mkdir(parents=True, exist_ok=True); 겹 = [c for c in 쓴 if (보관 / f'{c}.json').exists()]
    if 겹: 멈춤(f'보관 폴더에 이미 있다: {겹}')
    for c in 쓴:
        for e in ('.mp3', '.json'): (D / (c + e)).rename(보관 / (c + e))
    for cid, rec, x in out:
        K.쓰기(x, D / f'{cid}.mp3'); (D / f'{cid}.json').write_text(json.dumps(rec, ensure_ascii=False), encoding='utf-8')
    print('쓴 큐', len(out), '· 보관', len(쓴))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main(sys.argv[1:])
