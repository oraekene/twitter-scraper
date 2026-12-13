"""Turn the achievements-tweet harvest into a ranked opportunity list with queries.

Reads out/quotes-<id>.json and out/replies-<id>.json, assigns every post to the
opportunity categories it mentions, counts how many posts and how many bookmarks
carry each category, and writes a markdown report plus a JSON query table that
the schedules can be wired from.

    python win_report.py                      # tweet 2127304060814455234
    python win_report.py --selftest
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent / "out"
ARCHIVE = Path(os.path.expandvars(r"%USERPROFILE%\.fieldtheory\bookmarks\bookmarks.jsonl"))

DEFAULT_TWEET = "2127304060814455234"

# category -> (regex that names it, phrases people use, X query to find more)
CATEGORIES = {
    "giveaway_win": (
        r"\b(giveaway|give away|giving away|winner\w*|ga\b|wl\b|whitelist)\b",
        ["giveaway", "giving away", "winner", "WL", "whitelist"],
        '"giveaway" OR "giving away" OR "winner" -filter:replies',
    ),
    "airdrop_farming": (
        r"\b(airdrop\w*|degen\w*|farm\w*|farming|tge\b|points)\b",
        ["airdrop", "farming", "TGE", "points program"],
        '"airdrop" OR "airdrop farming" OR "TGE" -filter:replies',
    ),
    "quest_platform": (
        r"\b(galxe|layer3|zealy|kaito|yaps?|quest\w*|task\s?on)\b",
        ["Galxe", "Layer3", "zealy", "Kaito", "quest", "yap"],
        '"Galxe" OR "Layer3" OR "Kaito" OR "quest" -filter:replies',
    ),
    "paid_yap_kol": (
        r"\b(yap\w*|kol\w*|paid yap|ambassador\w*|advocate|degen call)\b",
        ["paid yap", "KOL", "ambassador", "yapping"],
        '"paid yap" OR "yap and earn" OR "KOL" -filter:replies',
    ),
    "testnet_exchange": (
        r"\b(testnet\w*|faucet\w*|mexc|binance|bybit|okx|kucoin|dexscreener|dex paid)\b",
        ["testnet", "faucet", "CEX listing", "MEXC"],
        '"testnet" OR "faucet" OR "listing on MEXC" -filter:replies',
    ),
    "teaching_collab_income": (
        r"\b(collaboration\w*|collab\w*|taught|teaching|students|mentor\w*|tutor\w*)\b",
        ["collaboration", "taught students", "mentorship"],
        '"paid collaboration" OR "taught students" OR "mentor" -filter:replies',
    ),
    "speaking_events": (
        r"\b(speaking|speaker\w*|panel\w*|webinar\w*|space\w*|ama\b)\b",
        ["speaking event", "virtual speaking", "AMA"],
        '"call for speakers" OR "speaking event" OR "AMA session" -filter:replies',
    ),
    "content_creation": (
        r"\b(youtube|tiktok|creator\w*|channel\w*|newsletter\w*|thread\w*|content creation)\b",
        ["YouTube channel", "creator", "content creation"],
        '"started a YouTube channel" OR "creator program" -filter:replies',
    ),
    "job_offer": (
        r"\b(hired|offer letter|job\b|role\b|recruiter\w*|4 fig|remote job)\b",
        ["hired", "offer letter", "4-fig job"],
        '"I got hired" OR "offer letter" -filter:replies',
    ),
    "migration_visa": (
        r"\b(moved to|relocat\w+|visa\b|japa\w*|europe|uk\b|canada\b)\b",
        ["moved abroad", "relocated", "visa"],
        '"relocated to" OR "moved to the UK" -filter:replies',
    ),
    "certification_education": (
        r"\b(certificate\w*|certification\w*|nysc|msc\b|thesis|diploma|degree|bootcamp\w*|course\w*)\b",
        ["certificate", "NYSC", "MSc", "bootcamp"],
        '"got certified" OR "certification voucher" OR "bootcamp scholarship" -filter:replies',
    ),
    "hackathon_grant": (
        r"\b(hackathon\w*|grant\w*|fellowship\w*|scholarship\w*|bount\w+|accelerator\w*|residency)\b",
        ["hackathon", "grant", "fellowship"],
        '"hackathon" OR "grant" OR "fellowship" OR "bounty" -filter:replies',
    ),
    "business_income": (
        r"\b(business|first \d+k|made my first|10k|500k|1 million|mrr|arr|client\w*)\b",
        ["first 10k", "first client", "online business"],
        '"made my first" OR "first client" OR "first 500k" -filter:replies',
    ),
    "trading_gains": (
        r"\b(trading|profit\w*|7 figs?|figs?|bags?|roi\b)\b",
        ["trading profit", "7 figures"],
        '"trading profit" OR "7 figures" -filter:replies',
    ),
    "property_asset": (
        r"\b(house|land|car|built a|laptop|phone)\b",
        ["built a house", "bought a car"],
        '"bought my first car" OR "built a house" -filter:replies',
    ),
    "referral_tag_cash": (
        r"\b(tag\w*|tagging|referral\w*|invite|kickstart)\b",
        ["tagging for cash", "referral bonus"],
        '"tagging" OR "referral bonus" -filter:replies',
    ),
    "open_source": (
        r"\b(open source|pull request\w*|repo\w*|gsoc|outreachy|contribution\w*)\b",
        ["open source", "PR merged", "GSoC"],
        '"open source bounty" OR "GSoC" OR "outreachy" -filter:replies',
    ),
    "sponsor_partnership": (
        r"\b(sponsor\w*|partnership\w*|brand deal\w*)\b",
        ["sponsor", "brand deal"],
        '"brand deal" OR "looking for sponsors" -filter:replies',
    ),
    "personal_milestone": (
        r"\b(alive|sanity|gave birth|marri\w+|health\w*|sober|stopped gambling|fought)\b",
        ["still alive", "stopped gambling", "gave birth"],
        '"stopped gambling" OR "gave birth" -filter:replies',
    ),
}

STOPWORDS = set("the a an and or of to in for on at by with from".split())


def load_corpus(tweet_id):
    rows = []
    for kind, stem in (("quote", f"quotes-{tweet_id}"), ("reply", f"replies-{tweet_id}")):
        path = OUT / f"{stem}.json"
        qmerged = OUT / f"quotes-merged-{tweet_id}.json"
        if kind == "quote" and qmerged.exists():
            path = qmerged
        merged = OUT / f"replies-merged-{tweet_id}.json"
        if kind == "reply" and merged.exists():
            path = merged
        if path.exists():
            rows += [{"kind": kind, **r} for r in json.loads(path.read_text(encoding="utf-8"))]
    return rows


def classify(text):
    low = (text or "").lower()
    return [c for c, (rx, _, _) in CATEGORIES.items() if re.search(rx, low, re.I)]


def selftest():
    assert "giveaway_win" in classify("GIVING AWAY 10X WL, follow and retweet")
    assert "quest_platform" in classify("9 Galxe Quest and Kaito yaps today")
    assert "teaching_collab_income" in classify("Taught over 2000 students AI content creation")
    assert "migration_visa" in classify("Moved to Europe this year")
    assert "paid_yap_kol" in classify("Haven't yapped on TheoriqAI for 72h, ambassador hype")
    assert "referral_tag_cash" in classify("Day 18 of tagging for $60 to kickstart")
    assert "personal_milestone" in classify("I STOPPED GAMBLING, nine years of struggle")
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tweet", default=DEFAULT_TWEET)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0

    rows = load_corpus(a.tweet)
    hits = Counter()
    likes = Counter()
    first_evidence = {}
    assigned = 0
    for r in rows:
        cats = classify(r.get("text"))
        if cats:
            assigned += 1
        for c in cats:
            hits[c] += 1
            likes[c] += int((r.get("metrics") or {}).get("likes") or 0)
            first_evidence.setdefault(c, r)

    # archive count per category query, one pass over the JSONL
    archive_hits = Counter()
    archive_likes = Counter()
    category_posts = {c: [] for c in CATEGORIES}
    if ARCHIVE.exists():
        rxs = {c: re.compile(rx, re.I) for c, (rx, _, _) in CATEGORIES.items()}
        with ARCHIVE.open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                low = (row.get("text") or "")
                for c, rx in rxs.items():
                    if rx.search(low):
                        archive_hits[c] += 1
                        archive_likes[c] += int((row.get("metrics") or {}).get("likes") or 0)
                        if len(category_posts[c]) < 5:
                            category_posts[c].append(row)

    ranked = sorted(hits.items(), key=lambda kv: (-kv[1], -likes[kv[0]]))
    lines = [
        f"# Win opportunities from tweet {a.tweet}",
        "",
        f"Corpus: {len(rows)} posts ({sum(1 for r in rows if r['kind']=='quote')} quotes, "
        f"{sum(1 for r in rows if r['kind']=='reply')} replies); "
        f"{assigned} posts matched at least one category.",
        "",
        "Ranked by how many posts carried the category, then by likes the posts drew. "
        "Archive count is how many of your 100k bookmarks already hold it, so a low "
        "archive count with live posts means the search query is the thing that is missing.",
        "",
        "| rank | category | posts | likes | archive hits | query |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for i, (c, n) in enumerate(ranked, 1):
        rx, phrases, query = CATEGORIES[c]
        lines.append(
            f"| {i} | {c} | {n} | {likes[c]} | {archive_hits[c]} | "
            f"`{query}` |"
        )
    lines += ["", "## Evidence", ""]
    for c, n in ranked:
        rx, phrases, query = CATEGORIES[c]
        ev = first_evidence.get(c)
        txt = (ev.get("text") or "").replace("\n", " ")[:220] if ev else ""
        lines += [
            f"### {c} ({n} posts, {likes[c]} likes, archive {archive_hits[c]})",
            "",
            f"Query: `{query}`",
            f"Phrases: {', '.join(phrases)}",
            "",
            f"Example (@{ev.get('author') or (ev or {}).get('author', {}).get('screenName')}, "
            f"{(ev or {}).get('metrics', {}).get('likes')} likes): {txt}",
            "",
        ]
    report = OUT / f"achievements-win-opportunities-{a.tweet}.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {report} with {len(ranked)} ranked categories")

    payload = {
        "tweet": a.tweet,
        "corpus": len(rows),
        "assigned": assigned,
        "categories": [
            {
                "name": c, "posts": n, "likes": likes[c],
                "archive_hits": archive_hits[c],
                "query": CATEGORIES[c][2], "phrases": CATEGORIES[c][1],
            }
            for c, n in ranked
        ],
    }
    qpath = OUT / f"achievements-win-queries-{a.tweet}.json"
    qpath.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {qpath}")
    for c, n in ranked:
        print(f"  {c}: {n} posts, {likes[c]} likes, archive {archive_hits[c]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())