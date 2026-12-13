"""Drop four families the user asked to remove, from searches.json and the taxonomy."""
import json
from pathlib import Path

HERE = Path(__file__).parent
TAX = HERE / "full_taxonomy.py"
SEARCHES = HERE / "searches.json"
REMOVE = ("depin_network", "alpha_newsletter", "ama_space_hosting", "sponsor_seeking")

src = TAX.read_text(encoding="utf-8")
n = 0
for name in REMOVE:
    lines = src.splitlines(keepends=True)
    out = []
    skip = False
    for line in lines:
        if line.strip().startswith(f'("{name}",'):
            skip = True
        if skip:
            skip = not line.rstrip().endswith("),")
            n += 1
            continue
        out.append(line)
    src = "".join(out)
TAX.write_text(src, encoding="utf-8")
print(f"removed {n} taxonomy lines for {REMOVE}")

data = json.loads(SEARCHES.read_text(encoding="utf-8"))
before = len(data["searches"])
kept, dropped = [], []
for s in data["searches"]:
    stem = s["name"].split("-")[0]
    if stem in REMOVE:
        dropped.append(s["name"])
    else:
        kept.append(s)
data["searches"] = kept
SEARCHES.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"dropped {len(dropped)} searches: {dropped}")
print(f"{before} -> {len(kept)} entries")