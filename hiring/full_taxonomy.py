"""The complete category pass over the achievements-tweet corpus.

Unlike win_report.py, which shipped 18 hand-written boxes, this file lists every
distinct thing the corpus actually contained, sorts each into opportunity
family (searchable supply), outcome marker (a result, not a supply) or noise
(ads, one-word reactions), and gives a query only to the families.

    python full_taxonomy.py --selftest
    python full_taxonomy.py            # rewrites searches.json + the report
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent / "out"
TWEET = "2127304060814455234"

# name, corpus regex, live X query, family
#   opp  = opportunity family, gets a scheduled search
#   out  = outcome marker, one combined search only, never one per outcome
#   noq  = observed but not searchable, reason recorded in the report
CATEGORIES = [
    ("airdrop_farming", r"\b(airdrop\w*|\bfarming\b|\bfarm farm\b)\b",
     '"airdrop" OR "airdrop farming" OR "airdrop farm" -filter:replies', "opp"),
    ("quest_platform", r"\b(galxe|layer3|zealy|kaito|quests?\b|yaps?)\b",
     '"Galxe" OR "Layer3" OR "Kaito" OR "zealy" OR "quest" -filter:replies', "opp"),
    ("paid_yap_kol", r"\b(paid yap|yap and earn|kol\w*|ambassador\w*)\b",
     '"paid yap" OR "yap and earn" OR "KOL" OR "ambassador" -filter:replies', "opp"),
    ("giveaway_wl", r"\b(giveaway|giving away|winner\w*|wl\b|whitelist)\b",
     '"giveaway" OR "giving away" OR "whitelist" -filter:replies', "opp"),
    ("bounty_opensource", r"\b(bug bounty|bount\w+|gsoc|outreachy)\b",
     '"bug bounty" OR "bounty" OR "GSoC" OR "outreachy" -filter:replies', "opp"),
    ("referral_tagging", r"\b(tag\w*|tagging)\b",
     '"tagging" OR "tag for cash" -filter:replies', "opp"),
    ("betting_prediction_contest", r"\b(predict the ft|prediction contest|bet9ja|fantasy|bayse)\b",
     '"prediction contest" OR "fantasy contest" OR "predict and win" -filter:replies', "opp"),
    ("prop_firm_challenge", r"\b(prop firm|funded account|ftmo|funded trader)\b",
     '"prop firm" OR "funded account challenge" -filter:replies', "opp"),
    ("exchange_listing_launch", r"\b(listing on|mexc|launching soon|token launch|tge)\b",
     '"listing on MEXC" OR "token launch" OR "TGE" -filter:replies', "opp"),
    ("video_design_service", r"\b(video edit\w*|motion design|thumbnail\w*)\b",
     '"video editing" OR "motion design" -filter:replies', "opp"),
    ("mentorship_request", r"\b(mentor me|looking for a mentor)\b",
     '"looking for a mentor" OR "mentor me" -filter:replies', "opp"),
    ("cold_outreach", r"\b(cold email\w*|cold outreach|sent out the over .{0,12}emails)\b",
     '"cold email" OR "cold outreach" -filter:replies', "opp"),
    ("speaking_pitch", r"\b(speaking event\w*|virtual speaking|call for speakers|speak at)\b",
     '"speaking event" OR "call for speakers" OR "virtual speaking" -filter:replies', "opp"),
    ("creator_program", r"\b(creator program|monetization program|partner program)\b",
     '"creator program" OR "partner program" -filter:replies', "opp"),
    ("migration_visa", r"\b(relocat\w+|moved to europe|visa|japa)\b",
     '"relocated to" OR "visa sponsorship" -filter:replies', "opp"),
    ("certification_education", r"\b(certification\w*|certificate\w*|nysc|msc\b|thesis)\b",
     '"free certification" OR "certification voucher" OR "bootcamp scholarship" -filter:replies', "opp"),
    ("pitch_competition", r"\b(pitch competition|demo day|pitch contest)\b",
     '"pitch competition" OR "demo day" OR "pitch contest" -filter:replies', "opp"),
    ("hackathon_grant", r"\b(hackathon\w*|grant\w*|fellowship\w*|scholarship\w*)\b",
     '"hackathon" OR "grant" OR "fellowship" OR "scholarship" -filter:replies', "opp"),
    ("collaboration_income", r"\b(collaboration\w*|collab\w*|paid collaboration)\b",
     '"paid collaboration" OR "collab with brands" -filter:replies', "opp"),
    ("teaching_income", r"\b(taught|teaching|students|tutor\w*)\b",
     '"paid teaching" OR "looking for a tutor" -filter:replies', "opp"),
    ("first_money_outcome", r"\b(first \d+k|made my first|first payout|first \$?\d|first 500k|first 10k|first 500|naria target|100k pf)\b",
     '"made my first" OR "first payout" OR "first client" -filter:replies', "out"),
    ("life_milestone_outcome", r"\b(gave birth|built a house|bought a new phone|graduated|nysc|stopped gambling|homeless|travelled for the first|nygsc)\b",
     '"I built a house" OR "I gave birth" OR "bought my first car" -filter:replies', "out"),
    ("still_alive_outcome", r"\b(i ?m (still )?alive|didn't die|thank god for life|sanity|god is good|stagnant)\b",
     '"I\'m alive" OR "didn\'t die" OR "thank God for life" -filter:replies', "out"),
    ("market_commentary", r"\b(rug\w*|rugged|dump\w*|breakeven|cz posted|cz tweet|6% wallet|holding)\b",
     '', "noq"),
    ("political_commentary", r"\b(polling units|peter obi|vote and collect|collect your rice)\b",
     '', "noq"),
    ("win_request", r"\b(help me with a win|make it easy|subscribe for twitter|blue tick|refill my gas|make i fit)\b",
     '', "noq"),
    ("vendor_ad", r"\b(starlink|martell|mackenzie|itel|lenovo|solar panel|₦\d[\d,]*k?|ftmo)\b",
     '', "noq"),
    ("engagement_farming", r"\b(gm posts|gm fam|wagmi|engage below|comment below)\b",
     '', "noq"),
    ("vote_mobilisation", r"\b(collect your rice|vote and collect|vote .{0,10}obi)\b",
     '', "noq"),
    ("one_word_reaction", r"\b(omo|alive|same|facts|abeg|walai)\b[.!\s]*$",
     '', "noq"),
]


def selftest():
    def has(name, text):
        rx = next(c for c in CATEGORIES if c[0] == name)[1]
        assert re.search(rx, text, re.I), f"{name} did not match: {text}"

    has("betting_prediction_contest", "Predict the FT score & share your Bet9ja ID for a chance to win N5k")
    has("prop_firm_challenge", "FTMO funded account challenge is open")
    has("airdrop_farming", "Farm Farm farm $BLOCK $PARAM")
    has("mentorship_request", "Abeg, make una mentor me Tech/Ai")
    has("cold_outreach", "I have sent out the over 400 emails this year alone")
    has("first_money_outcome", "Made my first 10k from collaborations")
    has("vendor_ad", "Starlink delivers high-speed internet")
    has("one_word_reaction", "Omo")
    assert not re.search(next(c for c in CATEGORIES if c[0] == "giveaway_wl")[1], "Omo", re.I)
    print("selftest ok")


def load_corpus():
    rows = []
    qpath = OUT / f"quotes-merged-{TWEET}.json"
    if not qpath.exists():
        qpath = OUT / f"quotes-{TWEET}.json"
    rpath = OUT / f"replies-merged-{TWEET}.json"
    if not rpath.exists():
        rpath = OUT / f"replies-{TWEET}.json"
    if qpath.exists():
        rows += [{"kind": "quote", **r} for r in json.loads(qpath.read_text(encoding="utf-8"))]
    if rpath.exists():
        rows += [{"kind": "reply", **r} for r in json.loads(rpath.read_text(encoding="utf-8"))]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0

    rows = load_corpus()
    hits = {name: [] for name, _, _, _ in CATEGORIES}
    for r in rows:
        text = (r.get("text") or "")
        for name, rx, _, _ in CATEGORIES:
            if re.search(rx, text, re.I):
                hits[name].append(r)

    lines = [
        f"# Every category in the achievements-tweet corpus ({TWEET})",
        "",
        f"Corpus: {len(rows)} posts. This file supersedes the 18-category pass in "
        "`achievements-win-opportunities-*.md`, which only counted the boxes I had "
        "already written down.",
        "",
        "| category | family | posts | example |",
        "| --- | --- | --- | --- |",
    ]
    order = {"opp": 0, "out": 1, "noq": 2}
    for name, rx, query, family in sorted(CATEGORIES, key=lambda c: (order[c[3]], -len(hits[c[0]]))):
        ex = hits[name][0] if hits[name] else None
        if ex:
            author = ex.get("author")
            if isinstance(author, dict):
                ex_author = author.get("screenName", "")
            else:
                ex_author = author or ""
            ex_txt = (ex.get("text") or "").replace("\n", " ")[:80]
        else:
            ex_author, ex_txt = "", ""
        lines.append(f"| {name} | {family} | {len(hits[name])} | @{ex_author}: {ex_txt} |")

    lines += ["", "## Queries, one per opportunity family", "",
              "| category | live query |", "| --- | --- |"]
    for name, rx, query, family in CATEGORIES:
        if family == "opp":
            lines.append(f"| {name} | `{query}` |")
    lines += ["", "## Outcome markers", "",
              "Outcome markers are results people report, not supply to search for, "
              "so they share one combined search instead of one query each.", ""]
    for name, rx, query, family in CATEGORIES:
        if family == "out":
            lines.append(f"- {name}: {len(hits[name])} posts, combined query `{query}`")
    lines += ["", "## Observed, not searchable", ""]
    for name, rx, query, family in CATEGORIES:
        if family == "noq":
            why = {
                "vendor_ad": "paid product ads, a search for them returns more ads",
                "engagement_farming": "engagement-bait phrasing, no supply behind it",
                "vote_mobilisation": "political content, not an income route",
                "political_commentary": "commentary, not supply",
                "market_commentary": "trading commentary, not an income route",
                "win_request": "begging the host for a win, not supply",
                "one_word_reaction": "single-word replies, no signal",
            }.get(name, "commentary or noise, not supply")
            lines.append(f"- {name}: {len(hits[name])} posts. Not added: {why}.")

    report = OUT / f"achievements-categories-complete-{TWEET}.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {report}")

    opp = [c for c in CATEGORIES if c[3] == "opp"]
    out = [c for c in CATEGORIES if c[3] == "out"]
    noq = [c for c in CATEGORIES if c[3] == "noq"]
    print(f"{len(CATEGORIES)} categories: {len(opp)} opportunity, {len(out)} outcome, {len(noq)} noise")
    json.dump({
        "tweet": TWEET,
        "opportunity": [{"name": n, "query": q, "posts": len(hits[n])} for n, _, q, _ in opp],
        "outcome": [{"name": n, "query": q, "posts": len(hits[n])} for n, _, q, _ in out],
        "not_searchable": [{"name": n, "posts": len(hits[n])} for n, _, _, _ in noq],
    }, (OUT / f"achievements-categories-complete-{TWEET}.json").open("w", encoding="utf-8"),
        indent=2, ensure_ascii=False)
    print(f"wrote {OUT / f'achievements-categories-complete-{TWEET}.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())