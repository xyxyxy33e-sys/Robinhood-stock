"""2026-12-01, owner: "test holding only one BOXX slot and the best fund" (on the day the December rotation picked
nothing and both slots went to BOXX). Live rules otherwise. Named before running:
  best1      when neither of the top two beats T-bills, hold the best fund in one slot anyway; other slot BOXX
  best1pos   the same, but only if the best fund's 6-month return is above zero
  best1any   the top fund always holds a slot whatever its return; only the second must beat T-bills (identical to
             best1: listed to say so, not run)
(Logged before: no cash rule at all, and five stricter ones, all worse.) The rotation funds start in 2007, so there
is no longer history; the rule differs from live only in the months when no fund qualifies."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
class R(B.Live):
    def __init__(s, rule=None, **k): super().__init__(**k); s.rule = rule; s.forced = []
    def step(s, i):
        if not (s.rule and i in B.mes and B.mi[i] >= 10): return super().step(i)
        j = B.me[B.mi[i] - 6]; cr = np.prod(1 + B.C[j + 1:i + 1]) - 1
        rk = sorted(((B.X[t][i] / B.X[t][j] - 1, t) for t in B.ROT), reverse=True)
        nr = {t: 0.5 for m, t in rk[:2] if m > cr}
        if not nr and (s.rule == 'best1' or rk[0][0] > 0): nr = {rk[0][1]: 0.5}; s.forced.append((B.dates[i], rk[0][1], rk[0][0]))
        old = s.rot; hold = B.mes; B.mes = set()                 # the parent skips its own rotation step this day
        try: tr = super().step(i)
        finally: B.mes = hold
        if nr != old: s.rot = nr; tr = True
        ok = B.X['IEF'][i] / B.X['IEF'][j] - 1 > cr
        if ok != s.iefok:
            s.iefok = ok
            if s.on is not None and not s.on: tr = True
        return tr
halves = [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')]
print(f"{'':9s}| before tax: CAGR Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{a[:4]}-{b[:4]} pre/after" for a, b in halves))
for nm in (None, 'best1', 'best1pos'):
    mk = lambda: R(rule=nm, band=.02, panic=.5)
    a = B.sim(mk); t = B.sim(mk, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1])
    h = [B.stats(*B.sim(mk, start=x, end=y, tax=tx)[:2])[0] for x, y in halves for tx in (False, True)]
    print(f"{nm or 'live':9s}| {sa[0]:5.2f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {st[0]:5.2f}     | " + ' | '.join(f"{h[2*j]:5.2f} / {h[2*j+1]:5.2f}   " for j in range(2)))
s = R(rule='best1', band=.02, panic=.5)
for i in range(200, B.n): s.step(i)
print("\nMonths where best1 holds a fund and live holds none (fund, its 6-month return at the pick, its return over the next month, T-bills that month):")
for d, t, m in s.forced:
    if d < '2007-07-01': continue
    i = B.dates.index(d); k = B.me[B.mi[i] + 1] if B.mi[i] + 1 < len(B.me) else B.n - 1
    print(f"  {d}  {t}  {m:+.1%}  next month {B.X[t][k] / B.X[t][i] - 1:+.1%}  T-bills {np.prod(1 + B.C[i + 1:k + 1]) - 1:+.2%}")
