"""다시 볼 날 — 오늘에서 DAYS일 뒤. 오늘 날짜와 다시 볼 날을 JSON 한 줄로 찍는다."""
from datetime import date, timedelta
import json

DAYS = 1

today = date.today()
print(json.dumps({'오늘': today.isoformat(), '다시 볼 날': (today + timedelta(days=DAYS)).isoformat()}, ensure_ascii=False))
