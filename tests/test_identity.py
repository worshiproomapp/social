"""Write-identity and review-window fixtures for tools/reconcile.py (2026-12-15). No network, no Buffer writes.

    python3 tests/test_identity.py

Each test is a situation the scheduling loop can meet after upload_asset re-hosts media (so the asset basename no longer
identifies a post). The rule under test: never create a post when an earlier write's identity is ambiguous.
"""
import json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import reconcile as RC

M = 'https://worshiproomapp.github.io/social/media/2099-W02/'
CAD = {'timezone': 'America/Chicago', 'veto_days': 5, 'guide_gap_days': 14,
       'channels': {'tiktok': {'per_week': 5, 'time': '19:30'}, 'instagram': {'per_week': 4, 'time': '12:00'},
                    'pinterest': {'per_week': 5, 'time': '20:00'}}}
REHOST = 'https://buffer-media.example/{}.mp4'


def item(i, ch='instagram', when='2099-01-13T12:00:00-06:00', caption=None, **kw):
    return dict(id=f'2099-W02-{ch[:2]}-{i:02d}', channel=ch, when=when, url=f'{M}v-{i}-{ch[:2]}.mp4',
                caption=caption or f'What to pray when the night is long, number {i}. Psalm 4:8 and a short prayer.', art_id='Lamp', ai_generated=True, **kw)


def node(nid, it, text=None, due=None, created='2099-01-07T21:00:00Z', status='scheduled', rehost=True):
    return dict(id=nid, channelService=it['channel'], status=status, dueAt=due or it['when'], createdAt=created,
                text=it['caption'] if text is None else text, assets=[{'source': REHOST.format(nid) if rehost else it['url']}])


SERIES = 'Night prayers, part {}: what to pray when your mind replays a conversation. '


class Identity(unittest.TestCase):
    # similar captions ---------------------------------------------------------------------------------------------
    def test_similar_caption_same_opening_is_ambiguous_not_matched_or_created(self):
        it = item(1)
        edited = node('b1', it, text=it['caption'][:70] + ' (edited by hand in Buffer)')
        r = RC.reconcile([it], [edited])
        self.assertNotIn(it['id'], r['matched']); self.assertEqual(r['to_create'], [])
        self.assertIn('same caption opening', r['ambiguous'][it['id']])

    def test_two_pack_posts_with_near_identical_captions_each_find_their_own(self):
        a, b = item(1, caption='Psalm 4:8 for tonight. Lie down in peace.'), item(2, when='2099-01-14T12:00:00-06:00', caption='Psalm 4:8 for tonight. Lie down in peace, again.')
        r = RC.reconcile([a, b], [node('ba', a), node('bb', b)])
        self.assertEqual(r['matched'][a['id']]['buffer_id'], 'ba'); self.assertEqual(r['matched'][b['id']]['buffer_id'], 'bb')
        self.assertFalse(r['ambiguous']); self.assertFalse(r['duplicates'])

    # recurring series ---------------------------------------------------------------------------------------------
    def test_recurring_series_last_week_does_not_match_or_block_this_week(self):
        last = item(1, when='2099-01-01T12:00:00-06:00', caption=SERIES.format(1) + 'Psalm 4:4.')
        this = item(2, when='2099-01-15T12:00:00-06:00', caption=SERIES.format(2) + 'Psalm 62:8.')
        r = RC.reconcile([this], [node('old', last)])
        self.assertEqual(r['to_create'], [this['id']]); self.assertFalse(r['ambiguous'])

    def test_recurring_series_same_opening_within_a_week_is_ambiguous(self):
        it = item(2, caption=SERIES.format(2) + 'Psalm 62:8.')
        nearby = node('x', item(9, when='2099-01-11T12:00:00-06:00', caption=SERIES.format(2) + 'Psalm 3:5.'))
        r = RC.reconcile([it], [nearby])
        self.assertIn(it['id'], r['ambiguous']); self.assertEqual(r['to_create'], [])

    # ambiguous API responses ---------------------------------------------------------------------------------------
    def test_lost_answer_then_post_visible_is_matched(self):
        it = item(1)
        w = {'intents': {it['id']: {'stage': 'create-sent', 'at': '2099-01-07T20:59:00Z'}}}
        r = RC.reconcile([it], [node('b1', it)], w)
        self.assertEqual(r['matched'][it['id']]['how'], 'time+caption'); self.assertEqual(r['to_create'], [])

    def test_lost_answer_and_nothing_listed_yet_is_held(self):
        it = item(1)
        w = {'intents': {it['id']: {'stage': 'create-sent', 'at': '2099-01-07T20:59:00Z'}}}
        r = RC.reconcile([it], [], w)
        self.assertEqual(r['to_create'], []); self.assertIn('absence not yet confirmed', r['ambiguous'][it['id']])

    def test_lost_answer_with_an_unexplained_new_post_is_held(self):
        it = item(1)
        w = {'intents': {it['id']: {'stage': 'create-sent', 'at': '2099-01-07T20:59:00Z',
                                     'absent_checks': ['2099-01-07T21:05:00Z', '2099-01-07T21:45:00Z']}}}
        stray = node('s1', it, text='Something Buffer stored differently', due='2099-01-13T12:01:00-06:00', created='2099-01-07T21:00:00Z')
        r = RC.reconcile([it], [stray], w)
        self.assertIn('unexplained', r['ambiguous'][it['id']]); self.assertEqual(r['to_create'], [])

    def test_absence_confirmed_twice_30_minutes_apart_allows_create(self):
        it = item(1)
        w = {'intents': {it['id']: {'stage': 'create-sent', 'at': '2099-01-07T20:59:00Z',
                                     'absent_checks': ['2099-01-07T21:05:00Z', '2099-01-07T21:40:00Z']}}}
        self.assertEqual(RC.reconcile([it], [], w)['to_create'], [it['id']])

    def test_two_quick_absence_checks_are_not_enough(self):
        it = item(1)
        w = {'intents': {it['id']: {'stage': 'create-sent', 'at': '2099-01-07T20:59:00Z',
                                     'absent_checks': ['2099-01-07T21:05:00Z', '2099-01-07T21:10:00Z']}}}
        self.assertIn(it['id'], RC.reconcile([it], [], w)['ambiguous'])

    def test_definitive_refusal_may_be_retried(self):
        it = item(1)
        w = {'intents': {it['id']: {'stage': 'refused', 'at': '2099-01-07T20:59:00Z', 'error': 'validation: missing board'}}}
        self.assertEqual(RC.reconcile([it], [], w)['to_create'], [it['id']])

    # partial uploads -----------------------------------------------------------------------------------------------
    def test_upload_done_but_create_never_sent_is_safe_to_create(self):
        it = item(1)
        w = {'intents': {it['id']: {'stage': 'uploaded', 'at': '2099-01-07T20:59:00Z', 'asset_ids': ['a1']}}}
        self.assertEqual(RC.reconcile([it], [], w)['to_create'], [it['id']])

    def test_carousel_with_one_image_missing_is_still_one_post(self):
        it = dict(item(1, ch='tiktok', when='2099-01-13T19:30:00-06:00'), url=None, images=[{'url': f'{M}c-1-01.png'}, {'url': f'{M}c-1-02.png'}])
        n = node('c1', it); n['assets'] = [{'source': f'{M}c-1-01.png'}]           # Buffer kept only the first image
        r = RC.reconcile([it], [n])
        self.assertEqual(r['matched'][it['id']]['how'], 'asset'); self.assertEqual(r['to_create'], [])

    # changed publication times -------------------------------------------------------------------------------------
    def test_owner_moved_post_is_matched_and_never_moved_back(self):
        it = item(1)
        moved = node('b1', it, due='2099-01-14T09:00:00-06:00')
        r = RC.reconcile([it], [moved])
        self.assertEqual(r['matched'][it['id']]['how'], 'caption'); self.assertIn(it['id'], r['moved'])
        self.assertEqual(r['to_create'], [])

    def test_moved_post_with_recorded_id_keeps_its_id(self):
        it = item(1, buffer_id='b1')
        moved = node('b1', it, due='2099-01-16T09:00:00-06:00', text='Owner rewrote this caption completely')
        r = RC.reconcile([it], [moved])
        self.assertEqual(r['matched'][it['id']], {'buffer_id': 'b1', 'how': 'recorded id'}); self.assertFalse(r['held'])

    # multiple candidate matches ------------------------------------------------------------------------------------
    def test_two_buffer_posts_with_the_same_caption_are_suspect_not_deleted(self):
        it = item(1)
        r = RC.reconcile([it], [node('b1', it), node('b2', it, created='2099-01-07T21:02:00Z')])
        self.assertEqual(r['to_create'], []); self.assertFalse(r['duplicates'])
        self.assertIn(it['id'], r['ambiguous']); self.assertEqual(sorted(r['suspect'][it['id']]), ['b1', 'b2'])

    def test_strong_duplicates_by_asset_are_deletable(self):
        it = item(1)
        r = RC.reconcile([it], [node('old', it, rehost=False), node('new', it, rehost=False, created='2099-01-08T00:00:00Z')])
        self.assertEqual(r['matched'][it['id']]['buffer_id'], 'old'); self.assertEqual(r['duplicates'][it['id']], ['new'])

    def test_two_pack_posts_sharing_a_caption_do_not_claim_one_buffer_post(self):
        a = item(1, caption='Same words twice.'); b = item(2, when='2099-01-15T12:00:00-06:00', caption='Same words twice.')
        r = RC.reconcile([a, b], [node('b1', a)])
        self.assertFalse(r['matched']); self.assertEqual(r['to_create'], [])
        self.assertEqual(set(r['ambiguous']), {a['id'], b['id']})

    def test_unrelated_post_at_the_same_minute_does_not_block_a_first_create(self):
        it = item(1)
        stranger = node('x', it, text='A different post entirely, written by hand')
        self.assertEqual(RC.reconcile([it], [stranger])['to_create'], [it['id']])


class ReviewWindow(unittest.TestCase):
    W = {'preview_live_at': '2099-01-07T21:30:00Z'}           # Wed 3:30 PM CT: previews first fetched by Buffer

    def test_monday_noon_reel_moves_to_tuesday(self):
        it = item(1, when='2099-01-12T12:00:00-06:00')           # 4 d 20.5 h after previews went live
        r = RC.reconcile([it], [], self.W, cadence=CAD)
        self.assertEqual(r['to_create'], [it['id']]); self.assertTrue(r['moved'][it['id']]['to'].startswith('2099-01-13T12:00'))

    def test_monday_evening_tiktok_clears_and_stays(self):
        it = item(1, ch='tiktok', when='2099-01-12T19:30:00-06:00')
        r = RC.reconcile([it], [], self.W, cadence=CAD)
        self.assertEqual(r['to_create'], [it['id']]); self.assertNotIn(it['id'], r['moved'])

    def test_delayed_preview_pushes_more_posts_later(self):
        late = {'preview_live_at': '2099-01-08T02:00:00Z'}       # Wed 8:00 PM CT: a slow or retried build
        it = item(1, ch='tiktok', when='2099-01-12T19:30:00-06:00')
        r = RC.reconcile([it], [], late, cadence=CAD)
        self.assertTrue(r['moved'][it['id']]['to'].startswith('2099-01-13T19:30'))

    def test_no_free_slot_left_in_the_week_is_reported_not_created(self):
        mon = item(1, when='2099-01-12T12:00:00-06:00')
        rest = [item(i, when=f'2099-01-{d}T12:00:00-06:00', buffer_id=f'b{i}') for i, d in zip(range(2, 8), range(13, 19))]
        nodes = [node(f'b{i}', x) for i, x in zip(range(2, 8), rest)]
        r = RC.reconcile([mon] + rest, nodes, self.W, cadence=CAD)
        self.assertEqual(r['window'], [mon['id']]); self.assertNotIn(mon['id'], r['to_create'])

    def test_move_respects_the_guide_gap(self):
        it = item(1, when='2099-01-12T12:00:00-06:00', guide='g-sleep')
        other = item(2, when='2099-01-20T12:00:00-06:00', guide='g-sleep', buffer_id='b2')   # next week, same guide
        r = RC.reconcile([it, other], [node('b2', other)], self.W, cadence=CAD)
        self.assertIn(it['id'], r['window'])                        # every later slot this week is within 14 days of it

    def test_already_scheduled_post_is_never_rejudged(self):
        it = item(1, when='2099-01-12T12:00:00-06:00', buffer_id='b1')
        r = RC.reconcile([it], [node('b1', it)], self.W, cadence=CAD)
        self.assertEqual(r['matched'][it['id']]['buffer_id'], 'b1'); self.assertFalse(r['window'])


class WriteLog(unittest.TestCase):
    def test_absence_checks_are_recorded_and_matches_close_the_entry(self):
        import tempfile
        a, b = item(1), item(2, when='2099-01-14T12:00:00-06:00')
        p = os.path.join(tempfile.mkdtemp(), 'w.json')
        json.dump({'intents': {a['id']: {'stage': 'create-sent', 'at': '2099-01-07T20:59:00Z'},
                               b['id']: {'stage': 'create-sent', 'at': '2099-01-07T21:01:00Z'}}}, open(p, 'w'))
        w = json.load(open(p)); r = RC.reconcile([a, b], [node('bb', b)], w)
        RC.note_absence(p, r, '2099-01-07T21:10:00Z')
        out = json.load(open(p))['intents']
        self.assertEqual(out[a['id']]['absent_checks'], ['2099-01-07T21:10:00Z'])
        self.assertEqual(out[b['id']]['stage'], 'created'); self.assertEqual(out[b['id']]['buffer_id'], 'bb')


if __name__ == '__main__':
    unittest.main(verbosity=1)
