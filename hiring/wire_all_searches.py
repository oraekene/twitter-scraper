"""Add every opportunity family from the full taxonomy to searches.json.

One local bookmarks entry per family (free, runs daily) and one live entry per
family (ran every 4th day, staggered minutes so X is not hit in one burst).
Outcome markers share two combined searches instead of one query each.

    python wire_all_searches.py --dry-run   # show what would be added
    python wire_all_searches.py             # write plus live-verify each query
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
OUT = ROOT / "out"
SEARCHES = HERE / "searches.json"
sys.path.insert(0, str(ROOT))
from sync_bookmarks import load_env  # noqa: E402
sys.path.insert(0, str(HERE))
from full_taxonomy import CATEGORIES, TWEET  # noqa: E402


def make_pair(name, family, query):
    """A bookmarks entry (FTS5-safe) and a live entry for one family."""
    local_query = query.replace(" -filter:replies", "") if query else ""
    entries = [
        {
            "name": f"{name}-bookmarks",
            "source": "bookmarks",
            "enabled": True,
            "every_days": 1,
            "time": "09:40",
            "days_back": 30,
            "limit": 200,
            "min_likes": 0,
            "notes": f"Harvested from achievements tweet {TWEET}. Local, no network.",
            "query": local_query,
        },
        {
            "name": f"{name}-live",
            "source": "live",
            "enabled": True,
            "every_days": 4,
            "time": "09:45",
            "days_back": 14,
            "limit": 50,
            "min_likes": 5,
            "notes": f"Harvested from achievements tweet {TWEET}. Searched on X every 4th day.",
            "query": query,
        },
    ]
    return entries


def live_count(query):
    load_env()
    tmp = Path(tempfile.gettempdir()) / "wire_live_rows.json"
    tmp.unlink(missing_ok=True)
    proc = subprocess.run(
        [sys.executable, str(HERE / "search.py"), "--live", "--query", query,
         "--days", "30", "--min-likes", "5", "--limit", "40", "--json", str(tmp)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if not tmp.exists():
        return -1
    try:
        return len(json.loads(tmp.read_text(encoding="utf-8")))
    except json.JSONDecodeError:
        return -1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-live", action="store_true")
    a = ap.parse_args()

    data = json.loads(SEARCHES.read_text(encoding="utf-8"))
    have = {s["name"] for s in data["searches"]}

    new_entries = []
    verification = []
    n = 0
    for name, rx, query, family in CATEGORIES:
        if family != "opp" or not query:
            continue
        for entry in make_pair(name, family, query):
            if entry["name"] in have:
                continue
            entry["time"] = f"09:{40 + (n % 50):02d}" if n < 50 else "10:00"
            new_entries.append(entry)
            n += 1
        if not a.skip_live and f"{name}-live" not in have and not a.dry_run:
            pass  # live verification happens after writing, below

    # Two combined outcome searches, one bookmark pass and one live pass.
    outcome_queries = [q for _, _, q, f in CATEGORIES if f == "out" and q]
    for stem, q in zip(("wins-outcome", "wins-alive"), outcome_queries[:2]):
        for src, days, tm in (("bookmarks", "1", "10:20"), ("live", "4", "10:25")):
            nm = f"{stem}-{src}"
            if nm in have:
                continue
            new_entries.append({
                "name": nm,
                "source": src,
                "enabled": True,
                "every_days": days,
                "time": tm,
                "days_back": 30,
                "limit": 200 if src == "bookmarks" else 50,
                "min_likes": 0 if src == "bookmarks" else 5,
                "notes": f"Outcome markers from achievements tweet {TWEET}: results people report, not supply, so they share one search.",
                "query": q,
            })

    print(f"{len(new_entries)} new search entries planned")
    if a.dry_run:
        for e in new_entries:
            print("  ", e["name"], "|", e["source"], "|", e["query"][:90])
        return 0

    for e in new_entries:
        if e["source"] == "live" and not a.skip_live:
            rows = live_count(e["query"])
            e["notes"] += f" Live check 2026-12-12: {rows} rows."
            verification.append((e["name"], rows))
            print(f"  live {e['name']}: {rows} rows")
            if rows == 0:
                e["enabled"] = False
                e["notes"] += " Left disabled: returned nothing."

    data["searches"].extend(new_entries)
    SEARCHES.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {SEARCHES} with {len(data['searches'])} entries")

    (OUT / f"achievements-wiring-{TWEET}.json").write_text(json.dumps(
        {"added": [e["name"] for e in new_entries],
         "live_checks": verification}, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())