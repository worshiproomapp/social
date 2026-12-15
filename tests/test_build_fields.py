"""Optional post fields added 2026-12-14 stay optional and validated; pulled posts free their week.
    python3 tests/test_build_fields.py"""
import copy, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build as B
w51 = json.load(open(os.path.join(ROOT, 'content', 'packs', '2026-W51.json')))
def errs(pack): return [e for e in B.check(pack) if 'desired_response' in e or 'series' in e]
assert errs(w51) == [], 'existing pack must pass unchanged'
p = copy.deepcopy(w51); p['posts'][0]['desired_response'] = 'save'; p['posts'][0]['series'] = 'A prayer for tonight'
assert errs(p) == [], errs(p)
p['posts'][1]['desired_response'] = 'go viral'; p['posts'][2]['series'] = ''
e = errs(p); assert len(e) == 2, e
dec = json.load(open(os.path.join(ROOT, 'content', 'packs', '2026-12.json')))
assert not [x for x in B.cadence_errors(dec) if '2026-12-ig-05' in x], 'a pulled post must not count toward its week'
print('OK')
