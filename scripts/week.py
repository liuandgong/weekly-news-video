#!/usr/bin/env python3
"""算“上周”：北京时间，周一到周日。用法：python3 -I week.py [YYYY-MM-DD 北京日期，默认今天]"""
import sys, json
from datetime import datetime, timedelta, timezone, date
bj = timezone(timedelta(hours=8))
d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.now(bj).date()
mon = d - timedelta(days=d.weekday() + 7); sun = mon + timedelta(days=6)
print(json.dumps({"今天_北京": str(d), "monday": str(mon), "sunday": str(sun),
                  "label": f"{mon.month}.{mon.day}–{sun.month}.{sun.day}", "期目录后缀": f"{sun.month:02d}{sun.day:02d}"}, ensure_ascii=False))
