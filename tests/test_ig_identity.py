"""ig-identity (never started; its gates and rules now serve ig-layout: The Room vs Immersive): the registry, the pairing and fallback gates, the holds that keep
earlier packs off guides and passages already written for, the two-sided decision rule, and rollback.

    python3 tests/test_ig_identity.py
"""
import copy, csv, json, os, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import analyze as A, build as B
from illustrated import timeline as T
REG = {e['name']: e for e in json.load(open(os.path.join(ROOT, 'content', 'experiments.json')))['experiments']}
E = REG['ig-identity']
G = 'https://worshiproom.com/guides/'


def post(n, arm, when, guide, **k):
    return dict(dict(id=f'2027-W01-ig-{n:02d}', channel='instagram', when=when + 'T12:00:00-06:00', media=f'm{n}', link=G + guide, pair='W01-1',
                     theme='coming back', job='reconnect', purpose='save', desired_response='save', experiment={'name': 'ig-identity', 'arm': arm}), **k)


def pair(**k): return [post(1, 'painted', '2027-01-05', 'how-to-read-the-bible-in-a-year'), post(2, 'room', '2027-01-06', 'how-to-pray', **k)]


class Registry(unittest.TestCase):
    def test_one_experiment_replaces_two(self):
        self.assertEqual((REG['ig-room']['status'], REG['ig-painted']['status']), ('retired', 'retired'))
        self.assertEqual((E['status'], REG['ig-rotation']['status'], REG['ig-layout']['status'], REG['ig-layout']['arms']), ('retired', 'retired', 'running', ['room', 'immersive']))
        run = [e['channel'] for e in REG.values() if e['status'] == 'running']; self.assertEqual(len(run), len(set(run)))

    def test_equal_weekdays(self):
        for x in (E, REG['ig-layout']):
          w = x['weekday_plan']
          for arm in x['arms']: self.assertEqual(sorted(d for k in w['order'] for d in w[k][arm]), sorted(['Tue', 'Wed', 'Thu', 'Sat'] * 2))


class Pairing(unittest.TestCase):
    RUN = {'ig-identity': dict(E, status='running', start_week='2027-W01')}
    def e(self, posts, run=None): return B.pairing_errors({'posts': posts}, self.RUN if run is None else run)
    def test_clean_pair(self): self.assertEqual(self.e(pair()) + B.weekday_plan_errors({'posts': pair()}, self.RUN), [])
    def test_mismatch_is_refused(self):
        for k, v in (('theme', 'grief'), ('job', 'prayer'), ('purpose', 'visit'), ('desired_response', 'send')): self.assertTrue(self.e(pair(**{k: v})), k)
        self.assertTrue(self.e(pair(link=G + 'how-to-read-the-bible-in-a-year')))
    def test_half_a_pair_and_missing_fields(self):
        self.assertTrue(self.e(pair()[:1])); self.assertEqual(B.pairing_errors({'posts': pair()[:1], 'short': {'instagram': 'art store unavailable'}}, self.RUN), [])
        self.assertTrue(self.e(pair(theme=None)))
    def test_old_look_only_as_a_named_fallback(self):
        old = post(3, None, '2027-01-07', 'bible-verses-about-peace'); old.pop('experiment')
        self.assertTrue(self.e(pair() + [old])); self.assertEqual(self.e(pair() + [dict(old, fallback='art store unavailable')]), [])
        self.assertEqual(self.e([dict(old, channel='tiktok')]), [])
        self.assertEqual(self.e([dict(old, when='2027-02-02T12:00:00-06:00')]), [])   # after its four weeks the rule ends
    def test_not_running_checks_nothing(self): self.assertEqual(self.e([post(1, 'painted', '2027-01-05', 'how-to-pray')], {}), [])


class Rotation(unittest.TestCase):
    R = dict(REG['ig-rotation'], status='running', start_week='2027-W05')
    def p(self, arm, day): return dict(id='x' + day, media='m', channel='instagram', when=day + 'T12:00:00-06:00', experiment={'name': 'ig-rotation', 'arm': arm})
    def test_kept_apart_from_the_experiment(self):
        self.assertNotIn('repeat', E['weekday_plan']); self.assertTrue(self.R['weekday_plan']['repeat'])
        run = {'ig-identity': dict(E, start_week='2027-W01')}   # the original never accepts a fifth week
        self.assertTrue(B.weekday_plan_errors({'posts': [dict(self.p('painted', '2027-02-02'), experiment={'name': 'ig-identity', 'arm': 'painted'})]}, run))
    def test_plan_repeats(self):
        e = lambda *a: B.weekday_plan_errors({'posts': [self.p(*a)]}, {'ig-rotation': self.R})
        self.assertEqual(e('painted', '2027-02-02') + e('painted', '2027-03-02') + e('room', '2027-03-09'), []); self.assertTrue(e('painted', '2027-03-09'))
    def test_blocks_are_read_separately(self):
        r = lambda a, day, d: dict(id=a + day, arm=a, pair=day[:7], sent=day, kind='video', denom=d, watch=3, likes=1, comments=0, saves=0, shares=0, follows=None)
        t = '\n'.join(A.rotation_blocks([r('room', '2027-02-03', 11), r('painted', '2027-02-02', 22), r('room', '2027-03-02', 33), r('painted', '2027-03-03', 44)], 'ig-rotation', {}, self.R))
        self.assertIn('block 1 (2027-02-01 to 2027-02-28', t); self.assertIn('block 2', t); self.assertIn('1 Reels, 33 reach', t); self.assertNotIn('44 reach (median 33', t)
        self.assertIsNone(A.rotation_blocks([], 'ig-identity', {}, E))


class Retired(unittest.TestCase):
    def e(self, **k): return B.look_errors(dict(pack='2027-W06', lamplight=[{'id': 'room'}], illustrated=[{'id': 'art', 'art_id': 'Lamp'}], posts=[dict(dict(id='x', channel='instagram', media='galaxy', when='2027-02-09T12:00:00-06:00'), **k)]))
    def test_no_way_back_for_the_old_looks(self):
        for ch in ('instagram', 'tiktok', 'pinterest'):
            for m in ('galaxy', 'room'): self.assertTrue(self.e(channel=ch, media=m)); self.assertTrue(self.e(channel=ch, media=m, fallback='render failed'))
            self.assertEqual(self.e(channel=ch, media='art'), [])
        self.assertEqual(self.e(when='2026-12-25T12:00:00-06:00'), [])   # history is never re-judged


class Holds(unittest.TestCase):
    def setUp(self):
        f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
        json.dump({'holds': [dict(pack='2099-W01', channel='instagram', date='2027-01-07', guide='prayer-for-anxiety', verses=[['PSA', 27, 14]])]}, f); f.close()
        self.old, B.HOLDS_FILE = B.HOLDS_FILE, f.name
    def tearDown(self): B.HOLDS_FILE = self.old
    def e(self, **k):
        p = dict(id='x', channel='instagram', when='2026-12-29T12:00:00-06:00', media='v', link=G + 'bible-verses-about-peace'); p.update(k)
        return B.hold_errors(dict(pack='2098-W01', template=4, posts=[p], payoff=[dict(id='v', verify=[['PSA', 27, 14, 14]]), dict(id='w', verify=[['PSA', 23, 1, 1]])]))
    def test_guide_and_passage(self):
        self.assertTrue(self.e(media='w', link=G + 'prayer-for-anxiety')); self.assertTrue(self.e(channel='tiktok'))
        self.assertEqual(self.e(media='w'), []); self.assertEqual(self.e(media='w', link=G + 'prayer-for-anxiety', channel='pinterest'), [])
    def test_room_passages_are_seen(self):   # The Room writes verify as one flat list
        self.assertEqual(T.verses(T._collect_verify({'verify': ['PSA', 4, 4, 4], 'ref': 'Psalm 4:4'}, [])), {('PSA', 4, 4)})


class Decision(unittest.TestCase):
    def rows(self, room, painted, watch=(3, 3), act=(2, 2)):
        r = lambda a, i, d, w, n: dict(id=f'{a}{i}', arm=a, pair=f'p{i}', kind='video', denom=d, watch=w, likes=n, comments=0, saves=0, shares=0, follows=None)
        return [r('room', i, d, watch[0], act[0]) for i, d in enumerate(room)] + [r('painted', i, d, watch[1], act[1]) for i, d in enumerate(painted)]
    def v(self, *a, **k): return '\n'.join(A.pair_decision(self.rows(*a, **k), 'ig-identity'))
    def test_two_sided_lead(self):
        self.assertIn('LEAD for painted', self.v([50] * 8, [100] * 8)); self.assertIn('LEAD for room', self.v([100] * 8, [50] * 8))
    def test_one_hit_is_not_a_lead(self): self.assertIn('NO CLEAR DIFFERENCE', self.v([50] * 8, [50] * 7 + [900]))
    def test_small_audience_is_said_plainly(self): self.assertIn('reach verdict: INSUFFICIENT', self.v([10] * 8, [30] * 8))
    def test_watch_time_guards_reach(self): self.assertIn('NO CLEAR DIFFERENCE', self.v([50] * 8, [100] * 8, watch=(5, 3)))
    def test_response_needs_real_counts(self):
        self.assertIn('counts only', self.v([50] * 8, [50] * 8, act=(0, 3)))
        self.assertIn('response verdict: PRELIMINARY LEAD for painted', self.v([50] * 8, [50] * 8, act=(1, 3)))
    def test_other_experiments_untouched(self): self.assertEqual(A.pair_decision(self.rows([1], [1]), 'ig-render'), [])
    def test_reading_is_the_first_wednesday_at_three_days(self):
        f = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, newline=''); w = csv.writer(f)
        w.writerow('snapshot_at,age_days,post_id,reach,views,averageTimeWatched,reactions,comments,shares,saves,follows'.split(','))
        for at, age, reach in (('2027-01-13', 1, 5), ('2027-01-15', 3.1, 20), ('2027-01-20', 8, 40), ('2027-01-27', 15, 90)): w.writerow([at + 'T00:00:00Z', age, 'x', reach, reach, 2.5, 1, 0, 0, 1, ''])
        f.close(); r = A.first_reads(f.name)['x']; self.assertEqual((r['denom'], r['saves'], r['follows']), (40, 1, None))


if __name__ == '__main__':
    unittest.main(verbosity=1)
