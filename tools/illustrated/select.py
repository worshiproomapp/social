"""History-aware choice of painting and soundtrack for a slot. Picks ASSETS for new writing only; never writes live state.

Limits (the supplied proposal, tightened where the live rules are stricter):
  same painting: 35 days on one channel, 5 days across channels;  same guide: 14 days on one channel (live rule);
  same melody family: 10 days on one channel (silent Pins exempt);  same passage: 42 days on any channel (live rule);
  occasion paintings only inside their window; care paintings only when the slot's topic allows care;
  only paintings both reviews approved (or an explicit draft allow-list for private previews).
History rows: {channel, when (ISO with offset), art_id?, guide, family?, passage?}. Legacy posts have no art_id and still
count for guide and passage spacing. FUTURE reservations must be included; missing history fails closed (returns None).
"""
import datetime as dt, hashlib
from collections import Counter

ART_DAYS, CROSS_DAYS, GUIDE_DAYS, FAMILY_DAYS, PASSAGE_DAYS = 35, 5, 14, 10, 42


def ts(x):
    return dt.datetime.fromisoformat(x.replace('Z', '+00:00')).timestamp()


LIVE = ('tiktok', 'instagram', 'pinterest')


def _vs(ref):
    from illustrated.checks import ref_to_verify
    v = ref_to_verify(ref) if isinstance(ref, str) else ref
    return [(v[0], v[1], n) for n in range(v[2], v[3] + 1)] if v else []


def network_enabled(channel):
    """The three live channels, or a future network marked enabled in content/networks.json (all false today)."""
    if channel in LIVE: return True
    import json, os
    cfg = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'content', 'networks.json')))
    return bool(cfg['networks'].get(channel, {}).get('enabled'))


def pick(store, channel, when, history, allowed=None, blocked=(), topics=None, care_ok=False, passage=None, today=None, draft=False):
    """Production by default: only paintings the shared eligibility rule allows at this instant (approved, auto or care
    rotation, in season, right weekday). `allowed` can only narrow that set. Never picks a manual or excluded painting."""
    from illustrated.eligibility import eligible
    if not channel or history is None or not network_enabled(channel) or allowed is not None and not allowed: return None
    try: day = ts(when)
    except (TypeError, ValueError): return None
    if not all(h.get('channel') and h.get('when') for h in history): return None
    forbid, guides, music, used, same, last = set(blocked), set(), set(), Counter(), Counter(), {}
    for h in history:
        gap = abs(day - ts(h['when'])) / 86400; local = h['channel'] == channel
        if local and gap < GUIDE_DAYS and h.get('guide'): guides.add(h['guide'])
        if local and gap < FAMILY_DAYS and h.get('family'): music.add(h['family'])
        if passage and h.get('passage') and set(map(tuple, _vs(passage))) & set(map(tuple, _vs(h['passage']))) and gap < PASSAGE_DAYS: return None
        a = h.get('art_id')
        if not a: continue
        used[a] += 1; same[a] += local; last[a] = min(last.get(a, 9999), gap)
        if gap < (ART_DAYS if local else CROSS_DAYS): forbid.add(a)
    def ok(s):
        if (allowed is not None and s['id'] not in allowed) or s['id'] in forbid: return False
        if not eligible(store, s['id'], when, channel, care_ok=care_ok, manual=False, draft=draft)[0]: return False
        if s['guide'] in guides or (topics is not None and s['guide'] not in topics): return False
        if channel != 'pinterest' and s.get('family') in music: return False
        return True
    pool = [s for s in store.scenes.values() if ok(s)]
    if not pool: return None
    def rank(s):
        salt = hashlib.sha256((channel + when + s['id']).encode()).hexdigest()
        return (same[s['id']], used[s['id']], -last.get(s['id'], 9999), salt)
    s = min(pool, key=rank)
    return dict(channel=channel, when=when, art_id=s['id'], guide=s['guide'], track=s['id'],
                family='' if channel == 'pinterest' else s['family'], status='NEW_COPY_REQUIRED', review='care' if s.get('care') else 'standard')


def history_from_schedules(rows, art_of=lambda r: r.get('art_id')):
    """Normalize committed schedule items (content/schedules/*.json) and Buffer nodes into history rows."""
    out = []
    for r in rows:
        if r.get('pulled'): continue
        out.append(dict(channel=r.get('channel') or r.get('channelService'), when=r.get('when') or r.get('dueAt'),
                        art_id=art_of(r), guide=r.get('guide'), family=r.get('family'), passage=r.get('passage')))
    return [h for h in out if h['channel'] and h['when']]
