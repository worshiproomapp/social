"""Private draft path: render illustrated specs for review. Never writes media/, previews/, content/ or any live state.

    WR_ART_STORE=<private store> python3 tools/illustrated/draft.py <specs.json> --out <private dir> [--slots slots.json]

Output: <out>/<spec>-<tt|ig>.mp4, <out>/<spec>-pin.png, <out>/draft-schedule.json (ids start with "draft-", status
PRIVATE_DRAFT, never importable as live schedule items), <out>/checks.json. Works with the switch OFF: it is the review path.
"""
import argparse, hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
from illustrated import VERSION, checks, compose
from illustrated.store import open_store

CH = {'tt': 'tiktok', 'ig': 'instagram', 'pin': 'pinterest'}


def guard_out(out):
    real = os.path.realpath(out)
    for bad in ('media', 'previews', 'content', 'build'):
        if real.startswith(os.path.realpath(os.path.join(ROOT, bad))): raise SystemExit(f'draft output may not go under {bad}/ (public or live paths)')
    if real.startswith(os.path.realpath(ROOT)): raise SystemExit('draft output must be outside the repository')


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def run(specs, store, out, slots=None, history=()):
    guard_out(out); os.makedirs(out, exist_ok=True)
    items, report, seen = [], {}, list(history)
    for s in specs:
        errs = []
        for p in ('tt', 'ig', 'pin'):
            if not s.get(p): continue
            when = (slots or {}).get(f"{s['id']}/{p}")
            e = checks.spec_errors(store, s, history=seen, when=when, draft=True)
            errs += [x for x in e if x not in errs]
        for p in ('tt', 'ig', 'pin'):          # measured fit: words that do not fit are a hold, never squeezed
            if s.get(p):
                try: compose.compose(store, s, p)
                except compose.Fit as e: errs.append(f"{s['id']}/{p}: {e}")
        report[s['id']] = errs
        if errs: continue
        for p in ('tt', 'ig', 'pin'):
            if not s.get(p): continue
            path = os.path.join(out, f"{s['id']}-{p}." + ('png' if p == 'pin' else 'mp4'))
            facts = compose.pin(store, s, path) if p == 'pin' else compose.film(store, s, p, path)
            post = s['posts'][p]; w = s[p]
            item = dict(id=f"draft-{s['id']}-{p}", status='PRIVATE_DRAFT', channel=CH[p], when=(slots or {}).get(f"{s['id']}/{p}"),
                        media=os.path.basename(path), media_sha256=sha(path), kind='image' if p == 'pin' else 'video',
                        creative_version=VERSION, ai_generated=True, art_id=s['art_id'], track=None if p == 'pin' else s['track'],
                        family=None if p == 'pin' else store.family(s['track']), credit=None if p == 'pin' else store.credit(s['track']),
                        guide=s['guide'], link=f"https://worshiproom.com/guides/{s['guide']}", passage=(w.get('verse') or {}).get('ref'),
                        purpose=s.get('purpose'), desired_response=s.get('desired_response'), return_of=s.get('return_of'),
                        caption=post['caption'], alt=post['alt'], title=post.get('title'), board=post.get('board'), **{k: v for k, v in facts.items() if k in ('seconds', 'thumbnail_ms')})
            items.append(item)
            seen.append(dict(spec=s['id'], place=p, hook=w.get('hook') or w.get('title'), body=w.get('body'), caption=post['caption'],
                             passage=item['passage'], when=item['when'], media_sha=item['media_sha256']))
    json.dump(items, open(os.path.join(out, 'draft-schedule.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump(report, open(os.path.join(out, 'checks.json'), 'w'), indent=1, ensure_ascii=False)
    return items, report


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('specs'); a.add_argument('--out', required=True); a.add_argument('--slots'); a.add_argument('--store')
    o = a.parse_args()
    items, rep = run(json.load(open(o.specs)), open_store(o.store), o.out, json.load(open(o.slots)) if o.slots else None)
    bad = {k: v for k, v in rep.items() if v}
    print(f'{len(items)} renders; {len(bad)} specs held' + ''.join(f'\n  {k}: ' + '; '.join(v) for k, v in bad.items()))
    sys.exit(1 if bad else 0)
