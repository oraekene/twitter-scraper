"""Run the new candidate queries through the project's own live search path.

Shell quoting mangles OR-phrases, so this drives search.py by argv from Python.
Writes each run's JSON to a temp file and prints the row count.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from sync_bookmarks import load_env  # noqa: E402

load_env()

QUERIES = [
    '"airdrop" OR "airdrop farming" OR "TGE" -filter:replies',
    '"paid yap" OR "yap and earn" OR "KOL" -filter:replies',
    '"bug bounty" OR "bounty" OR "bounties" -filter:replies',
    '"made my first" OR "first client" OR "first 500k" -filter:replies',
    '"paid collaboration" OR "taught students" OR "mentor" -filter:replies',
    '"relocated to" OR "moved to the UK" -filter:replies',
    '"open source bounty" OR "GSoC" OR "outreachy" -filter:replies',
    '"giveaway" OR "giving away" OR "winner" -filter:replies',
    '"Galxe" OR "Layer3" OR "Kaito" OR "quest" -filter:replies',
]

tmp = Path(tempfile.gettempdir()) / "win_query_rows.json"
for q in QUERIES:
    tmp.unlink(missing_ok=True)
    proc = subprocess.run(
        [sys.executable, str(HERE / "hiring" / "search.py"), "--live", "--query", q,
         "--days", "30", "--min-likes", "5", "--limit", "40", "--json", str(tmp)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    rows = 0
    if tmp.exists():
        try:
            rows = len(json.loads(tmp.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            rows = -1
    tail = (proc.stdout or "").strip().splitlines()[-1:] or [proc.stderr.strip()[-120:]]
    print(f"{rows:4d} rows  <- {q}")
    print("        ", tail[0][:150])