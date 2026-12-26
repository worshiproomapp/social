"""Illustrated (illustrated-1) as an opt-in, OFF-by-default family: the switch, the private store and its hash check, per-
painting approval, the experiment gate, copy and Scripture checks, spacing, future networks, the draft path's output guard,
and duplicate-safe scheduling with illustrated items. A synthetic fixture store; no real paintings, no network, no Buffer.

    python3 tests/test_illustrated.py
"""
import copy, datetime as dt, hashlib, json, os, shutil, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.environ['BUILD_NOW'] = '2027-01-06T19:45:00+00:00'   # a Wednesday build, 13:45 CT
import build as B
import reconcile as RC
from illustrated import store as IS, checks as IC, select as SEL, draft as DR, eligibility as IE, timeline as IT

GUIDE = 'what-to-pray-when-you-cant-sleep'
CREDIT = 'Dawn chorus by the National Park Service / Jennifer Jerrett, Yellowstone National Park.'


def make_store(tmp, approved=('Lamp', 'Dawn', 'Crib', 'Star', 'Toast', 'Kite', 'Bell', 'Baby')):
    for d in ('masters', 'audio', 'catalog', 'register'): os.makedirs(os.path.join(tmp, d))
    S = lambda i, **kw: dict(dict(id=i, layout='landscape', alt=f'A painting called {i}.', motion={'style': 'lamp', 'focus': [100, 100, 40, 40]},
                                  track=i, credit=None, occasion=None, guide=GUIDE, family=f'f-{i}', care=False), **kw)
    scenes = [S('Lamp'), S('Dawn', layout='portrait', credit=CREDIT, guide='prayer-for-guidance'),
              S('Crib', care=True, guide='bible-verses-about-hope'), S('Star', occasion='Christmas Eve', guide='bible-verses-about-hope'),
              S('Toast', occasion='Tuesday', guide='how-to-start-a-prayer-journal'), S('Kite', occasion='Summer for Pin', guide='bible-verses-about-hope'),
              S('Bell', family='f-Lamp', guide='bible-verses-about-peace'),
              S('Baby', guide='bible-verses-about-strength'), S('Held', guide='bible-verses-about-peace'), S('Fresh', guide='bible-verses-about-peace')]
    rot = {'Crib': {'mode': 'care'}, 'Star': {'mode': 'auto', 'season': {'rule': 'fixed', 'from': '12-18', 'to': '12-26'}},
           'Toast': {'mode': 'auto', 'weekdays': ['Tue']},
           'Kite': {'mode': 'auto', 'season': {'rule': 'fixed', 'from': '06-01', 'to': '08-31'},
                    'season_by_channel': {'pinterest': {'rule': 'fixed', 'from': '05-01', 'to': '08-15'}}},
           'Baby': {'mode': 'manual', 'care': True}}
    reg = []
    for s in scenes:
        a, m = s['id'].encode() * 50, (s['id'] + '-audio').encode() * 50
        open(os.path.join(tmp, 'masters', s['id'] + '.png'), 'wb').write(a)
        open(os.path.join(tmp, 'audio', s['id'] + '.flac'), 'wb').write(m)
        reg.append(dict(id=s['id'], sha256=hashlib.sha256(a).hexdigest(), soundtrack={'sha256': hashlib.sha256(m).hexdigest()},
                        rotation=rot.get(s['id'], {'mode': 'auto'}),
                        review={'claude': 'hold' if s['id'] == 'Held' else 'pass', 'owner': 'approved' if s['id'] in approved else 'pending'}))
    json.dump(scenes, open(os.path.join(tmp, 'catalog', 'scenes.json'), 'w'))
    json.dump(reg, open(os.path.join(tmp, 'register', 'provenance.json'), 'w'))
    return IS.open_store(tmp)


def spec(**kw):
    cap = ('What to pray when you can’t sleep:\n\nLord, hold me steady tonight.\n\nA prayer for the night, from Worship Room: '
           f'worshiproom.com/guides/{GUIDE}\n\n#prayer #sleep')
    s = dict(id='il-test', art_id='Lamp', track='Lamp', guide=GUIDE, purpose='save',
             tt=dict(layout='daily', label='Tonight', hook='Can’t sleep tonight?', body='Lord, hold me steady tonight.', body_kind='prayer',
                     verse=dict(text='In peace I will both lay myself down and sleep, for you alone, Yahweh, make me live in safety.', ref='Psalm 4:8')),
             ig=dict(layout='room', label='Tonight', hook='Rest is allowed tonight.', body='Lord, you already know tomorrow.', body_kind='prayer', close='Sleep now.'),
             pin=dict(layout='pin', label='A prayer', title='A prayer for when you can’t sleep', body='Lord, hold me steady tonight.', body_kind='prayer'),
             posts=dict(tt=dict(caption=cap, alt='A lamp by a window. Words: Can’t sleep tonight? Worship Room.'),
                        ig=dict(caption='Rest is allowed tonight. A short prayer, from Worship Room: ' f'worshiproom.com/guides/{GUIDE} #prayer',
                                alt='A lamp by a window, framed. Words: Rest is allowed tonight. Worship Room.'),
                        pin=dict(caption='A short prayer for nights when sleep will not come. Illustration made with AI.', alt='A lamp by a window. A prayer. Worship Room.',
                                 title='A prayer for when you can’t sleep', board='Prayers')))
    s.update(kw); return s


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.st = make_store(os.path.join(self.tmp, 'store'))
        from illustrated import layouts as IL   # the fixture store has no real pictures or fonts
        self._still, IL.still = IL.still, lambda *a: (None, None, dict(layout='room', id='fixture'))
        self._cfg = IS.config; self._env = os.environ.pop('WR_ART_STORE', None)

    def tearDown(self):
        from illustrated import layouts as IL
        IL.still = self._still; IS.config = self._cfg; shutil.rmtree(self.tmp)
        os.environ.pop('WR_ART_STORE', None)
        if self._env: os.environ['WR_ART_STORE'] = self._env

    def turn_on(self):
        IS.config = lambda: {'enabled': True, 'store_env': 'WR_ART_STORE'}
        os.environ['WR_ART_STORE'] = os.path.join(self.tmp, 'store')

    def pack(self, s, exp=('illus-test', 'daily'), when='2027-01-19T19:30:00-06:00'):
        post = dict(id='2027-W03-tt-01', channel='tiktok', when=when, media=s['id'], purpose='save', objective='connect', cta='none', opening='scene', emotion='rest',
                    link=f'https://worshiproom.com/guides/{GUIDE}', caption=s['posts']['tt']['caption'], alt=s['posts']['tt']['alt'])
        if exp: post['experiment'] = {'name': exp[0], 'arm': exp[1]}
        return dict(pack='2027-W03', template=4, videos=[], images=[], posts=[post], illustrated=[s])

    RUNNING = {'illus-test': {'name': 'illus-test', 'layout_arms': ['daily', 'room']}}


class Switch(Base):
    def test_shipped_config_is_on_and_needs_a_store(self):
        self.assertTrue(json.load(open(os.path.join(ROOT, 'content', 'illustrated.json')))['enabled'])
        self.assertFalse(IS.enabled())   # never without a store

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
        e = B.illustrated_errors(self.pack(spec(art_id='Fresh', track='Lamp')), self.RUNNING)
        self.assertTrue(any('not approved' in x for x in e), e)

    def test_no_experiment_is_fine_but_an_arm_fixes_the_layout(self):
        self.turn_on()
        self.assertEqual([x for x in B.illustrated_errors(self.pack(spec(), exp=None), self.RUNNING) if 'repeats 2026' not in x], [])
        self.assertTrue(any('must use the room layout' in x for x in B.illustrated_errors(self.pack(spec(), exp=('illus-test', 'room')), self.RUNNING)))
        s = spec(); s['tt'].pop('layout'); self.assertTrue(any('needs a layout' in x for x in B.illustrated_errors(self.pack(s, exp=None), self.RUNNING)))

    def test_on_approved_in_arm_passes(self):
        self.turn_on()
        self.assertEqual([x for x in B.illustrated_errors(self.pack(spec()), self.RUNNING) if 'repeats 2026' not in x], [])   # real December history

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

    def test_pinterest_carries_the_disclosure_line(self):
        s = spec(); s['posts']['pin']['caption'] = 'A short prayer for nights when sleep will not come.'
        self.assertTrue(any('disclosure line' in x for x in self.e(s)))

    def test_caption_verses_count(self):
        s = spec(); s['posts']['ig']['caption'] += ' “Wait for Yahweh.” Psalm 27:14'
        self.assertIn(['PSA', 27, 14, 14], IC.spec_verses(s, 'ig'))

    def test_brand_rules_apply(self):
        s = spec(); s['posts']['tt']['caption'] += ' Free app!'
        self.assertTrue(any('breaks rule' in x for x in self.e(s)))

    def test_care_painting_needs_care_review(self):
        s = spec(art_id='Crib', track='Lamp')
        self.assertTrue(any('care' in x for x in self.e(s)))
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


class Eligibility(Base):
    """One rule for the selector and the build: approval, holds, manual/care modes, seasons and weekdays in Central time."""
    def ok(self, art, when, ch='tiktok', **kw): return IE.eligible(self.st, art, when, ch, **kw)[0]

    def test_held_and_unapproved_never_eligible_in_production(self):
        self.assertFalse(self.ok('Held', '2027-01-19T19:30:00-06:00'))
        self.assertFalse(self.ok('Fresh', '2027-01-19T19:30:00-06:00'))
        self.assertTrue(self.ok('Fresh', '2027-01-19T19:30:00-06:00', draft=True))   # private preview only
        self.assertFalse(self.ok('Held', '2027-01-19T19:30:00-06:00', draft=True))   # a hold binds even drafts

    def test_manual_painting_is_never_automatic(self):
        self.assertFalse(self.ok('Baby', '2027-01-19T19:30:00-06:00', care_ok=True))
        self.assertTrue(self.ok('Baby', '2027-01-19T19:30:00-06:00', care_ok=True, manual=True))
        self.assertFalse(self.ok('Baby', '2027-01-19T19:30:00-06:00', manual=True))   # still needs the care review

    def test_care_needs_a_care_slot(self):
        self.assertFalse(self.ok('Crib', '2027-01-19T19:30:00-06:00'))
        self.assertTrue(self.ok('Crib', '2027-01-19T19:30:00-06:00', care_ok=True))

    def test_tuesday_only_in_central_time(self):
        self.assertTrue(self.ok('Toast', '2027-01-19T21:30:00-06:00'))            # Tue 9:30 PM CT
        self.assertTrue(self.ok('Toast', '2027-01-20T03:30:00+00:00'))            # the same instant, Wed in UTC
        self.assertFalse(self.ok('Toast', '2027-01-20T12:00:00-06:00'))           # Wed CT
        self.assertFalse(self.ok('Toast', '2027-01-19T05:30:00+00:00'))           # Mon 11:30 PM CT, Tue in UTC
        self.assertFalse(self.ok('Toast', '2027-01-19'))                          # no offset: refused, never guessed

    def test_seasons_per_channel_and_movable_feasts(self):
        self.assertFalse(self.ok('Star', '2027-01-19T19:30:00-06:00'))
        self.assertTrue(self.ok('Star', '2027-12-24T19:30:00-06:00'))
        self.assertTrue(self.ok('Kite', '2027-05-05T20:00:00-05:00', 'pinterest'))
        self.assertFalse(self.ok('Kite', '2027-05-05T19:30:00-05:00', 'tiktok'))
        self.assertEqual(IE.easter(2027).isoformat(), '2027-03-28'); self.assertEqual(IE.easter(2028).isoformat(), '2028-04-16')
        self.assertEqual(IE.advent_sunday(2027).isoformat(), '2027-11-28'); self.assertEqual(IE.advent_sunday(2026).isoformat(), '2026-11-29')
        wrap = {'rule': 'fixed', 'from': '12-01', 'to': '02-28'}
        self.assertTrue(IE.in_season(wrap, IE.local_date('2027-01-19T12:00:00-06:00')))
        self.assertFalse(IE.in_season(wrap, IE.local_date('2027-03-02T12:00:00-06:00')))

    def test_occasion_without_a_rule_fails_closed(self):
        self.st.register['Star']['rotation'] = {'mode': 'auto'}
        self.assertFalse(self.ok('Star', '2027-12-24T19:30:00-06:00'))

    def test_date_specific_copy(self):
        self.assertTrue(IE.copy_date_errors('A small celebration this Tuesday.', '2027-01-20T12:00:00-06:00'))
        self.assertEqual(IE.copy_date_errors('A small celebration this Tuesday.', '2027-01-19T21:30:00-06:00'), [])
        self.assertTrue(IE.copy_date_errors('A prayer for Christmas Eve.', '2027-03-02T12:00:00-06:00'))
        self.assertEqual(IE.copy_date_errors('A prayer for Christmas Eve.', '2027-12-24T12:00:00-06:00'), [])
        self.assertTrue(IE.copy_date_errors('Easter morning, and the tomb is open.', '2027-06-01T12:00:00-05:00'))

    def test_selector_never_picks_held_manual_unapproved_or_out_of_season(self):
        # the regression ChatGPT found: a held painting chosen by the dry run because the caller allowed it
        everything = set(self.st.scenes)
        got = set()
        for d in range(1, 60):
            t = (dt.date(2027, 1, 4) + dt.timedelta(days=d)).isoformat() + 'T19:30:00-06:00'
            r = SEL.pick(self.st, 'tiktok', t, [], everything)
            if r: got.add(r['art_id'])
        self.assertTrue(got)
        for bad in ('Held', 'Fresh', 'Baby', 'Crib', 'Star', 'Kite'): self.assertNotIn(bad, got)
        tues = [SEL.pick(self.st, 'tiktok', '2027-01-19T19:30:00-06:00', [], {'Toast'}), SEL.pick(self.st, 'tiktok', '2027-01-20T19:30:00-06:00', [], {'Toast'})]
        self.assertEqual([x and x['art_id'] for x in tues], ['Toast', None])
        self.assertEqual(SEL.pick(self.st, 'tiktok', '2027-01-19T19:30:00-06:00', [], {'Crib'}, care_ok=True)['art_id'], 'Crib')

    def test_pick_fails_closed(self):
        self.assertIsNone(SEL.pick(self.st, 'tiktok', '2027-01-19T19:30:00-06:00', None))
        self.assertIsNone(SEL.pick(self.st, 'tiktok', 'not a time', []))
        self.assertIsNone(SEL.pick(self.st, 'tiktok', '2027-01-19T19:30:00-06:00', [], set()))

    def test_future_networks_are_disabled(self):
        nets = json.load(open(os.path.join(ROOT, 'content', 'networks.json')))['networks']
        self.assertTrue(nets and not any(n['enabled'] for n in nets.values()))
        for ch in nets: self.assertIsNone(SEL.pick(self.st, ch, '2027-01-19T19:30:00-06:00', []))


class Timeline(Base):
    """The FINAL dated build, against committed history, the current pack and future reservations (a temp repo root)."""
    def setUp(self):
        super().setUp(); self.root = os.path.join(self.tmp, 'repo')
        for d in ('content/packs', 'content/schedules'): os.makedirs(os.path.join(self.root, d))
        json.dump({'pack': 'R', 'reserve': True, 'posts': []}, open(os.path.join(self.root, 'content', 'reserve.json'), 'w'))

    def spec_(self, sid, art='Lamp', track='Lamp', ref=None, guide=GUIDE):
        s = spec(id=sid, art_id=art, track=track, guide=guide)
        if ref: s['tt']['verse'] = dict(text='x', ref=ref)
        else: s['tt'].pop('verse', None)
        return s

    def post(self, pid, ch, when, media, guide=GUIDE):
        return dict(id=pid, channel=ch, when=when, media=media, link=f'https://worshiproom.com/guides/{guide}')

    def write(self, name, posts, illustrated=(), videos=(), pulled=()):
        json.dump(dict(pack=name, template=4, posts=posts, illustrated=list(illustrated), videos=list(videos)),
                  open(os.path.join(self.root, 'content', 'packs', f'{name}.json'), 'w'))
        json.dump([dict(id=p['id'], channel=p['channel'], when=p['when'], pulled=p['id'] in pulled) for p in posts],
                  open(os.path.join(self.root, 'content', 'schedules', f'{name}.json'), 'w'))

    def cur(self, posts, specs, videos=()):
        return dict(pack='2027-W04', template=4, posts=posts, illustrated=list(specs), videos=list(videos))

    def errs(self, pack): return IT.spacing_errors(pack, self.st, self.root)

    def test_painting_35_days_same_channel_and_5_across(self):
        self.write('2027-W01', [self.post('h-ig', 'instagram', '2027-01-05T12:00:00-06:00', 'old')], [self.spec_('old')])
        p = self.cur([self.post('n-ig', 'instagram', '2027-01-26T12:00:00-06:00', 'new', 'prayer-for-guidance')], [self.spec_('new', guide='prayer-for-guidance')])
        self.assertTrue(any('35+' in e for e in self.errs(p)))
        p = self.cur([self.post('n-tt', 'tiktok', '2027-01-07T19:30:00-06:00', 'new', 'prayer-for-guidance')], [self.spec_('new', guide='prayer-for-guidance')])
        self.assertTrue(any('across channels' in e for e in self.errs(p)))
        p = self.cur([self.post('n-tt', 'tiktok', '2027-01-26T19:30:00-06:00', 'new', 'prayer-for-guidance')], [self.spec_('new', guide='prayer-for-guidance')])
        self.assertEqual(self.errs(p), [])

    def test_future_reservations_count(self):
        self.write('2027-W06', [self.post('f-ig', 'instagram', '2027-02-09T12:00:00-06:00', 'later')], [self.spec_('later')])
        p = self.cur([self.post('n-ig', 'instagram', '2027-01-26T12:00:00-06:00', 'new', 'prayer-for-guidance')], [self.spec_('new', guide='prayer-for-guidance')])
        self.assertTrue(any('2027-W06' in e for e in self.errs(p)))

    def test_pulled_history_does_not_count(self):
        self.write('2027-W01', [self.post('h-ig', 'instagram', '2027-01-05T12:00:00-06:00', 'old')], [self.spec_('old')], pulled={'h-ig'})
        p = self.cur([self.post('n-ig', 'instagram', '2027-01-26T12:00:00-06:00', 'new', 'prayer-for-guidance')], [self.spec_('new', guide='prayer-for-guidance')])
        self.assertEqual(self.errs(p), [])

    def test_guide_14_days_same_channel_against_legacy(self):
        self.write('2027-W03', [self.post('l-ig', 'instagram', '2027-01-20T12:00:00-06:00', 'v1')], videos=[dict(id='v1', verify=[['ISA', 41, 10, 10]])])
        p = self.cur([self.post('n-ig', 'instagram', '2027-01-26T12:00:00-06:00', 'new', 'what-to-pray-when-you-cant-sleep')],
                     [self.spec_('new', art='Dawn', track='Dawn')])
        self.assertTrue(any('guide' in e for e in self.errs(p)))

    def test_melody_family_follows_the_soundtrack_substitution(self):
        self.write('2027-W03', [self.post('h-tt', 'tiktok', '2027-01-20T19:30:00-06:00', 'old')], [self.spec_('old', art='Dawn', track='Lamp', guide='prayer-for-guidance')])
        swap = self.cur([self.post('n-tt', 'tiktok', '2027-01-26T19:30:00-06:00', 'new', 'bible-verses-about-peace')],
                        [self.spec_('new', art='Bell', track='Bell', guide='bible-verses-about-peace')])   # Bell's own mix shares f-Lamp
        self.assertTrue(any('melody family f-Lamp' in e for e in self.errs(swap)))
        fixed = self.cur([self.post('n-tt', 'tiktok', '2027-01-26T19:30:00-06:00', 'new', 'bible-verses-about-peace')],
                         [self.spec_('new', art='Bell', track='Toast', guide='bible-verses-about-peace')])  # swapped to another family
        self.assertEqual(self.errs(fixed), [])
        pin = self.cur([self.post('n-pin', 'pinterest', '2027-01-26T20:00:00-06:00', 'new', 'bible-verses-about-peace')],
                       [self.spec_('new', art='Bell', track='Bell', guide='bible-verses-about-peace')])
        self.assertEqual(self.errs(pin), [])   # silent pins are exempt

    def test_scripture_42_days_any_channel_by_overlap(self):
        self.write('2026-W51', [self.post('l-pin', 'pinterest', '2026-12-20T20:00:00-06:00', 'v1', 'bible-verses-about-peace')],
                   videos=[dict(id='v1', verify=[['PSA', 4, 7, 8]])])
        p = self.cur([self.post('n-tt', 'tiktok', '2027-01-19T19:30:00-06:00', 'new')], [self.spec_('new', ref='Psalm 4:8')])
        self.assertTrue(any('Scripture' in e for e in self.errs(p)))
        p = self.cur([self.post('n-tt', 'tiktok', '2027-02-02T19:30:00-06:00', 'new')], [self.spec_('new', ref='Psalm 4:8')])
        self.assertEqual(self.errs(p), [])
        p = self.cur([self.post('n-tt', 'tiktok', '2027-01-19T19:30:00-06:00', 'new')], [self.spec_('new', ref='Psalm 4:6')])
        self.assertEqual(self.errs(p), [])

    def test_current_pack_posts_check_each_other(self):
        a, b = self.spec_('a', ref='Psalm 4:8'), self.spec_('b', guide='prayer-for-guidance')
        p = self.cur([self.post('a-tt', 'tiktok', '2027-01-26T19:30:00-06:00', 'a'),
                      self.post('b-ig', 'instagram', '2027-01-28T12:00:00-06:00', 'b', 'prayer-for-guidance'),
                      self.post('l-pin', 'pinterest', '2027-01-29T20:00:00-06:00', 'v1', 'bible-verses-about-peace')], [a, b],
                     videos=[dict(id='v1', verify=[['PSA', 4, 8, 8]])])
        e = self.errs(p)
        self.assertTrue(any('across channels' in x for x in e), e)       # same painting 2 days apart
        self.assertTrue(any(x.startswith('l-pin') and 'Scripture' in x for x in e), e)   # the legacy post in this pack too

    def test_reserve_used_counts(self):
        json.dump({'pack': 'R', 'reserve': True, 'posts': [], 'videos': [dict(id='rv', verify=[['PSA', 4, 8, 8]])]},
                  open(os.path.join(self.root, 'content', 'reserve.json'), 'w'))
        json.dump([dict(id='reserve-tt-01@2027-01-21', channel='tiktok', when='2027-01-21T19:30:00-06:00', media='rv',
                        link='https://worshiproom.com/guides/x')], open(os.path.join(self.root, 'content', 'schedules', 'reserve-used.json'), 'w'))
        p = self.cur([self.post('n-ig', 'instagram', '2027-01-26T12:00:00-06:00', 'new')], [self.spec_('new', ref='Psalm 4:8')])
        p['illustrated'][0]['ig']['verse'] = dict(text='x', ref='Psalm 4:8')
        self.assertTrue(any('reserve-used' in e for e in self.errs(p)))

    def test_legacy_only_pack_is_untouched(self):
        p = dict(pack='2027-W04', posts=[self.post('l', 'tiktok', '2027-01-26T19:30:00-06:00', 'v1')], videos=[dict(id='v1', verify=[['PSA', 4, 8, 8]])])
        self.assertEqual(self.errs(p), [])

    def test_pick_then_substitute_is_rechecked(self):
        # the selector's pick is spacing-clean; a later swap of the soundtrack into a recent family is caught by the build
        self.write('2027-W03', [self.post('h-tt', 'tiktok', '2027-01-20T19:30:00-06:00', 'old')], [self.spec_('old', art='Dawn', track='Lamp', guide='prayer-for-guidance')])
        hist = [dict(channel='tiktok', when='2027-01-20T19:30:00-06:00', art_id='Dawn', guide='prayer-for-guidance', family='f-Lamp')]
        r = \
            SEL.pick(self.st, 'tiktok', '2027-01-26T19:30:00-06:00', hist)
        self.assertIsNotNone(r); self.assertNotIn(r['family'], ('f-Lamp',))
        s = self.spec_('new', art=r['art_id'], track='Lamp', guide=r['guide'])
        p = self.cur([self.post('n-tt', 'tiktok', '2027-01-26T19:30:00-06:00', 'new', r['guide'])], [s])
        self.assertTrue(any('melody family' in e for e in self.errs(p)))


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
                    creative_version='painted-2', ai_generated=True, art_id='Lamp', **kw)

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


class WeekdayPlan(unittest.TestCase):
    PLAN = {'tz': 'America/Chicago', 'A': {'painted': ['Tue', 'Thu'], 'control': ['Wed', 'Sat']},
            'B': {'painted': ['Wed', 'Sat'], 'control': ['Tue', 'Thu']}, 'order': ['A', 'B', 'A', 'B']}
    RUN = {'ig-painted': {'name': 'ig-painted', 'weekday_plan': PLAN, 'start_week': '2027-W04'}}

    def p(self, i, when, arm): return dict(id=f'p{i}', media='m', when=when, experiment={'name': 'ig-painted', 'arm': arm})
    def e(self, posts): return B.weekday_plan_errors({'posts': posts}, self.RUN)

    def test_plan_is_balanced(self):
        from collections import Counter
        for arm in ('painted', 'control'):
            c = Counter(d for w in self.PLAN['order'] for d in self.PLAN[w][arm]); self.assertEqual(set(c.values()), {2}, (arm, c))
        self.assertEqual(Counter(d for w in self.PLAN['order'] for d in self.PLAN[w]['painted']),
                         Counter(d for w in self.PLAN['order'] for d in self.PLAN[w]['control']))
        reg = [x for x in json.load(open(os.path.join(ROOT, 'content', 'experiments.json')))['experiments'] if x['name'] == 'ig-identity'][0]
        self.assertEqual(reg['weekday_plan']['order'], self.PLAN['order'])     # the registered plan has the same balance, room in the control slots
        for k in ('A', 'B'): self.assertEqual({'painted': reg['weekday_plan'][k]['painted'], 'control': reg['weekday_plan'][k]['room']}, self.PLAN[k])

    def test_week1_and_week2(self):
        ok = [self.p(1, '2027-01-26T12:00:00-06:00', 'painted'), self.p(2, '2027-01-27T12:00:00-06:00', 'control'),
              self.p(3, '2027-01-28T12:00:00-06:00', 'painted'), self.p(4, '2027-01-30T12:00:00-06:00', 'control'),
              self.p(5, '2027-02-02T12:00:00-06:00', 'control'), self.p(6, '2027-02-03T12:00:00-06:00', 'painted')]
        self.assertEqual(self.e(ok), [])
        self.assertTrue(self.e([self.p(1, '2027-01-27T12:00:00-06:00', 'painted')]))     # Wed is control in week 1
        self.assertTrue(self.e([self.p(1, '2027-01-26T12:00:00-06:00', 'control')]))     # Tue is painted in week 1

    def test_outside_the_four_weeks_and_too_many(self):
        self.assertTrue(self.e([self.p(1, '2027-02-23T12:00:00-06:00', 'painted')]))
        self.assertTrue(self.e([self.p(1, '2027-01-19T12:00:00-06:00', 'painted')]))
        three = [self.p(i, '2027-01-26T12:00:00-06:00', 'painted') for i in range(3)]
        self.assertTrue(any('more painted' in x for x in self.e(three)))

    def test_deferral_moves_every_date(self):
        run = {'ig-painted': dict(self.RUN['ig-painted'], start_week='2027-W05')}
        e = B.weekday_plan_errors({'posts': [self.p(1, '2027-02-02T12:00:00-06:00', 'painted')]}, run)   # W05 Tue is week 1 (A)
        self.assertEqual(e, [])

    def test_not_started_means_nothing_to_check(self):
        run = {'ig-painted': dict(self.RUN['ig-painted'], start_week=None)}
        self.assertEqual(B.weekday_plan_errors({'posts': [self.p(1, '2027-01-27T12:00:00-06:00', 'painted')]}, run), [])


class StoreVerifier(Base):
    def test_sums_catch_any_change(self):
        import subprocess
        root = os.path.join(self.tmp, 'store')
        files = sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs)
        with open(os.path.join(root, 'SHA256SUMS'), 'w') as out:
            for f in files: out.write(hashlib.sha256(open(os.path.join(root, f), 'rb').read()).hexdigest() + '  ' + f + '\n')
        tool = os.path.join(ROOT, 'tools', 'illustrated', 'verify_store.py')
        r = subprocess.run([sys.executable, tool, root], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn('verified', r.stdout)
        open(os.path.join(root, 'catalog', 'scenes.json'), 'a').write(' ')
        r = subprocess.run([sys.executable, tool, root], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1); self.assertIn('mismatch', r.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=1)
