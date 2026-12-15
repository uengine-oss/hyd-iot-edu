"""언제: 학생 랩의 결과 화면(output/result.html — session2_feature · session3_shared · 4회차 app/ui · 5회차 agent_page가 그린다)의 글꼴과 모양을 정할 때. 랩들이 이 한 벌을 써서 회차가 달라도 화면 모양이 같다.

    from lab_theme import HEAD, CSS, TONE   # <head>에 HEAD, <style> 맨 앞에 CSS, 요약 띠 색은 TONE

- 글꼴은 Pretendard(jsDelivr의 웹 글꼴)이고, 받지 못하는 곳에서는 운영체제 한글 글꼴(Apple SD Gothic Neo · 맑은 고딕)로 그린다.
- 색 · 둥글기는 :root 변수로만 둔다. 판정처럼 값이 갈리는 칸은 꼬리표(.tag ok · bad · warn · info)로, 기대와 같은지는 .match · .miss로 그린다.
- 한글은 낱말 중간에서 줄을 바꾸지 않는다(word-break: keep-all). 줄에서 갈리면 안 되는 토막(SOP-COOL-13 · 70 % · 58.5 ℃)은 .nb로 묶는다.
- 영상으로 봐도 읽히게 칸 머리 · 표 아래 글 · 근거 문장은 작고 흐린 글씨로 두지 않는다.
- 여러 사실을 한 문장에 몰아 쓰지 않는다 — 한 칸에 여럿이면 .rule(하나씩) · .sub-line(그 아래 덧붙임), 알림의 자리(파일:줄)는 .where로 설명과 줄을 나누고, 요약 띠의 사실 여럿은 .facts(이름과 값을 칸으로)로 쓴다.
"""

HEAD = ('<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>'
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">')

# 요약 띠(lead)의 글자색 · 바탕색
TONE = {'ok': ('#065f46', '#eaf8f1'), 'stop': ('#9f1239', '#fdeef1'), 'info': ('#3730a3', '#eef0ff'), 'warn': ('#8a4b06', '#fff5e6')}

CSS = '''
:root{
  --ink:#141821;--ink2:#3e4453;--muted:#6b7280;--line:#e7e9ef;--bg:#f4f5f8;--card:#fff;
  --accent:#4f46e5;--accent-soft:#eef0ff;--ok:#047857;--ok-soft:#eaf8f1;--bad:#be123c;--bad-soft:#fdeef1;--warn:#b45309;--warn-soft:#fff5e6;
  --radius:16px;--radius-s:10px;--shadow:0 1px 2px rgba(17,24,39,.04),0 6px 22px rgba(17,24,39,.05);
  --font:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif;
  --mono:"JetBrains Mono","D2Coding",Consolas,"SFMono-Regular","Malgun Gothic","Apple SD Gothic Neo",monospace;
}
*{box-sizing:border-box}
html{background:var(--bg)}
body{margin:0;color:var(--ink);font-family:var(--font);font-size:16px;line-height:1.65;letter-spacing:-.01em;word-break:keep-all;overflow-wrap:break-word;-webkit-font-smoothing:antialiased}
main{max-width:1280px;margin:0 auto;padding:40px 32px 80px}
h1{font-size:28px;line-height:1.3;font-weight:800;letter-spacing:-.03em;margin:0 0 6px}
.sub{color:var(--ink2);font-size:15px;margin:0 0 24px}
h2{font-size:19px;line-height:1.4;font-weight:750;letter-spacing:-.02em;margin:36px 0 12px}
.lead{border-radius:var(--radius);padding:18px 22px;font-size:19px;font-weight:750;letter-spacing:-.02em;margin:10px 0 8px;border:1px solid rgba(17,24,39,.05)}
.lead p{font-size:16px;font-weight:500;margin:6px 0 0;line-height:1.7}
.lead .facts{display:grid;grid-template-columns:repeat(4,auto);justify-content:start;gap:2px 32px} .fact{font-weight:650} .fact .k{font-weight:500;opacity:.8}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:18px 22px;margin:12px 0}
.card.stop{border-left:4px solid var(--bad)} .card.info{border-left:4px solid var(--accent)} .card.note{border-left:4px solid #9ca3af}
.card h3{font-size:17.5px;font-weight:700;margin:0 0 4px} .card .meta{color:var(--ink2);font-size:15px;margin:0 0 10px}
.card b.k{display:block;font-size:16.5px;margin-bottom:4px}
.card ul{margin:6px 0 0;padding-left:20px} .card li{margin:4px 0}
table{border-collapse:separate;border-spacing:0;width:100%;background:var(--card);border:1px solid var(--line);border-radius:var(--radius-s);overflow:hidden;margin:8px 0 14px;font-size:15px}
th,td{padding:12px 14px;text-align:left;vertical-align:top;border:0;border-bottom:1px solid var(--line)}
th{background:#f8f9fb;color:var(--ink2);font-size:14px;font-weight:700;white-space:nowrap;letter-spacing:0}
tr:last-child>td{border-bottom:0} tbody tr:hover>td{background:#fafbff}
td.src{color:var(--ink2);font-size:15px;background:#fafbfc;width:42%} td.slot{white-space:nowrap;font-weight:700;width:12%}
.note{color:var(--ink2);font-size:15px;margin:8px 0 0;line-height:1.7}
.nb{white-space:nowrap}
.sub-line{display:block;color:var(--ink2);font-size:14.5px;margin-top:2px}
.where{display:block;font-family:var(--mono);font-size:14px;color:var(--ink2);margin-bottom:1px}
.rule+.rule{margin-top:8px}
details{background:var(--card);border:1px solid var(--line);border-radius:var(--radius-s);padding:4px 18px;margin:14px 0}
details[open]{padding-bottom:12px}
summary{cursor:pointer;font-weight:650;font-size:15.5px;padding:10px 0;color:var(--ink2)}
code,.mono{font-family:var(--mono);font-size:.88em}
.tag{display:inline-block;padding:2px 10px;border-radius:999px;font-size:14px;font-weight:650;white-space:nowrap;line-height:1.6}
.tag.ok{background:var(--ok-soft);color:var(--ok)} .tag.bad{background:var(--bad-soft);color:var(--bad)}
.tag.warn{background:var(--warn-soft);color:var(--warn)} .tag.info{background:var(--accent-soft);color:var(--accent)}
.match{color:var(--ok);font-weight:750;white-space:nowrap} .miss{color:var(--bad);font-weight:750;white-space:nowrap}
.eyebrow{margin:0 0 4px;color:var(--accent);font-size:14.5px;font-weight:700}
.sub code{font-size:.92em;background:#e9ebf3;color:var(--ink);border-radius:6px;padding:2px 8px}
table.fit{width:auto;min-width:min(100%,560px)}
.kvs{display:flex;flex-wrap:wrap;gap:4px 28px;margin:4px 0 12px;color:var(--ink2);font-size:15px}
.kv .k{color:var(--muted);margin-right:8px}
li.more{color:var(--ink2)}
details h3{font-size:16px;margin:18px 0 6px}
.q h3{display:flex;align-items:baseline;gap:12px;font-size:17.5px;line-height:1.5;margin:0 0 14px}
.q h3 .no{flex:none;background:var(--accent);color:#fff;border-radius:999px;padding:0 12px;font-size:14px;font-weight:700;line-height:1.8}
.q .card{box-shadow:none;margin:10px 0} .q table{margin-bottom:2px}
.chain{display:flex;flex-wrap:wrap;align-items:center;gap:8px 10px;margin:0 0 14px}
.chain .cls{background:var(--accent-soft);border:1px solid #d9dcfd;border-radius:10px;padding:7px 14px;font-weight:700;color:#312e81}
.chain .cls small{display:block;font-weight:500;font-size:14px;color:var(--ink2);margin-top:1px}
.chain .rel{color:var(--ink2);font-size:14.5px;font-weight:600;white-space:nowrap}
.pairs th{width:28%;white-space:normal;font-size:14.5px} .pairs th .sub-line{font-weight:500;font-size:14px;color:var(--muted)}
.pairs td{font-size:15.5px} .pairs td.none{background:#fafbfc;color:var(--muted)}
.figure{margin:12px 0 8px;padding:24px;background:var(--card);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);overflow-x:auto}
.figure svg{display:block;margin:0 auto;max-width:100%;height:auto}
.sg-box{fill:#fff} .sg-head{fill:var(--accent-soft)} .sg-rule{stroke:#dfe2fb} .sg-frame{fill:none;stroke:#c3c8f2;stroke-width:1.5}
.sg-name{fill:#312e81} .sg-id{fill:var(--ink2)} .sg-attr{fill:var(--ink)} .sg-kind{fill:var(--muted)} .sg-req{fill:var(--ink2);font-weight:650} .sg-none{fill:var(--muted)}
.sg-edge{fill:none;stroke:#64748b;stroke-width:1.6;stroke-linejoin:round} .sg-arrow{fill:#64748b}
.sg-pill{fill:#fff;stroke:#d5d9e4} .sg-rel{fill:var(--ink)} .sg-card{fill:var(--muted)}
.bar{margin:12px 0 16px} .bar .name{font-weight:700} .bar .sum{float:right;font-weight:750}
.track{display:flex;height:12px;border-radius:999px;overflow:hidden;background:#eceef3;margin:6px 0}
.seg{height:100%} .legend{font-size:15px;color:var(--ink2)} .legend span{display:inline-block;margin-right:14px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:0}
.flag{display:inline-block;background:var(--warn-soft);color:var(--warn);border-radius:999px;padding:0 10px;font-size:14px;font-weight:650;margin-left:6px}
svg text{font-family:var(--font)}
@media (max-width:760px){main{padding:24px 16px 60px}h1{font-size:23px}th,td{padding:9px 10px}.lead .facts{grid-template-columns:repeat(2,auto)}}
'''
