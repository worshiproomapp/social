"""Failure-scenario tests for duplicate-safe scheduling, coverage and the run lock. No network, no Buffer writes.

    python3 tests/test_safety.py
"""
import copy, datetime as dt, json, os, shutil, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import reconcile as RC
import coverage as CV

M = 'https://worshiproomapp.github.io/social/media/2099-W01/'


def item(i, ch='tiktok', when='2099-01-05T19:30:00-06:00', **kw):
    return dict(id=f'2099-W01-{ch[:2]}-{i:02d}', channel=ch, when=when, url=f'{M}v-{i}-{ch[:2]}.mp4', caption=f'Caption number {i} about prayer', art_id='Lamp', ai_generated=True, **kw)


def node(nid, it, url=None, text=None, created='2099-01-01T00:00:00Z', status='scheduled', due=None):
    return dict(id=nid, channelService=it['channel'], status=status, dueAt=due or it['when'], createdAt=created,
                text=text if text is not None else it['caption'], assets=[{'source': url or it['url']}])


class Reconcile(unittest.TestCase):
    def test_fresh_pack_creates_everything(self):
        items = [item(1), item(2)]
        r = RC.reconcile(items, [])
        self.assertEqual(r['to_create'], [i['id'] for i in items]); self.assertFalse(r['matched'])

    def test_interrupted_run_resumes_without_repeating(self):
        items = [item(1), item(2), item(3)]
        nodes = [node('b1', items[0])]                 # run died after the first create, before recording anything
        r = RC.reconcile(items, nodes)
        self.assertEqual(r['matched'][items[0]['id']]['buffer_id'], 'b1')
        self.assertEqual(r['to_create'], [items[1]['id'], items[2]['id']])

    def test_lost_answer_is_found_not_repeated(self):
        it = item(1)                                    # create_post timed out, but Buffer did create it
        r = RC.reconcile([it], [node('b9', it)])
        self.assertEqual(r['to_create'], []); self.assertEqual(r['matched'][it['id']]['how'], 'asset')

    def test_duplicates_are_flagged_and_oldest_kept(self):
        it = item(1)
        r = RC.reconcile([it], [node('new', it, created='2099-01-02T00:00:00Z'), node('old', it, created='2099-01-01T00:00:00Z')])
        self.assertEqual(r['matched'][it['id']]['buffer_id'], 'old'); self.assertEqual(r['duplicates'][it['id']], ['new'])

    def test_recorded_id_wins_over_age(self):
        it = item(1, buffer_id='mine')
        r = RC.reconcile([it], [node('other', it, created='2098-01-01T00:00:00Z'), node('mine', it)])
        self.assertEqual(r['matched'][it['id']]['buffer_id'], 'mine'); self.assertEqual(r['duplicates'][it['id']], ['other'])

    def test_pulled_or_missing_post_is_never_recreated(self):
        it = item(1, buffer_id='gone')                  # owner deleted it ("pull #N"), or it vanished
        r = RC.reconcile([it], [])
        self.assertEqual(r['held'], [it['id']]); self.assertEqual(r['to_create'], [])
        it2 = item(2, pulled=True)
        self.assertEqual(RC.reconcile([it2], [])['to_create'], [])

    def test_time_collision_alone_is_not_a_match(self):
        it = item(1)
        stranger = node('x', it, url=f'{M}something-else.mp4', text='A different post entirely')
        r = RC.reconcile([it], [stranger])
        self.assertEqual(r['to_create'], [it['id']])

    def test_rehosted_media_matches_on_time_and_caption(self):
        it = item(1)
        r = RC.reconcile([it], [node('b1', it, url='https://buffer-media.example/abc.mp4', status='sent')])
        self.assertEqual(r['matched'][it['id']]['how'], 'time+caption')

    def test_other_channel_same_file_is_not_a_match(self):
        tt, ig = item(1, 'tiktok'), dict(item(1, 'instagram'), url=item(1, 'tiktok')['url'])
        r = RC.reconcile([ig], [node('t', tt)])
        self.assertEqual(r['to_create'], [ig['id']])

    def test_stale_manifest_gets_ids_from_committed_schedule(self):
        d = tempfile.mkdtemp()
        it = item(1)
        build = os.path.join(d, 'build.json'); json.dump([it], open(build, 'w'))
        committed = os.path.join(d, 'committed.json'); json.dump([dict(it, buffer_id='gone')], open(committed, 'w'))
        empty = os.path.join(d, 'buffer.json'); json.dump([], open(empty, 'w'))
        p = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'reconcile.py'), build, empty, '--record', committed, '--now', '2098-12-20T00:00:00Z'], capture_output=True, text=True)
        self.assertEqual(json.loads(p.stdout)['held'], [it['id']])   # not recreated: the committed copy knew it had an id
        shutil.rmtree(d)

    def test_real_buffer_state_w50_is_fully_matched(self):
        dump = os.path.join(ROOT, 'tests', 'fixtures', 'buffer-2026-12-07.json')
        items = json.load(open(os.path.join(ROOT, 'content', 'schedules', '2026-W50.json')))
        r = RC.reconcile(items, RC.nodes_from(dump))
        self.assertEqual(len(r['matched']), 3); self.assertEqual(r['to_create'], []); self.assertEqual(r['duplicates'], {})


class Coverage(unittest.TestCase):
    def setUp(self):
        self.dump = RC.nodes_from(os.path.join(ROOT, 'tests', 'fixtures', 'buffer-2026-12-07.json'))

    def test_transition_week_is_not_a_gap(self):
        res = CV.analyze(self.dump, dt.datetime.fromisoformat('2026-12-07T21:30:00-06:00'))
        w50 = [w for w in res['weeks'] if w['week'] == '2026-W50']
        self.assertTrue(all(w['short_by'] == 0 for w in w50))

    def test_unfilled_week_is_short_against_its_own_target(self):
        res = CV.analyze(self.dump, dt.datetime.fromisoformat('2026-12-10T09:00:00-06:00'))
        w51 = {w['channel']: w for w in res['weeks'] if w['week'] == '2026-W51'}
        self.assertEqual((w51['instagram']['target'], w51['tiktok']['target'], w51['pinterest']['target']), (4, 5, 5))
        self.assertEqual(w51['instagram']['short_by'], 4 - w51['instagram']['have'])

    def test_plan_respects_veto_window_queue_cap_and_shortfall(self):
        res = CV.analyze(self.dump, dt.datetime.fromisoformat('2026-12-10T09:00:00-06:00'), plan=True)
        vis = dt.datetime.fromisoformat(json.load(open(os.path.join(ROOT, 'ops', 'reserve-state.json')))['visible_since'])
        for p in res['plan']:
            self.assertGreaterEqual(dt.datetime.fromisoformat(p['when']), vis + dt.timedelta(days=5))
            self.assertGreaterEqual(dt.datetime.fromisoformat(p['when']), dt.datetime.fromisoformat('2026-12-11T09:00:00-06:00'))
        for ch in ('tiktok', 'instagram', 'pinterest'):
            short = sum(w['short_by'] for w in res['weeks'] if w['channel'] == ch)
            self.assertLessEqual(sum(p['channel'] == ch for p in res['plan']), short)
            self.assertLessEqual(res['queued'][ch], 10)
        days = [(p['channel'], p['when'][:10]) for p in res['plan']]
        self.assertEqual(len(days), len(set(days)))   # never two reserve posts on one channel on one day


class Lock(unittest.TestCase):
    def test_two_runs_cannot_both_hold_the_lock(self):
        d = tempfile.mkdtemp()
        remote = os.path.join(d, 'remote.git')
        subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', remote], check=True)
        clones = []
        for name in ('a', 'b'):
            c = os.path.join(d, name)
            subprocess.run(['git', 'clone', '-q', remote, c], check=True, capture_output=True)
            for k, v in (('user.email', 't@example.com'), ('user.name', 't')): subprocess.run(['git', '-C', c, 'config', k, v], check=True)
            os.makedirs(os.path.join(c, 'tools')); shutil.copy(os.path.join(ROOT, 'tools', 'lock.py'), os.path.join(c, 'tools'))
            clones.append(c)
        a = clones[0]
        open(os.path.join(a, 'README'), 'w').write('x')
        subprocess.run(['git', '-C', a, 'add', 'README'], check=True); subprocess.run(['git', '-C', a, 'commit', '-qm', 'init'], check=True)
        subprocess.run(['git', '-C', a, 'push', '-q', 'origin', 'main'], check=True, capture_output=True)
        subprocess.run(['git', '-C', clones[1], 'pull', '-q', 'origin', 'main'], check=True, capture_output=True)
        subprocess.run(['git', '-C', clones[1], 'branch', '-q', '--set-upstream-to=origin/main', 'main'], check=True, capture_output=True)
        lk = lambda c, *a: subprocess.run([sys.executable, os.path.join(c, 'tools', 'lock.py'), *a], capture_output=True, text=True).returncode
        self.assertEqual(lk(a, 'acquire', 'weekly'), 0)
        self.assertEqual(lk(clones[1], 'acquire', 'recovery'), 2)       # fresh lock held elsewhere
        self.assertEqual(lk(a, 'release', 'weekly'), 0)
        self.assertEqual(lk(clones[1], 'acquire', 'recovery'), 0)       # free again
        shutil.rmtree(d)


if __name__ == '__main__':
    unittest.main(verbosity=2)
