"""오늘 날짜 · 지금 시각 · 어제 저녁 6시 · 오늘의 시작과 끝 · 이번 주와 다음 주의 요일마다 며칠인지를 JSON 한 줄로 찍는다(한국 시각)."""
from datetime import datetime, timedelta, timezone
import json

SINCE_HOUR = 18          # 어제 이 시각 뒤에 온 메일부터 본다

kst = timezone(timedelta(hours=9))
now = datetime.now(kst)
today = now.replace(hour=0, minute=0, second=0, microsecond=0)
since = today - timedelta(days=1) + timedelta(hours=SINCE_HOUR)
monday = today - timedelta(days=today.weekday())
days = [today + timedelta(days=n) for n in range(14 - today.weekday())]      # 오늘부터 다음 주 일요일까지
weeks = {name: {'월화수목금토일'[d.weekday()]: d.date().isoformat() for d in days if (d - monday).days // 7 == n} for n, name in enumerate(('이번 주', '다음 주'))}      # 「금요일까지」 · 「다음 주 수요일까지」가 며칠인지
print(json.dumps({'오늘': today.date().isoformat(), '지금': now.strftime('%H:%M'), '어제 저녁 6시': since.isoformat(), '메일 찾기': f'after:{int(since.timestamp())}',
                  '오늘 시작': today.strftime('%Y-%m-%dT%H:%M:%S'), '오늘 끝': (today + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M:%S'), '요일': weeks}, ensure_ascii=False))
