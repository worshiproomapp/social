"""Performance history that outlives Buffer's 30-day window.

    python3 tools/ledger.py metrics/<date>.json [--snapshot-at 2026-12-09T19:45:00Z]

Appends one row per sent post per observation to metrics/ledger.csv (long format: a post appears once per
snapshot in which Buffer reported fresh metrics). Every row records WHEN it was measured and how old the post was
then, so nothing is ever labeled a "day 3" or "day 30" figure unless it was actually measured at that age:
  measured_at   Buffer's metricsUpdatedAt for the post (when Buffer last refreshed its numbers)
  snapshot_at   when we saved the snapshot (the file's --snapshot-at, else the date in its name at 00:00 UTC)
  age_days      measured_at - sent_at, in days (one decimal)
A metric Buffer did not return is left empty (missing), never written as 0. Rows are deduplicated on
(buffer_id, measured_at), so re-running on the same snapshot adds nothing.
"""
import csv, datetime as dt, glob, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from reconcile import nodes_from, assets_of

OUT = os.path.join(ROOT, 'metrics', 'ledger.csv')
METRICS = ['reach', 'views', 'impressions', 'averageTimeWatched', 'totalTimeWatched', 'reactions', 'comments', 'shares', 'saves',
           'follows', 'clicks', 'engagementRate']
COLS = ['measured_at', 'snapshot_at', 'age_days', 'buffer_id', 'post_id', 'channel', 'kind', 'format', 'placement', 'guide', 'seconds',
        'experiment', 'arm', 'sent_at'] + METRICS


def schedule_index():
    by_bid, by_asset = {}, {}
    for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')):
        if f.endswith('.writes.json'): continue  # write logs (CLAUDE.md step 8) are not schedules
        for p in json.load(open(f)):
            if p.get('buffer_id'): by_bid[p['buffer_id']] = p
            urls = [p['url']] if p.get('url') else [i['url'] for i in p.get('images', [])]
            if urls: by_asset[(p['channel'], os.path.basename(urls[0]))] = p
    return by_bid, by_asset


def ts(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(dt.timezone.utc)


def append(snapshot, snapshot_at):
    by_bid, by_asset = schedule_index()
    seen = set()
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT)): seen.add((r['buffer_id'], r['measured_at']))
    rows = []
    for n in nodes_from(snapshot):
        if n.get('status') != 'sent' or not n.get('metrics'): continue
        a = assets_of(n)
        p = by_bid.get(n['id']) or (by_asset.get((n['channelService'], a[0])) if a else None) or {}
        measured = n.get('metricsUpdatedAt') or snapshot_at
        if (n['id'], measured) in seen: continue
        sent = n.get('sentAt') or n.get('dueAt')
        m = {x['type']: x.get('value') for x in n['metrics']}
        x = p.get('experiment') or {}
        row = {'measured_at': measured, 'snapshot_at': snapshot_at, 'age_days': round((ts(measured) - ts(sent)).total_seconds() / 86400, 1),
               'buffer_id': n['id'], 'post_id': p.get('id', ''), 'channel': n['channelService'], 'kind': p.get('kind', ''),
               'format': p.get('format', 'classic' if p.get('kind') == 'video' else ''), 'placement': p.get('placement', ''),
               'guide': p.get('guide', ''), 'seconds': p.get('seconds', ''), 'experiment': x.get('name', ''), 'arm': x.get('arm', ''), 'sent_at': sent}
        for k in METRICS: row[k] = '' if m.get(k) is None else m[k]
        rows.append(row)
    new = not os.path.exists(OUT)
    with open(OUT, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new: w.writeheader()
        w.writerows(rows)
    print(f'ledger: +{len(rows)} rows ({len(seen) + len(rows)} total)')


if __name__ == '__main__':
    snap = sys.argv[1]
    at = sys.argv[sys.argv.index('--snapshot-at') + 1] if '--snapshot-at' in sys.argv else \
        os.path.basename(snap)[:10] + 'T00:00:00Z'
    append(snap, at)
