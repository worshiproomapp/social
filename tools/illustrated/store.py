"""The private art store: paintings, soundtracks, fonts and the provenance register, outside this repository.

Layout (a private location only; never this repo or Pages):
    <store>/masters/<id>.png            original paintings, bytes unchanged (C2PA kept)
    <store>/audio/<id>.flac             soundtrack mixes
    <store>/fonts/                      RoomText (Lora-derived), Inter, Caveat + OFL.txt
    <store>/catalog/scenes.json         one row per painting: id, layout, alt, motion, track, credit, family, care, occasion, guide
    <store>/catalog/tracks.json         soundtracks without a painting, reversible rests, repaired files
    <store>/register/audio-qa.json      measured sound checks per track (tools/illustrated/audio_qa.py)
    <store>/register/provenance.json    one record per painting: sha256, prompt, references, generator, C2PA, review state
"""
import hashlib, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONFIG = os.path.join(ROOT, 'content', 'illustrated.json')


def config():
    return json.load(open(CONFIG))


def store_path():
    return os.environ.get(config().get('store_env', 'WR_ART_STORE')) or None


def enabled():
    """True only when the switch is on AND a store is configured. The default is off."""
    return bool(config().get('enabled')) and bool(store_path())


def _sha(path):
    with open(path, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()


class Store:
    def __init__(self, path):
        self.path = path
        self.scenes = {s['id']: s for s in json.load(open(os.path.join(path, 'catalog', 'scenes.json')))}
        self.register = {r['id']: r for r in json.load(open(os.path.join(path, 'register', 'provenance.json')))}
        comp = os.path.join(path, 'catalog', 'compositions.json')   # crops, tints and motion regions per painting (painted-2)
        self.comps = json.load(open(comp)) if os.path.exists(comp) else {}
        tr = os.path.join(path, 'catalog', 'tracks.json')   # soundtracks that belong to no painting, rests and repairs
        self.sound = json.load(open(tr)) if os.path.exists(tr) else {}

    @property
    def tracks(self):
        """Every soundtrack by id: the painting-owned mixes, then the standalone pieces."""
        own = {i: s for i, s in self.scenes.items() if s.get('track')}
        return {**own, **self.sound.get('tracks', {})}

    def repaired(self, track):
        r = (self.sound.get('repairs') or {}).get(track)
        return r if r and r.get('owner') == 'approved' else None

    def track_blocked(self, track, seconds=13):
        """Why a soundtrack may not be used in a NEW post, or None. Posts already scheduled are never judged again."""
        s = self.sound
        if track not in self.tracks: return 'unknown soundtrack'
        if ((self.register.get(track) or {}).get('rotation') or {}).get('status') == 'held': return 'its painting is held'
        if track in s.get('rest', {}): return f"resting: {s['rest'][track]['why']}"
        if track in s.get('repairs', {}) and not self.repaired(track): return 'its ending fades out; the repaired version waits for the owner'
        t = s.get('tracks', {}).get(track)
        if t:
            own = t['review'].get('owner')
            if own != 'approved': return f'the owner has not approved it ({own})'
            if str(seconds) not in t['files']: return f'no {seconds} s version'
        elif seconds != 13: return f'no {seconds} s version'
        q = (self.qa().get(track) or {}).get(str(seconds)) or {}
        return 'failed the sound check: ' + '; '.join(q['errors']) if q.get('errors') else None

    def qa(self):
        f = os.path.join(self.path, 'register', 'audio-qa.json')
        if not hasattr(self, '_qa'): self._qa = json.load(open(f)) if os.path.exists(f) else {}
        return self._qa

    def companions(self, art_id):
        """Paintings that share one rest with this one (the same place at another hour), itself included."""
        g = (self.comps.get(art_id) or {}).get('companion')
        return {art_id} | ({i for i, c in self.comps.items() if c.get('companion') == g} if g else set())

    def file(self, *parts):
        return os.path.join(self.path, *parts)

    def art(self, art_id):
        return self.file('masters', art_id + '.png')

    def audio(self, track, seconds=13):
        t = self.sound.get('tracks', {}).get(track); r = self.repaired(track)
        return self.file((t['files'].get(str(seconds)) or t['files']['full'])['file'] if t else r['file'] if r else os.path.join('audio', track + '.flac'))

    def font(self, name):
        return self.file('fonts', name + '.ttf')

    def verify(self, ids=None):
        """Hash check of every painting and soundtrack against the register. Returns a list of problems (empty = ok)."""
        errs = []
        for k in (self.register if ids is None else ids):
            t = self.sound.get('tracks', {}).get(k)
            if t:
                for f in t['files'].values():
                    if not os.path.exists(self.file(f['file'])): errs.append(f"{k}: missing {f['file']}")
                    elif _sha(self.file(f['file'])) != f['sha256']: errs.append(f"{k}: hash mismatch for {f['file']}")
                continue
            r = self.register.get(k)
            if not r: errs.append(f'{k}: not in the provenance register'); continue
            if k not in self.scenes: errs.append(f'{k}: not in catalog/scenes.json')
            fix = (self.sound.get('repairs') or {}).get(k); snd = r.get('soundtrack')   # a painting may have no music of its own
            for path, want in [(self.art(k), r['sha256'])] + ([(self.file('audio', k + '.flac'), snd['sha256'])] if snd else []) + ([(self.file(fix['file']), fix['sha256'])] if fix else []):
                if not os.path.exists(path): errs.append(f'{k}: missing {os.path.relpath(path, self.path)}'); continue
                if _sha(path) != want: errs.append(f'{k}: hash mismatch for {os.path.relpath(path, self.path)}')
        return errs

    def damaged(self):
        """Paintings whose master or soundtrack is missing or altered: the planner skips them instead of stopping the week."""
        return {k for k in [*self.register, *self.sound.get('tracks', {})] if self.verify([k])}

    def approved(self, art_id):
        """A painting is usable in a live post only after BOTH reviews pass (the owner's is per image, by his rule)."""
        r = self.register.get(art_id) or {}
        rv = r.get('review', {})
        return rv.get('claude') == 'pass' and rv.get('owner') == 'approved'

    def credit(self, track):
        """The credit that travels with a soundtrack (by track id = the scene that owns the mix), or None."""
        return (self.tracks.get(track) or {}).get('credit') or None

    def family(self, track):
        return (self.tracks.get(track) or {}).get('family')


def open_store(path=None):
    p = path or store_path()
    if not p: raise SystemExit('illustrated: no art store (set WR_ART_STORE to the private store path)')
    return Store(p)
