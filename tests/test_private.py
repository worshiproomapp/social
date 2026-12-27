"""Performance data stays private, readings are never doubled, and missing is never zero.  python3 tests/test_private.py"""
import csv, json, os, re, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import collect as C, ledger as L, private, readings as RD, weekly as W, analyze as A


def post(i='a', sent='2026-12-27T01:30:00Z', at='2026-12-30T01:00:00Z', ch='tiktok', **m):
    ms = dict(dict(reach=100, views=110, reactions=4, comments=0, shares=1), **m)
    return dict(id=i, status='sent', channelService=ch, sentAt=sent, dueAt=sent, metricsUpdatedAt=at, text='private words', assets=[{'source': f'https://x/{i}.mp4'}], metrics=[dict(type=k, value=v) for k, v in ms.items()])


class Store(unittest.TestCase):
    def setUp(self):
        self.old = os.environ.get('WR_ART_STORE'); self.d = tempfile.mkdtemp(); os.mkdir(os.path.join(self.d, 'analytics')); os.environ['WR_ART_STORE'] = self.d
    def tearDown(self): os.environ.pop('WR_ART_STORE', None) if self.old is None else os.environ.__setitem__('WR_ART_STORE', self.old)
    def take(self, posts, at):
        f = os.path.join(self.d, 'l.json'); json.dump([dict(edges=[dict(node=p) for p in posts]), dict(rateLimit=[])], open(f, 'w')); return C.collect(f, at, 'daily')
    def rows(self): return RD.ledger()

    def test_a_second_run_adds_nothing(self):
        for _ in range(3): self.assertEqual(self.take([post()], '2026-12-30T02:50:00Z'), 0)
        self.assertEqual(len(self.rows()), 1); self.assertEqual(len(self.take and list(csv.DictReader(open(private.home('runs.csv'))))), 3)
    def test_age_is_measured_not_assumed(self):
        self.take([post()], '2026-12-30T02:50:00Z'); r = self.rows()[0]; self.assertEqual((r['age_days'], r['measured_at']), ('3.0', '2026-12-30T01:00:00Z'))
        self.assertTrue(RD.readings()['a']['day'][3]['on_time'])
    def test_missing_is_not_zero(self):
        self.take([post(shares=None, saves=None, comments=0)], '2026-12-30T02:50:00Z'); r = self.rows()[0]; self.assertEqual((r['shares'], r['saves'], r['comments']), ('', '', '0'))
        d = RD.readings()['a']['day'][3]; self.assertIsNone(d['shares']); self.assertEqual(d['comments'], 0)
        s = json.load(open(private.home('snapshots', '2026-12-30.json')))['posts'][0]; self.assertIsNone(s['metrics']['shares']); self.assertNotIn('private words', json.dumps(s))
    def test_undated_numbers_are_not_recorded(self):
        p = post(); p['metricsUpdatedAt'] = None; self.take([p], '2026-12-30T02:50:00Z'); self.assertEqual(self.rows(), [])
    def test_zeros_from_before_publishing_are_not_a_reading(self):
        self.take([post(at='2026-12-16T20:10:00Z', reach=0), post('b')], '2026-12-30T02:50:00Z'); self.assertEqual([r['buffer_id'] for r in self.rows()], ['b'])
        self.assertIsNone(next(p for p in json.load(open(private.home('snapshots', '2026-12-30.json')))['posts'] if p['id'] == 'a')['metrics'])
    def test_old_numbers_are_reported_as_stale(self): self.assertEqual(self.take([post()], '2027-01-02T03:00:00Z'), 4)
    def test_a_listing_without_metrics_stops(self):
        p = post(); p['metrics'] = None
        with self.assertRaises(SystemExit): self.take([p], '2026-12-30T02:50:00Z')
        self.assertFalse(os.path.exists(private.home('ledger.csv')))
    def test_what_is_due_and_what_was_missed(self):
        w, m = C.due(L.ts('2026-12-30T02:00:00Z'), [], [('a', 'tiktok', '2026-12-27T01:30:00Z'), ('b', 'tiktok', '2026-12-26T01:30:00Z'), ('old', 'tiktok', '2026-12-01T01:30:00Z')])
        self.assertEqual([x[:3] for x in w], [('a', 'tiktok', 3), ('b', 'tiktok', 3)]); self.assertEqual(m, [])
        w, m = C.due(L.ts('2027-01-03T02:00:00Z'), [], [('a', 'tiktok', '2026-12-27T01:30:00Z')]); self.assertEqual([x[:3] for x in m], [('a', 'tiktok', 3)])
    def test_every_weekday_gets_an_on_time_day_three(self):   # the reason collection is daily
        for d in range(7):
            s = f'2027-01-{4 + d:02d}T01:30:00Z'
            for k in range(1, 6): self.take([post(f'p{d}', s, f'2027-01-{4 + d + k:02d}T01:00:00Z')], f'2027-01-{4 + d + k:02d}T02:50:00Z')
        R = RD.readings(); self.assertTrue(all(R[f'p{d}']['day'][3]['on_time'] for d in range(7)))
        self.assertEqual(len(self.rows()), 35)
    def test_pins_are_read_late_and_gains_are_differences(self):
        P = lambda at, v: post('pin', '2027-01-01T02:00:00Z', at, 'pinterest', impressions=v, reach=None, views=None)
        self.take([P('2027-01-10T01:00:00Z', 2)], '2027-01-10T02:50:00Z'); self.take([P('2027-01-17T01:00:00Z', 30)], '2027-01-17T02:50:00Z')
        g = W.gained(RD.ledger(), W.t('2027-01-17T03:00:00Z')); self.assertEqual(g['pin'][0], 28)

    def test_reports_never_land_in_the_public_repository(self):
        for p in ('content/x.md', 'x.md', 'metrics/a.json'):
            with self.assertRaises(SystemExit): private.out(os.path.join(ROOT, p))
        private.out(os.path.join(self.d, 'analytics', 'reports', 'x.md'))
        os.environ['WR_ART_STORE'] = os.path.join(ROOT, 'content')
        with self.assertRaises(SystemExit): private.home()
    def test_no_store_means_stop(self):
        os.environ['WR_ART_STORE'] = ''
        with self.assertRaises(SystemExit): RD.ledger()


class Public(unittest.TestCase):
    def test_no_performance_data_is_tracked(self):
        fs = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard'], cwd=ROOT, capture_output=True, text=True).stdout.split('\n')
        self.assertEqual([f for f in fs if f.startswith(('metrics/', 'content/reports/')) or os.path.basename(f) in ('ledger.csv', 'insights.md', 'followers.csv', 'runs.csv')], [])
        for f in fs:
            if f.endswith('.json') and os.path.exists(os.path.join(ROOT, f)):
                with open(os.path.join(ROOT, f)) as h: self.assertIsNone(re.search(r'"(metricsUpdatedAt|averageTimeWatched|engagementRate)"', h.read()), f)

    def test_no_result_numbers_in_public_words(self):
        rx = re.compile(r'(median|average) (reach|watch|average watch)[^.|]{0,20}\\b\\d|\\b[\\d,]{2,} (reached|reach\\b|impressions)(?! per)', re.I)
        for f in ('content/strategy.md', 'content/engagement.md', 'content/improvement.md', 'content/playbook.md', 'CLAUDE.md'):
            with open(os.path.join(ROOT, f)) as h: self.assertEqual([m.group(0) for m in rx.finditer(h.read()) if '300' not in m.group(0) and '100' not in m.group(0) and '1,000' not in m.group(0)], [], f)


if __name__ == '__main__': unittest.main()
