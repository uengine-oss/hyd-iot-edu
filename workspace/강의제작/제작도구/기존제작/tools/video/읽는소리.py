"""음성에 보낼 글로 바꾸기(said) — 이론 강의 영상과 실습 영상이 함께 쓰는 한 벌.
언제: 강사 복제 음성을 사거나, 음성 캐시 이름 · 견적을 낼 때 대본 · 큐 글을 음성에 보낼 글로 바꾼다(이론 강의영상.py · 실습 촬영도구/voice.py가 부른다).
      산 음성의 글자 시각(보낸 글 기준)을 큐 글 자리로 되돌릴 때 said_자리를 부른다(실습 vscode 촬영도구/말시각.py).
쓰는 법(파이썬에서 불러 쓴다 — 명령으로 돌리지 않는다):
    from 읽는소리 import said, said_자리
    said(글, "이론")                                                  # 이론 대본의 구획 글
    said(글, "실습", read_as=큐파일.get("read_as") or {}, comma_pause=큐파일.get("comma_pause_before_english") is True)
    said_자리(글, "실습", read_as=…, comma_pause=…)   # (said와 같은 글, said 글자마다 그 글자가 나온 큐 글 자리 [시작, 끝))

- 왜 바꾸나: eleven_v4가 「DB」를 영어 철자처럼 끊어 읽고(사용자 2026-11-20 「DB를 왜 끊어서 말하지」 · 11-26 「DB 발음이 … 어색하던데」),
  밑줄을 「underscore」로 소리 낸다(옛 Neo4j 음성 MONITORED_BY → 「Monitored underscore by」, 2026-11-20 받아쓰기). 그래서 대본 · 큐 글(화면 글자)은 그대로 두고
  음성에 보낼 때만 바꾼다.
- 두 꼴은 각 도구가 지금까지 보낸 글과 바이트까지 같은 글을 낸다. 음성 캐시가 보낸 글로 맞춰져 있어(이론은 캐시 이름, 실습은 기록의 said) 한 글자만 달라도
  이미 산 음성을 다시 사기 때문이다. 그래서 꼴 사이의 차이는 지우지 않고 꼴로 가른다.
  꼴 「이론」: ① READ_AS_이론의 낱말(앞뒤가 영문자가 아닌 자리)을 그 소리로 ② 밑줄로 이은 이름을 낱말마다 첫 글자만 대문자로 띄운다(HAS_COMPONENT → Has Component).
    받은 글자 시각을 원래 글자에 하나씩 되돌려 붙이므로 바꾼 뒤 글자 수가 같아야 하고(다르면 멈춘다), 그래서 READ_AS_이론의 짝도 글자 수가 같아야 한다(다르면 불러올 때 멈춘다).
  꼴 「실습」: ① 큐 파일 read_as의 낱말(앞뒤가 영문자가 아닌 자리)을 그 소리로 — 쉼표 처리보다 먼저라, 바꾼 낱말 앞 쉼표는 말줄임표가 되지 않는다
    ② comma_pause면 쉼표 바로 뒤에 영어 낱말이 오는 「, 」를 「... 」로 — eleven_v4는 쉼표에서 거의 쉬지 않고 말줄임표에서 0.45초쯤 쉬어서, 대본이 꾸밈말 뒤 영어 낱말을
    떼어 들리게 둔 쉼표다(큐 파일 comma_pause_before_english) ③ 밑줄 이름은 이론과 같이 띄우고, 붙여 쓴 이름은 띄운다(StateVariable → State Variable).
    대문자로만 된 낱말은 그대로 둔다(CREATE · ORDER BY는 낱말로 읽히고, 약어 GQL · MCP를 고치면 글자로 읽을 것이 낱말이 된다). 글자 수는 달라지므로,
    받은 글자 시각을 큐 글로 되돌릴 때는 said_자리가 바꾼 덩어리마다 원래 자리를 붙여 준다(글자 수가 다른 덩어리는 덩어리 안 글자가 모두 그 덩어리의 자리를 받는다).
- 꼴에 맞지 않는 인자는 멈춘다: 모르는 꼴, 이론에 read_as · comma_pause, 실습에 read_as가 {글자: 소리} 꼴이 아님(빈 글자 · 글이 아닌 값), comma_pause가 참 · 거짓이 아님.
"""
import re

READ_AS_이론 = {"DB": "디비"}   # 이론 대본을 음성에 보낼 때만 바꾸는 소리. 글자 수가 같은 짝만 둔다
if any(len(k) != len(v) for k, v in READ_AS_이론.items()):
    raise SystemExit(f"읽는소리.py: READ_AS_이론의 짝은 글자 수가 같아야 한다(받은 글자 시각을 원래 글자로 되돌린다): {READ_AS_이론}")

_밑줄_이름 = r"[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+"


def _띄운_이름(w):
    """밑줄로 이은 이름을 낱말마다 첫 글자만 대문자로 띄운다(HAS_COMPONENT → Has Component). _밑줄_이름에 맞은 이름에는 빈 조각이 없다."""
    return " ".join(x.capitalize() for x in w.split("_") if x)


def _소리로(text, read_as):
    for k, v in read_as.items():
        text = re.sub(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])", v, text)
    return text


def _실습_낱말(m):
    w = m.group(0)
    if "_" in w:
        return _띄운_이름(w)
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", w)


def said(text, 꼴, read_as=None, comma_pause=False):
    """음성에 보내는 글(머리말). 꼴은 「이론」 또는 「실습」이다."""
    if not isinstance(text, str):
        raise SystemExit(f"읽는소리.said: 글이 아니다({type(text).__name__})")
    if 꼴 == "이론":
        if read_as is not None or comma_pause is not False:
            raise SystemExit("읽는소리.said: 꼴 「이론」은 read_as · comma_pause를 받지 않는다(이론의 읽는 소리 표는 READ_AS_이론 하나다)")
        s = _소리로(text, READ_AS_이론)
        s = re.sub(_밑줄_이름, lambda m: _띄운_이름(m.group(0)), s)
        if len(s) != len(text):
            raise SystemExit(f"음성에 보낼 글의 글자 수가 대본과 다르다({len(text)} → {len(s)}): {text[:60]}")
        return s
    if 꼴 == "실습":
        if not isinstance(read_as, dict) or not all(isinstance(k, str) and k and isinstance(v, str) for k, v in read_as.items()):
            raise SystemExit(f"읽는소리.said: 꼴 「실습」의 read_as는 {{글자: 읽는 소리}}(빈 글자 없이)로 준다 — 큐 파일에 없으면 {{}}: {read_as!r}")
        if not isinstance(comma_pause, bool):
            raise SystemExit(f"읽는소리.said: comma_pause는 참 · 거짓으로 준다(큐 파일 comma_pause_before_english is True): {comma_pause!r}")
        s = _소리로(text, read_as)
        if comma_pause:
            s = re.sub(r", (?=[A-Za-z])", "... ", s)
        return re.sub(_밑줄_이름 + r"|[A-Za-z]+", _실습_낱말, s)
    raise SystemExit(f"읽는소리.said: 모르는 꼴 {꼴!r} — 「이론」 또는 「실습」")


def _바꿈_자리(pattern, repl, s, 자리):
    """re.sub(pattern, repl, s)와 같은 바꿈을 하면서, 바꾼 글의 글자마다 원래 text 자리 [시작, 끝)를 옮겨 붙인다.
    바꾼 덩어리는 앞뒤 글자 수가 같으면 한 글자씩 짝짓고, 다르면 덩어리 안 글자가 모두 그 덩어리의 text 자리를 받는다."""
    out, new, pos = [], [], 0
    for m in re.finditer(pattern, s):
        a, b = m.span()
        r = repl(m) if callable(repl) else m.expand(repl)   # 글 repl은 re.sub처럼 틀로 푼다
        out.append(s[pos:a]); new.extend(자리[pos:a])
        if len(r) == b - a:
            new.extend(자리[a:b])
        else:
            new.extend([(자리[a][0], 자리[b - 1][1])] * len(r))
        out.append(r); pos = b
    out.append(s[pos:]); new.extend(자리[pos:])
    return "".join(out), new


def said_자리(text, 꼴, read_as=None, comma_pause=False):
    """said(text, 꼴, read_as, comma_pause)와 같은 글 s와, s의 글자마다 그 글자가 나온 text 자리 [시작, 끝)의 목록을 돌려준다(len(자리) == len(s)).
    바꾸지 않은 글자는 (i, i + 1)이다. 바꾼 덩어리(읽는 소리 · 쉼표 → 말줄임표 · 붙여 쓴 이름 띄우기)는 앞뒤 글자 수가 같으면(밑줄 이름 · DB → 디비) 한 글자씩 짝짓고,
    다르면 덩어리 안 글자가 모두 그 덩어리의 text 자리를 받는다. 자리의 시작은 앞에서 뒤로 줄지 않는다.
    인자 검사와 바꾸는 규칙은 said()와 같고, 만든 s가 said()와 다르면 멈춘다(두 함수가 갈라지지 않게)."""
    s_want = said(text, 꼴, read_as=read_as, comma_pause=comma_pause)   # 인자 검사도 여기서 — 틀리면 said()가 멈춘다
    s, 자리 = text, [(i, i + 1) for i in range(len(text))]
    if 꼴 == "이론":
        for k, v in READ_AS_이론.items():
            s, 자리 = _바꿈_자리(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])", v, s, 자리)
        s, 자리 = _바꿈_자리(_밑줄_이름, lambda m: _띄운_이름(m.group(0)), s, 자리)
    else:   # 「실습」 — said()가 꼴을 이미 걸렀다
        for k, v in read_as.items():
            s, 자리 = _바꿈_자리(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])", v, s, 자리)
        if comma_pause:
            s, 자리 = _바꿈_자리(r", (?=[A-Za-z])", "... ", s, 자리)
        s, 자리 = _바꿈_자리(_밑줄_이름 + r"|[A-Za-z]+", _실습_낱말, s, 자리)
    if s != s_want or len(자리) != len(s):
        raise SystemExit(f"읽는소리.said_자리: 만든 글이 said()와 다르다 — 두 함수의 바꾸는 규칙이 갈라졌다: {text[:60]!r}")
    return s, 자리
