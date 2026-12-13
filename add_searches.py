"""Add the harvested win-opportunity searches to hiring/searches.json.

One entry per family, one pair per source (local bookmarks, live X), matching the
existing file shape. Idempotent: an existing name is left alone.
"""
import json
from pathlib import Path

PATH = Path(__file__).parent / "hiring" / "searches.json"

NEW = [
    {
        "name": "quests-bookmarks",
        "source": "bookmarks",
        "enabled": True,
        "every_days": 1,
        "time": "09:12",
        "days_back": 30,
        "limit": 200,
        "min_likes": 0,
        "notes": "Airdrop farming, quest platforms and testnet work: Galxe, Layer3, Kaito, TGE. Harvested from the December achievements tweet.",
        "query": '"airdrop" OR "airdrop farming" OR "TGE" OR "Galxe" OR "Layer3" OR "Kaito" OR "zealy" OR "quest" OR "testnet" OR "faucet" -filter:replies',
    },
    {
        "name": "quests-live",
        "source": "live",
        "enabled": True,
        "every_days": 4,
        "time": "09:22",
        "days_back": 14,
        "limit": 50,
        "min_likes": 5,
        "notes": "Same quest and airdrop vocabulary searched on X itself.",
        "query": '"airdrop" OR "airdrop farming" OR "TGE" OR "Galxe" OR "Layer3" OR "Kaito" OR "zealy" OR "quest" OR "testnet" OR "faucet" -filter:replies',
    },
    {
        "name": "yap-kol-bookmarks",
        "source": "bookmarks",
        "enabled": True,
        "every_days": 1,
        "time": "09:13",
        "days_back": 30,
        "limit": 200,
        "min_likes": 0,
        "notes": "Paid yap, KOL and ambassador programmes: paid posting, contributor and advocate roles.",
        "query": '"paid yap" OR "yap and earn" OR "KOL" OR "ambassador" OR "contributor program" OR "advocate" -filter:replies',
    },
    {
        "name": "yap-kol-live",
        "source": "live",
        "enabled": True,
        "every_days": 4,
        "time": "09:23",
        "days_back": 14,
        "limit": 50,
        "min_likes": 5,
        "notes": "The paid yap and ambassador vocabulary searched on X itself.",
        "query": '"paid yap" OR "yap and earn" OR "KOL" OR "ambassador" OR "contributor program" OR "advocate" -filter:replies',
    },
    {
        "name": "giveaway-bookmarks",
        "source": "bookmarks",
        "enabled": True,
        "every_days": 1,
        "time": "09:14",
        "days_back": 7,
        "limit": 200,
        "min_likes": 0,
        "notes": "Giveaways and whitelist drops, the cheapest entry on X. Short window because they expire.",
        "query": '"giveaway" OR "giving away" OR "winner" OR "WL" OR "whitelist" -filter:replies',
    },
    {
        "name": "giveaway-live",
        "source": "live",
        "enabled": True,
        "every_days": 2,
        "time": "09:24",
        "days_back": 3,
        "limit": 50,
        "min_likes": 5,
        "notes": "Live giveaways, fresh windows only.",
        "query": '"giveaway" OR "giving away" OR "winner" OR "WL" OR "whitelist" -filter:replies',
    },
    {
        "name": "bounty-opensource-bookmarks",
        "source": "bookmarks",
        "enabled": True,
        "every_days": 1,
        "time": "09:15",
        "days_back": 30,
        "limit": 200,
        "min_likes": 0,
        "notes": "Bug and open source bounties, GSoC and Outreachy: paid code work outside the AI data platforms.",
        "query": '"bug bounty" OR "bounty" OR "bounties" OR "GSoC" OR "outreachy" OR "open source contribution" -filter:replies',
    },
    {
        "name": "bounty-opensource-live",
        "source": "live",
        "enabled": True,
        "every_days": 4,
        "time": "09:25",
        "days_back": 14,
        "limit": 50,
        "min_likes": 5,
        "notes": "Bounty and open source programme vocabulary searched on X itself.",
        "query": '"bug bounty" OR "bounty" OR "bounties" OR "GSoC" OR "outreachy" OR "open source contribution" -filter:replies',
    },
    {
        "name": "win-collab-bookmarks",
        "source": "bookmarks",
        "enabled": True,
        "every_days": 1,
        "time": "09:16",
        "days_back": 30,
        "limit": 200,
        "min_likes": 0,
        "notes": "First-money and collaboration wins: paid collaborations, teaching, mentorship, relocation. These posts name the programmes that paid.",
        "query": '"made my first" OR "first client" OR "paid collaboration" OR "taught students" OR "mentorship" OR "relocated to" -filter:replies',
    },
    {
        "name": "win-collab-live",
        "source": "live",
        "enabled": True,
        "every_days": 4,
        "time": "09:26",
        "days_back": 14,
        "limit": 50,
        "min_likes": 5,
        "notes": "The collaboration and first-money vocabulary searched on X itself.",
        "query": '"made my first" OR "first client" OR "paid collaboration" OR "taught students" OR "mentorship" OR "relocated to" -filter:replies',
    },
]

data = json.loads(PATH.read_text(encoding="utf-8"))
by_name = {s["name"]: s for s in data["searches"]}
added, fixed = [], []
for entry in NEW:
    name = entry["name"]
    if name in by_name:
        continue
    data["searches"].append(entry)
    added.append(name)

# gig-live's note contradicts its own enabled flag; the search works again.
gig_live = by_name.get("gig-live")
if gig_live and "Disabled until you turn it on" in gig_live.get("notes", ""):
    gig_live["notes"] = ("The gig search on X itself. Live X search works again since "
                         "twitter-cli 0.9.0; before that it returned HTTP 404 and "
                         "matched nothing.")
    fixed.append("gig-live note")

PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"added {len(added)} searches: {added}")
print(f"fixed: {fixed}")
print(f"searches.json now holds {len(data['searches'])} entries")