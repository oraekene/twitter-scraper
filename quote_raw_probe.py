"""Fetch every quote tweet of the December-achievements tweet and save the corpus.

Quotes are found by searching the tweet's URL text (the X `url:` operator is
dead through this client). Writes out/quotes-2127304060814455234.json.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expandvars(r"%APPDATA%\uv\tools\twitter-cli\Lib\site-packages"))

from twitter_cli import cli  # noqa: E402
from twitter_cli.client import TwitterClient  # noqa: E402

HERE = Path(__file__).parent
OUT = HERE / "out"

URL = "https://x.com/teddi_speaks/status/2127304060814455234"
TWEET_ID = "2127304060814455234"

client = cli._get_client({}, quiet=True)

seen = {}
for product in ("Latest", "Top"):
    for extra in ("", " -filter:replies", " -filter:retweets"):
        q = URL + extra
        try:
            tweets = client.fetch_search(query=q, count=500, product=product)
        except Exception as e:  # noqa: BLE001
            print(f"[{product}] {q!r} -> ERROR {type(e).__name__}: {e}")
            continue
        new = 0
        for t in tweets:
            key = str(t.id)
            if key not in seen:
                seen[key] = {
                    "id": t.id,
                    "author": t.author.screen_name,
                    "name": getattr(t.author, "name", ""),
                    "text": t.text,
                    "metrics": {
                        "likes": getattr(t, "likes", 0),
                        "retweets": getattr(t, "retweets", 0),
                        "replies": getattr(t, "replies", 0),
                        "quotes": getattr(t, "quotes", 0),
                    },
                }
                new += 1
        print(f"[{product}] {q!r} -> {len(tweets)} tweets, {new} new")

rows = sorted(seen.values(), key=lambda r: -r["metrics"]["likes"])
OUT.mkdir(exist_ok=True)
path = OUT / f"quotes-{TWEET_ID}.json"
path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"saved {path} with {len(rows)} unique quote tweets")