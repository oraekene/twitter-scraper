"""Check every live query after expansion: length cap and live row count."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from sync_bookmarks import load_env  # noqa: E402

load_env()
data = json.loads((HERE / "searches.json").read_text(encoding="utf-8"))
bad_len = [s["name"] for s in data["searches"] if s.get("source") == "live" and len(s.get("query", "")) > 512]
print("live queries over 512 chars:", bad_len or "none")
print("fts queries over 900 chars:",
      [s["name"] for s in data["searches"]
       if s.get("source") == "bookmarks" and len(s.get("query", "")) > 900] or "none")

tmp = Path(tempfile.gettempdir()) / "verify_expanded.json"
rows_out = []
for s in data["searches"]:
    if s.get("source") != "live" or not s.get("enabled"):
        continue
    tmp.unlink(missing_ok=True)
    proc = subprocess.run(
        [sys.executable, str(HERE / "search.py"), "--live", "--query", s["query"],
         "--days", "30", "--min-likes", "5", "--limit", "40", "--json", str(tmp)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    n = -1
    if tmp.exists():
        try:
            n = len(json.loads(tmp.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            n = -1
    rows_out.append({"name": s["name"], "chars": len(s["query"]), "rows": n})
    print(f"{s['name']:42s} chars={len(s['query']):4d} rows={n}")
(ROOT / "out" / "expanded-live-checks.json").write_text(
    json.dumps(rows_out, indent=2), encoding="utf-8")
zero = [r["name"] for r in rows_out if r["rows"] == 0]
err = [r["name"] for r in rows_out if r["rows"] == -1]
print("zero rows:", zero or "none")
print("errored:", err or "none")