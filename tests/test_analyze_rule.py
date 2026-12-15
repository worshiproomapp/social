"""The registered tt-system rule is applied as written. python3 tests/test_analyze_rule.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
import analyze as A
def r(arm, den, w, l, s): return dict(arm=arm, kind='video', denom=den, watch=w, likes=l, shares=s)
v = lambda er: A.system_decision(er, 'tt-system')[-1]
assert 'PRELIMINARY FINDING' in v([r('current', 100, 2.0, 2, 0)] * 4 + [r('payoff', 160, 2.5, 4, 1)] * 4)
assert 'watch time fell' in v([r('current', 100, 3.0, 2, 0)] * 4 + [r('payoff', 400, 2.5, 9, 1)] * 4)
assert 'gap under' in v([r('current', 100, 2.0, 2, 0)] * 4 + [r('payoff', 120, 2.5, 2, 0)] * 4)
assert 'INSUFFICIENT' in v([r('current', 50, 2.0, 1, 0)] * 4 + [r('payoff', 160, 2.5, 4, 1)] * 4)   # control under 300 reach
zero = A.system_decision([r('current', 100, 2.0, 0, 0)] * 4 + [r('payoff', 100, 2.5, 5, 0)] * 4, 'tt-system')
assert any('not computed' in x for x in zero), zero  # no multiplier from a zero baseline
assert A.system_decision([], 'ig-render') == []
print('OK')
