"""Which posts need an AI disclosure, and whether the live ones carry it. The rule in words: content/disclosure.md.

    python3 tools/disclosure.py check <get_post answers.json> [...]     compare Buffer with what each post needs (never edits anything)
    python3 tools/disclosure.py record <get_post answers.json> [...]    the same, and log it in <store>/analytics/disclosures.csv
    python3 tools/disclosure.py seen <post id> yes|no|unknown "<who and how>"   what the LIVE post showed, only after looking at it

Exit 4 = a post that NEEDS a disclosure lacks it (act on it). Exit 6 = the answer did not say (list_posts never does: use get_post).
A painted post that is unlabeled on purpose is fine and never an alarm. Anything unknown counts as needing the disclosure.
"""
import csv, datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
LINE = 'Illustration made with AI.'
NATIVE = ('tiktok', 'instagram')


def register(store):
    f = os.path.join(store.path, 'register', 'disclosure.json')
    if not os.path.exists(f): return dict(paintings={}, sounds={})
    with open(f) as h: return json.load(h)


def reasons(reg, arts, track, channel):
    """Why this finished post needs a disclosure. Empty = it may go without one."""
    if channel == 'pinterest': return []   # Pinterest asks for no written line on any image; the file's IPTC note stays
    out = []
    for a in arts:
        p = (reg.get('paintings') or {}).get(a)
        if not p or not isinstance(p.get('could_pass_for_photo'), bool): out.append(f'painting {a} has not been reviewed for disclosure')
        elif p['could_pass_for_photo']: out.append(f'painting {a} could pass for a photo')
    s = (reg.get('sounds') or {}).get(track)
    if not s or not isinstance(s.get('ai_generated_audio'), bool): out.append(f'soundtrack {track} has no recorded production method')
    elif s['ai_generated_audio']: out.append(f'soundtrack {track} is AI-generated audio')
    return out


def decide(reg, posts):
    """posts: [{id, channel, arts, track, pair}]. Returns {id: {needs, why}}. The two halves of a matched test pair carry the same label."""
    out = {p['id']: dict(needs=bool(w), why=w) for p in posts for w in [reasons(reg, p['arts'], p.get('track'), p['channel'])]}
    for p in posts:
        if not p.get('pair') or out[p['id']]['needs']: continue
        if any(q['id'] != p['id'] and q.get('pair') == p['pair'] and q['channel'] == p['channel'] and out[q['id']]['why'] for q in posts):
            out[p['id']] = dict(needs=True, why=[])   # filled below, so a chain never forms
    for v in out.values():
        if v['needs'] and not v['why']: v['why'] = ['its test pair needs the label, and both halves must match']
    return out


def needs(item):
    """Whether a schedule item needs its disclosure. A painted item from before the rule, or with no decision, does."""
    return item['ai_label'] if isinstance(item.get('ai_label'), bool) else bool(item.get('ai_generated') or item.get('art_id'))


def fields(item):
    """What to send to Buffer for this item, always spelled out: never left to a default."""
    return {item['channel']: {'isAiGenerated': needs(item)}} if item['channel'] in NATIVE else {}


def pin_errors(tag, caption, need):
    if need and LINE not in caption: return [f'{tag}: Pinterest description must carry the disclosure line "{LINE}" (needed here)']
    if not need and LINE in caption: return [f'{tag}: the line "{LINE}" is optional on Pinterest and no longer used; remove it']
    return []


def judge(node, item):
    """(state, words) for one Buffer post against its schedule item."""
    ch = node.get('channelService') or item['channel']; need = needs(item)
    if ch in NATIVE:
        flag = (node.get('metadata') or {}).get('isAiGenerated')
        if not isinstance(flag, bool): return 'unread', 'Buffer\'s answer does not include the label setting'
        if need and not flag: return 'missing', 'needs the AI label and does not have it: ' + '; '.join(item.get('ai_label_why') or ['no decision on record'])
        if flag and not need: return 'extra', 'labeled, although the rule does not ask for it'
        return 'ok', 'labeled' if flag else 'unlabeled on purpose'
    has = LINE in (node.get('text') or '')
    if need and not has: return 'missing', 'the description lacks the disclosure line it needs'
    return ('extra', 'carries the line, although it is optional') if has and not need else ('ok', 'carries the line' if has else 'no line, on purpose')


def check(paths, record=False, at=None):
    from ledger import schedule_index
    from reconcile import nodes_from
    by, _ = schedule_index(); rows, worst = [], 0
    for n in [n for p in paths for n in nodes_from(p)]:
        item = by.get(n['id'])
        if not item: rows.append((n, {}, 'unknown', 'not in any schedule file')); continue
        if not (item.get('ai_generated') or item.get('art_id')): rows.append((n, item, 'ok', 'an older design with no AI artwork')); continue
        rows.append((n, item, *judge(n, item)))
    for n, item, state, words in rows: print(f"{state.upper():8}{item.get('id') or n['id']}: {words}")
    st = {r[2] for r in rows}; worst = 4 if 'missing' in st else 6 if 'unread' in st else 0
    if record and rows: log(rows, at or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    if not rows: raise SystemExit('no posts in the answer; nothing was checked')
    return worst


HEAD = ['at', 'post_id', 'buffer_id', 'channel', 'status', 'intended', 'submitted', 'written_line', 'visible', 'visible_from', 'visible_checked', 'why']


def rows_now(path=None):
    """{buffer_id: the newest line of the private log}. Three separate facts, never derived from one another:
    intended (our rule), submitted (what Buffer says it sent), visible (what someone saw on the live post; unknown until looked at)."""
    import private
    f = path or private.home('disclosures.csv')
    if not os.path.exists(f): return {}
    with open(f, newline='') as h: return {r['buffer_id']: r for r in csv.DictReader(h)}


def add(new):
    import private
    f = private.home('disclosures.csv'); first = not os.path.exists(f)
    with open(f, 'a', newline='') as h:
        w = csv.DictWriter(h, HEAD)
        if first: w.writeheader()
        w.writerows(new)


def log(rows, at):
    """One line per post, and one more when anything about it changes."""
    old, new = rows_now(), []
    for n, item, state, _ in rows:
        flag = (n.get('metadata') or {}).get('isAiGenerated'); ch = n.get('channelService'); prev = old.get(n['id'], {})
        r = dict(at=at, post_id=item.get('id', ''), buffer_id=n['id'], channel=ch, status=n.get('status'), intended='before the rule' if not isinstance(item.get('ai_label'), bool) else 'label' if item['ai_label'] else 'no label',
                 submitted='n/a' if ch not in NATIVE else 'not sent yet' if n.get('status') != 'sent' else 'unknown' if not isinstance(flag, bool) else 'label' if flag else 'no label',
                 written_line='yes' if 'made with ai' in (n.get('text') or '').lower() else 'no', visible=prev.get('visible') or 'unknown', visible_from=prev.get('visible_from', ''), visible_checked=prev.get('visible_checked', ''), why='; '.join(item.get('ai_label_why') or []))
        if any(str(prev.get(k)) != str(r[k]) for k in HEAD[1:]): new.append(r)
    if new: add(new)


def seen(post_id, visible, source, at=None):
    """Record what the live post itself showed. visible: yes, no or unknown. source: creator (ours), platform (added by them), or a short note."""
    if visible not in ('yes', 'no', 'unknown'): raise SystemExit('visible is yes, no or unknown')
    r = next((r for r in rows_now().values() if r['post_id'] == post_id), None)
    if not r: raise SystemExit(f'{post_id} is not in the log yet: run record first')
    if r['status'] != 'sent': raise SystemExit(f'{post_id} has not been recorded as published: run record first')
    at = at or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'); add([dict(r, at=at, visible=visible, visible_from=source, visible_checked=at)])


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == 'seen': seen(*sys.argv[2:]); sys.exit(0)
    if len(sys.argv) < 3 or sys.argv[1] not in ('check', 'record'): raise SystemExit(__doc__)
    sys.exit(check(sys.argv[2:], sys.argv[1] == 'record'))
