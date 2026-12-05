"""Maintainer script: refresh data/github-stats.json from the GitHub GraphQL API.
Needs GITHUB_TOKEN in the environment (never committed). The site build only reads the cached JSON."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import json, os
from urllib.request import Request, urlopen

LOGIN = 'Lucifer-Newstar'
OUT = Path(__file__).parent / 'data' / 'github-stats.json'
FIELDS = 'totalCommitContributions totalPullRequestContributions totalPullRequestReviewContributions totalIssueContributions'

def month_starts(end, n=12):
    y, m = end.year, end.month
    out = []
    for _ in range(n):
        out.append(date(y, m, 1))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(out))

def main():
    now = datetime.now(timezone.utc)
    today = now.date()
    start = date(today.year, 1, 1)
    months = month_starts(today, today.month)
    parts = [f'year:contributionsCollection(from:"{start}T00:00:00Z",to:"{now:%Y-%m-%dT%H:%M:%SZ}"){{{FIELDS}}}']
    for i, ms in enumerate(months):
        nxt = date(ms.year + (ms.month == 12), ms.month % 12 + 1, 1)
        lo = max(ms, start)
        hi = min(nxt, today + timedelta(days=1))
        parts.append(f'm{i}:contributionsCollection(from:"{lo}T00:00:00Z",to:"{hi}T00:00:00Z"){{{FIELDS}}}')
    query = 'query{user(login:"%s"){%s}}' % (LOGIN, ' '.join(parts))
    req = Request('https://api.github.com/graphql', data=json.dumps({'query': query}).encode(),
                  headers={'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'User-Agent': 'portfolio-stats'})
    u = json.load(urlopen(req, timeout=30))['data']['user']
    pick = lambda c: {'commits': c['totalCommitContributions'], 'prs': c['totalPullRequestContributions'],
                      'reviews': c['totalPullRequestReviewContributions'], 'issues': c['totalIssueContributions']}
    data = {'source': 'GitHub GraphQL API', 'fetched_at': now.isoformat(), 'from': str(start), 'to': str(today),
            'totals': pick(u['year']),
            'months': [dict(label=ms.strftime('%b'), year=ms.year, **pick(u[f'm{i}'])) for i, ms in enumerate(months)]}
    OUT.write_text(json.dumps(data, indent=2) + '\n')
    print(data['totals'], sum(m['commits'] for m in data['months']))

if __name__ == '__main__':
    main()
