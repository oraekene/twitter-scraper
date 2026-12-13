"""Put the correction back into the report the rerun overwrote."""
from pathlib import Path

REPORT = Path(__file__).parent / "out" / "achievements-win-opportunities-2127304060814455234.md"
EXTRA = """
## Live verification and correction

Every query here was run through `hiring\\search.py --live` against X with
twitter-cli 0.9.0; all 18 returned 40 matched posts.

Correction, carried from the review on 2026-12-12: this report's first version
used archive counts as evidence that a low count meant "the query is missing".
That reasoning was wrong. The bookmark database is a taste archive, not a
domain corpus, so an archive count measures what the user happens to like and
says nothing about coverage. The check that matters is the live query above.
For the complete category list, including the families this pass never had a box
for, read `achievements-categories-complete-2127304060814455234.md`.
"""

with REPORT.open("a", encoding="utf-8") as fh:
    fh.write(EXTRA)
print("appended to", REPORT)