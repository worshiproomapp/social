"""Illustrated (illustrated-1) as an opt-in, OFF-by-default family: the switch, the private store and its hash check, per-
painting approval, the experiment gate, copy and Scripture checks, spacing, future networks, the draft path's output guard,
and duplicate-safe scheduling with illustrated items. A synthetic fixture store; no real paintings, no network, no Buffer.

    python3 tests/test_illustrated.py
"""
import copy, hashlib, json, os, shutil, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.environ['BUILD_NOW'] = '2027-01-06T19:45:00+00:00'   # a Wednesday build, 13:45 CT
import build as B
import reconcile as RC
from illustrated import store as IS, checks as IC, select as SEL, draft as DR

GUIDE = 'what-to-pray-when-you-cant-sleep'
CREDIT = 'Dawn chorus by the National Park Service / Jennifer Jerrett, Yellowstone National Park.'


def make_store(tmp, approved=('Lamp',)):
    os.makedirs(os.path.join(tmp, 'masters')); os.makedirs(os.path.join(tmp, 'audio'))
    os.makedirs(os.path.join(tmp, 'catalog')); os.makedirs(os.path.join(tmp, 'register'))
    scenes = [dict(id='Lamp', layout='landscape', alt='A lamp by a window.', motion={'style': 'lamp', 'focus': [100, 100, 40, 40]},
                   track='Piano', credit=None, occasion=None, guide=GUIDE, family='Lamp', care=False),
              dict(id='Dawn', layout='portrait', alt='A path at dawn.', motion={'style': 'sun', 'focus': [180, 130, 100, 70]},
                   track='Harp and dawn chorus', credit=CREDIT, occasion=None, guide='prayer-for-guidance', family='Dawn', care=False),
              dict(id='Crib', layout='landscape', alt='A nursery.', motion={'style': 'lamp', 'focus': [100, 100, 40, 40]},
                   track='Music box', credit=None, occasion=None, guide='bible-verses-about-hope', family='Crib', care=True),
              dict(id='Star', layout='landscape', alt='A nativity.', motion={'style': 'stars', 'focus': [100, 100, 40, 40]},
                   track='Bells', credit=None, occasion='Christmas', guide='bible-verses-about-hope', family='Star', care=False, window=['2027-12-01', '2027-12-26'])]
    reg = []
    for s in scenes:
        a, m = s['id'].encode() * 50, (s['id'] + '-audio').encode() * 50
        open(os.path.join(tmp, 'masters', s['id'] + '.png'), 'wb').write(a)
        open(os.path.join(tmp, 'audio', s['id'] + '.flac'), 'wb').write(m)
        reg.append(dict(id=s['id'], sha256=hashlib.sha256(a).hexdigest(), soundtrack={'sha256': hashlib.sha256(m).hexdigest()},
                        review={'claude': 'pass' if s['id'] in approved else 'pending', 'owner': 'approved' if s['id'] in approved else 'pending'}))
    json.dump(scenes, open(os.path.join(tmp, 'catalog', 'scenes.json'), 'w'))
    json.dump(reg, open(os.path.join(tmp, 'register', 'provenance.json'), 'w'))
    return IS.open_store(tmp)


def spec(**kw):
    cap = ('What to pray when you can’t sleep:\n\nLord, hold me steady tonight.\n\nA prayer for the night, from Worship Room: '
           f'worshiproom.com/guides/{GUIDE}\n\n#prayer #sleep')
    s = dict(id='il-test', art_id='Lamp', track='Lamp', guide=GUIDE, purpose='save',
             tt=dict(label='Tonight', hook='Can’t sleep tonight?', body='Lord, hold me steady tonight.', body_kind='prayer',
                     verse=dict(text='In peace I will both lay myself down and sleep, for you alone, Yahweh, make me live in safety.', ref='Psalm 4:8')),
             ig=dict(label='Tonight', hook='Rest is allowed tonight.', body='Lord, you already know tomorrow.', body_kind='prayer', close='Sleep now.'),
             pin=dict(label='A prayer', title='A prayer for when you can’t sleep', body='Lord, hold me steady tonight.', body_kind='prayer'),
             posts=dict(tt=dict(caption=cap, alt='A lamp by a window. Words: Can’t sleep tonight? Worship Room.'),
                        ig=dict(caption='Rest is allowed tonight. A short prayer, from Worship Room: ' f'worshiproom.com/guides/{GUIDE} #prayer',
                                alt='A lamp by a window, framed. Words: Rest is allowed tonight. Worship Room.'),
                        pin=dict(caption='A short prayer for nights when sleep will not come.', alt='A lamp by a window. A prayer. Worship Room.',
                                 title='A prayer for when you can’t sleep', board='Prayers')))
    s.update(kw); return s


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.st = make_store(os.path.join(self.tmp, 'store'))
        self._cfg = IS.config; self._env = os.environ.pop('WR_ART_STORE', None)

    def tearDown(self):
        IS.config = self._cfg; shutil.rmtree(self.tmp)
        os.environ.pop('WR_ART_STORE', None)
        if self._env: os.environ['WR_ART_STORE'] = self._env

    def turn_on(self):
        IS.config = lambda: {'enabled': True, 'store_env': 'WR_ART_STORE'}
        os.environ['WR_ART_STORE'] = os.path.join(self.tmp, 'store')

    def pack(self, s, exp=('illus-test', 'painted'), when='2027-01-19T19:30:00-06:00'):
        post = dict(id='2027-W03-tt-01', channel='tiktok', when=when, media=s['id'], purpose='save',
                    link=f'https://worshiproom.com/guides/{GUIDE}', caption=s['posts']['tt']['caption'], alt=s['posts']['tt']['alt'])
        if exp: post['experiment'] = {'name': exp[0], 'arm': exp[1]}
        return dict(pack='2027-W03', template=4, videos=[], images=[], posts=[post], illustrated=[s])

    RUNNING = {'illus-test': {'name': 'illus-test', 'illustrated_arms': ['painted']}}


class Switch(Base):
    def test_shipped_config_is_off(self):
        self.assertFalse(json.load(open(os.path.join(ROOT, 'content', 'illustrated.json')))['enabled'])
        self.assertFalse(IS.enabled())

    def test_pack_without_illustrated_is_untouched(self):
        self.assertEqual(B.illustrated_errors(dict(posts=[], videos=[], images=[]), self.RUNNING), [])

    def test_off_refuses_illustrated_specs(self):
        e = B.illustrated_errors(self.pack(spec()), self.RUNNING)
        self.assertTrue(e and 'not active' in e[0], e)

    def test_on_without_a_store_is_refused(self):
        IS.config = lambda: {'enabled': True, 'store_env': 'WR_ART_STORE'}
        e = B.illustrated_errors(self.pack(spec()), self.RUNNING)
        self.assertTrue(e and 'not active' in e[0], e)

    def test_tampered_store_is_refused(self):
        self.turn_on(); open(os.path.join(self.tmp, 'store', 'masters', 'Lamp.png'), 'ab').write(b'x')
        e = B.illustrated_errors(self.pack(spec()), self.RUNNING)
        self.assertTrue(e and 'hash' in e[0], e)

    def test_unapproved_painting_is_refused(self):
        self.turn_on()
        e = B.illustrated_errors(self.pack(spec(art_id='Dawn', track='Lamp')), self.RUNNING)
        self.assertTrue(any('not approved' in x for x in e), e)

    def test_outside_an_experiment_arm_is_refused(self):
        self.turn_on()
        e = B.illustrated_errors(self.pack(spec(), exp=None), self.RUNNING)
        self.assertTrue(any("illustrated arm" in x for x in e), e)
        e = B.illustrated_errors(self.pack(spec()), {})
        self.assertTrue(any("illustrated arm" in x for x in e), e)

    def test_on_approved_in_arm_passes(self):
        self.turn_on()
        self.assertEqual(B.illustrated_errors(self.pack(spec()), self.RUNNING), [])

    def test_post_copy_must_equal_checked_spec(self):
        self.turn_on(); p = self.pack(spec()); p['posts'][0]['caption'] += ' edited'
        self.assertTrue(any('caption must equal' in x for x in B.illustrated_errors(p, self.RUNNING)))


class Copy(Base):
    def e(self, s, **kw): return IC.spec_errors(self.st, s, draft=True, **kw)

    def test_clean_spec(self): self.assertEqual(self.e(spec()), [])

    def test_wrong_scripture_wording(self):
        s = spec(); s['tt']['verse']['text'] = 'In peace I will lie down and sleep.'
        self.assertTrue(self.e(s))

    def test_excerpt_must_be_contiguous(self):
        s = spec(); s['tt']['verse'] = dict(text='In peace I will both lay myself down and sleep.', ref='Psalm 4:8', excerpt=True)
        self.assertEqual(self.e(s), [])
        s['tt']['verse']['text'] = 'In peace I will sleep.'
        self.assertTrue(self.e(s))

    def test_body_must_say_what_it_is(self):
        s = spec(); s['tt'].pop('body_kind'); self.assertTrue(any('body_kind' in x for x in self.e(s)))

    def test_instruction_must_come_from_the_guide(self):
        s = spec(); s['tt'].update(body='Drink warm milk and count backward from one thousand.', body_kind='instruction')
        self.assertTrue(any('not in the linked guide' in x for x in self.e(s)))

    def test_instagram_needs_its_own_opening(self):
        s = spec(); s['ig']['hook'] = s['tt']['hook']
        self.assertTrue(any('own opening' in x for x in self.e(s)))

    def test_too_many_words_for_13_seconds(self):
        s = spec(); s['tt']['body'] = 'Lord, ' + 'hold me steady tonight, ' * 8
        self.assertTrue(any('words on screen' in x for x in self.e(s)))

    def test_soundtrack_credit_travels_with_the_track(self):
        s = spec(track='Dawn')  # Lamp painting with the dawn-chorus mix: the credit must appear
        self.assertTrue(any('credit' in x for x in self.e(s)))
        for p in ('tt', 'ig'): s['posts'][p]['caption'] += '\n\n' + CREDIT
        self.assertEqual(self.e(s), [])

    def test_brand_rules_apply(self):
        s = spec(); s['posts']['tt']['caption'] += ' Free app!'
        self.assertTrue(any('breaks rule' in x for x in self.e(s)))

    def test_care_painting_needs_care_review(self):
        s = spec(art_id='Crib', track='Lamp')
        self.assertTrue(any('care painting' in x for x in self.e(s)))
        s['care_reviewed'] = True; self.assertEqual(self.e(s), [])

    def test_unclearned_source_flag_holds(self):
        s = spec(source_flags=['Check episode order and any future promise.'])
        self.assertTrue(any('flag not cleared' in x for x in self.e(s)))

    def test_repeat_copy_against_history(self):
        s = spec(); h = [dict(spec='old', place='tt', hook=s['tt']['hook'], body='x', caption='y', when='2026-12-01')]
        self.assertTrue(self.e(s, history=h))

    def test_passage_within_six_weeks(self):
        s = spec(); h = [dict(spec='old', place='pin', passage='Psalm 4:8', when='2027-01-01')]
        self.assertTrue(any('within 6 weeks' in x for x in self.e(s, history=h, when='2027-01-19T19:30:00-06:00')))
        self.assertEqual(self.e(s, history=h, when='2027-03-01T19:30:00-06:00'), [])


class Spacing(Base):
    def test_same_painting_across_channels_within_5_days(self):
        errs = []; IC.check_when(errs, 't', spec(), '2027-01-19', [dict(channel='instagram', when='2027-01-17', art_id='Lamp')], 'tiktok')
        self.assertTrue(errs)

    def test_same_painting_same_channel_within_35_days(self):
        errs = []; IC.check_when(errs, 't', spec(), '2027-01-19', [dict(channel='tiktok', when='2027-01-01', art_id='Lamp')], 'tiktok')
        self.assertTrue(errs)
        errs = []; IC.check_when(errs, 't', spec(), '2027-01-19', [dict(channel='instagram', when='2027-01-01', art_id='Lamp')], 'tiktok')
        self.assertEqual(errs, [])

    def test_pick_respects_rules_and_fails_closed(self):
        allowed = {'Lamp', 'Dawn', 'Crib', 'Star'}
        self.assertIsNone(SEL.pick(self.st, 'tiktok', '2027-01-19T19:30:00-06:00', None, allowed))
        self.assertIsNone(SEL.pick(self.st, 'tiktok', 'not a time', [], allowed))
        got = {SEL.pick(self.st, 'tiktok', f'2027-01-{d:02d}T19:30:00-06:00', [], allowed)['art_id'] for d in range(10, 30)}
        self.assertNotIn('Crib', got); self.assertNotIn('Star', got)          # care off, outside the occasion window
        self.assertIn('Star', {SEL.pick(self.st, 'tiktok', '2027-12-10T19:30:00-06:00', [], {'Star'})['art_id']})
        h = [dict(channel='tiktok', when='2027-01-10T19:30:00-06:00', art_id='Lamp', guide=GUIDE, family='Lamp')]
        self.assertEqual(SEL.pick(self.st, 'tiktok', '2027-01-20T19:30:00-06:00', h, {'Lamp', 'Dawn'})['art_id'], 'Dawn')
        self.assertIsNone(SEL.pick(self.st, 'tiktok', '2027-01-20T19:30:00-06:00', h, {'Lamp'}))

    def test_future_networks_are_disabled(self):
        nets = json.load(open(os.path.join(ROOT, 'content', 'networks.json')))['networks']
        self.assertTrue(nets and not any(n['enabled'] for n in nets.values()))
        for ch in nets: self.assertIsNone(SEL.pick(self.st, ch, '2027-01-19T19:30:00-06:00', [], {'Lamp'}))


class DraftPath(Base):
    def test_draft_output_may_not_land_in_the_repo(self):
        for bad in ('media/x', 'previews/x', 'content/x', 'tools/x'):
            with self.assertRaises(SystemExit): DR.guard_out(os.path.join(ROOT, bad))
        DR.guard_out(os.path.join(self.tmp, 'out'))  # outside: fine


class Scheduling(unittest.TestCase):
    """Illustrated items go through the same duplicate-safe loop: identity by asset basename or recorded id."""
    M = 'https://worshiproomapp.github.io/social/media/2027-W03/'

    def item(self, i, **kw):
        return dict(id=f'2027-W03-tt-{i:02d}', channel='tiktok', when=f'2027-01-{18 + i}T19:30:00-06:00', url=f'{self.M}il-{i}-tt.mp4',
                    caption=f'Illustrated test caption number {i}, a short prayer for tonight.', format='illustrated',
                    creative_version='illustrated-1', ai_generated=True, **kw)

    def node(self, nid, it, **kw):
        n = dict(id=nid, channelService='tiktok', status='scheduled', dueAt=it['when'], createdAt='2027-01-07T00:00:00Z',
                 text=it['caption'], assets=[{'source': it['url']}]); n.update(kw); return n

    def test_existing_is_matched_and_not_recreated(self):
        a, b = self.item(1), self.item(2)
        r = RC.reconcile([a, b], [self.node('n1', a)])
        self.assertIn(a['id'], r['matched']); self.assertEqual(r['to_create'], [b['id']])

    def test_duplicate_by_asset_is_flagged(self):
        a = self.item(1)
        r = RC.reconcile([a], [self.node('n1', a), self.node('n2', a, createdAt='2027-01-07T00:05:00Z')])
        self.assertTrue(r['duplicates']); self.assertEqual(r['to_create'], [])

    def test_pulled_post_is_held_not_recreated(self):
        a = self.item(1, buffer_id='gone')
        r = RC.reconcile([a], [])
        self.assertEqual(r['to_create'], []); self.assertIn(a['id'], r['held'])

    def test_rollback_is_a_pull(self):
        # rollback = mark the illustrated items pulled in the schedule; nothing is created, and a matched post stays put
        a = self.item(1); a['pulled'] = True
        r = RC.reconcile([a], [])
        self.assertEqual(r['to_create'], [])


if __name__ == '__main__':
    unittest.main(verbosity=1)
