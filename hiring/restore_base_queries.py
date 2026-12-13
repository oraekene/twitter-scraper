"""Rebuild each family query from its base, undoing the double expansion.

harvest_expand appends to whatever searches.json holds, so a second --apply run
doubled the terms. This restores the base query from full_taxonomy first.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from full_taxonomy import CATEGORIES  # noqa: E402

base = {name: q for name, rx, q, family in CATEGORIES if family == "opp" and q}
path = HERE / "searches.json"
data = json.loads(path.read_text(encoding="utf-8"))
restored = 0
for s in data["searches"]:
    for name, q in base.items():
        if s["name"] in (f"{name}-bookmarks", f"{name}-live"):
            want = q.replace(" -filter:replies", "") if s["source"] == "bookmarks" else q
            if s.get("query") != want:
                s["query"] = want
                s["notes"] = s.get("notes", "").split(" Query grown")[0].split(" Live check")[0]
                restored += 1
path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("restored to base:", restored)
print("sample:", next(s["query"] for s in data["searches"] if s["name"] == "airdrop_farming-live"))