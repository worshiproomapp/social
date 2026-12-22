"""The Room (lamplight-2) as an opt-in family: source checks with failing fixtures, the experiment gate (no leak into a live
pack), the review window, the year-boundary week (W53) and rollback. No network, no Buffer writes, no rendering.

    python3 tests/test_lamplight.py
"""
import copy, json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.environ['BUILD_NOW'] = '2026-12-23T19:45:00+00:00'   # a Wednesday build, 13:45 CT
import build as B
from lamplight import sources as LS, readtime as RT

G = 'https://worshiproom.com/guides/'


def keep_spec(**kw):
    s = dict(id='t-keep-119', template='keep', place='tt', label='Keep a line', verse='Your word is a lamp to my feet, and a light for my path.',
             mark='a light for my path.', ref='Psalm 119:105', verify=['PSA', 119, 105, 105], how='Read it slowly.', seconds=10,
             guide='how-to-read-the-bible-in-a-year', link=G + 'how-to-read-the-bible-in-a-year',
             caption='A Bible verse for the new year:\n\n“Your word is a lamp to my feet, and a light for my path.” Psalm 119:105\n\nA test caption claim. How to read the Bible in a year, from Worship Room: worshiproom.com/guides/how-to-read-the-bible-in-a-year\n\n#bibleverse #bibleinayear #newyear',
             claims=[{'text': 'A Bible verse for the new year:', 'kind': 'original'}, {'text': 'A test caption claim.', 'kind': 'original'},
                     {'text': 'How to read the Bible in a year, from Worship Room.', 'kind': 'original'}],
             alt_desc=['A test room with an arched window.'],
             sources=[{'path': 'label', 'kind': 'original'}, {'path': 'verse', 'kind': 'scripture'}, {'path': 'ref', 'kind': 'reference'}, {'path': 'how', 'kind': 'original'}])
    s.update(kw)
    s['alt'] = 'A test room with an arched window. The words read: Keep a line. Your word is a lamp to my feet, and a light for my path. Psalm 119:105. Read it slowly. Worship Room.'
    return s


def plan_pin(**kw):
    rows = [['1', 'Genesis 1–2', 'Matthew 1'], ['2', 'Genesis 3–4', 'Psalm 1'], ['5', 'Genesis 10–11', 'Psalm 2; Matthew 4']]
    s = dict(id='t-pin-plan', template='pin_plan', place='pin', go_deeper='Free printable Bible reading plans', guide='printable-bible-reading-plan', link=G + 'printable-bible-reading-plan',
             pin=dict(label='Free printable · 365 days', head='A Bible reading plan you can print', sub='Most days take about 15 minutes.', cols=['Day', 'Old Testament', 'New Testament & Psalms'],
                      rows=rows, notes=['Most days have two readings. A few, like day 5, have three.'], go_note='Free PDF at the top of the guide'),
             caption='A free printable 365-day Bible reading plan (PDF); 32 days, like day 5, add one more reading. From Worship Room.',
             claims=[{'text': 'A free printable 365-day Bible reading plan (PDF); 32 days, like day 5, add one more reading.', 'kind': 'original', 'fact': 'extra_reading_days'},
                     {'text': 'From Worship Room.', 'kind': 'original'}],
             title='Free Printable Bible Reading Plan (365 Days, PDF)', board='Bible Study & Reading Plans',
             tracked_link=G + 'printable-bible-reading-plan?utm_source=pinterest&utm_content=t-pin-plan', alt_desc=['A test pin.'],
             sources=[{'path': 'pin.label', 'kind': 'original'}, {'path': 'pin.head', 'kind': 'original'}, {'path': 'pin.sub', 'kind': 'guide'}, {'path': 'pin.cols', 'kind': 'original'},
                      {'path': 'pin.rows', 'kind': 'plan', 'plan': 'bible_in_a_year'}, {'path': 'pin.notes[0]', 'kind': 'plan_fact', 'fact': 'extra_reading_days', 'example_day': 5},
                      {'path': 'pin.go_note', 'kind': 'original'}, {'path': 'go_deeper', 'kind': 'guide_title'}])
    s.update(kw)
    s['alt'] = ('A test pin. Free printable · 365 days. A Bible reading plan you can print. Most days take about 15 minutes. Day 1: Genesis 1–2 and Matthew 1. Day 2: Genesis 3–4 and Psalm 1. '
                'Day 5: Genesis 10–11 and Psalm 2; Matthew 4. Most days have two readings. A few, like day 5, have three. Free PDF at the top of the guide. Free printable Bible reading plans. Worship Room.')
    return s


def codes(spec): return {c for ok, c, w, d in LS.check(spec) if not ok}


class Sources(unittest.TestCase):
    def test_clean_fixtures_pass(self):
        self.assertEqual(codes(keep_spec()), set()); self.assertEqual(codes(plan_pin()), set())

    def test_swapped_day(self):
        s = plan_pin(); s['pin']['rows'][0][2], s['pin']['rows'][1][2] = s['pin']['rows'][1][2], s['pin']['rows'][0][2]
        self.assertIn('PLAN_ROWS_MISMATCH', codes(s))

    def test_wrong_reference_correct_text(self):
        self.assertIn('REFERENCE_MISMATCH', codes(keep_spec(ref='Psalm 119:106')))

    def test_missing_source_field(self):
        s = keep_spec(); s['sources'] = [r for r in s['sources'] if r['path'] != 'how']
        self.assertIn('UNSOURCED_FIELD', codes(s))

    def test_declared_path_missing(self):
        s = keep_spec(); s['sources'].append({'path': 'moment', 'kind': 'original'})
        self.assertIn('PATH_EMPTY', codes(s))

    def test_altered_unquoted_caption_claim(self):
        s = keep_spec(); s['caption'] = s['caption'].replace('A test caption claim.', 'A changed caption claim.')
        self.assertIn('CAPTION_CLAIM_UNAPPROVED', codes(s))

    def test_prohibited_term_in_nested_field(self):
        s = plan_pin(); s['pin']['notes'][0] += ' Keep your streak.'
        self.assertIn('PROHIBITED_TERM', codes(s))

    def test_plan_fact_recomputed(self):
        s = plan_pin(); s['caption'] = s['caption'].replace('32 days', '31 days'); s['claims'][0]['text'] = s['claims'][0]['text'].replace('32 days', '31 days')
        self.assertIn('CAPTION_FACT_MISMATCH', codes(s))

    def test_read_time_budget(self):
        self.assertTrue(RT.fits(keep_spec())); self.assertFalse(RT.fits(keep_spec(seconds=4)))


def pack(posts, ll=None):
    return {'pack': '2026-W53', 'template': 4, 'videos': [], 'images': [], 'payoff': [], 'lamplight': ll or [plan_pin()], 'posts': posts}


def post(pid, when, arm=None, media='t-pin-plan', **kw):
    s = plan_pin()
    p = dict(id=pid, channel='pinterest', when=when, media=media, link=s['link'], caption=s['caption'], alt=s['alt'], title=s['title'], board=s['board'], purpose='save')
    if arm: p['experiment'] = {'name': 'pin-paper', 'arm': arm}
    p.update(kw); return p


def running(*names, status='running'):
    reg = copy.deepcopy(B.REGISTRY)
    for e in reg['experiments']:
        if e['name'] in names: e['status'] = status
    return reg


def errs_with(reg, pk):
    old = B.REGISTRY; B.REGISTRY = reg
    try: return B.check(pk)
    finally: B.REGISTRY = old


class Gate(unittest.TestCase):
    def test_planned_experiment_cannot_leak_into_a_live_pack(self):
        e = errs_with(running('pin-paper', status='planned'), pack([post('2026-W53-pin-01', '2026-12-29T20:00:00-06:00', 'paper')]))
        self.assertTrue(any("RUNNING experiment's lamplight arm" in x for x in e), e)

    def test_running_paper_arm_passes(self):
        e = errs_with(running('pin-paper'), pack([post('2026-W53-pin-01', '2026-12-29T20:00:00-06:00', 'paper')]))
        self.assertEqual([x for x in e if 'lamplight' in x or 'arm' in x], [])

    def test_lamplight_without_experiment_or_in_control_arm_fails(self):
        reg = running('pin-paper')
        self.assertTrue(any('lamplight arm' in x for x in errs_with(reg, pack([post('2026-W53-pin-01', '2026-12-29T20:00:00-06:00')]))))
        self.assertTrue(any('lamplight arm' in x for x in errs_with(reg, pack([post('2026-W53-pin-01', '2026-12-29T20:00:00-06:00', 'galaxy')]))))

    def test_copy_must_match_the_checked_spec(self):
        e = errs_with(running('pin-paper'), pack([post('2026-W53-pin-01', '2026-12-29T20:00:00-06:00', 'paper', caption='An edited caption from Worship Room.')]))
        self.assertTrue(any('must equal its lamplight spec' in x for x in e), e)

    def test_rollback_pausing_the_experiment_rejects_lamplight_and_leaves_legacy_alone(self):
        e = errs_with(running('pin-paper', status='paused'), pack([post('2026-W53-pin-01', '2026-12-29T20:00:00-06:00', 'paper')]))
        self.assertTrue(any('lamplight arm' in x for x in e))
        for f in ('2026-W51.json', '2026-12.json'):  # legacy packs are unaffected by the family and its gate
            legacy = json.load(open(os.path.join(ROOT, 'content', 'packs', f)))
            reg = running('pin-paper', status='paused')   # legacy packs are judged with the tests that ran in their own week
            for e in reg['experiments']:
                if e['name'] in ('tt-system', 'ig-render'): e['status'] = 'running'
                elif e['channel'] in ('tiktok', 'instagram') and e['status'] == 'running': e['status'] = 'planned'
            self.assertEqual(errs_with(reg, legacy), [])


class Window(unittest.TestCase):
    def test_monday_noon_is_inside_the_review_window(self):
        e = B.review_window_errors(pack([post('2026-W53-pin-01', '2026-12-28T12:00:00-06:00')]))
        self.assertEqual(len(e), 1)

    def test_monday_evening_clears_five_full_days(self):
        self.assertEqual(B.review_window_errors(pack([post('2026-W53-pin-01', '2026-12-28T20:00:00-06:00')])), [])


class YearBoundary(unittest.TestCase):
    def test_w53_spans_new_year_and_caps_count_across_it(self):
        days = ['2026-12-28', '2026-12-29', '2026-12-31', '2027-01-01', '2027-01-03']
        guides = ['how-to-read-the-bible-in-a-year', 'what-to-pray-when-you-cant-sleep', 'printable-bible-reading-plan', 'where-to-start-reading-the-bible', 'prayer-for-guidance']
        ps = [post(f'2026-W53-pin-{i + 1:02d}', f'{d}T20:00:00-06:00', link=G + g) for i, (d, g) in enumerate(zip(days, guides))]
        self.assertEqual([x for x in B.cadence_errors(pack(ps)) if 'ISO week' in x], [])
        ps.append(post('2026-W53-pin-06', '2027-01-02T20:00:00-06:00', link=G + 'psalm-23-meaning'))
        self.assertTrue(any('ISO week 53' in x for x in B.cadence_errors(pack(ps))))


if __name__ == '__main__':
    unittest.main(verbosity=1)
