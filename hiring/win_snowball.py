"""Snowball the win and opportunity vocabulary out of one achievements tweet.

Reads the tweet's quotes (out/quotes-<id>.json) and its replies
(out/replies-<id>.json), keeps the posts that claim a win, harvests their
phrases, and measures each phrase against the whole bookmark archive so only
specific names survive. Same shape as gig_snowball.py: an anchor keeps the
harvester on subject, and archive frequency keeps generic words out.

    python win_snowball.py                       # tweet 2127304060814455234
    python win_snowball.py --selftest
    python win_snowball.py --tweet <id>          # another achievements post

Writes out/win-terms.md (ranked) and out/win-queries.json (category queries).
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

# A post that claims a win, earns money, or names a programme that pays out.
WIN_ANCHOR = re.compile(
    r"\b("
    r"accomplish\w*|achiev\w+|achievement\w*|won|wins|winning|winner|i got|got my|"
    r"landed|earned|earning|graduated|graduation|promoted|promotion|hired|offer letter|"
    r"admitted|accepted|selected|shortlisted|launched|shipped|published|released|"
    r"raised|milestone\w*|overcame|quit|stopped|closed|signed|featured|certified|certification|"
    r"first time|paid off|breakthrough|became|turned 2[05]|made it|broke into|ranked|placed|"
    r"medal|prize|award\w*|stipend\w*|scholarship\w*|fellowship\w*|grant\w*|bount\w+|"
    r"hackathon\w*|datathon\w*|competition\w*|contest\w*|challenge\w*|ambassador\w*|"
    r"cohort|residency|residenc\w+|accelerator\w*|incubator\w*|bootcamp\w*|internship\w*|"
    r"apprenticeship\w*|mentorship\w*|certificate\w*|diploma|degree|masters|phd|doctorate|"
    r"visa|green card|citizenship|passport|savings|debt|income|revenue|profit|clients|"
    r"customers|users|followers|mrr|arr|salary|raise|switched|transition\w*|"
    r"airdrop\w*|testnet\w*|quest\w*|quests|galxe|layer3|zealy|kaito|devpost|kaggle|zindi|"
    r"hackerearth|mlh|topcoder|codechef|codewars|leetcode|"
    r"level up|proud|grateful|thankful|blessed|proof|hard work|"
    r"presentation\w*|speaker\w*|panel\w*|podcast\w*|guest post\w*|newsletter\w*|"
    r"open source|oss|repo\w*|pull request\w*|contribution\w*"
    r")\b",
    re.I,
)

STOP = set("""
a an the and or but if then than that this these those it its i me my mine you your
yours he she they them their we us our ours is are was were be been being am do does
did doing have has had having will would shall should can could of to in on for with
at by from as up down out over under again further once here there all any both each
few more most other some such no nor not only own same so too very just now today
tomorrow yesterday this year last year next first second one two three months month
year years day days week weeks time times people person im ive id ill dont cant wont
""".split())

WORD = re.compile(r"[a-z][a-z0-9'&\-]{1,}")
MENTION = re.compile(r"@\w+")
URL = re.compile(r"https?://\S+")

# Opportunity families. Every category carries the phrase that names it, so a
# mapped term is a term this tool can search for.
CATEGORIES = {
    "grants_funding": [
        "grant", "grants", "microgrant", "micro-grant", "devgrant", "dev grant",
        "funding", "travel grant", "blockchain grant", "ecosystem grant",
        "research grant", "small grant", "matched grant", "cash prize",
    ],
    "bounties": [
        "bounty", "bounties", "bug bounty", "bugbounty", "open source bounty",
        "fix bounty", "task bounty", "paid bounty", "bounty program",
    ],
    "hackathons": [
        "hackathon", "hackathons", "datathon", "datathons", "buildathon",
        "codeathon", "campus hackathon", "online hackathon", "ai hackathon",
        "crypto hackathon", " hack", "sprint",
    ],
    "competitions": [
        "competition", "competitions", "contest", "contests", "challenge",
        "challenges", "coding challenge", "leetcode challenge", "tournament",
        "leaderboard", "capture the flag", "ctf", "case competition",
    ],
    "scholarships_education": [
        "scholarship", "scholarships", "tuition", "stipend", "education fund",
        "course free", "free course", "certification", "certificate",
        "bootcamp scholarship", "paid course", "voucher",
    ],
    "fellowships_residencies": [
        "fellowship", "fellowships", "residency", "residencies", "fellow",
        "research fellowship", "visiting fellow", "writer residency",
        "artist residency", "cohort", "cohorts",
    ],
    "accelerators": [
        "accelerator", "accelerators", "incubator", "incubators", "pre-seed",
        "seed fund", "startup program", "y combinator", "yc", "techstars",
        "antler", "founder institute", "demo day",
    ],
    "ambassador_programs": [
        "ambassador", "ambassadors", "campus ambassador", "brand ambassador",
        "community manager", "developer advocate", "devrel", "content creator",
        "creator program", "advocate program", "champion",
    ],
    "referral_affiliate": [
        "referral", "referrals", "affiliate", "referral bonus", "cashback",
        "sign up bonus", "invite link", "rewards program",
    ],
    "freelance_gigs": [
        "freelance", "gig", "gigs", "contract", "contracts", "side hustle",
        "paid task", "paid gig", "hourly", "per hour", "remote work",
        "annotation", "data annotation", "expert tasks", "ai rater",
    ],
    "crypto_quests": [
        "airdrop", "airdrops", "testnet", "testnets", "quest", "quests",
        "galxe", "layer3", "zealy", "kaito yaps", "yaps", "points program",
        "whitelist", "allowlist", "mint", "early access",
    ],
    "speaking_creator": [
        "call for papers", "call for speakers", "cfp", "speaker", "speaking",
        "speak at", "panel", "panels", "podcast", "guest post", "newsletter",
        "featured on", "interview", "press", "media feature", "collab",
    ],
    "writing_publishing": [
        "writing contest", "essay", "essays", "published", "publication",
        "paper", "papers", "journal", "arxiv", "anthology", "blog post",
        "guest article", "editorial",
    ],
    "hiring_jobs": [
        "hired", "offer", "offer letter", "job", "jobs", "role", "position",
        "recruiter", "hiring", "internship", "apprenticeship", "new grad",
        "remote job", "referral",
    ],
    "open_source": [
        "open source", "oss", "repo", "repos", "pull request", "pr merged",
        "maintainer", "contributor", "contribution", "gsoc", "gsocext",
        "outreachy", "season of docs", "lfx mentorship",
    ],
    "competitions_platform": [
        "kaggle", "zindi", "devpost", "hackerearth", "topcoder", "codechef",
        "codewars", "leetcode", "mlh", "devfolio", "dorahacks", "ethglobal",
    ],
    "design_creative": [
        "design contest", "logo contest", "poster contest", "dribbble",
        "behance", "99designs", "design brief", "art challenge",
        "illustration", "ui challenge",
    ],
    "sports_physical": [
        "marathon", "race", "tournament", "league", "medal", "gold medal",
        "certificate", "fitness", "gym", "pr", "personal record",
    ],
}


def load_corpus(tweet_id):
    rows = []
    qpath = OUT / f"quotes-{tweet_id}.json"
    rpath = OUT / f"replies-{tweet_id}.json"
    if qpath.exists():
        rows += [{"kind": "quote", **r} for r in json.loads(qpath.read_text(encoding="utf-8"))]
    if rpath.exists():
        rows += [{"kind": "reply", **r} for r in json.loads(rpath.read_text(encoding="utf-8"))]
    return rows


def norm(text):
    return MENTION.sub(" ", URL.sub(" ", (text or "")))


def candidates(text):
    words = WORD.findall(norm(text).lower())
    out = set(w for w in words if w not in STOP and len(w) >= 3)
    for a, b in zip(words, words[1:]):
        if a not in STOP and b not in STOP:
            out.add(f"{a} {b}")
    for a, b, c in zip(words, words[1:], words[2:]):
        if a not in STOP and c not in STOP:
            out.add(f"{a} {b} {c}")
    return {w for w in out if w not in STOP}


def capital_entities(text):
    """Proper-noun runs a search can use: 'Google Summer of Code', 'MLH'."""
    runs = re.findall(r"\b(?:[A-Z][A-Za-z0-9&.\-]{1,}|[A-Z]{2,})\b(?:\s+(?:[A-Z][A-Za-z0-9&.\-]{1,}|[A-Z]{2,}|of|for|the|and))*", text or "")
    keep = []
    for r in runs:
        words = r.split()
        if 1 <= len(words) <= 5 and not all(w in STOP for w in words):
            keep.append(r.strip())
    return keep


def selftest():
    assert WIN_ANCHOR.search("I got my first client this year")
    assert WIN_ANCHOR.search("Won a hackathon and pocketed the grant")
    assert WIN_ANCHOR.search("Graduated and got hired two weeks later")
    assert not WIN_ANCHOR.search("the weather is lovely today in lagos")
    assert not WIN_ANCHOR.search("follow me for more tech content")
    assert "hackathon" in candidates("I WON a hackathon!!")
    assert "bug bounty" in candidates("earned my first bug bounty")
    assert "Google Summer of Code" in capital_entities("shipped my GSoC patch, thanks Google Summer of Code")
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tweet", default=DEFAULT_TWEET)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--max-df", type=int, default=400,
                    help="archive ceiling; above this a word is too generic to search")
    ap.add_argument("--min-anchored", type=int, default=2)
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0

    rows = load_corpus(a.tweet)
    wins = [r for r in rows if WIN_ANCHOR.search(norm(r.get("text", "")))]
    print(f"corpus: {len(rows)} posts, {len(wins)} look like wins")

    # Archive frequency, one pass, for specificity only.
    archive_df = Counter()
    if ARCHIVE.exists():
        with ARCHIVE.open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    text = json.loads(line).get("text", "")
                except json.JSONDecodeError:
                    continue
                low = norm(text).lower()
                for c in candidates(low):
                    archive_df[c] += 1

    inside = Counter()
    entities = Counter()
    entity_likes = Counter()
    cat_hits = Counter()
    for r in wins:
        text = norm(r.get("text", ""))
        for c in candidates(text.lower()):
            inside[c] += 1
        for e in capital_entities(text):
            entities[e] += 1
            entity_likes[e] += int((r.get("metrics") or {}).get("likes") or 0)
        low = text.lower()
        for cat, words in CATEGORIES.items():
            if any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in words):
                cat_hits[cat] += 1

    scored = []
    for term, n in inside.items():
        df = archive_df.get(term, 0)
        if n < a.min_anchored:
            continue
        if df > a.max_df:
            continue
        scored.append((term, n, df))
    scored.sort(key=lambda t: (-t[1], t[2]))
    for term, n, df in scored:
        for cat, words in CATEGORIES.items():
            if term in words or any(w == term for w in words):
                cat_hits[cat] += 0  # category tally already counted above
                break

    report = OUT / "win-terms.md"
    lines = [
        f"# Win vocabulary harvested from tweet {a.tweet}",
        "",
        f"Corpus: {len(rows)} posts ({len(wins)} claim a win). "
        f"Archive ceiling: {a.max_df} tweets.",
        "",
        "## Categories hit (win posts per category)",
        "",
        "| category | win posts |",
        "| --- | --- |",
    ]
    for cat, n in cat_hits.most_common():
        lines.append(f"| {cat} | {n} |")
    lines += ["", "## Harvested phrases (win-post count, archive count)", "",
              "| phrase | in win posts | in archive |", "| --- | --- | --- |"]
    for term, n, df in scored[:400]:
        lines.append(f"| {term} | {n} | {df} |")
    lines += ["", "## Named programmes (capitalised, mentions, total likes)", "",
              "| programme | mentions | likes |", "| --- | --- | --- |"]
    for e, n in entities.most_common(60):
        lines.append(f"| {e} | {n} | {entity_likes[e]} |")
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {report}")
    print("top phrases:", [t for t, _, _ in scored[:25]])

    queries = {
        "tweet": a.tweet,
        "corpus": len(rows),
        "wins": len(wins),
        "categories": dict(cat_hits),
        "phrases": [{"term": t, "wins": n, "archive_df": df} for t, n, df in scored[:400]],
        "programmes": [{"name": e, "mentions": n, "likes": entity_likes[e]}
                       for e, n in entities.most_common(60)],
        "archive_ceiling": a.max_df,
    }
    qpath = OUT / "win-queries.json"
    qpath.write_text(json.dumps(queries, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {qpath}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())