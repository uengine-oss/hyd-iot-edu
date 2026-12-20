"""유튜브 일부 공개 올리기(배포 B-2).

언제: 확정 영상 mp4를 사용자 채널에 「일부 공개 · 아동용 아님」으로 올리고 제목을 대조할 때.
무엇: 표준 라이브러리만 쓴다(YouTube Data API v3, OAuth 데스크톱 클라이언트, 이어 올리기).
  인증   <py> workspace/강의제작/제작도구/배포/유튜브.py 인증
         작업/_로컬/배포/유튜브_클라이언트.json(Google Cloud에서 받은 데스크톱 OAuth 클라이언트)을 읽어
         동의 주소를 브라우저로 열고, 사용자가 로그인 · 동의하면 갱신 토큰을 작업/_로컬/배포/유튜브토큰.json에 쓴다.
  올리기 <py> workspace/강의제작/제작도구/배포/유튜브.py 올리기 <mp4> --제목 "1-1 이론 · 지식 자산화" [--설명 "…"] [--dry]
         일부 공개(unlisted) · 아동용 아님 · 교육 분류(27) · 구독자 알림 끔(notifySubscribers=false)으로 올리고, 받은 영상 id를 작업/_로컬/배포/영상제목.json에 더한 뒤
         oEmbed 제목을 대조한다. --dry는 네트워크 없이 올릴 파일 · 크기 · 제목만 찍는다.
  대조   <py> workspace/강의제작/제작도구/배포/유튜브.py 대조 <영상 id> --제목 "…"
  지우기 <py> workspace/강의제작/제작도구/배포/유튜브.py 지우기 <영상 id> --제목 "…"
         새 판으로 바꾼 옛 영상을 완전삭제한다(되돌릴 수 없다 — 작업자는 그 영상 이름을 대고 사용자 승인을 받은 뒤에만 돌린다, 배포 길 11).
         지우기 전에 oEmbed 제목이 --제목과 같고 채널이 강의 채널인지 대조하고, 지운 뒤 그 주소가 404인지 확인하며, 주소표에서 그 id를 뺀다.
         영상 id가 「-」로 시작하면 옵션으로 읽혀 멈추므로 `지우기 --제목 "…" -- -XrEE…`처럼 id 앞에 `--`를 둔다(대조 · 제목바꾸기도 같다, 2026-11-27).
  제목바꾸기 <py> workspace/강의제작/제작도구/배포/유튜브.py 제목바꾸기 <영상 id> --제목 "지금 제목" --새제목 "새 제목"
         수업 차례가 바뀌어 이미 낸 영상의 번호(N-M)만 바뀔 때 쓴다. 지금 제목과 채널을 대조한 뒤 snippet의 제목만 바꾸고
         (설명 · 분류 · 태그 · 언어는 받은 값을 그대로 다시 보낸다), oEmbed 제목이 새 제목이 될 때까지 대조하고 주소표의 제목을 고친다.
비밀: 클라이언트 비밀값과 토큰은 화면에 찍지 않고 git 밖 작업/_로컬/배포/에만 둔다. 게시는 외부 공개이므로 작업자는 올리기 전에
  파일 · 제목 목록으로 사용자 승인을 받는다(배포 B-6).
"""
import argparse, base64, hashlib, http.client, http.server, json, secrets, sys, threading, time, urllib.error, urllib.parse, urllib.request, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL = ROOT / "작업" / "_로컬" / "배포"
CLIENT = LOCAL / "유튜브_클라이언트.json"
TOKEN = LOCAL / "유튜브토큰.json"
TITLES = LOCAL / "영상제목.json"
CHANNEL = LOCAL / "유튜브채널.txt"  # 강의 채널 이름 한 줄(예: 브랜드 계정 채널). 있으면 올린 영상의 채널을 대조한다
SCOPE = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl"  # 올리기 + 지우기
CHUNK = 8 * 1024 * 1024  # 256 KiB의 배수


def fail(msg):
    sys.exit(f"유튜브.py: {msg}")


def client():
    if not CLIENT.exists():
        fail(f"{CLIENT}가 없다 — Google Cloud 콘솔 「API 및 서비스 → 사용자 인증 정보」에서 데스크톱 앱 OAuth 클라이언트의 JSON을 받아 이 자리에 둔다")
    c = json.loads(CLIENT.read_text(encoding="utf-8")).get("installed")
    if not c:
        fail(f"{CLIENT}: 「installed」 항목이 없다 — 클라이언트 종류가 「데스크톱 앱」이어야 한다")
    return c["client_id"], c["client_secret"]


def post_form(url, fields):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode(), method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        fail(f"{url} {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")


def cmd_auth(_):
    cid, csec = client()
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    got = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got.update({k: v[0] for k, v in q.items()})
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write("동의를 받았습니다. 이 창을 닫아도 됩니다.".encode("utf-8"))

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    redirect = f"http://127.0.0.1:{srv.server_port}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "code_challenge": challenge,
        "code_challenge_method": "S256", "state": state})
    print("브라우저에서 YouTube 채널 계정으로 로그인하고 동의한다. 창이 열리지 않으면 이 주소를 연다:\n" + url, flush=True)
    webbrowser.open(url)
    t = threading.Thread(target=srv.handle_request, daemon=True); t.start(); t.join(timeout=600)
    srv.server_close()
    if got.get("state") != state or "code" not in got:
        fail(f"동의를 받지 못했다({got.get('error', '10분 안에 응답 없음')})")
    tok = post_form("https://oauth2.googleapis.com/token", {
        "client_id": cid, "client_secret": csec, "code": got["code"], "code_verifier": verifier,
        "grant_type": "authorization_code", "redirect_uri": redirect})
    if "refresh_token" not in tok:
        fail("갱신 토큰이 오지 않았다 — 계정의 「서드 파티 액세스」에서 이 앱을 지운 뒤 다시 인증한다")
    LOCAL.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(json.dumps({"refresh_token": tok["refresh_token"], "scope": tok.get("scope"),
                                 "받은 때": time.strftime("%Y-%m-%d %H:%M")}, ensure_ascii=False), encoding="utf-8")
    print(f"토큰을 {TOKEN}에 썼다(범위 {tok.get('scope')})")


def access_token():
    if not TOKEN.exists():
        fail(f"{TOKEN}가 없다 — 먼저 「인증」을 돌린다")
    cid, csec = client()
    rt = json.loads(TOKEN.read_text(encoding="utf-8"))["refresh_token"]
    return post_form("https://oauth2.googleapis.com/token", {
        "client_id": cid, "client_secret": csec, "refresh_token": rt, "grant_type": "refresh_token"})["access_token"]


def oembed(vid):
    u = "https://www.youtube.com/oembed?" + urllib.parse.urlencode({"url": f"https://youtu.be/{vid}", "format": "json"})
    for _ in range(12):
        try:
            with urllib.request.urlopen(u, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError:
            time.sleep(10)  # 막 올린 영상은 처리 중이라 잠시 404를 돌려준다
    fail(f"{vid}: oEmbed가 2분 동안 제목을 돌려주지 않는다 — Studio에서 처리 상태를 본다")


def cmd_check(a):
    d = oembed(a.id)
    if d["title"] != a.제목:
        fail(f"{a.id}: 유튜브 제목 「{d['title']}」이 제목표 「{a.제목}」과 다르다")
    # 강의 채널(작업/_로컬/배포/유튜브채널.txt)과 다른 채널에 올라갔으면 실패한다 — 계정 기본 채널로 잘못 올라간 일이 있었다(2026-11-12)
    if CHANNEL.exists() and d["author_name"] != CHANNEL.read_text(encoding="utf-8").strip():
        fail(f"{a.id}: 채널 「{d['author_name']}」에 올라갔다 — 강의 채널 「{CHANNEL.read_text(encoding='utf-8').strip()}」이 아니다. 인증을 다시 받아 계정 선택 화면에서 강의 채널을 고른다")
    print(f"{a.id}: 제목 일치 「{d['title']}」 · 채널 「{d['author_name']}」")


def cmd_delete(a):
    cmd_check(a)  # 제목 · 채널이 다르면 여기서 멈춘다
    tok = access_token()
    c = http.client.HTTPSConnection("www.googleapis.com", timeout=120)
    c.request("DELETE", "/youtube/v3/videos?" + urllib.parse.urlencode({"id": a.id}), headers={"Authorization": f"Bearer {tok}"})
    r = c.getresponse(); txt = r.read().decode("utf-8", "replace"); c.close()
    if r.status == 403 and "insufficient" in txt.lower():
        fail(f"{a.id}: 토큰에 지우기 권한이 없다 — 「인증」을 다시 돌려 강의 채널로 동의한다")
    if r.status != 204:
        fail(f"{a.id}: 지우기 {r.status}: {txt[:300]}")
    u = "https://www.youtube.com/oembed?" + urllib.parse.urlencode({"url": f"https://youtu.be/{a.id}", "format": "json"})
    for _ in range(6):
        try:
            urllib.request.urlopen(u, timeout=30).close(); time.sleep(5)
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404):
                break
    else:
        fail(f"{a.id}: 지우기 응답은 204인데 주소가 아직 열린다 — Studio에서 확인한다")
    if TITLES.exists():
        titles = json.loads(TITLES.read_text(encoding="utf-8"))
        if titles.pop(a.id, None) is not None:
            TITLES.write_text(json.dumps(titles, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"지움: {a.id} 「{a.제목}」 — 주소가 닫힌 것을 확인함")


def api(method, path, tok, body=None):
    c = http.client.HTTPSConnection("www.googleapis.com", timeout=120)
    c.request(method, path, body=None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8"),
              headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"})
    r = c.getresponse(); txt = r.read().decode("utf-8", "replace"); c.close()
    if r.status != 200:
        fail(f"{method} {path.split('?')[0]} {r.status}: {txt[:300]}")
    return json.loads(txt)


def cmd_retitle(a):
    cmd_check(a)  # 지금 제목 · 채널이 다르면 여기서 멈춘다
    tok = access_token()
    items = api("GET", "/youtube/v3/videos?" + urllib.parse.urlencode({"part": "snippet", "id": a.id}), tok).get("items", [])
    if len(items) != 1:
        fail(f"{a.id}: 영상 정보를 받지 못했다(받은 수 {len(items)})")
    old = items[0]["snippet"]
    # videos.update는 snippet에서 빠진 설명 · 태그 · 언어를 지우므로, 받은 값을 그대로 다시 보내고 제목만 바꾼다
    snip = {k: old[k] for k in ("description", "categoryId", "tags", "defaultLanguage", "defaultAudioLanguage") if k in old}
    snip["title"] = a.새제목
    got = api("PUT", "/youtube/v3/videos?part=snippet", tok, {"id": a.id, "snippet": snip})
    if got["snippet"]["title"] != a.새제목:
        fail(f"{a.id}: 바꾼 응답의 제목이 「{got['snippet']['title']}」이다")
    for _ in range(12):  # oEmbed는 잠시 옛 제목을 돌려줄 수 있다
        if oembed(a.id)["title"] == a.새제목:
            break
        time.sleep(10)
    else:
        fail(f"{a.id}: 2분이 지나도 oEmbed 제목이 「{a.새제목}」이 아니다 — Studio에서 확인한다")
    if TITLES.exists():
        titles = json.loads(TITLES.read_text(encoding="utf-8"))
        titles[a.id] = a.새제목
        TITLES.write_text(json.dumps(titles, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"제목 바꿈: {a.id} 「{a.제목}」 → 「{a.새제목}」 — oEmbed 대조 일치")


def put_chunk(loc, sess, data, start, size):
    end = start + len(data) - 1
    for attempt in range(5):
        try:
            c = http.client.HTTPSConnection(loc.netloc, timeout=300)
            c.request("PUT", sess, body=data, headers={"Content-Length": str(len(data)),
                                                        "Content-Range": f"bytes {start}-{end}/{size}"})
            r = c.getresponse(); txt = r.read().decode("utf-8", "replace"); rng = r.getheader("Range"); c.close()
            return r.status, txt, rng
        except (OSError, http.client.HTTPException) as e:
            if attempt == 4:
                fail(f"{start} 바이트에서 연결이 다섯 번 끊겼다: {e}")
            time.sleep(5 * (attempt + 1))


def cmd_upload(a):
    f = Path(a.mp4)
    if not f.is_file():
        fail(f"{f}가 없다")
    size = f.stat().st_size
    meta = {"snippet": {"title": a.제목, "description": a.설명 or "", "categoryId": "27", "defaultLanguage": "ko"},
            "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False, "embeddable": True}}
    print(f"올릴 것: {f.name} · {size / 1e6:.1f} MB · 제목 「{a.제목}」 · 일부 공개 · 아동용 아님")
    if a.dry:
        return
    tok = access_token()
    c = http.client.HTTPSConnection("www.googleapis.com", timeout=120)
    c.request("POST", "/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=false",
              body=json.dumps(meta, ensure_ascii=False).encode("utf-8"), headers={
                  "Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                  "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"})
    r = c.getresponse(); txt = r.read().decode("utf-8", "replace"); location = r.getheader("Location"); c.close()
    if r.status != 200 or not location:
        fail(f"올리기 시작 {r.status}: {txt[:400]}")
    loc = urllib.parse.urlparse(location)
    sess = loc.path + "?" + loc.query
    sent, result = 0, None
    with f.open("rb") as fh:
        while result is None:
            fh.seek(sent)
            status, txt, rng = put_chunk(loc, sess, fh.read(CHUNK), sent, size)
            if status in (200, 201):
                result = json.loads(txt)
            elif status == 308:
                sent = int(rng.split("-")[1]) + 1 if rng else 0
                print(f"  {sent * 100 // size}%", flush=True)
            else:
                fail(f"{sent} 바이트에서 {status}: {txt[:400]}")
    vid = result["id"]
    privacy = result.get("status", {}).get("privacyStatus")
    if privacy != "unlisted":
        fail(f"{vid}: 공개 상태가 {privacy}로 올라갔다 — Studio에서 바로 「일부 공개」로 바꾼다")
    titles = json.loads(TITLES.read_text(encoding="utf-8")) if TITLES.exists() else {}
    titles[vid] = a.제목
    TITLES.write_text(json.dumps(titles, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"올림: {vid} · 일부 공개 · 주소표 {TITLES.name}에 더함")
    a.id = vid
    cmd_check(a)


def main():
    p = argparse.ArgumentParser(description="유튜브 일부 공개 올리기(배포 B-2)")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("인증").set_defaults(fn=cmd_auth)
    u = s.add_parser("올리기"); u.add_argument("mp4"); u.add_argument("--제목", required=True)
    u.add_argument("--설명"); u.add_argument("--dry", action="store_true"); u.set_defaults(fn=cmd_upload)
    k = s.add_parser("대조"); k.add_argument("id"); k.add_argument("--제목", required=True); k.set_defaults(fn=cmd_check)
    d = s.add_parser("지우기"); d.add_argument("id"); d.add_argument("--제목", required=True); d.set_defaults(fn=cmd_delete)
    t = s.add_parser("제목바꾸기"); t.add_argument("id"); t.add_argument("--제목", required=True); t.add_argument("--새제목", required=True)
    t.set_defaults(fn=cmd_retitle)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
