"""Structured source validation for Lamplight specs (lamplight-2). Every rendered or promotional string has a record.

A spec carries `sources`: a list of {path, kind, ...}. `path` addresses a field, with nesting and wildcards:
  'moment', 'pin.sub', 'pin.notes[0]', 'pin.stops[*].d', 'pin.rows' (a plan table).
Kinds:
  scripture    exact, contiguous WEB text of `verify`, from a sentence start to a sentence end (a complete selection)
  reference    the displayed reference must equal the reference formatted from `verify`
  guide        an exact substring of the linked guide's text (record may name another `guide`)
  guide_title  the title of a guide in content/guides.json (e.g. the "Go deeper" line)
  plan         rows of a canonical reading plan: each row's day number and its ordered readings must match that day
  plan_fact    a claim computed from the canonical plan (e.g. which days carry an extra reading)
  original     Worship Room's own words: allowed, but checked for prohibited terms and never presented as a quote
Then the whole spec is checked:
  - every text-bearing field the template renders is covered by a record (no silent, unsourced text)
  - a record whose path resolves to nothing fails (a declared field that is missing)
  - prohibited terms anywhere, nested fields included (labels, notes, captions, titles, alt text)
  - captions: every sentence is a guide sentence, verified Scripture, a rendered field, the required "from Worship
    Room: <guide path>" line, hashtags, or an approved claim in `claims` (exact text; an altered claim fails);
    claims with a `fact` are recomputed from the canonical plan
  - alt text: the description plus every rendered string verbatim; no internal field labels, no doubled punctuation
  - links: `link` is the guide's URL; a tracked link carries utm_content = the post id
Returns findings as (ok, code, where, detail).
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('SOCIAL_ROOT') or os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import web as WEB  # noqa: E402

BOOKS = {'GEN': 'Genesis', 'EXO': 'Exodus', 'NUM': 'Numbers', 'DEU': 'Deuteronomy', 'JOS': 'Joshua', 'PSA': 'Psalm', 'PRO': 'Proverbs', 'ISA': 'Isaiah',
         'JER': 'Jeremiah', 'LAM': 'Lamentations', 'MAT': 'Matthew', 'MRK': 'Mark', 'LUK': 'Luke', 'JHN': 'John', 'ROM': 'Romans', '1CO': '1 Corinthians',
         '2CO': '2 Corinthians', 'GAL': 'Galatians', 'EPH': 'Ephesians', 'PHP': 'Philippians', 'COL': 'Colossians', 'HEB': 'Hebrews', 'JAS': 'James',
         '1PE': '1 Peter', '1JN': '1 John', 'REV': 'Revelation'}
BANNED = [r'\bchallenges?\b', r'\bmeditat', r'local support', r'celebrate recovery', r'prayer ai', r'\bfriends?\b', r'\bmessag', r'\btherap', r'\bcounsel',
          r'\bdiagnos', r'\bcure\b', r'\bguarantee', r'god sent this', r'comment amen', r'type amen', r'\bfaith points\b', r'\bseeds?\b', r'\bstreak',
          r'\bfree\b(?! (one-page printable|one-page pdf|printable|pdf|to start|guide))', r'\bprivate\b', r'\bencrypt', r'\bsecure\b', r'\bfounder\b']
TEXT_FIELDS = {  # what each template renders (and so what must be sourced)
    'tonight': ['label', 'moment', 'body', 'peak', 'scripture', 'ref'], 'keep': ['label', 'moment', 'verse', 'ref', 'how'],
    'back': ['label', 'head', 'line', 'next_label', 'next'], 'reflect': ['label', 'head', 'date', 'big', 'small', 'scripture', 'ref'],
    'send': ['label', 'moment', 'body', 'ref'],
    'pin_plan': ['pin.label', 'pin.head', 'pin.sub', 'pin.cols', 'pin.rows', 'pin.notes[*]', 'pin.go_note', 'go_deeper'],
    'pin_steps': ['pin.label', 'pin.head', 'pin.sample_label', 'pin.sample', 'pin.stops[*].t', 'pin.stops[*].d', 'go_deeper'],
    'pin_prayer': ['pin.label', 'pin.head', 'pin.pray_label', 'pin.scripture_label', 'body', 'scripture', 'ref', 'go_deeper'],
    'pin_choose': ['pin.label', 'pin.head', 'pin.sub', 'pin.choices[*].t', 'pin.choices[*].d', 'pin.choices[*].f', 'pin.note', 'go_deeper']}
FIELD_LABELS = re.compile(r'\b(Label|Heading|Footer|Kicker|Wordmark|Hook|Leadin|Caption|Quote):', re.I)


def norm(s):
    return re.sub(r'\s+', ' ', str(s).replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"').replace('…', '...')).strip()


def fmt_ref(v):
    b, c, a, z = v
    return f"{BOOKS[b]} {c}:{a}" + (f"–{z}" if z != a else '')


def web_text(v):
    b, c, a, z = v
    return WEB.passage(b, c, a, z)


def guide_text(slug):
    p = os.path.join(ROOT, 'content', 'guides-text', slug + '.txt')
    return norm(open(p).read()) if os.path.exists(p) else None


def guide_titles():
    g = json.load(open(os.path.join(ROOT, 'content', 'guides.json')))
    return {x['url'].rsplit('/', 1)[-1]: x['title'] for x in g}


def plans(path=None):
    return json.load(open(path or os.path.join(ROOT, 'content', 'plans.json')))


def resolve(spec, path):
    """Return a list of (where, value) for a path like 'pin.stops[*].d' or 'pin.notes[0]'. [] if nothing resolves."""
    out = [('', spec)]
    for part in path.split('.'):
        m = re.match(r'^(\w+)(?:\[(\*|\d+)\])?$', part)
        if not m: return []
        key, idx = m.groups(); nxt = []
        for w, obj in out:
            if not isinstance(obj, dict) or key not in obj or obj[key] in (None, '', []): continue
            v = obj[key]
            if idx is None: nxt.append((f'{w}.{key}'.strip('.'), v))
            elif idx == '*':
                if isinstance(v, list): nxt += [(f'{w}.{key}[{i}]'.strip('.'), x) for i, x in enumerate(v)]
            elif isinstance(v, list) and int(idx) < len(v): nxt.append((f'{w}.{key}[{idx}]'.strip('.'), v[int(idx)]))
        out = nxt
    return out


def strings(v):
    if isinstance(v, str): return [v]
    if isinstance(v, list): return [s for x in v for s in strings(x)]
    if isinstance(v, dict): return [s for x in v.values() for s in strings(x)]
    return []


def scripture_ok(text, ver):
    w = norm(web_text(ver)); t = norm(text).strip("'\" ")
    if t not in w: return f'not in WEB {fmt_ref(ver)}'
    i = w.index(t); before = w[:i].rstrip()
    if before and before[-1] not in '.!?:;\'"': return 'selection does not start at a sentence start'
    if t[-1] not in '.!?\'"': return 'selection does not end a sentence'
    return None


def plan_rows_ok(rows, plan, cols):
    errs = []
    for r in rows:
        if r[0] in ('…', '...'):
            if any(x for x in r[1:]): errs.append(f'gap row carries text {r}')
            continue
        if not r[0].isdigit(): errs.append(f'row without a day number {r}'); continue
        d = int(r[0])
        if plan == 'bible_in_a_year':
            P = plans()['bible_in_a_year']
            if not 1 <= d <= len(P): errs.append(f'day {d} outside the plan'); continue
            want = [P[d - 1]['ot'], '; '.join(P[d - 1]['nt'])]
        else:
            P = plans()['starter_30']
            if not 1 <= d <= len(P): errs.append(f'day {d} outside the plan'); continue
            want = [P[d - 1]['gospel'], P[d - 1]['psalm']]
        if [norm(x) for x in r[1:3]] != [norm(x) for x in want]: errs.append(f'day {d}: shows {r[1:3]}, plan says {want}')
    return errs


FACTS = {
    'extra_reading_days': lambda: [x['day'] for x in plans()['bible_in_a_year'] if len(x['nt']) > 1],
    'chapter_count': lambda: '{:,}'.format(sum(_chapters(x) for x in plans()['bible_in_a_year'])),
    'starter_day1': lambda: '{} and {}'.format(plans()['starter_30'][0]['gospel'], plans()['starter_30'][0]['psalm']),
}


def _chapters(day):
    n = 0
    for ref in day['ot'].split(';') + day['nt']:
        m = re.match(r'.+ (\d+)(?:–(\d+))?$', ref.strip()); a = int(m.group(1)); n += int(m.group(2) or a) - a + 1
    return n


def check(spec):
    F = []
    add = lambda ok, code, where, detail='': F.append((ok, code, where, detail))
    sid = spec.get('id', '?'); ver = spec.get('verify'); gslug = spec.get('guide'); titles = guide_titles()
    recs = spec.get('sources')
    if not recs: add(False, 'NO_SOURCES', sid, 'spec has no source records'); return F
    covered = set()
    for r in recs:
        hits = resolve(spec, r.get('path', ''))
        if not hits: add(False, 'PATH_EMPTY', f"{sid}:{r.get('path')}", 'declared source field resolves to nothing'); continue
        kind = r.get('kind')
        for where, v in hits:
            covered.add(where)
            if kind == 'scripture':
                if not ver: add(False, 'NO_VERIFY', where, 'scripture without verify'); continue
                e = scripture_ok(v, ver); add(e is None, 'SCRIPTURE' if e is None else 'SCRIPTURE_MISMATCH', where, e or fmt_ref(ver))
            elif kind == 'reference':
                ok = ver and norm(v) == norm(fmt_ref(ver)); add(bool(ok), 'REFERENCE' if ok else 'REFERENCE_MISMATCH', where, f'shows {v!r}, verified passage is {fmt_ref(ver) if ver else None!r}')
            elif kind == 'guide':
                g = guide_text(r.get('guide', gslug))
                for s in strings(v):
                    ns = norm(s); ok = g is not None and (ns in g or (len(ns) > 1 and ns[0].lower() + ns[1:] in g))
                    add(ok, 'GUIDE' if ok else 'GUIDE_MISMATCH', where, s[:60])
            elif kind == 'guide_title':
                ok = norm(v).lower() in {norm(t).lower() for t in titles.values()} or norm(v).lower() == norm(titles.get(gslug, '')).lower()
                ok = ok or any(norm(t).lower().startswith(norm(v).lower()) for t in titles.values())
                add(ok, 'GUIDE_TITLE' if ok else 'GUIDE_TITLE_MISMATCH', where, v)
            elif kind == 'plan':
                errs = plan_rows_ok(v, r.get('plan'), None); add(not errs, 'PLAN_ROWS' if not errs else 'PLAN_ROWS_MISMATCH', where, '; '.join(errs) or f"{len(v)} rows match {r.get('plan')}")
            elif kind == 'plan_fact':
                days = FACTS[r['fact']](); ex = r.get('example_day'); ok = ex in days
                add(ok, 'PLAN_FACT' if ok else 'PLAN_FACT_MISMATCH', where, f"{r['fact']}: {len(days)} days; example day {ex} {'qualifies' if ok else 'does not qualify'}")
            elif kind == 'original':
                add(True, 'ORIGINAL', where, 'Worship Room wording')
            else:
                add(False, 'UNKNOWN_KIND', where, str(kind))
    # every rendered text field must be covered
    for path in TEXT_FIELDS.get(spec.get('template'), []):
        for where, v in resolve(spec, path):
            if not strings(v): continue
            if not any(where == c or where.startswith(c + '.') or where.startswith(c + '[') or c.startswith(where + '[') for c in covered):
                add(False, 'UNSOURCED_FIELD', f'{sid}:{where}', str(v)[:60])
    # prohibited terms anywhere (nested included), except inside verified Scripture
    scrip = {norm(spec.get(k, '')) for k in ('scripture', 'verse')} | ({norm(spec.get('body', ''))} if any(r.get('path') == 'body' and r.get('kind') == 'scripture' for r in recs) else set())
    for where, v in [(k, spec[k]) for k in spec if k not in ('sources', 'claims', 'verify', 'link', 'tracked_link')]:
        for s in strings(v):
            if norm(s) in scrip: continue
            for b in BANNED:
                m = re.search(b, s, re.I)
                if m: add(False, 'PROHIBITED_TERM', f'{sid}:{where}', f'{m.group(0)!r} in {s[:50]!r}')
    # captions
    cap = spec.get('caption', '')
    if cap: F += check_caption(spec, cap)
    else: add(False, 'NO_CAPTION', sid)
    # alt text
    F += check_alt(spec)
    # links
    if gslug and spec.get('link') != f'https://worshiproom.com/guides/{gslug}': add(False, 'LINK_MISMATCH', sid, spec.get('link'))
    if spec.get('place') == 'pin':
        tl = spec.get('tracked_link', '')
        ok = tl.startswith(spec.get('link', '') + '?') and f"utm_content={sid}" in tl
        add(ok, 'TRACKED_LINK' if ok else 'TRACKED_LINK_MISMATCH', sid, tl[:80])
        for k in ('title', 'board'):
            if not spec.get(k): add(False, 'PIN_FIELD_MISSING', sid, k)
    return F


def rendered(spec):
    out = []
    for path in TEXT_FIELDS.get(spec.get('template'), []):
        for _, v in resolve(spec, path):
            if path == 'pin.cols': continue
            if path == 'pin.rows': out += [x for r in v for x in r if x and x not in ('…', '...')]
            else: out += strings(v)
    return out


def sentences(text):
    parts = re.split(r'(?<=[.!?…:])\s+(?=[“‘"A-Z0-9#\u27e6])|\n+', text)
    return [p.strip() for p in parts if p.strip()]


def check_caption(spec, cap):
    F = []; add = lambda ok, code, where, d='': F.append((ok, code, where, d))
    sid = spec['id']; g = guide_text(spec.get('guide')) or ''; ver = spec.get('verify')
    w = norm(web_text(ver)) if ver else ''
    fields = {norm(x) for x in rendered(spec)}
    claims = {norm(c['text']): c for c in spec.get('claims', [])}
    if spec.get('place') != 'pin':
        line = 'from Worship Room: worshiproom.com/guides/' + spec['guide']
        if line not in cap: add(False, 'CAPTION_GUIDE_LINE', sid, 'missing "from Worship Room: <guide path>"')
        n = len(re.findall(r'(?<![\w])#\w+', cap))
        if not 3 <= n <= 4: add(False, 'CAPTION_HASHTAGS', sid, f'{n} hashtags')
    if cap.count('!') > 1: add(False, 'CAPTION_EXCLAMATION', sid)
    # quoted strings: Scripture or guide, exact
    for q in re.findall(r'[“‘"]([^”’"]{6,}?)[”’"](?![a-z])', cap):
        nq = norm(q).strip()
        ok = nq in w or nq in g
        add(ok, 'CAPTION_QUOTE' if ok else 'CAPTION_QUOTE_UNVERIFIED', sid, q[:60])
    body = re.sub(r'(?<![\w])#\w+', '', cap).replace('from Worship Room: worshiproom.com/guides/' + spec.get('guide', ''), 'from Worship Room.')
    quote = re.compile(r'[“‘"][^”’"]{6,}?[”’"](?![a-z])')
    qs = quote.findall(body); masked = quote.sub('\u27e6Q\u27e7', body); restored = []
    for m in sentences(masked):
        while '\u27e6Q\u27e7' in m: m = m.replace('\u27e6Q\u27e7', qs.pop(0), 1)
        restored.append(m)
    for s in restored:
        ns = norm(s).strip()
        if not ns: continue
        if ns in g or (len(ns) > 1 and ns[0].lower() + ns[1:] in g): continue          # a guide sentence (quotes included)
        if any(ns.rstrip('.:') in f for f in fields): continue                          # a rendered line, or part of one
        rest = norm(quote.sub('', s)).strip(' .:;,')
        rest = re.sub(r'^(Scripture to keep|Scripture to pray)$', '', re.sub(r'\b[1-3]?\s?[A-Z][a-z]+ \d+:\d+(–\d+)?\.?', '', rest)).strip(' .:;,')
        if not rest: continue                                                            # only verified quotes and references
        if ns in claims:
            c = claims[ns]
            if c.get('fact'):
                val = FACTS[c['fact']](); n = len(val) if isinstance(val, list) else val; ok = str(n) in s
                F.append((ok, 'CAPTION_FACT' if ok else 'CAPTION_FACT_MISMATCH', sid, f"{c['fact']} = {n}; claim: {s[:60]}"))
            continue
        add(False, 'CAPTION_CLAIM_UNAPPROVED', sid, s[:90])
    return F


def check_alt(spec):
    F = []; add = lambda ok, code, where, d='': F.append((ok, code, where, d))
    sid = spec['id']; alt = spec.get('alt', '')
    if not alt: add(False, 'ALT_MISSING', sid); return F
    if FIELD_LABELS.search(alt): add(False, 'ALT_FIELD_LABEL', sid, FIELD_LABELS.search(alt).group(0))
    if re.search(r'[.!?:;,]\s*[.!?:;,]|\.\.(?!\.)|…\.', alt): add(False, 'ALT_DOUBLED_PUNCTUATION', sid, re.search(r'.{0,20}([.!?:;,]\s*[.!?:;,]|\.\.(?!\.)|…\.).{0,10}', alt).group(0))
    na = norm(alt)
    for s in rendered(spec):
        if norm(s).rstrip('.') not in na: add(False, 'ALT_MISSING_TEXT', sid, s[:60])
    for d in spec.get('alt_desc', []):
        if norm(d) not in na: add(False, 'ALT_MISSING_DESCRIPTION', sid, d[:60])
    return F

