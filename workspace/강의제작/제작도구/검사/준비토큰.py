"""새 세션 하나가 일을 시작하기 전에 쌓은 입력 토큰을 그 세션의 대화 기록에서 잰다(실제 값).
언제: 지침 · 스킬 · CLAUDE.md를 바꾼 뒤, 새로 시작한 세션이 일을 시작하기 전에 실제로 읽은 양(컨텍스트)을 잴 때.
명령: <py> workspace/강의제작/제작도구/검사/준비토큰.py <세션 jsonl>   (jsonl은 ~/.claude/projects/D--work-study-hyd-iot-edu-system/<세션 id>.jsonl)
- 첫 응답: 첫 assistant 응답의 입력 토큰 합(input + cache_creation + cache_read) — 앱 기본 · CLAUDE.md · 시작 알림이 든 몫.
- 일 시작 전: Edit · Write · NotebookEdit을 처음 부른 응답의 입력 토큰 합 — 그때까지 읽은 지침 · 스킬 · 기록이 더해진 몫.
- 그 사이 Read로 연 파일을 차례대로, 그 Read 뒤 응답의 입력 토큰 합과 함께 찍는다(지침을 다 읽은 직후가 몇인지 본다). 편집이 한 번도 없으면 마지막 응답까지를 「일 시작 전」으로 본다고 밝힌다.
"""
import json
import sys

EDIT = {"Edit", "Write", "NotebookEdit"}


def total(u):
    return u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        raise SystemExit("쓰는 법: 준비토큰.py <세션 jsonl>")
    first = None
    reads = []          # [파일, 그 Read 뒤 응답의 입력 합, Read를 부른 응답 id] — 한 응답이 여러 줄로 기록되므로 다른 응답에서만 채운다
    last = None
    for line in open(sys.argv[1], encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("type") != "assistant" or r.get("isSidechain"):
            continue
        m = r["message"]
        u = m.get("usage") or {}
        if not u:
            continue
        t = total(u)
        mid = m.get("id")
        if first is None:
            first = t
        for rd in reads:
            if rd[1] is None and rd[2] != mid:
                rd[1] = t
        last = t
        for c in m.get("content", []):
            if c.get("type") != "tool_use":
                continue
            if c["name"] in EDIT:
                print(f"첫 응답 {first:,} · 일 시작 전(첫 편집 응답) {t:,} · 그 사이 Read {len(reads)}번")
                show(reads)
                return
            if c["name"] == "Read":
                reads.append([c.get("input", {}).get("file_path", "?"), None, mid])
    if first is None:
        raise SystemExit(f"{sys.argv[1]}: usage가 있는 assistant 응답이 없다")
    print(f"첫 응답 {first:,} · 편집 없음 — 마지막 응답 {last:,}까지를 일 시작 전으로 봄 · Read {len(reads)}번")
    show(reads)


def show(reads):
    for path, after, _ in reads:
        print(f"  {after:>9,}  {path}" if after else f"  {'—':>9}  {path}")


if __name__ == "__main__":
    main()
