"""언제: 사용자에게 보이는 실습 확인 HTML(흐름 HTML — `검사/초안html.py`, 화면과 대본의 HTML — `촬영/vscode/흐름html.py`)을 만들 때 그 도구가 머리에 넣는 글꼴과 바탕 모양. 두 도구가 이 한 곳을 쓰므로 회차 · 단계가 달라도 페이지 모양이 같다.

    from 확인꼴 import 머리, 바탕   # <head> 안에 머리를, <style> 맨 앞에 바탕을 넣고 그 뒤에 도구마다의 부품 모양을 잇는다

- 글꼴은 Pretendard(jsDelivr의 웹 글꼴)이고, 글꼴을 받지 못하는 곳에서는 운영체제 한글 글꼴(Apple SD Gothic Neo · 맑은 고딕)로 그린다.
- 색 · 둥글기 · 그림자는 `:root`의 변수로만 두고, 도구의 부품 모양은 그 변수를 쓴다. 색을 바꿀 때는 여기 한 곳만 고친다.
- 한글은 낱말 중간에서 줄을 바꾸지 않는다(`word-break: keep-all`) — 읽는 사람이 낱말을 끊어 읽지 않게 한다.
"""

머리 = ('<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>'
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">')

바탕 = '''
:root{
  --ink:#141821;--ink2:#3e4453;--muted:#6b7280;--line:#e6e8ee;--bg:#f4f5f8;--card:#fff;
  --accent:#4f46e5;--accent-soft:#f0f1ff;--accent-line:#dcdffd;--accent-ink:#3730a3;
  --ok:#047857;--ok-soft:#effcf6;--ok-line:#c9efdc;--ok-ink:#065f46;
  --warn-soft:#fff8ee;--warn-line:#fbdcb4;--bad:#b91c1c;--bad-soft:#fef3f2;--bad-line:#fbd0cc;
  --radius:18px;--radius-s:12px;
  --shadow:0 1px 2px rgba(17,24,39,.04),0 8px 28px rgba(17,24,39,.06);
  --font:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif;
  --mono:"JetBrains Mono","D2Coding",Consolas,"SFMono-Regular",monospace;
}
*{box-sizing:border-box}
html{background:var(--bg);-webkit-text-size-adjust:100%}
body{max-width:880px;margin:0 auto;padding:64px 24px 96px;color:var(--ink);font-family:var(--font);font-size:16.5px;line-height:1.78;
  letter-spacing:-.011em;word-break:keep-all;overflow-wrap:break-word;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
h1{font-size:34px;line-height:1.28;font-weight:800;letter-spacing:-.032em;margin:0 0 14px}
h2{font-size:23px;line-height:1.4;font-weight:760;letter-spacing:-.022em}
h3{font-size:18.5px;line-height:1.45;font-weight:700;letter-spacing:-.016em}
p{margin:10px 0}
strong,b{font-weight:700;color:var(--ink)}
a{color:var(--accent);text-underline-offset:3px}
code{font-family:var(--mono);font-size:.86em;background:#f1f2f6;border:1px solid #e8e9ef;padding:1px 6px;border-radius:6px}
ul,ol{padding-left:1.3em} li{margin:6px 0} li::marker{color:var(--muted)}
table{border-collapse:separate;border-spacing:0;width:100%;font-size:15px;background:var(--card);border:1px solid var(--line);border-radius:var(--radius-s);overflow:hidden;margin:16px 0 22px}
th,td{padding:11px 14px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
th{background:#f8f9fb;color:var(--ink2);font-size:14px;font-weight:650}
tr:last-child>td{border-bottom:0}
button{font:inherit}
::selection{background:#e0e3ff}
'''
