"""Performance history that outlives Buffer's 30-day window.

    python3 tools/collect.py <listing.json>        the normal way in: ledger, slim snapshot and run record together

Appends one row per sent post per observation to the PRIVATE ledger (analytics/ledger.csv in the art store) (long format: a post appears once per
snapshot in which Buffer reported fresh metrics). Every row records WHEN it was measured and how old the post was
then, so nothing is ever labeled a "day 3" or "day 30" figure unless it was actually measured at that age:
  measured_at   Buffer's metricsUpdatedAt for the post (when Buffer last refreshed its numbers)
  snapshot_at   when we saved the snapshot (the file's --snapshot-at, else the date in its name at 00:00 UTC)
  age_days      measured_at - sent_at, in days (one decimal)
A metric Buffer did not return is left empty (missing), never written as 0. Rows are deduplicated on
(buffer_id, measured_at), so re-running on the same snapshot adds nothing. Each row also carries what the viewer saw (TRAITS).
"""
import csv, datetime as dt, glob, json, os, sys
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from reconcile import nodes_from, assets_of

import private
OUT = None   # tests may point this at a scratch file; otherwise the private ledger
METRICS = ['reach', 'views', 'impressions', 'averageTimeWatched', 'totalTimeWatched', 'reactions', 'comments', 'shares', 'saves',
           'follows', 'clicks', 'engagementRate']
TRAITS = ['objective', 'cta', 'opening', 'emotion', 'theme', 'job', 'layout', 'art', 'setting', 'tone', 'color', 'track', 'music', 'hook', 'weekday', 'hour']   # what the viewer saw, from the schedule
COLS = ['measured_at', 'snapshot_at', 'age_days', 'buffer_id', 'post_id', 'channel', 'kind', 'format', 'placement', 'guide', 'seconds',
        'experiment', 'arm', 'sent_at'] + METRICS + TRAITS


def schedule_index():
    by_bid, by_asset = {}, {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json'))):
        if f.endswith('.writes.json'): continue  # write logs (CLAUDE.md step 8) are not schedules
        for p in json.load(open(f)):
            if p.get('pulled'): continue   # a post edited in place keeps its id: only the live record describes it
            if p.get('buffer_id'): by_bid[p['buffer_id']] = p
            urls = [p['url']] if p.get('url') else [i['url'] for i in p.get('images', [])]
            if urls: by_asset[(p['channel'], os.path.basename(urls[0]))] = p
    return by_bid, by_asset


def real(n):
    """Buffer stamps a new post with zeros dated when it was scheduled. A number counts only if it was taken after publishing."""
    m, s = n.get('metricsUpdatedAt'), n.get('sentAt') or n.get('dueAt')
    return bool(n.get('metrics') and m and s and ts(m) >= ts(s))


def traits(p, sent):
    t = ts(sent).astimezone(ZoneInfo('America/Chicago'))
    d = {k: p.get(k) or '' for k in TRAITS}; d.update(art='+'.join(p.get('arts') or [p['art_id']]) if p.get('art_id') else '', weekday=t.strftime('%a'), hour=t.hour)
    return {k: ' '.join(str(v).replace('|', ' ').split()) for k, v in d.items()}


def path():
    return OUT or private.home('ledger.csv')


def upgrade(by_bid):
    """Add the descriptive columns to an older ledger once. Measurements are never changed."""
    OUT = path()
    if not os.path.exists(OUT): return
    with open(OUT) as f: rd = csv.DictReader(f); rows = list(rd); have = rd.fieldnames
    if have == COLS: return
    for r in rows: r.update({k: v for k, v in traits(by_bid.get(r['buffer_id']) or {}, r['sent_at']).items() if not r.get(k)})
    with open(OUT, 'w', newline='') as f: w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    print('ledger: descriptive columns added to', len(rows), 'rows')


def ts(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(dt.timezone.utc)


def append(snapshot, snapshot_at):
    OUT = path(); by_bid, by_asset = schedule_index()
    upgrade(by_bid)
    seen = set()
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT)): seen.add((r['buffer_id'], r['measured_at']))
    rows, skipped, had = [], 0, len(seen)
    for n in nodes_from(snapshot):
        if n.get('status') != 'sent' or not n.get('metrics'): continue
        a = assets_of(n)
        p = by_bid.get(n['id']) or (by_asset.get((n['channelService'], a[0])) if a else None) or {}
        measured = n.get('metricsUpdatedAt')
        if not real(n): skipped += 1; continue   # undated, or stamped before the post was out: not a reading
        if (n['id'], measured) in seen: continue
        seen.add((n['id'], measured))
        sent = n.get('sentAt') or n.get('dueAt')
        m = {x['type']: x.get('value') for x in n['metrics']}
        x = p.get('experiment') or {}
        row = {'measured_at': measured, 'snapshot_at': snapshot_at, 'age_days': round((ts(measured) - ts(sent)).total_seconds() / 86400, 1),
               'buffer_id': n['id'], 'post_id': p.get('id', ''), 'channel': n['channelService'], 'kind': p.get('kind', ''),
               'format': p.get('format', 'classic' if p.get('kind') == 'video' else ''), 'placement': p.get('placement', ''),
               'guide': p.get('guide', ''), 'seconds': p.get('seconds', ''), 'experiment': x.get('name', ''), 'arm': x.get('arm', ''), 'sent_at': sent}
        for k in METRICS: row[k] = '' if m.get(k) is None else m[k]
        row.update(traits(p, sent)); rows.append(row)
    new = not os.path.exists(OUT)
    with open(OUT, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new: w.writeheader()
        w.writerows(rows)
    print(f'ledger: +{len(rows)} rows ({had + len(rows)} total)' + (f', {skipped} undated readings skipped' if skipped else ''))
    return dict(added=len(rows), skipped=skipped)


if __name__ == '__main__':
    snap = sys.argv[1]
    at = sys.argv[sys.argv.index('--snapshot-at') + 1] if '--snapshot-at' in sys.argv else \
        os.path.basename(snap)[:10] + 'T00:00:00Z'
    append(snap, at)
