#!/usr/bin/env python3
"""Scrape the public contribution calendar into data/contributions.json (no token needed)."""
import json, re, sys, urllib.request
from pathlib import Path

USER = sys.argv[1] if len(sys.argv) > 1 else "amtout-oualid"
ROOT = Path(__file__).resolve().parent.parent
html = urllib.request.urlopen(f"https://github.com/users/{USER}/contributions", timeout=30).read().decode()
days = re.findall(r'data-date="([\d-]+)" id="contribution-day-component-(\d+)-(\d+)" data-level="(\d)"', html)
tips = dict(re.findall(r'<tool-tip[^>]*for="contribution-day-component-(\d+-\d+)"[^>]*>([^<]*)</tool-tip>', html))
out = []
for date, r, c, lvl in days:
    m = re.match(r"(\d+) contribution", tips.get(f"{r}-{c}", ""))
    out.append({"date": date, "level": int(lvl), "count": int(m.group(1)) if m else 0})
out.sort(key=lambda d: d["date"])
if len(out) < 300:
    sys.exit(f"only {len(out)} days parsed - GitHub markup changed? keeping the old data")
(ROOT / "data" / "contributions.json").write_text(json.dumps(out))
print(f"{len(out)} days, {sum(d['count'] for d in out)} contributions")
