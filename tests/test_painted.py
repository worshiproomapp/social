"""Painted-only publishing (owner's decision 2026-12-25): the retired looks cannot return through any path, the week plans itself,
a failed painting falls to an approved painted backup, and a slot with no backup stays open and is flagged.

    python3 tests/test_painted.py          (the planner cases need WR_ART_STORE; without it they are skipped and say so)
"""
import copy, datetime as dt, json, os, subprocess, sys, tempfile, unittest
from unittest import mock
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build as B, coverage as C, reconcile as R
from illustrated import plan_week as P, store as IS
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
STORE = os.environ.get('WR_ART_STORE'); TZ = P.TZ


class NoWayBack(unittest.TestCase):
    def test_old_schedules_never_create(self):   # recovery and reruns read committed schedules
        for ch in ('tiktok', 'instagram', 'pinterest'):
            for fmt, cv in (('payoff', 'payoff-1'), ('image', 'image-1'), ('lamplight', 'lamplight-2')):
                it = dict(id='old', channel=ch, when='2027-01-20T12:00:00-06:00', url='https://x/old.mp4', caption='An old post', format=fmt, creative_version=cv)
                r = R.reconcile([it], []); self.assertEqual((r['to_create'], r['retired']), ([], ['old']))
        r = R.reconcile([dict(it, art_id='Lamp', ai_generated=True)], []); self.assertEqual(r['to_create'], ['old'])

    def test_nothing_queued_or_reserved_uses_an_old_look(self):
        import glob
        for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')):
            if f.endswith('.writes.json'): continue
            for x in json.load(open(f)):
                if not x.get('pulled') and x['when'][:4] != 'YYYY' and x['when'][:10] >= '2026-12-26': self.assertFalse(B.retired_look(x), (f, x['id']))

    def test_backups_are_painted(self):
        for x in J('content', 'schedules', 'reserve.json'): self.assertFalse(B.retired_look(x)); self.assertTrue(x['ai_generated'] and x['layout'])
        per = {}
        for x in J('content', 'schedules', 'reserve.json'): per[x['channel']] = per.get(x['channel'], 0) + 1
        self.assertTrue(all(per.get(c, 0) >= 3 for c in ('tiktok', 'instagram', 'pinterest')))

    def test_instructions_do_not_bring_it_back(self):
        t = open(os.path.join(ROOT, 'CLAUDE.md')).read().lower()
        for bad in ('build the current look', 'emergency fallback', 'hero galaxy'): self.assertNotIn(bad, t)

    def test_reserved_january_posts(self):
        d = {x['when'][:10]: x for x in J('content', 'schedules', '2027-W01-reserved.json')}
        self.assertEqual({k: v['art_id'] for k, v in d.items()}, {'2027-01-05': 'Kingfisher', '2027-01-08': 'PlaceKept'}); self.assertTrue(all(v['buffer_id'] for v in d.values()))
        p = dict(id='2027-W01-tt-01', channel='tiktok', when='2027-01-05T19:30:00-06:00', media='m', link='https://worshiproom.com/guides/how-to-pray')
        self.assertTrue(any('already has' in e for e in B.cadence_errors(dict(pack='2027-W01', posts=[p]))))


class Listing(unittest.TestCase):
    """Found by the cloud dry run of 2026-12-25: a saved listing in an unknown shape must stop the run, never read as an empty queue."""
    def read(self, x):
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f: json.dump(x, f)
        return R.nodes_from(f.name)
    def test_every_shape_the_connector_saves(self):
        n = {'id': 'a', 'channelService': 'tiktok', 'dueAt': '2027-01-01T00:00:00Z'}; e = {'edges': [{'cursor': 'x', 'node': n}], 'pageInfo': {'hasNextPage': False}}
        for x in ([n], e, {'posts': e}, [e, {'rateLimit': [], 'credits': {}}]): self.assertEqual([p['id'] for p in self.read(x)], ['a'])
        self.assertEqual(self.read([]), [])
    def test_unreadable_or_partial_stops(self):
        for x in ({'error': 'timeout'}, 'text', [{'foo': 1}], {'edges': [], 'pageInfo': {'hasNextPage': True}}):
            with self.assertRaises(SystemExit): self.read(x)


class Backups(unittest.TestCase):
    NOW = dt.datetime(2027, 3, 1, 14, 0, tzinfo=TZ)
    def test_a_short_week_uses_painted_backups_then_flags(self):
        with mock.patch.object(C, 'guide_dates', lambda: {}), mock.patch.object(C, 'art_dates', lambda: []):
            r = C.analyze([], self.NOW, True)
        for ch, n in (('tiktok', 5), ('instagram', 4), ('pinterest', 5)):
            used = [p for p in r['plan'] if p['channel'] == ch]; open_ = [s for s in r['shortages'] if s['channel'] == ch]
            self.assertTrue(used, ch); self.assertTrue(all(not B.retired_look(p) for p in used)); self.assertTrue(open_)
        self.assertTrue(all('never an old look' in s['status'] or s['when'] is None for s in r['shortages']))
        self.assertEqual(len({p['reserve_id'] for p in r['plan']}), len(r['plan']))

    def test_an_old_look_backup_is_refused(self):
        self.assertIn('not an approved', C.blocked(dict(id='x', channel='tiktok', caption='c'), 'tiktok', self.NOW, []))

    def test_painting_melody_and_passage_rest(self):
        r = dict(id='x', art_id='Lamp', ai_generated=True, family='f', caption='“…” Psalm 91:2'); d = self.NOW
        from illustrated.timeline import verses
        self.assertIsNone(C.blocked(r, 'tiktok', d, []))
        self.assertIn('painting', C.blocked(r, 'tiktok', d, [('tiktok', 'Lamp', None, d - dt.timedelta(days=20))])); self.assertIsNone(C.blocked(r, 'tiktok', d, [('pinterest', 'Lamp', None, d - dt.timedelta(days=6))]))
        self.assertIn('melody', C.blocked(r, 'tiktok', d, [('tiktok', 'Other', 'f', d - dt.timedelta(days=5))]))
        self.assertIn('passage', C.blocked(r, 'tiktok', d, [('pinterest', 'Other', None, d - dt.timedelta(days=30), verses([['PSA', 91, 1, 4]]))]))


@unittest.skipUnless(STORE, 'WR_ART_STORE not set: planner cases need the private store')
class Planner(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.st = IS.open_store(STORE)
    def go(self, week, **k): return P.plan(week, self.st, **k)

    def test_weeks_fill_themselves_with_rested_paintings(self):
        rows = None
        for w in range(1, 9):
            out, rows = self.go(f'2027-W{w:02d}', rows=rows); self.assertTrue(all(s['source'] == 'painting' for s in out), w)
        rs = [r for r in rows if r.get('art_id')]
        for i, a in enumerate(rs):
            for b in rs[i + 1:]:
                if a['art_id'] == b['art_id'] and max(a['when'], b['when']).date() > dt.date(2027, 1, 10):
                    self.assertGreaterEqual(abs((a['when'] - b['when']).total_seconds()) / 86400, 35 if a['channel'] == b['channel'] else 5, (a['id'], b['id']))

    def test_first_choice_guides_never_repeat_in_a_week(self):
        for w in (1, 2, 3, 4):
            for ch in ('tiktok', 'instagram', 'pinterest'):
                g = [s['guides'][0] for s in self.go(f'2027-W{w:02d}')[0] if s['channel'] == ch]; self.assertEqual(len(g), len(set(g)), (w, ch, g))

    def test_same_answer_twice(self): self.assertEqual(self.go('2027-W03')[0], self.go('2027-W03')[0])

    def test_reserved_slots_and_written_reels_are_left_alone(self):
        out, _ = self.go('2027-W01'); self.assertFalse([s for s in out if s['channel'] == 'tiktok' and s['when'][:10] in ('2027-01-05', '2027-01-08')])
        mine = [w for w in P.written(self.st) if w['id'].startswith('2027-W01-tt')] if not os.path.exists(os.path.join(ROOT, 'content', 'schedules', '2027-W01.json')) else []
        if not os.path.exists(os.path.join(ROOT, 'content', 'schedules', '2027-W01.json')): self.assertEqual(len([s for s in out if s['channel'] == 'tiktok']) + len(mine), 3); self.assertFalse([s for s in out if s['channel'] == 'instagram'])

    def test_failed_choice_moves_to_another_painting(self):
        a, _ = self.go('2027-W03'); first = a[0]['art_id']; b, _ = self.go('2027-W03', fail=[first])
        self.assertNotIn(first, [s.get('art_id') for s in b]); self.assertEqual(b[0]['source'], 'painting')

    def test_all_paintings_fail_then_backups_then_shortage(self):
        out, _ = self.go('2027-W12', fail=list(self.st.scenes)); src = {s['source'] for s in out}
        self.assertEqual(src, {'backup', 'shortage'}); self.assertTrue(all('look' in s['status'] for s in out if s['source'] == 'shortage'))
        no_store, _ = P.plan('2027-W12', None); self.assertEqual({s['source'] for s in no_store}, {'backup', 'shortage'})

    def test_only_eligible_paintings(self):
        out, _ = self.go('2027-W03'); ids = {s['art_id'] for s in out}
        self.assertFalse(ids & {'Feed', 'Kitchen', 'Supper', 'Shift', 'Sewing', 'Bench', 'Easter', 'Nativity'}); self.assertFalse(ids & {b['art_id'] for b in J('content', 'schedules', 'reserve.json')})

    def test_layout_test_is_balanced(self):
        n = {}
        for w in range(3, 7):
            for s in self.go(f'2027-W{w:02d}')[0]:
                if s['experiment']: k = (s['layout'], P.NAMES[dt.datetime.fromisoformat(s['when']).weekday()]); n[k] = n.get(k, 0) + 1; self.assertEqual(s['layout'], s['experiment']['arm'])
        self.assertEqual(set(n.values()), {2}); self.assertEqual(len(n), 8)


if __name__ == '__main__': unittest.main()
