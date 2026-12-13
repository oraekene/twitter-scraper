"""Merge the deep reply page into the corpus and rerun the two reports."""
import json
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "out"
TWEET = "2127304060814455234"

deep = json.loads((OUT / f"replies-deep-{TWEET}.json").read_text(encoding="utf-8"))
logged = json.loads((OUT / f"replies-loggedin-{TWEET}.json").read_text(encoding="utf-8"))
cli = json.loads((OUT / f"replies-{TWEET}.json").read_text(encoding="utf-8"))

seen, rows = set(), []
for r in deep:
    if r["id"] not in seen:
        seen.add(r["id"])
        rows.append({"kind": "reply-deep", "id": r["id"], "author": r["author"],
                     "text": r["text"], "metrics": r["metrics"]})
for r in logged:
    key = r.get("id") or r.get("url", "").rsplit("/", 1)[-1]
    if key and key not in seen:
        seen.add(key)
        rows.append({"kind": "reply-loggedin", "id": key, "author": r.get("author", ""),
                     "text": r.get("text", ""), "metrics": r.get("metrics") or {}})
for r in cli:
    key = r.get("id") or r["url"].rsplit("/", 1)[-1]
    if key not in seen:
        seen.add(key)
        rows.append({"kind": "reply", "id": key,
                     "author": (r.get("author") or {}).get("screenName", ""),
                     "text": r.get("text", ""), "metrics": r.get("metrics") or {}})

(OUT / f"replies-merged-{TWEET}.json").write_text(
    json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"deep {len(deep)}, logged-in {len(logged)}, cli {len(cli)} -> merged {len(rows)}")