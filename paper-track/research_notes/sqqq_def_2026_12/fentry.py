"""Owner 2026-12-18: "What about the first 5 days in f". SQQQ for the first N sessions after the effective state turns F
(the 50-day crossing under the 200-day with QQQ under both). Windows N 3/5/10, lag 1, excluding days with a QQQ leg held,
and QQQ's path after each F entry by era. Research only."""
import contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import ef2 as X
E, D = X.E, X.D
def first_n(eff, n):
    F = eff == 5; t = np.zeros(len(eff), bool); start = None
    for i in range(len(eff)):
        if F[i] and (i == 0 or not F[i - 1]): start = i
        if not F[i]: start = None
        t[i] = start is not None and i - start < n
    return t
print("SQQQ 25%: dSharpe (dCAGR pp, dMaxDD pp, days on) real | proxy | untouched 2001-10 ; one session late")
for n in (3, 5, 10):
    for excl in (False, True):
        cells, late = [], []
        for w in E.WIN:
            b = X.AR[w][0]; t = first_n(b['eff'], n)
            if excl:
                qi = [i for i, nm in enumerate(b['names']) if nm == 'qqq']; t = t & ~(b['W'][:, qi].sum(1) > 0)
            cells.append(X.go(w, t, 0.25)); late.append(X.go(w, t, 0.25, lag=1)[0])
        print(f"  first {n:2d} days of F{' (no QQQ leg held)' if excl else '':20} " + ' | '.join(f"{a:+.3f} ({c:+.1f}, {m:+.1f}, {o:.1f}%)" for a, c, m, o in cells)
              + ' ; ' + ' / '.join(f"{x:+.3f}" for x in late))
bp, T, sg = D.trig_arrays('proxy'); ds = bp['ds']; eff = bp['eff']; q = np.cumprod(1 + D.H.p['qqq'])
starts = [i for i in range(1, len(eff)) if eff[i] == 5 and eff[i - 1] != 5]
print(f"\nF entries 2001-today: {len(starts)}")
for era, a, z in (('2001-10', '2001', '2010-02-11'), ('2010-26', '2010-02-12', '2099')):
    ss = [i for i in starts if a <= ds[i] <= z]
    for n in (1, 3, 5, 10, 20):
        f = np.array([q[i + n] / q[i] - 1 for i in ss if i + n < len(q)])
        print(f"  {era}: QQQ {n:2d} sessions after F entry: mean {f.mean()*100:+.2f}%  median {np.median(f)*100:+.2f}%  down {np.mean(f < 0)*100:.0f}%  (n {len(f)})")
print('  entries:', ', '.join(ds[i] for i in starts))
