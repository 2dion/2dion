"""github.com/users/<user>/contributions 를 읽어 data/contributions.json 으로 저장한다."""
import json
import re
import sys
import urllib.request
from pathlib import Path

USER = sys.argv[1] if len(sys.argv) > 1 else "2dion"
ROOT = Path(__file__).resolve().parent.parent

req = urllib.request.Request(
    f"https://github.com/users/{USER}/contributions",
    headers={"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"},
)
html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")

tips = {}
for m in re.finditer(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
    t = m.group(2).strip()
    n = re.match(r"(\d+|No) contribution", t)
    tips[m.group(1)] = 0 if not n or n.group(1) == "No" else int(n.group(1))

days = []
for m in re.finditer(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
    tag = m.group(0)
    date = re.search(r'data-date="([^"]+)"', tag)
    level = re.search(r'data-level="(\d)"', tag)
    cid = re.search(r'\bid="([^"]+)"', tag)
    if date and level and cid:
        days.append([date.group(1), tips.get(cid.group(1), 0), int(level.group(1))])
days.sort()
if len(days) < 300:
    sys.exit(f"unexpected calendar size: {len(days)}")
(ROOT / "data").mkdir(exist_ok=True)
(ROOT / "data" / "contributions.json").write_text(json.dumps(days), encoding="utf-8")
print(len(days), "days,", sum(d[1] for d in days), "contributions")
