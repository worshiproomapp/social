"""The disclosure rule both ways: a post that needs an AI label can't ship without it, and one that doesn't never raises an alarm."""
import copy, glob, json, os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'tests')]
import disclosure as D

REG = dict(paintings=dict(Boat=dict(could_pass_for_photo=False), Road=dict(could_pass_for_photo=True)),
           sounds=dict(Piano=dict(ai_generated_audio=False), Rain=dict(ai_generated_audio=False, method=['field recording']), Made=dict(ai_generated_audio=True)))
P = lambda i='x', ch='instagram', art='Boat', track='Piano', **k: dict(id=i, channel=ch, arts=[art] if isinstance(art, str) else art, track=track, **k)
need = lambda *p: {i: v['needs'] for i, v in D.decide(REG, list(p)).items()}


class Rule(unittest.TestCase):
    def test_a_clear_painting_with_recorded_sound_needs_nothing(self):
        for ch in ('instagram', 'tiktok'):
            self.assertEqual(need(P(ch=ch)), {'x': False}); self.assertEqual(need(P(ch=ch, track='Rain')), {'x': False})
        self.assertEqual(need(P(ch='pinterest', track=None)), {'x': False})

    def test_what_still_needs_it(self):
        for p in (P(art='Road'), P(track='Made'), P(ch='tiktok', track='Made'), P(art=['Boat', 'Road'])): self.assertTrue(need(p)['x'], p)

    def test_the_unknown_needs_it(self):
        for p in (P(art='New'), P(track='New'), P(track=None)): self.assertTrue(need(p)['x'], p)
        self.assertTrue(D.decide({}, [P()])['x']['needs'])
        self.assertTrue(D.decide(dict(paintings=dict(Boat=dict(could_pass_for_photo=None)), sounds=REG['sounds']), [P()])['x']['needs'])

    def test_a_pin_never_needs_the_written_line(self):
        for a in ('Boat', 'Road', 'New'): self.assertFalse(need(P(ch='pinterest', art=a, track=None))['x'])

    def test_matched_pairs_match(self):
        r = D.decide(REG, [P('a', pair='1'), P('b', art='Road', pair='1'), P('c', pair='2'), P('d', pair='2')])
        self.assertEqual({k: v['needs'] for k, v in r.items()}, dict(a=True, b=True, c=False, d=False)); self.assertIn('pair', r['a']['why'][0])

    def test_pin_line_both_ways(self):
        self.assertTrue(D.pin_errors('t', 'A prayer.', True)); self.assertTrue(D.pin_errors('t', 'A prayer. ' + D.LINE, False))
        self.assertEqual(D.pin_errors('t', 'A prayer. ' + D.LINE, True) + D.pin_errors('t', 'A prayer.', False), [])


def post(i, flag=None, ch='instagram', text='words', **k): return dict(dict(id=i, channelService=ch, status='sent', text=text, dueAt='2027-01-05T18:00:00Z', metadata={} if flag is None else dict(isAiGenerated=flag)), **k)


class Live(unittest.TestCase):
    """What the weekly, recovery and health runs see."""
    IT = lambda s, label, ch='instagram', **k: dict(dict(id='it', channel=ch, art_id='Boat', ai_generated=True, buffer_id='b1'), **({} if label is None else dict(ai_label=label)), **k)

    def test_unlabeled_on_purpose_is_no_alarm(self): self.assertEqual(D.judge(post('b1', False), self.IT(False)), ('ok', 'unlabeled on purpose'))
    def test_a_missing_required_label_is(self): self.assertEqual(D.judge(post('b1', False), self.IT(True, ai_label_why=['x']))[0], 'missing')
    def test_an_old_item_without_a_decision_needs_it(self): self.assertEqual(D.judge(post('b1', False), self.IT(None))[0], 'missing'); self.assertEqual(D.fields(self.IT(None)), {'instagram': {'isAiGenerated': True}})
    def test_an_answer_that_does_not_say_is_not_a_pass(self): self.assertEqual(D.judge(post('b1'), self.IT(False))[0], 'unread'); self.assertEqual(D.judge(post('b1'), self.IT(True))[0], 'unread')
    def test_an_extra_label_is_only_noted(self): self.assertEqual(D.judge(post('b1', True), self.IT(False))[0], 'extra')
    def test_pins(self):
        self.assertEqual(D.judge(post('b1', ch='pinterest'), self.IT(False, 'pinterest'))[0], 'ok'); self.assertEqual(D.judge(post('b1', ch='pinterest'), self.IT(True, 'pinterest'))[0], 'missing')
        self.assertEqual(D.judge(post('b1', ch='pinterest', text='A. ' + D.LINE), self.IT(True, 'pinterest'))[0], 'ok')
    def test_the_value_is_always_spelled_out(self): self.assertEqual(D.fields(self.IT(False, 'tiktok')), {'tiktok': {'isAiGenerated': False}}); self.assertEqual(D.fields(self.IT(True, 'pinterest')), {})

    def test_command_line_and_private_log(self):
        import ledger, private
        idx, home = ledger.schedule_index, private.home
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'a.json'); ledger.schedule_index = lambda: ({'b1': self.IT(False), 'b2': dict(self.IT(True), id='it2', buffer_id='b2')}, {}); private.home = lambda *a: os.path.join(d, *a)
            try:
                for flags, code in (((False, True), 0), ((False, False), 4), ((False, None), 6)):
                    json.dump([post('b1', flags[0]), post('b2', flags[1])], open(f, 'w')); self.assertEqual(D.check([f], True, 'now'), code)
                json.dump([post('b1', False)], open(f, 'w')); D.check([f], True, 'later')
                rows = open(os.path.join(d, 'disclosures.csv')).read().splitlines(); self.assertEqual(len(rows), 1 + 2 + 1 + 1, rows)   # an unchanged post adds nothing
            finally: ledger.schedule_index, private.home = idx, home


class Repo(unittest.TestCase):
    def items(self): return [(f, p) for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')) if not f.endswith('.writes.json') for p in json.load(open(f)) if 'ai_label' in p]
    def test_every_decided_item_is_consistent(self):
        self.assertTrue(self.items())
        for f, p in self.items():
            self.assertEqual(p['ai_label'], bool(p['ai_label_why']), p['id'])
            if p['channel'] == 'pinterest': self.assertEqual(D.pin_errors(p['id'], p['caption'], p['ai_label']), [])

    def test_videos_carry_the_source_note_and_still_play(self):
        from illustrated import layouts as L
        with tempfile.TemporaryDirectory() as d:
            a = os.path.join(d, 'a.mp4'); subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=d=1:s=64x64', '-f', 'lavfi', '-i', 'sine=d=1', '-movflags', '+faststart', '-pix_fmt', 'yuv420p', a], check=True)
            h = lambda: subprocess.run(['ffmpeg', '-v', 'error', '-i', a, '-f', 'md5', '-'], capture_output=True, text=True); before = h(); L.tag_source(a); after = h()
            self.assertEqual(before.stdout, after.stdout); self.assertEqual(after.stderr, ''); self.assertIn(L.IPTC_AI.encode(), open(a, 'rb').read())

    @unittest.skipUnless(os.environ.get('WR_ART_STORE'), 'needs the art store')
    def test_the_real_register_covers_everything_and_a_real_pack_obeys(self):
        from illustrated import store as IS
        import build as B
        st = IS.open_store(); reg = D.register(st)
        self.assertEqual(set(st.scenes) - set(reg['paintings']), set()); self.assertEqual(set(st.tracks) - set(reg['sounds']), set())
        for i, t in st.sound.get('tracks', {}).items(): self.assertTrue(reg['sounds'][i]['ai_generated_audio'], i)
        for f, p in self.items():
            if '-reserved' in f or f.endswith(('reserve.json', 'W53p.json')): self.assertEqual(p['ai_label'], bool(D.reasons(reg, p.get('arts') or [p['art_id']], p.get('track'), p['channel'])), p['id'])
        pack = json.load(open(os.path.join(ROOT, 'content', 'reserve.json'))); bad = copy.deepcopy(pack); bad['posts'][0]['ai_label'] = True
        self.assertFalse([e for e in B.illustrated_errors(pack, {}) if 'ai_label' in e or 'disclosure' in e or 'optional' in e]); self.assertTrue([e for e in B.illustrated_errors(bad, {}) if 'ai_label is computed' in e])


if __name__ == '__main__': unittest.main()
