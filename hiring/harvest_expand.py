"""Grow every opportunity query from the corpus and the bookmark archive.

One pass over the archive tests each tweet against every family anchor, then only
the matched tweets are tokenised. Ranking uses inside-family coverage against
whole-archive share, which compares category with category and is not a claim
that a thin archive means a missing category.

    python harvest_expand.py --selftest
    python harvest_expand.py [--apply]

Writes out/query-expansion-<date>.md and, with --apply, updates searches.json.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
OUT = ROOT / "out"
ARCHIVE = Path(os.path.expandvars(r"%USERPROFILE%\.fieldtheory\bookmarks\bookmarks.jsonl"))
TWEET = "2127304060814455234"

sys.path.insert(0, str(HERE))
from full_taxonomy import CATEGORIES  # noqa: E402

STOP = set("""
a an the and or but if then than that this these those it its of to in on for with at by from
as up down out over under again further once here there all any both each few more most other
some such no nor not only own same so too very just now today tomorrow yesterday year years
month months day days week weeks time people person ive id ill dont cant wont im
you your yours he she they them their we us our ours is are was were be been being am
do does did doing have has had having will would shall should can could may might must
i me my mine him his her its it's let us let's go goes going went get gets got gotten
make makes made take takes taken give gives given find finds found think thinks thought
want wants wanted need needs needed use uses used using work works working job jobs
new old good great big small best better first last next one two three four five ten
way ways thing things lot lots bit something anything nothing everything
how what when where why who whom whose which while during before after above below
off very really just also still even much many lot well back out into through about
like because know see right actually never without someone everyone every top man media
getting help much way thing things dont don cant im ive lol omg rt via
""".split())

WORD = re.compile(r"[a-z][a-z0-9'&+\-]{1,}")
URL = re.compile(r"https?://\S+")
MENTION = re.compile(r"@\w+")
LIVE_CAP = 500
FTS_CAP = 900


def terms_of(text):
    low = MENTION.sub(" ", URL.sub(" ", (text or ""))).lower()
    words = WORD.findall(low)
    out = set(w for w in words if w not in STOP and len(w) >= 3)
    for a, b in zip(words, words[1:]):
        if a not in STOP and b not in STOP:
            out.add(f"{a} {b}")
    for a, b, c in zip(words, words[1:], words[2:]):
        if a not in STOP and c not in STOP:
            out.add(f"{a} {b} {c}")
    return {t for t in out if t not in STOP}


def anchors():
    return {name: re.compile(rx, re.I) for name, rx, _, family in CATEGORIES if family == "opp"}


def existing_query(name):
    data = json.loads((HERE / "searches.json").read_text(encoding="utf-8"))
    for s in data["searches"]:
        if s["name"] == f"{name}-bookmarks":
            return data, s.get("query", "")
    return data, ""


def selftest():
    assert terms_of("I want a paid collab for my newsletter") >= {"paid collab", "newsletter"}
    assert "the" not in terms_of("the quick and the dead")
    tx = terms_of("https://x.com/foo @bar hackathon grants")
    assert "hackathon" in tx and "grants" in tx
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0

    fams = anchors()

    # corpus first: 78 quotes plus the merged replies
    corpus = []
    qpath = OUT / f"quotes-{TWEET}.json"
    rpath = OUT / f"replies-merged-{TWEET}.json"
    if qpath.exists():
        corpus += [r["text"] for r in json.loads(qpath.read_text(encoding="utf-8"))]
    if rpath.exists():
        corpus += [r["text"] for r in json.loads(rpath.read_text(encoding="utf-8"))]

    corpus_hits = Counter()
    corpus_docs = {name: [] for name in fams}
    for t in corpus:
        for name, rx in fams.items():
            if rx.search(t or ""):
                corpus_hits[name] += 1
                corpus_docs[name].append(t)

    # one archive pass, testing every anchor, then tokenising only the matches
    archive_docs = {name: [] for name in fams}
    archive_docs_capped = 6000
    total_archive = 0
    with ARCHIVE.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            total_archive += 1
            text = row.get("text") or ""
            for name, rx in fams.items():
                if rx.search(text):
                    if len(archive_docs[name]) < archive_docs_capped:
                        archive_docs[name].append(text)

    # terms, ranked by in-family coverage over whole-archive share
    archive_share = Counter()
    per_family = {}
    for name in fams:
        docs = archive_docs[name]
        counts = Counter()
        for d in docs:
            for t in terms_of(d):
                counts[t] += 1
        per_family[name] = counts
        archive_share.update(counts.keys())

    base_queries = {}
    for name in fams:
        _, q = existing_query(name)
        base_queries[name] = q

    lines = [
        f"# Query expansion from the corpus and the archive ({date.today()})",
        "",
        f"Corpus: {len(corpus)} posts. Archive scanned: {total_archive} bookmarks. "
        "A term is ranked by how many of its family's tweets hold it against how "
        "many archive tweets hold it, which compares family with family and does "
        "not treat the archive as coverage evidence.",
        "",
        "| family | corpus posts | archive tweets | base query | growth terms | new query |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    plan = {}
    for name in fams:
        counts = per_family[name]
        fam_n = len(archive_docs[name]) or 1
        existing = set()
        for part in re.split(r"\bOR\b", base_queries[name]):
            p = part.strip().strip('"').replace(" -filter:replies", "").strip().lower()
            if p:
                existing.add(p)
        scored = []
        for term, n in counts.items():
            if term in existing:
                continue
            if " " in term and n < 2:
                continue
            if " " not in term and n < 8:
                continue
            corpus_n = sum(1 for d in corpus_docs[name] if term in terms_of(d))
            if corpus_n == 0 and n / fam_n < 0.05:
                continue
            share = archive_share[term] or 1
            ratio = n / share
            scored.append((round(n / fam_n * (1 + ratio), 2), n, share, term))
        scored.sort(reverse=True)
        corpus_terms = Counter()
        for t in corpus_docs[name]:
            for x in terms_of(t):
                corpus_terms[x] += 1
        corpus_top = [t for t, _ in corpus_terms.most_common(25) if t not in existing]

        live = base_queries[name]
        kept, spent = [], len(live)
        for _, n, share, term in scored:
            add = f'"{term}"'
            if spent + len(add) + 6 > LIVE_CAP:
                break
            kept.append(add)
            spent += len(add) + 6
        new_live = live if not kept else live + " OR " + " OR ".join(kept)

        fts = live.replace(" -filter:replies", "")
        kept2, spent2 = [], len(fts)
        for _, n, share, term in scored[:400]:
            add = f'"{term}"'
            if spent2 + len(add) + 6 > FTS_CAP:
                break
            kept2.append(add)
            spent2 += len(add) + 6
        new_fts = fts if not kept2 else fts + " OR " + " OR ".join(kept2)

        plan[name] = {"live": new_live, "fts": new_fts,
                      "growth": [t for _, _, _, t in scored[:25]],
                      "corpus_terms": corpus_top[:15],
                      "corpus_posts": corpus_hits[name],
                      "archive_tweets": len(archive_docs[name])}
        lines.append(
            f"| {name} | {corpus_hits[name]} | {len(archive_docs[name])} "
            f"| `{live[:60]}...` | {len(kept)} live / {len(kept2)} local | "
            f"`{new_live[:70]}...` |"
        )

    lines += ["", "## Growth terms per family", ""]
    for name, p in plan.items():
        lines += [f"### {name}", "",
                  f"corpus posts: {p['corpus_posts']}, archive tweets: {p['archive_tweets']}",
                  "archive terms: " + ", ".join(p["growth"]),
                  "corpus terms: " + ", ".join(p["corpus_terms"]), ""]

    report = OUT / f"query-expansion-{date.today()}.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", report)

    if a.apply:
        path = HERE / "searches.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        by_name = {s["name"]: s for s in data["searches"]}
        changed = 0
        for name, p in plan.items():
            for suffix, key in (("bookmarks", "fts"), ("live", "live")):
                nm = f"{name}-{suffix}"
                if nm in by_name:
                    by_name[nm]["query"] = p[key]
                    by_name[nm]["notes"] = (by_name[nm].get("notes", "") +
                                            f" Query grown {date.today()} from the corpus and the archive.").strip()
                    changed += 1
                else:
                    data["searches"].append({
                        "name": nm, "source": suffix, "enabled": True,
                        "every_days": 1 if suffix == "bookmarks" else 4,
                        "time": "09:40" if suffix == "bookmarks" else "09:45",
                        "days_back": 30, "limit": 200 if suffix == "bookmarks" else 50,
                        "min_likes": 0 if suffix == "bookmarks" else 5,
                        "notes": f"Family {name} query grown {date.today()} from the corpus and the archive.",
                        "query": p[key],
                    })
                    changed += 1
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"applied to {changed} searches, {len(data['searches'])} entries total")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())