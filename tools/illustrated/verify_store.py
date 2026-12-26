"""Verify the private art store: every master and soundtrack against the provenance register, every file against the store's
own SHA256SUMS, and the register's review states. Read-only. Used by the weekly run (step 1) and by anyone checking a fresh clone.

    python3 tools/illustrated/verify_store.py [<store path>]      (default: $WR_ART_STORE)

Prints one line, "art store: verified N/N files; A approved, H held", and exits 0 only when every file matches.
"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from illustrated.store import open_store


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def verify(path):
    st = open_store(path); errs = st.verify()
    sums = os.path.join(path, 'SHA256SUMS'); n = 0
    if not os.path.exists(sums): errs.append('SHA256SUMS missing')
    else:
        for line in open(sums):
            if not line.strip(): continue
            want, rel = line.split(None, 1); rel = rel.strip().lstrip('*'); n += 1
            p = os.path.join(path, rel)
            if not os.path.exists(p): errs.append(f'missing {rel}')
            elif sha(p) != want: errs.append(f'checksum mismatch {rel}')
        listed = {l.split(None, 1)[1].strip().lstrip('*') for l in open(sums) if l.strip()}
        for d in ('masters', 'audio'):
            for f in os.listdir(os.path.join(path, d)):
                if f'{d}/{f}' not in listed: errs.append(f'unlisted file {d}/{f}')
    rv = [r['review'] for r in st.register.values()]
    ok = sum(1 for r in rv if r.get('claude') == 'pass' and r.get('owner') == 'approved')
    return errs, n, ok, len(rv) - ok


if __name__ == '__main__':
    p = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('WR_ART_STORE')
    if not p: raise SystemExit('no store path (argument or WR_ART_STORE)')
    errs, n, ok, held = verify(p)
    print(f'art store: {"FAILED " if errs else ""}verified {n - len([e for e in errs if e.startswith(("checksum mismatch", "missing "))])}/{n} files; {ok} approved, {held} held')
    for e in errs[:20]: print('  -', e)
    sys.exit(1 if errs else 0)
