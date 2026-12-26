"""Every fault the cloud rehearsals of 2026-12-26 found, kept as a test.  python3 tests/test_rehearsal.py"""
import copy, datetime as dt, json, os, shutil, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import analyze as A, build as B, coverage as C, engagement as E, ledger as L, reconcile as R, weekly as W
CAD = json.load(open(os.path.join(ROOT, 'content', 'cadence.json'))); STORE = os.environ.get('WR_ART_STORE')


def item(i, when, ch='instagram', **k): return dict(dict(id=i, channel=ch, when=when, caption=f'words of {i} from Worship Room', url=f'https://x/{i}.mp4', guide='g-' + i, art_id='Coast', layout='room', creative_version='painted-3', illustrated=True, ai_generated=True), **k)
def node(i, when, ch='instagram', text='other', asset='q.mp4', **k): return dict(dict(id=i, status='scheduled', channelService=ch, dueAt=when, text=text, createdAt='2026-12-30T20:00:00Z', assets=[dict(source='https://buffer/' + asset)]), **k)


class Pulled(unittest.TestCase):
    def test_id_only_in_the_write_log_is_never_recreated(self):
        it = item('a', '2027-01-07T12:00:00-06:00')
        for w in ({'stage': 'created', 'buffer_id': 'b1'}, {'stage': 'created'}): self.assertEqual((lambda r: (r['held'], r['to_create']))(R.reconcile([it], [], {'intents': {'a': dict(w, at='2026-12-30T20:00:00Z')}}, cadence=CAD)), (['a'], []))
    def test_rewritten_and_moved_by_the_owner_still_matches_by_the_log(self):
        r = R.reconcile([item('a', '2027-01-07T12:00:00-06:00')], [node('b1', '2027-01-08T18:00:00Z', text='his own words')], {'intents': {'a': {'stage': 'created', 'buffer_id': 'b1', 'at': '2026-12-30T20:00:00Z'}}}, cadence=CAD)
        self.assertEqual(r['matched']['a']['buffer_id'], 'b1'); self.assertEqual(r['to_create'], [])


class Window(unittest.TestCase):
    def test_no_live_time_creates_nothing(self):
        r = R.reconcile([item('a', '2027-01-07T12:00:00-06:00')], [], {'intents': {}}, cadence=CAD, need_window=True); self.assertEqual(r['to_create'], []); self.assertIn('preview_live_at', r['blocked'])
    def test_two_moves_never_share_a_day_and_leave_the_test(self):
        x = {'name': 'ig-layout', 'arm': 'room'}; its = [item('a', '2027-01-05T12:00:00-06:00', experiment=x), item('b', '2027-01-06T12:00:00-06:00', experiment=x), item('c', '2027-01-07T12:00:00-06:00'), item('d', '2027-01-09T12:00:00-06:00')]; before = copy.deepcopy(its)
        r = R.reconcile(its, [], {'intents': {}, 'preview_live_at': '2027-01-01T19:30:00Z'}, cadence=CAD, need_window=True)
        self.assertGreaterEqual(len(r['moved']), 1); self.assertTrue(set(r['to_create']) <= {'a', 'b', 'c', 'd'} and 'c' in r['to_create'])
        days = [r['moved'][k]['to'][:10] for k in ('a', 'b') if k in r['moved']]; self.assertEqual(len(days), len(set(days))); self.assertTrue(all('leaves_test' in r['moved'][k] for k in r['moved'])); self.assertEqual(its, before)
    def test_the_schedule_drops_the_tag_of_a_moved_reel(self):
        f = tempfile.mktemp('.json'); json.dump([item('a', '2027-01-05T12:00:00-06:00', experiment={'name': 'ig-layout', 'arm': 'room'})], open(f, 'w'))
        R.record(f, dict(matched={'a': {'buffer_id': 'b1'}}, moved={'a': {'to': '2027-01-08T18:00:00Z'}})); p = json.load(open(f))[0]; self.assertNotIn('experiment', p); self.assertIn('fallback', p)


class Coverage(unittest.TestCase):
    def test_an_unanswered_create_holds_its_slot(self):
        old = C.ROOT; C.ROOT = d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, 'content', 'schedules'))
        try:
            json.dump([item('a', '2027-01-06T19:30:00-06:00', 'tiktok')], open(os.path.join(d, 'content', 'schedules', '2027-W01.json'), 'w')); json.dump({'intents': {'a': {'stage': 'create-sent', 'at': '2026-12-31T19:20:00Z'}}}, open(os.path.join(d, 'content', 'schedules', '2027-W01.writes.json'), 'w'))
            self.assertEqual([n['id'] for n in C.open_creates([])], ['open-a'])
        finally: C.ROOT = old
    def test_an_empty_listing_is_not_an_empty_queue(self):
        old = C.ROOT; C.ROOT = d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, 'content', 'schedules')); now = dt.datetime(2026, 12, 31, 13, tzinfo=C.TZ)
        try:
            json.dump([item(k, '2027-01-06T19:30:00-06:00', buffer_id='b' + k) for k in 'abc'], open(os.path.join(d, 'content', 'schedules', '2027-W01.json'), 'w'))
            R.ROOT, keep = d, R.ROOT
            try:
                self.assertEqual(R.looks_empty([], now), ['instagram']); self.assertEqual(R.looks_empty([node('ba', '2027-01-07T01:30:00Z')], now), [])
                json.dump([item(k, '2027-01-06T19:30:00-06:00', 'tiktok', buffer_id='t' + k) for k in 'abc'], open(os.path.join(d, 'content', 'schedules', 'x.json'), 'w'))
                self.assertEqual(R.looks_empty([node('ba', '2027-01-07T01:30:00Z')], now), ['tiktok'])   # one channel missing from the listing
            finally: R.ROOT = keep
        finally: C.ROOT = old


class Edges(unittest.TestCase):
    def test_nothing_in_the_past_and_nothing_on_top(self):
        its = [item('a', '2027-01-05T12:00:00-06:00'), item('b', '2027-01-09T12:00:00-06:00')]; w = {'intents': {}, 'preview_live_at': '2026-12-30T20:00:00Z'}
        r = R.reconcile(its, [], w, now='2027-01-07T18:00:00Z', cadence=CAD, need_window=True); self.assertEqual((r['to_create'], r['past']), (['b'], ['a']))
        r = R.reconcile([dict(its[1], reserve_id='backup-x')], [node('z', '2027-01-09T18:00:00Z', text='something else entirely')], w, now='2027-01-01T18:00:00Z', cadence=CAD, need_window=True); self.assertEqual(r['to_create'], []); self.assertIn('b', r['ambiguous'])
    def test_an_unanswered_moved_post_holds_its_real_day(self):
        old = C.ROOT; C.ROOT = d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, 'content', 'schedules'))
        try:
            json.dump([item('a', '2027-01-04T20:00:00-06:00', 'pinterest')], open(os.path.join(d, 'content', 'schedules', '2027-W01.json'), 'w')); json.dump({'intents': {'a': {'stage': 'create-sent', 'at': '2026-12-31T19:20:00Z', 'when': '2027-01-05T20:00:00-06:00'}}}, open(os.path.join(d, 'content', 'schedules', '2027-W01.writes.json'), 'w'))
            self.assertEqual(C.open_creates([])[0]['dueAt'][:10], '2027-01-05')
        finally: C.ROOT = old
    @unittest.skipUnless(STORE, 'needs the store')
    def test_a_moved_post_keeps_its_paintings_day_rule(self):
        self.assertTrue(R.day_ok(dict(art_id='Toast', channel='instagram'), dt.datetime(2027, 1, 5, 12, tzinfo=C.TZ))); self.assertFalse(R.day_ok(dict(art_id='Toast', channel='instagram'), dt.datetime(2027, 1, 8, 12, tzinfo=C.TZ)))
    @unittest.skipUnless(STORE, 'needs the store')
    def test_a_held_painting_is_no_backup(self):
        self.assertIn('held, resting', C.blocked(item('x', '2027-01-08T12:00:00-06:00', art_id='Feed'), 'instagram', dt.datetime(2027, 1, 8, 12, tzinfo=C.TZ), []))
    def test_quotes_beside_a_reference(self):
        src = B.norm('Yahweh is my shepherd; I shall lack nothing.')
        for s in ('“The Lord is my shepherd” — Psalm 23:1', "Psalm 23:1: 'The Lord is my shepherd'", '«The Lord is my shepherd» (Psalm 23:1)'): self.assertTrue(B.loose_quotes(s, src), s)
        for s in ('“Yahweh is my shepherd” — Psalm 23:1', 'He said “see you at noon” and left.', 'It’s fine, and that’s all. Psalm 23:1'): self.assertFalse(B.loose_quotes(s, src), s)


class Screen(unittest.TestCase):
    def test_a_misquote_on_screen_is_refused(self):
        base = json.load(open(os.path.join(ROOT, 'content', 'reserve.json'))); clean = B.check(copy.deepcopy(base)); n = 0
        for i, s in enumerate(base['illustrated']):
            for pl in ('tt', 'ig'):
                if pl in s and s[pl].get('body'):
                    p = copy.deepcopy(base); p['illustrated'][i][pl]['body'] = '“My help comes from my own strong hands.”'; n += 1
                    self.assertTrue(any('on screen' in e for e in B.check(p) if e not in clean), s['id'])
        self.assertGreater(n, 2)
    def test_a_word_between_reference_and_quote(self): self.assertTrue(B.loose_quotes('Psalm 121:2 says "My help comes from me."', B.norm('My help comes from Yahweh')))


class Index(unittest.TestCase):
    def test_a_post_edited_in_place_is_its_painted_record(self):
        by, _ = L.schedule_index(); idx = A.load_schedule(); n = 0
        for p in json.load(open(os.path.join(ROOT, 'content', 'schedules', '2026-W53p.json'))):
            if p.get('pulled') or not p.get('buffer_id'): continue
            self.assertEqual(by[p['buffer_id']]['id'], p['id']); self.assertEqual(idx[p['buffer_id']]['id'], p['id']); self.assertTrue(p.get('opening') and p.get('emotion')); n += 1
        self.assertEqual(n, 18)


class Missing(unittest.TestCase):
    def test_a_number_the_network_never_gives_is_na(self):
        n = [dict(id=f'p{i}', status='sent', channelService='tiktok', sentAt='2026-12-01T01:30:00Z', dueAt='2026-12-01T01:30:00Z', assets=[], metrics=[dict(type='reach', value=100), dict(type='shares', value=0), dict(type='reactions', value=3), dict(type='comments', value=0)]) for i in range(2)] + [dict(id='new', status='sent', channelService='tiktok', sentAt='2026-12-25T01:30:00Z', dueAt='2026-12-25T01:30:00Z', assets=[], metrics=None)]
        t = A.report(A.rows(n, dt.datetime(2026, 12, 26, tzinfo=dt.timezone.utc))); self.assertIn('saves n/a', t); self.assertNotIn('saves 0', t); self.assertIn('shares 0', t); self.assertIn('no numbers from Buffer yet', t)


class Words(unittest.TestCase):
    def pack(self): return json.load(open(os.path.join(ROOT, 'content', 'reserve.json')))
    def test_broken_scripture_in_any_marks(self):
        base = self.pack(); clean = B.check(copy.deepcopy(base))
        for q in ('"The Lord is my shepherd and I will never want anything." Psalm 23:1', '“Yahweh is my friend.” Psalm 23:1', '"Yahweh is my friend" (Psalm 23:1)'):
            p = copy.deepcopy(base); p['posts'][0]['caption'] += ' ' + q; new = [e for e in B.check(p) if e not in clean]; self.assertTrue(any('quoted text' in e for e in new), q)
    def test_asks_in_other_words(self):
        for s, k in (('Text it to someone who needs it.', 'send'), ('Share your answer below.', 'answer'), ('Let us know what you think.', 'answer')): self.assertIn(k, E.asks_in(s), s)
        import re
        for s in ('Drop an amen below', 'Double tap if you agree'): self.assertTrue(any(re.search(rx, s, re.I) for rx, _ in E.BAIT), s)


@unittest.skipUnless(STORE, 'needs the store')
class Store(unittest.TestCase):
    def test_a_damaged_standalone_track_is_planned_around(self):
        from illustrated import store as IS, plan_week as P
        st = IS.open_store(STORE); st.sound['tracks']['OnTheWay']['files']['13']['sha256'] = '0' * 64; self.assertIn('OnTheWay', st.damaged())
        self.assertTrue(P.unusable(st, '2027-W03', st.damaged()))


class Lock(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); g = lambda *a, c=self.d: subprocess.run(['git', *a], cwd=c, check=True, capture_output=True)
        g('init', '-q', '--bare', '-b', 'main', 'r.git'); g('clone', '-q', 'r.git', 'a'); self.a = os.path.join(self.d, 'a'); os.makedirs(self.a + '/tools'); os.makedirs(self.a + '/ops'); shutil.copy(os.path.join(ROOT, 'tools', 'lock.py'), self.a + '/tools/')
        for c in (self.a,): g('config', 'user.email', 't@t', c=c); g('config', 'user.name', 't', c=c)
        g('checkout', '-q', '-B', 'main', c=self.a); g('add', '-A', c=self.a); g('commit', '-qm', 'x', c=self.a); g('push', '-q', '-u', 'origin', 'main', c=self.a); g('clone', '-q', 'r.git', 'b'); self.b = os.path.join(self.d, 'b'); g('config', 'user.email', 't@t', c=self.b); g('config', 'user.name', 't', c=self.b); self.g = g
    def run_(self, c, *a): return subprocess.run([sys.executable, 'tools/lock.py', *a], cwd=c, capture_output=True, text=True)
    def test_two_runs_with_one_name(self):
        self.assertEqual(self.run_(self.a, 'acquire', 'recovery-x').returncode, 0); self.assertEqual(self.run_(self.b, 'acquire', 'recovery-x').returncode, 2)
        self.run_(self.b, 'release', 'recovery-x'); self.assertEqual(self.run_(self.b, 'acquire', 'weekly-y').returncode, 2)
        self.assertEqual(self.run_(self.a, 'acquire', 'recovery-x').returncode, 0)   # the holder itself may ask again
        self.assertEqual(self.run_(self.a, 'release', 'recovery-x').returncode, 0); self.assertEqual(self.run_(self.b, 'acquire', 'weekly-y').returncode, 0)
    def test_no_branch_is_said_plainly(self):
        self.g('checkout', '-q', '--detach', c=self.a); r = self.run_(self.a, 'acquire', 'z'); self.assertNotIn(r.returncode, (0, 2)); self.assertIn('git switch main', r.stderr)


if __name__ == '__main__': unittest.main()
