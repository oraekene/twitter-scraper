"""Merge the quotes-view harvest into the corpus and rerun both reports."""
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "out"
TWEET = "2127304060814455234"
SRC = Path.home() / "Downloads" / "quotes-loggedin.json"
DST = OUT / f"quotes-view-{TWEET}.json"

rows = []
if SRC.exists():
    shutil.copyfile(SRC, DST)
    for it in json.loads(SRC.read_text(encoding="utf-8", errors="replace")):
        lines = it["raw"].split("\n")
        if len(lines) < 4:
            continue
        handle = lines[1].lstrip("@").strip()
        rows.append({
            "kind": "quote-view",
            "id": it["url"].rsplit("/", 1)[-1],
            "author": handle,
            "text": "\n".join(lines[3:]).strip(),
            "url": "https://x.com" + it["url"],
        })

# merge with the URL-search quotes already on disk
existing = json.loads((OUT / f"quotes-{TWEET}.json").read_text(encoding="utf-8"))
seen, merged = set(), []
for r in rows + existing:
    key = r.get("id") or r.get("url", "").rsplit("/", 1)[-1]
    if key and key not in seen:
        seen.add(key)
        merged.append(r)

(OUT / f"quotes-merged-{TWEET}.json").write_text(
    json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"view {len(rows)}, search {len(existing)} -> merged {len(merged)}")