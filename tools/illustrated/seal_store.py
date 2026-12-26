"""Refresh SHA256SUMS after an INTENDED edit in the private art store, so the next verify means something. Run it before every store commit.

    python3 tools/illustrated/seal_store.py

It rewrites the checksum of text records (catalog/, specs/, register/*.json, README.md) and adds new files. It refuses when a painting, font or
recording that is already listed has changed: those bytes never change; a new version is a new file. analytics/ is not sealed.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_store import sha
if __name__ == '__main__':
    root = os.environ['WR_ART_STORE']; f = os.path.join(root, 'SHA256SUMS')
    old = {l.split(None, 1)[1].strip().lstrip('*'): l.split()[0] for l in open(f) if l.strip()}; new = {}
    for d, ds, fs in os.walk(root):
        rel = os.path.relpath(d, root); ds[:] = [x for x in ds if x != '.git' and not (rel == '.' and x in ('analytics', 'dry-runs'))]
        for x in fs:
            p = os.path.normpath(os.path.join(rel, x))
            if p != 'SHA256SUMS': new[p] = sha(os.path.join(root, p))
    bad = [p for p, h in old.items() if p.split('/')[0] in ('masters', 'audio', 'originals', 'fonts') and new.get(p) != h]
    if bad: raise SystemExit('refused, these files must never change: ' + ', '.join(bad))
    with open(f, 'w') as h: h.writelines(f'{new[p]}  {p}\n' for p in sorted(new))
    print(f'sealed {len(new)} files, {sum(old.get(p) != h for p, h in new.items())} new or edited')
