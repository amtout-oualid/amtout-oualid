#!/usr/bin/env python3
"""Save the public repo count to data/profile.json (used by the stats bar)."""
import json, os, sys, urllib.request
from pathlib import Path

USER = sys.argv[1] if len(sys.argv) > 1 else "amtout-oualid"
ROOT = Path(__file__).resolve().parent.parent
headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-cards"}
if os.environ.get("GITHUB_TOKEN"):
    headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
req = urllib.request.Request(f"https://api.github.com/users/{USER}", headers=headers)
u = json.load(urllib.request.urlopen(req, timeout=30))
out = {"public_repos": u.get("public_repos", 0), "followers": u.get("followers", 0)}
(ROOT / "data" / "profile.json").write_text(json.dumps(out))
print(out)
