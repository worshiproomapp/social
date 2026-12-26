"""The rules added on 2026-12-25 (evening): still words, looping sound, sound checks, stories, companions, rests, one ask per post.

    WR_ART_STORE=<store> python3 tests/test_expansion.py     (cases that need the private store are skipped without it)
"""
import copy, datetime as dt, json, os, subprocess, sys, tempfile, unittest
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build as B, engagement as E
from illustrated import audio_qa as Q, checks as IC, eligibility as IE, layouts as L, plan_week as P, store as IS, timeline as T
STORE = os.environ.get('WR_ART_STORE')


def wav(x):
    f = tempfile.NamedTemporaryFile(suffix='.wav', delete=False).name
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', '48000', '-i', '-', f], input=x.astype(np.float32).tobytes(), check=True); return f


class Sound(unittest.TestCase):
    def tone(self, sec=6, f=600): t = np.arange(sec * 48000) / 48000; s = .2 * np.sin(2 * np.pi * f * t); return np.stack([s, s], 1)
    def test_steady_loop_passes(self): self.assertEqual(Q.measure(wav(self.tone()))['errors'], [])
    def test_fade_and_silence_are_caught(self):
        x = self.tone(); x[-72000:] *= np.linspace(1, 0, 72000)[:, None] ** 6; e = ' '.join(Q.measure(wav(x))['errors']); self.assertIn('early fade', e); self.assertIn('silence', e)
    def test_opposite_sides_vanish_in_mono(self): x = self.tone(); x[:, 1] *= -.95; self.assertTrue(any('mono' in e for e in Q.measure(wav(x))['errors']))
    def test_bass_only_is_silent_on_a_phone(self): self.assertTrue(any('phone' in e for e in Q.measure(wav(self.tone(f=60)))['errors']))
    def test_clipping(self): self.assertIn('clipping', Q.measure(wav(np.clip(self.tone() * 9, -1, 1)))['errors'])
    def test_click_at_the_seam(self): x = self.tone(f=50) * .2; x += self.tone(f=900) * .3; x[-1:] += .5; self.assertTrue(any('click' in e for e in Q.measure(wav(x))['errors']))


class Asks(unittest.TestCase):
    def post(self, **k): return dict(dict(id='x', channel='tiktok', when='2027-01-20T19:30:00-06:00', media='m', link='https://worshiproom.com/guides/how-to-pray', caption='A quiet line.', objective='connect', cta='none', opening='scene', emotion='waiting'), **k)
    def err(self, *ps, **k): return E.errors(dict(pack='2099-W01', posts=list(ps)), **k)
    def test_no_ask_is_fine(self): self.assertEqual(self.err(self.post()), [])
    def test_fields_are_required(self): self.assertTrue(any('missing' in e for e in self.err(self.post(objective=None))))
    def test_a_hidden_ask_is_found(self): self.assertTrue(any('asks to' in e for e in self.err(self.post(caption='Save this for later.'))))
    def test_two_asks_are_refused(self): self.assertTrue(any('more than one ask' in e for e in self.err(self.post(objective='save', cta='save', cta_text='Save this.', caption='Save this. Send this to a friend.'))))
    def test_bait_is_refused(self):
        for t in ('Comment Amen if you agree.', 'Tag someone who needs this.', "Don’t scroll past.", 'If you love Jesus, share.', 'This was meant for you.'): self.assertTrue(self.err(self.post(caption=t)), t)
    def test_grief_and_care_ask_for_nothing(self):
        p = self.post(objective='save', cta='save', cta_text='Save this.', caption='Save this.')
        self.assertTrue(any('ask for nothing' in e for e in self.err(p, tender={'x'}))); self.assertTrue(any('ask for nothing' in e for e in self.err(dict(p, link='https://worshiproom.com/guides/prayer-for-grief'))))
    def test_ask_must_serve_the_objective(self): self.assertTrue(any('does not serve' in e for e in self.err(self.post(cta='follow', cta_text='Follow Worship Room for short prayers.', caption='Follow Worship Room for short prayers.'))))
    def test_no_visit_ask_where_captions_cannot_be_tapped(self): self.assertTrue(any('not clickable' in e for e in self.err(self.post(objective='visit', cta='visit', cta_text='Read it.', caption='Read it.'))))


class Verdict(unittest.TestCase):
    def run_(self, sa, sb, wa=4.0, wb=4.0, reach=100, n=8):
        import analyze as A
        er = [dict(id=f'{a}{i}', arm=a, pair=f'p{i}') for a in ('story', 'immersive') for i in range(n)]
        rd = {f'{a}{i}': dict(reach=reach, watch=w, shares=s[i % len(s)], likes=1, comments=0) for a, s, w in (('story', sa, wa), ('immersive', sb, wb)) for i in range(n)}
        return ' '.join(A.story_decision(er, reads=rd))
    def test_lead(self): self.assertIn('PRELIMINARY LEAD for story', self.run_([2], [0]))
    def test_one_lucky_film_is_not_a_lead(self): self.assertNotIn('LEAD', self.run_([14, 0, 0, 0, 0, 0, 0, 0], [0]))
    def test_too_few_shares(self): self.assertIn('INSUFFICIENT', self.run_([1], [0]))
    def test_lead_needs_watch_time(self): self.assertNotIn('LEAD', self.run_([2], [0], wa=3))
    def test_watch_signal_is_not_a_win(self): r = self.run_([0], [0], wa=6); self.assertIn('WATCH SIGNAL', r); self.assertNotIn('LEAD', r)
    def test_small_reach(self): self.assertIn('INSUFFICIENT', self.run_([2], [0], reach=20))
    def test_readings_use_their_window_and_keep_missing_missing(self):
        import readings as RD
        row = lambda age, sh: dict(buffer_id='b', post_id='x', channel='tiktok', sent_at='2027-01-05T01:30:00Z', age_days=str(age), reach='90', views='95', impressions='', averageTimeWatched='3', reactions='4', comments='0', shares=str(sh), saves='', follows='')
        d = RD.readings([row(.8, 0), row(2.8, 1), row(4.9, 2), row(9, 3)])['b']['day']; self.assertEqual((d[3]['shares'], d[3]['saves'], 14 in d), (1, None, False))


class Story(unittest.TestCase):
    W = dict(layout='story', seconds=18, scenes=[dict(art_id='A', hook='One line here', until=8), dict(art_id='B', hook='Another line', body='A short prayer.', body_kind='prayer')])
    def test_good(self): self.assertEqual(IC.story_errors('t', self.W), [])
    def test_rushed_scene(self): w = copy.deepcopy(self.W); w['scenes'][0]['until'] = .5; self.assertTrue(IC.story_errors('t', w))
    def test_repeated_painting(self): w = copy.deepcopy(self.W); w['scenes'][1]['art_id'] = 'A'; self.assertTrue(IC.story_errors('t', w))
    def test_word_budget_follows_length(self): self.assertEqual((IC.words_allowed(13), IC.words_allowed(18)), (34, 50))


@unittest.skipUnless(STORE, 'WR_ART_STORE not set')
class WithStore(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.st = IS.open_store(STORE); L.use(c.st)
    def spec(self, a='Harbor', **k): return dict(id='t', art_id=a, tt=dict(dict(layout='immersive', label='Tonight', hook='A line to|read twice.', body='Lord, keep it for me.', body_kind='prayer', close='Good night.'), **k))
    def test_words_never_move(self):
        im, _, sp = L.still(self.st, self.spec(), 'tt'); m = L.Mover(sp); a = m.frame(0); self.assertTrue((a == np.asarray(im)).all())
        words = np.abs(m.W).max(2) > 120
        for t in (.13, .37, .71): self.assertLessEqual(int(np.abs(m.frame(t).astype(int) - a)[words].max()), 2)
        self.assertGreater(int(np.abs(m.frame(.37).astype(int) - a).max()), 6)   # the picture still moves
        self.assertTrue((m.frame(1.0) == a).mean() > .999)                       # and comes back to where it began
    def test_the_lightest_readable_shade(self):
        for a in ('SkyOpens', 'GoIn', 'Lemon'): _, _, sp = L.still(self.st, self.spec(a), 'tt'); self.assertGreaterEqual(L.contrast(sp), 3)
        self.assertEqual(L.still(self.st, self.spec('GoIn'), 'tt')[2]['shade'], L.SHADES[0])
    def test_resting_and_companion_paintings(self):
        self.assertIn('resting', IE.eligible(self.st, 'Reply', '2027-01-12T12:00:00-06:00', care_ok=True)[1]); w = '2027-01-12T12:00:00-06:00'
        self.assertFalse(IE.eligible(self.st, 'FirstShop', w)[0]); self.assertTrue(IE.eligible(self.st, 'FirstShop', w, beside=['LastShop'])[0]); self.assertFalse(IE.eligible(self.st, 'LastShop', '2027-03-02T12:00:00-06:00')[0])
        self.assertTrue(IE.eligible(self.st, 'LongWay', '2027-07-01T12:00:00-05:00')[0]); self.assertFalse(IE.eligible(self.st, 'BesideDoor', w)[0])
    def test_companions_rest_together(self):
        r = lambda a, d, **k: dict(id=a + d, channel='tiktok', when=dt.datetime.fromisoformat(d + 'T19:30:00-06:00'), guide=None, art_id=a, family=None, verses=frozenset(), illustrated=True, **k)
        self.assertEqual(T.shares_rest(self.st, r('LastShop', '2027-01-01'), r('Phone', '2027-01-20', arts=['Phone', 'FirstShop'])), ['LastShop']); self.assertEqual(T.shares_rest(self.st, r('Pew', '2027-01-01'), r('Doors', '2027-01-20')), [])
    def test_rests_pending_music_and_broken_endings_are_not_offered(self):
        for t in ('Sewing', 'Window', 'Coast', 'Orchard', 'Chess', 'Move', 'Picnic', 'SlowTurn', 'Feed'): self.assertTrue(self.st.track_blocked(t), t)
        for t, v in self.st.sound['tracks'].items(): self.assertEqual(bool(self.st.track_blocked(t)), v['review']['owner'] != 'approved', t)
        for t, v in self.st.sound['repairs'].items(): self.assertEqual(bool(self.st.track_blocked(t)), v['owner'] != 'approved', t)
        self.assertNotIn('LastEmber', self.st.tracks); self.assertIsNone(self.st.track_blocked('Harbor')); self.assertTrue(self.st.track_blocked('Harbor', 18))
    def test_store_is_whole(self): self.assertEqual(self.st.verify(list(self.st.register) + list(self.st.sound['tracks'])), [])
    def test_written_stories_reserve_every_painting(self):
        rows = [r for r in P.written(self.st) if r['id'].startswith('2027-W03')]; self.assertTrue(any(len(T.arts_of(r)) == 3 for r in rows))
        out, _ = P.plan('2027-W03', self.st); self.assertTrue(all(s['source'] == 'painting' for s in out)); st = IS.open_store(STORE)
        waiting = [t for t in st.sound['tracks'].values() if t['review']['owner'] == 'pending']; self.assertEqual(sum(s['channel'] == 'tiktok' for s in out), 5 if len(waiting) == 8 else sum(s['channel'] == 'tiktok' for s in out))   # no music yet: a regular week
        [t['review'].update(owner='approved') for t in waiting]; out, _ = P.plan('2027-W03', st); self.assertEqual(sum(s['channel'] == 'tiktok' for s in out), 1)
    def test_a_written_post_that_cannot_run_is_planned_again(self):
        w = '2027-W01'
        if os.path.exists(os.path.join(ROOT, 'content', 'schedules', w + '.json')): self.skipTest('W01 is built')
        mine = [r for r in P.written(self.st) if r['id'].startswith(w) and r['channel'] == 'tiktok']; a = mine[0]['art_id']
        out, _ = P.plan(w, self.st, fail=[a]); tt = [s for s in out if s['channel'] == 'tiktok']; self.assertEqual(len(tt), 1); self.assertNotEqual(tt[0].get('art_id'), a); self.assertIn(mine[0]['id'], P.unusable(self.st, w, {a}))
    def test_every_written_week_passes_the_whole_check(self):   # with the waiting music treated as approved, so a copy fault can't hide behind it
        st = IS.open_store(STORE); [t['review'].update(owner='approved') for t in st.sound['tracks'].values() if t['review']['owner'] == 'pending']; old, reg = IS.open_store, B.REGISTRY
        IS.open_store = lambda p=None: st; B.REGISTRY = dict(reg, experiments=[dict(e, status='running') if e['name'] == 'tt-story' else e for e in reg['experiments']])
        try:
            D = [json.load(open(st.file('specs', n))) for n in P.WRITTEN]
            for w in sorted({p['id'][:8] for d in D for p in d['posts']}):
                if os.path.exists(os.path.join(ROOT, 'content', 'schedules', w + '.json')): continue
                ps = [p for d in D for p in d['posts'] if p['id'].startswith(w)]; m = {p['media'] for p in ps}
                pk = dict(pack=w, template=4, videos=[], images=[], illustrated=[s for d in D for s in d['illustrated'] if s['id'] in m], posts=ps, short=dict(tiktok='test', instagram='test', pinterest='test'))
                self.assertEqual([e for e in B.check(pk) if 'review window' not in e], [], w)
        finally: IS.open_store, B.REGISTRY = old, reg
    def test_planner_varies_music_and_light(self):
        rows = None
        for w in range(1, 11): _, rows = P.plan(f'2027-W{w:02d}', self.st, rows)
        lead = lambda r: (self.st.tracks[r['track']].get('lead') or self.st.tracks[r['track']]['music'].split(' ')[0])
        for ch in ('tiktok', 'instagram'):
            rs = sorted((r for r in rows if r['channel'] == ch and r.get('source') == 'plan'), key=lambda r: r['when']); same = sum(a['art_id'] and self.st.comps[a['art_id']]['look']['tone'] == self.st.comps[b['art_id']]['look']['tone'] == 'dark' for a, b in zip(rs, rs[1:])); self.assertLessEqual(same, max(1, len(rs) // 8), ch)
            self.assertFalse([r['id'] for r in rs if self.st.track_blocked(r['track'])])


if __name__ == '__main__': unittest.main()
