"""Merge the logged-in browser harvest into the CLI corpus and re-run the passes."""
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "out"
SRC = Path.home() / "Downloads" / "conversation-loggedin.json"
DST = OUT / "replies-loggedin-2127304060814455234.json"

raw_items = json.loads(SRC.read_text(encoding="utf-8", errors="replace"))
shutil.copyfile(SRC, DST)

DATE = re.compile(r"^(Nov 3[0-9]|Dec [1-3])$")

rows = []
for it in raw_items:
    lines = [l for l in it["raw"].split("\n")]
    if len(lines) < 4:
        continue
    if not DATE.match(lines[2].strip()):
        continue
    handle = lines[1].lstrip("@").strip()
    body = lines[3:]
    # trailing metrics: the last lines that are bare numbers, e.g. "1", "3.2K"
    metrics, keep = [], []
    for l in reversed(body):
        if re.fullmatch(r"[\d.,]+[KM]?", l.strip()):
            metrics.insert(0, l.strip())
        else:
            keep = body[: len(body) - len(metrics)]
            break
    text = "\n".join(keep).strip()
    nums = [m for m in metrics if re.fullmatch(r"[\d.,]+[KM]?", m)]
    likes = nums[0] if len(nums) >= 1 else "0"
    rows.append({
        "kind": "reply-loggedin",
        "id": it["url"].rsplit("/", 1)[-1],
        "author": handle,
        "text": text,
        "metrics": {"likes": likes, "retweets": 0, "replies": 0, "quotes": 0},
        "url": "https://x.com" + it["url"],
    })

cli = json.loads((OUT / "replies-2127304060814455234.json").read_text(encoding="utf-8"))
seen = set()
merged = []
for r in rows + cli:
    key = r.get("id") or r["url"].rsplit("/", 1)[-1]
    if key in seen:
        continue
    seen.add(key)
    merged.append(r)

(OUT / "replies-merged-2127304060814455234.json").write_text(
    json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"logged-in harvest: {len(rows)} posts, CLI replies: {len(cli)}, merged unique: {len(merged)}")