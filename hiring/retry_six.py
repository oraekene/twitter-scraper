"""Retry the six live checks that errored, with a pause between calls."""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from sync_bookmarks import load_env  # noqa: E402

load_env()
data = json.loads((HERE / "searches.json").read_text(encoding="utf-8"))
targets = ["gig-live", "quests-live", "yap-kol-live", "giveaway-live",
           "bounty-opensource-live", "win-collab-live"]
tmp = Path(tempfile.gettempdir()) / "retry.json"
for name in targets:
    q = next(s["query"] for s in data["searches"] if s["name"] == name)
    tmp.unlink(missing_ok=True)
    proc = subprocess.run(
        [sys.executable, str(HERE / "search.py"), "--live", "--query", q,
         "--days", "30", "--min-likes", "5", "--limit", "40", "--json", str(tmp)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    n = -1
    if tmp.exists():
        try:
            n = len(json.loads(tmp.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            n = -1
    tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-1:] or [""]
    print(f"{name:28s} chars={len(q):4d} rows={n}  {tail[0][:90]}")
    time.sleep(8)