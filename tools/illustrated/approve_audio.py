"""Record the owner's listening decision in the private store. Nothing else changes a track's status.

    python3 tools/illustrated/approve_audio.py --ref "owner, 2026-12-27" OnTheWay=approved Lighter=hold Crossing=approved ...

Names: a standalone track (catalog/tracks.json "tracks") or a repaired one ("repairs": Crossing, Kingfisher, PlaceKept). Values:
approved, hold, pending. Commit and push the store afterwards. Undo by setting the value back: files are never deleted.
"""
import json, os, sys
E_ = ('approved', 'hold', 'pending')
if __name__ == '__main__':
    a = sys.argv[1:]; ref = a[a.index('--ref') + 1]; f = os.path.join(os.environ['WR_ART_STORE'], 'catalog', 'tracks.json'); d = json.load(open(f))
    for x in a:
        if '=' not in x: continue
        k, v = x.split('='); assert v in E_, f'{v}: use one of {E_}'
        if k in d['tracks']: d['tracks'][k]['review'].update(owner=v, owner_ref=ref)
        elif k in d['repairs']: d['repairs'][k].update(owner=v, owner_ref=ref)
        else: raise SystemExit(f'{k}: not a standalone or repaired track')
        print(k, v)
    json.dump(d, open(f, 'w'), indent=1, ensure_ascii=False)
