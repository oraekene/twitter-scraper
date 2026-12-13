"""Scan the live bookmarks store for every tweet that mentions Muse and split
the setup tweets from the rest.

The store is %USERPROFILE%\\.fieldtheory\\bookmarks\\bookmarks.jsonl, one JSON
tweet per line. bookmarks.db is the FTS index of the same data but it is stale
(last written 2026-11-08), so it cannot answer a question that needs tweets
bookmarked since then. This reads the file the sync writes to.

Muse names one product in this account: the Meta personal assistant at muse.ai
(also called Muse AI, from the Muse Spark and Ember models). The earlier rough
split of "AI tool" and "agent" was wrong, they are the same thing. What matters
for the user is whether a tweet is about SETTING UP access (account, signup,
install, proxy, waitlist, redeem code) or about using Muse afterwards.

Run: python hiring/muse_scan.py
"""

import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

STORE = os.path.expandvars(r'%USERPROFILE%\.fieldtheory\bookmarks\bookmarks.jsonl')

# Setup and access language. Tight on purpose: the first version matched any
# long tweet containing the word "code" or "account" anywhere, which pulled in
# two essays on agent network effects that have nothing to do with setup.
SETUP = re.compile(
    r"(sign[\s-]?up|sign\s?in|log\s?in|log\s?on|account|redeem|referral|"
    r"install|download|proxy|vpn|waitlist|\.ai/join|muse\.ai|"
    r"1\s?b(illion)?\s?token|create (an? )?(muse|account)|"
    r"how to (try|use|create|get|access)|anyone can |is now available|"
    r"try it now|free until|opt(ed|ing)? in|switch off)", re.I)

# Use, results, opinions. Separated only to make the setup list auditable.
USE = re.compile(
    r"(edited|edit(ed)? my|clipping|clip|automat|generate|voice ?over|"
    r"goated|beat|slandering|use cases|tutor|arbitrage|millionaires)", re.I)


def flat(t):
    return re.sub(r'\s+', ' ', t or '').strip()


def parse(raw):
    d = json.loads(raw)
    q = d.get('quotedTweet') or {}
    return {
        'id': d.get('id') or d.get('tweetId'),
        'url': d.get('url') or '',
        'handle': d.get('authorHandle') or '',
        'name': d.get('authorName') or '',
        'date': d.get('postedAt') or '',
        'text': d.get('text') or '',
        'qt': q.get('text') or '',
        'qt_handle': q.get('authorHandle') or '',
    }


def main():
    setup, other, name_only = [], [], []
    lines = 0
    with open(STORE, encoding='utf-8') as f:
        for raw in f:
            lines += 1
            low = raw.lower()
            if 'muse' not in low:
                continue
            r = parse(raw)
            body = r['text'] + ' ' + r['qt']
            if 'muse' not in body.lower():
                # The word lives only in the author name or handle.
                if 'muse' in (r['handle'] + r['name'] + r['qt_handle']).lower():
                    name_only.append(r)
                continue
            if SETUP.search(body):
                setup.append(r)
            else:
                other.append(r)

    def key(r):
        return r['date']

    print(f'store: {lines} bookmark lines')
    print(f'setup tweets: {len(setup)}')
    print(f'other muse tweets: {len(other)}')
    print(f'author name only (not about Muse): {len(name_only)}')

    print('\n=== every mention of muse/muse.ai is the Meta assistant; '
          'these are the setup and access tweets ===')
    for r in sorted(setup, key=key):
        print(f"\n@{r['handle']} / {r['name']}  {r['date']}\n{r['url']}")
        print(flat(r['text'])[:600])
        if r['qt']:
            print('  [quote of @%s] %s' % (r['qt_handle'], flat(r['qt'])[:300]))

    print('\n=== the rest: using Muse, opinions, news (no setup) ===')
    for r in sorted(other, key=key):
        print(f"@{r['handle']} ({r['date'][:16]}) {r['url']} :: {flat(r['text'])[:140]}")

    print('\n=== name contains muse, not about Muse ===')
    for r in sorted(name_only, key=key):
        print(f"@{r['handle']} / {r['name']} ({r['date'][:16]}) {r['url']}")


if __name__ == '__main__':
    main()