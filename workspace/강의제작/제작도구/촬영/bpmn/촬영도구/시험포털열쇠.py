# -*- coding: utf-8 -*-
"""시험용 포털(시험포털.sh)의 .env에 중계 키를 넣고 뺀다. 키 값은 화면 · 기록 어디에도 내지 않는다.
  <py> 시험포털열쇠.py <포털 폴더> 넣기 <키 파일>   키 파일에서 LLM_API_KEY 한 줄만 읽어 넣는다
  <py> 시험포털열쇠.py <포털 폴더> 빼기             비운다(켜진 컨테이너는 그대로 돈다)
  <py> 시험포털열쇠.py <포털 폴더> 쓴돈 <키 파일>   그 키가 중계에서 지금까지 쓴 금액만 묻는다(AI를 부르지 않는다)"""
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path


def key_of(path):
    found = re.findall(r"(?m)^\s*(?:export\s+)?LLM_API_KEY\s*=\s*[\"']?([^\"'\s#]+)", Path(path).read_text(encoding="utf-8-sig"))
    if len(found) != 1:
        sys.exit(f"{path}: LLM_API_KEY 줄이 {len(found)}개다(하나여야 한다)")
    return found[0]


def put(portal, value):
    sys.path.insert(0, str(portal / "scripts"))
    import hyd_env                                                        # 시작 파일이 쓰는 .env 해석기 한 벌
    env = portal / ".env"
    if not env.exists():
        env.write_bytes((portal / ".env.example").read_bytes())
    hyd_env.write_updates(env, {"LLM_API_KEY": value})
    if bool(hyd_env.read(env).get("LLM_API_KEY", "").strip()) != bool(value):
        sys.exit("시험용 포털 .env를 고치지 못했다")


def spend(portal, path):
    relay = re.search(r"LLM_RELAY_URL:\s*(https://\S+)", (portal / "compose.yaml").read_text(encoding="utf-8"))[1].strip("\"'")
    req = urllib.request.Request(relay + "/key/info", headers={"Authorization": f"Bearer {key_of(path)}", "User-Agent": "spend-check"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            info = json.loads(r.read()).get("info") or {}
    except urllib.error.HTTPError as e:
        sys.exit(f"중계가 {e.code}로 답했다")
    print(f"쓴 금액 {info.get('spend')} 달러 · 한도 {info.get('max_budget')} · 모델 {info.get('models')}")


if __name__ == "__main__":
    a = sys.argv[1:]; P = Path(a[0]) if a else None
    if not P or not (P / ".hyd-runtime/project.json").is_file():
        sys.exit(__doc__ if not P else f"{P}: 시험용 포털 폴더가 아니다")
    if a[1:2] == ["넣기"] and len(a) == 3:
        put(P, key_of(a[2])); print("시험용 포털 .env에 키를 넣었다(값은 내지 않음)")
    elif a[1:] == ["빼기"]:
        if (P / ".env").exists():
            put(P, "")
        print("시험용 포털 .env에 키가 없다")
    elif a[1:2] == ["쓴돈"] and len(a) == 3:
        spend(P, a[2])
    else:
        sys.exit(__doc__)
