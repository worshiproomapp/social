"""Whether a painting may be used at a given instant, on a given channel. The ONE eligibility rule: the selector and the
build gate both call it, so nothing reaches production by a path that skips it.

A painting is eligible for production only if ALL of these hold:
  1. it is in the catalog and the provenance register;
  2. both reviews approved it (register review.claude == 'pass' and review.owner == 'approved');
  3. its rotation mode allows the use: 'auto' (any slot), 'care' (only a slot whose topic allows care, and only with a
     care-reviewed spec), 'manual' (never picked automatically; a spec must name it with manual_pick and care_reviewed),
     'excluded' (never), 'rest' (reversibly resting: `was` keeps the previous rotation), 'companion' (only in a story that
     also shows the painting named in `with`);
  4. its season or weekday permission covers the post's LOCAL date in America/Chicago (with per-channel windows if given);
  5. the channel is live or an enabled future network.
Draft previews (draft=True) waive only the pending owner approval, so unapproved paintings can be shown privately; a hold,
seasons, weekdays, care and manual rules still apply (dates when given).

Rotation policy lives in the register (`rotation`), e.g.
  {"mode": "auto"} | {"mode": "care"} | {"mode": "manual"} |
  {"mode": "auto", "season": {"rule": "fixed", "from": "12-01", "to": "02-28"}} |
  {"mode": "auto", "season": {"rule": "easter", "from": -7, "to": 7}} | {"mode": "auto", "season": {"rule": "advent", "to": "12-24"}} |
  {"mode": "auto", "weekdays": ["Tue"]} | {"mode": "auto", "season": {...}, "season_by_channel": {"pinterest": {...}}}
A painting with a non-empty catalog `occasion` and no season or weekday rule is treated as NOT eligible (fail closed).
"""
import datetime as dt
from zoneinfo import ZoneInfo

TZ = ZoneInfo('America/Chicago')
WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
MODES = ('auto', 'care', 'manual', 'excluded', 'rest', 'companion')


def local_date(when):
    """The post's calendar date and weekday in Central time, from an ISO instant (offset required)."""
    t = dt.datetime.fromisoformat(when.replace('Z', '+00:00'))
    if t.tzinfo is None: raise ValueError(f'{when}: an instant needs a UTC offset')
    return t.astimezone(TZ).date()


def easter(year):
    a = year % 19; b, c = divmod(year, 100); d, e = divmod(b, 4); g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30; j, k = divmod(c, 4); m = (a + 11 * h) // 319
    r = (2 * e + 2 * j - k - h + m + 32) % 7; n = (h - m + r + 90) // 25; p = (h - m + r + n + 19) % 32
    return dt.date(year, n, p)


def advent_sunday(year):
    xmas = dt.date(year, 12, 25)
    return xmas - dt.timedelta(days=(xmas.weekday() + 1) % 7 or 7) - dt.timedelta(weeks=3)


def _md(year, s):
    m, d = map(int, s.split('-'))
    if (m, d) == (2, 29) and not (year % 4 == 0 and (year % 100 or year % 400 == 0)): d = 28
    return dt.date(year, m, d)


def in_season(season, day):
    """True when `day` (a local date) falls inside the season rule for its year (fixed ranges may wrap the new year)."""
    rule = season.get('rule')
    if rule == 'fixed':
        a, b = _md(day.year, season['from']), _md(day.year, season['to'])
        return a <= day <= b if a <= b else (day >= a or day <= b)
    if rule == 'easter':
        e = easter(day.year); return e + dt.timedelta(days=season['from']) <= day <= e + dt.timedelta(days=season['to'])
    if rule == 'advent':
        return advent_sunday(day.year) <= day <= _md(day.year, season.get('to', '12-24'))
    return False


def eligible(store, art_id, when=None, channel=None, care_ok=False, manual=False, draft=False, beside=()):
    """(True, '') or (False, reason). `when` None = no date known yet (drafts only): date rules are reported, not applied."""
    from illustrated.select import network_enabled
    s, r = store.scenes.get(art_id), store.register.get(art_id)
    if not s or not r: return False, f'{art_id}: not in the catalog and register'
    rot = r.get('rotation')
    if not rot or rot.get('mode') not in MODES: return False, f'{art_id}: no rotation policy in the register'
    rv = r.get('review', {})
    if rv.get('claude') == 'hold': return False, f'{art_id}: held at review'
    if rv.get('claude') != 'pass' and not draft: return False, f'{art_id}: not passed at review ({rv.get("claude")})'
    if not draft and rv.get('owner') != 'approved': return False, f'{art_id}: not approved by the owner'
    mode = rot['mode']
    if mode == 'excluded': return False, f'{art_id}: excluded from use'
    if mode == 'rest': return False, f'{art_id}: resting ({rot.get("summary")})'
    if mode == 'companion' and rot.get('with') not in beside: return False, f'{art_id}: companion only, in one story with {rot.get("with")}'
    if mode == 'manual' and not manual: return False, f'{art_id}: manual use only (never automatic rotation)'
    if (mode == 'care' or s.get('care') or rot.get('care')) and not care_ok:
        return False, f'{art_id}: sensitive (care) painting; the topic and a care review must allow it'
    if channel and not network_enabled(channel): return False, f'{channel}: network not enabled'
    season = (rot.get('season_by_channel') or {}).get(channel) or rot.get('season')
    if s.get('occasion') and not season and not rot.get('weekdays'):
        return False, f'{art_id}: occasion painting ({s["occasion"]}) with no season rule'
    if when is None: return True, ''
    try: day = local_date(when)
    except (TypeError, ValueError) as e: return False, f'{art_id}: bad time {when!r}'
    if season and not in_season(season, day): return False, f'{art_id}: out of season on {day} ({s.get("occasion") or "seasonal"})'
    if rot.get('weekdays') and WEEKDAYS[day.weekday()] not in rot['weekdays']:
        return False, f'{art_id}: allowed only on {"/".join(rot["weekdays"])} in Central time ({day} is a {WEEKDAYS[day.weekday()]})'
    return True, ''


# Date-specific words in COPY (any painting): the post's local date must fit the occasion they name.
COPY_OCCASIONS = [
    (r'\bChristmas|\bNativity\b|\bmanger\b', 'christmas', {'rule': 'advent', 'to': '12-31'}),
    (r'\bAdvent\b', 'advent', {'rule': 'advent', 'to': '12-24'}),
    (r'\bEaster\b|\bresurrection morning\b|\bempty tomb\b', 'easter', {'rule': 'easter', 'from': -7, 'to': 14}),
    (r'\bGood Friday\b|\bHoly Week\b|\bPalm Sunday\b', 'holy-week', {'rule': 'easter', 'from': -7, 'to': -1}),
    (r'\bLent\b|\bAsh Wednesday\b', 'lent', {'rule': 'easter', 'from': -46, 'to': -1}),
    (r'\bThanksgiving\b(?!:)', 'thanksgiving', {'rule': 'fixed', 'from': '11-01', 'to': '11-30'}),
    (r'\bnew year\b', 'new-year', {'rule': 'fixed', 'from': '12-26', 'to': '01-31'}),
    (r'\bback to school\b|\bfirst day of school\b|\bmove-in\b|\bdorm\b', 'school', {'rule': 'fixed', 'from': '07-25', 'to': '09-15'}),
    (r"\bValentine", 'valentine', {'rule': 'fixed', 'from': '02-01', 'to': '02-14'}),
    (r"\bMother['’]s Day\b", 'mothers-day', {'rule': 'fixed', 'from': '05-01', 'to': '05-14'}),
    (r"\bFather['’]s Day\b", 'fathers-day', {'rule': 'fixed', 'from': '06-01', 'to': '06-21'}),
    (r'\b(?:autumn|fall leaves)\b', 'autumn', {'rule': 'fixed', 'from': '09-15', 'to': '11-30'}),
    (r'\b(?:snow|snowy|winter)\b', 'winter', {'rule': 'fixed', 'from': '11-15', 'to': '03-15'}),
    (r'\bsummer\b', 'summer', {'rule': 'fixed', 'from': '05-15', 'to': '08-31'}),
]
DAYNAMES = {'Monday': 'Mon', 'Tuesday': 'Tue', 'Wednesday': 'Wed', 'Thursday': 'Thu', 'Friday': 'Fri', 'Saturday': 'Sat', 'Sunday': 'Sun'}


def copy_date_errors(text, when):
    """Date-specific copy must run on its date: an occasion word outside its window, or a weekday name that isn't the
    post's own local weekday (e.g. "this Tuesday" published on a Wednesday), is an error."""
    import re
    errs, day = [], local_date(when)
    for rx, name, season in COPY_OCCASIONS:
        if re.search(rx, text, re.I) and not in_season(season, day):
            errs.append(f'copy names {name} but posts on {day}')
    for full, short in DAYNAMES.items():
        if re.search(r'\b' + full + r's?\b', text) and WEEKDAYS[day.weekday()] != short:
            errs.append(f'copy says {full} but posts on a {WEEKDAYS[day.weekday()]} ({day}, Central time)')
    return errs
