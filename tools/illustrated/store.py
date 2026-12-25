"""The private art store: paintings, soundtracks, fonts and the provenance register, outside this repository.

Layout (a private location only; never this repo or Pages):
    <store>/masters/<id>.png            original paintings, bytes unchanged (C2PA kept)
    <store>/audio/<id>.flac             soundtrack mixes
    <store>/fonts/                      RoomText (Lora-derived), Inter, Caveat + OFL.txt
    <store>/catalog/scenes.json         one row per painting: id, layout, alt, motion, track, credit, family, care, occasion, guide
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

    def file(self, *parts):
        return os.path.join(self.path, *parts)

    def art(self, art_id):
        return self.file('masters', art_id + '.png')

    def audio(self, track):
        return self.file('audio', track + '.flac')

    def font(self, name):
        return self.file('fonts', name + '.ttf')

    def verify(self, ids=None):
        """Hash check of every painting and soundtrack against the register. Returns a list of problems (empty = ok)."""
        errs = []
        for k in (self.register if ids is None else ids):
            r = self.register.get(k)
            if not r: errs.append(f'{k}: not in the provenance register'); continue
            if k not in self.scenes: errs.append(f'{k}: not in catalog/scenes.json')
            for path, want in ((self.art(k), r['sha256']), (self.audio(k), r['soundtrack']['sha256'])):
                if not os.path.exists(path): errs.append(f'{k}: missing {os.path.relpath(path, self.path)}'); continue
                if _sha(path) != want: errs.append(f'{k}: hash mismatch for {os.path.relpath(path, self.path)}')
        return errs

    def damaged(self):
        """Paintings whose master or soundtrack is missing or altered: the planner skips them instead of stopping the week."""
        return {k for k in self.register if self.verify([k])}

    def approved(self, art_id):
        """A painting is usable in a live post only after BOTH reviews pass (the owner's is per image, by his rule)."""
        r = self.register.get(art_id) or {}
        rv = r.get('review', {})
        return rv.get('claude') == 'pass' and rv.get('owner') == 'approved'

    def credit(self, track):
        """The credit that travels with a soundtrack (by track id = the scene that owns the mix), or None."""
        s = self.scenes.get(track)
        return (s or {}).get('credit') or None

    def family(self, track):
        return (self.scenes.get(track) or {}).get('family')


def open_store(path=None):
    p = path or store_path()
    if not p: raise SystemExit('illustrated: no art store (set WR_ART_STORE to the private store path)')
    return Store(p)
