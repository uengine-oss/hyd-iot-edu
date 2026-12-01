"""드라이브 정리판의 원본 폴더를 산출물에서 모은다(배포 길 3의 앞 단계) — 계획에 적힌 차례 · 이름대로 복사하고, 가이드가 ZIP 안 가이드와 같은 바이트인지 본다(배포 B-4).
언제: 회차의 🧪 실습 자료를 처음 올리거나 새 판으로 바꾸기 전에. 다음은 드라이브정리.py <원본> <출력> --회차 NN이다.
명령: <py> workspace/강의제작/제작도구/배포/정리판원본.py <반> <NN> <원본 폴더>   — <원본>/<반>/<NN>회차/를 새로 만든다(있으면 지우고 다시 만든다)
계획: 이 폴더의 정리판원본.json {"<반>": {"<NN>": {"바탕": 산출물 회차 폴더(저장소 루트 기준), "파일": [[정리판 이름, 원본 | null, [ZIP, ZIP 안 이름의 끝] | null], …]}}}
  원본 · ZIP은 바탕 기준이다. 원본과 ZIP 짝이 둘 다 있으면 같은 바이트여야 하고, 원본이 null이면 ZIP 안 파일을 꺼낸다. 이름은 드라이브정리.py가 가르는 꼴(「NN 실습M 이름…」 · 랩 ZIP)이다.
  회차를 새로 낼 때 그 회차 줄을 더한다.
멈추는 때: 계획에 그 반 · 회차가 없음, 원본 · ZIP이 없음, ZIP 안에 그 이름으로 끝나는 파일이 하나가 아님, 가이드가 ZIP 안 가이드와 다름."""
import hashlib, json, shutil, sys, zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]                                 # 이 폴더 = workspace/강의제작/제작도구/배포


def fail(msg):
    sys.exit(f'정리판 원본 멈춤: {msg}')


def zip_member(zpath, suffix):
    if not zpath.is_file():
        fail(f'ZIP이 없다: {zpath}')
    with zipfile.ZipFile(zpath) as z:
        names = [n for n in z.namelist() if n.endswith(suffix)]
        if len(names) != 1:
            fail(f'{zpath.name}: 「{suffix}」로 끝나는 파일이 {len(names)}개 — 하나여야 한다')
        return z.read(names[0])


def sha(b):
    return hashlib.sha256(b).hexdigest()[:12]


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    course, nn, dst_root = argv
    plan = json.loads((HERE / '정리판원본.json').read_text(encoding='utf-8')).get(course, {}).get(nn)
    if not plan:
        fail(f'정리판원본.json에 {course} {nn}회차가 없다 — 그 회차 줄을 더한다')
    base = ROOT / plan['바탕']
    dst = Path(dst_root) / course / f'{nn}회차'
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    for name, src, inzip in plan['파일']:
        if src is None:
            data = zip_member(base / inzip[0], inzip[1])
        else:
            if not (base / src).is_file():
                fail(f'{name}: 원본이 없다: {base / src}')
            data = (base / src).read_bytes()
            if inzip:
                inner = zip_member(base / inzip[0], inzip[1])
                if inner != data:
                    fail(f'{name}: 산출물 가이드 {sha(data)} ≠ ZIP 안 가이드 {sha(inner)} — 다시 묶는다')
        (dst / name).write_bytes(data)
        print(f'{name} · {len(data) / 1e6:.2f}MB · sha256 {sha(data)}')


if __name__ == '__main__':
    main(sys.argv[1:])
