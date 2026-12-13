"""Write every harvested post to a plain text file for reading."""
import json
from pathlib import Path

OUT = Path(__file__).parent / "out"

quotes = json.loads((OUT / "quotes-2127304060814455234.json").read_text(encoding="utf-8"))
replies = json.loads((OUT / "replies-2127304060814455234.json").read_text(encoding="utf-8"))
rows = [("Q", t) for t in quotes] + [("R", t) for t in replies]

lines = []
for kind, t in rows:
    m = t.get("metrics") or {}
    author = t["author"]["screenName"] if kind == "R" else t["author"]
    text = (t.get("text") or "").replace("\n", " ")
    lines.append(f"[{kind}] @{author} L{m.get('likes', 0)} | {text[:200]}")

path = OUT / "corpus-2127304060814455234.txt"
path.write_text("\n".join(lines), encoding="utf-8")
print("wrote", len(lines), "posts to", path)