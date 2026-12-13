"""Page every reply of one tweet through the CLI's own cursor support.

`twitter tweet <id>` prints one page of replies and hides the cursor, so the
conversation caps near 115 of 292. The library underneath exposes
`fetch_tweet_detail(tweet_id, count, cursor, return_cursor=True)`, which walks
the rest, so this script drives it directly and merges the pages.

    python deep_replies.py 2127304060814455234                 # fetch every page
    python deep_replies.py 2127304060814455234 --max-pages 5   # bounded run
    python deep_replies.py --selftest                          # no network

Writes out/replies-deep-<id>.json in the same shape as the crawler's replies.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "out"
sys.path.insert(0, str(HERE))
sys.path.insert(0, os.path.expandvars(r"%APPDATA%\uv\tools\twitter-cli\Lib\site-packages"))
from sync_bookmarks import load_env  # noqa: E402


def get_client():
    from twitter_cli import cli  # imported lazily so --selftest needs no install
    load_env()
    return cli._get_client({}, quiet=True)


def shape(tweet):
    author = tweet.author
    handle = getattr(author, "screen_name", None) or getattr(author, "screenName", "")
    return {
        "id": tweet.id,
        "author": handle,
        "text": tweet.text,
        "metrics": {
            "likes": getattr(tweet, "likes", 0),
            "retweets": getattr(tweet, "retweets", 0),
            "replies": getattr(tweet, "replies", 0),
            "quotes": getattr(tweet, "quotes", 0),
        },
    }


def page(client, tweet_id, cursor, ranking="Relevance"):
    """One page. Returns (tweets, next_cursor).

    The client hardcodes rankingMode, so Recency is reached by calling the
    private timeline fetcher with the same variables and one changed value.
    """
    if ranking == "Relevance":
        tweets, cursor = client.fetch_tweet_detail(
            tweet_id, count=100, cursor=cursor, return_cursor=True)
        return tweets, cursor
    extract = lambda data: (  # noqa: E731
        _deep_get_local(data, "data", "tweetResult", "result", "timeline", "instructions")
        or _deep_get_local(data, "data", "threaded_conversation_with_injections_v2", "instructions"))
    from twitter_cli import client as client_mod
    result = client._fetch_timeline(
        "TweetDetail",
        100,
        extract,
        extra_variables={
            "focalTweetId": tweet_id,
            "referrer": "tweet",
            "with_rux_injections": False,
            "includePromotedContent": True,
            "rankingMode": ranking,
            "withCommunity": True,
            "withQuickPromoteEligibilityTweetFields": True,
            "withBirdwatchNotes": True,
            "withVoice": True,
        },
        override_base_variables=True,
        field_toggles={
            "withArticleRichContentState": True,
            "withArticlePlainText": False,
            "withGrokAnalyze": False,
            "withDisallowedReplyControls": False,
        },
        start_cursor=cursor,
        return_cursor=True,
        truncate=cursor is not None,
    )
    return result


def _deep_get_local(data, *keys):
    for k in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(k)
    return data


def harvest(client, tweet_id, max_pages=30, pause=1.5, ranking="Relevance"):
    """Walk the cursor until it repeats, empties or the page cap is hit."""
    seen, cursor, stop_reason = {}, None, "pages exhausted"
    for _ in range(max_pages):
        tweets, next_cursor = page(client, tweet_id, cursor, ranking)
        for t in tweets:
            seen.setdefault(t.id, t)
        if not tweets:
            stop_reason = "empty page"
            break
        if next_cursor in (None, "", cursor):
            stop_reason = "cursor exhausted"
            break
        cursor = next_cursor
        time.sleep(pause)
    return list(seen.values()), stop_reason


def selftest():
    class Fake:
        def __init__(self):
            self.n = 0

        def fetch_tweet_detail(self, tweet_id, count=20, cursor=None, return_cursor=False):
            self.n += 1
            page = [type("T", (), {"id": f"{tweet_id}-{self.n}-{i}", "author": type("A", (), {"screenName": "x"})(),
                                   "text": "hi", "likes": 1, "retweets": 0, "replies": 0, "quotes": 0})()
                    for i in range(3)]
            return (page, None if self.n >= 3 else f"c{self.n}")

    tweets, reason = harvest(Fake(), "42", max_pages=10, pause=0)
    assert len(tweets) == 9, len(tweets)
    assert reason == "cursor exhausted", reason
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tweet_id", nargs="?")
    ap.add_argument("--max-pages", type=int, default=30)
    ap.add_argument("--pause", type=float, default=1.5)
    ap.add_argument("--ranking", choices=["Relevance", "Recency"], default="Relevance")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0
    if not a.tweet_id:
        ap.error("tweet_id is required")
    client = get_client()
    tweets, reason = harvest(client, a.tweet_id, a.max_pages, a.pause, a.ranking)
    rows = [shape(t) for t in tweets]
    path = OUT / f"replies-deep-{a.tweet_id}.json"
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"fetched {len(rows)} unique posts, stop reason: {reason}, saved {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())