"""2026-12-01, owner: "analyze vnq on its own" (VNQ was the best rotation fund at the Nov 2026 month-end, +1.2% over
6 months against T-bills +2.07%, so it did not get a slot). Descriptive; adjusted closes, Jul 2007 - 19 Nov 2026."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
def st(x, i0, i1):
    r = x[i0 + 1:i1 + 1] / x[i0:i1] - 1; nav = x[i0:i1 + 1] / x[i0]; c = B.C[i0 + 1:i1 + 1]
    return (nav[-1] ** (252 / len(r)) - 1) * 100, r.std(ddof=1) * 252 ** .5 * 100, (r - c).mean() * 252 / (r.std(ddof=1) * 252 ** .5), (nav / np.maximum.accumulate(nav) - 1).min() * 100
i0 = next(i for i, d in enumerate(B.dates) if d >= '2007-07-02'); n = B.n - 1; h = next(i for i, d in enumerate(B.dates) if d >= '2016-01-04')
print("1. Bought and held (total return)            CAGR   vol  Sharpe  MaxDD | 2007-15 | 2016-26")
for t in ('VNQ', 'VTI', 'EFA', 'IEF', 'TLT', 'GLD', 'DBC'):
    a = st(B.X[t], i0, n); print(f"   {t:4s}                                    {a[0]:5.1f} {a[1]:5.1f}  {a[2]:5.2f} {a[3]:6.1f} | {st(B.X[t], i0, h - 1)[0]:5.1f}   | {st(B.X[t], h, n)[0]:5.1f}")
x = B.X['VNQ']; print(f"\n2. Now ({B.dates[n]}): " + ', '.join(f"{k} {x[n] / x[n - d] - 1:+.1%}" for k, d in (('1m', 21), ('3m', 63), ('6m', 126), ('12m', 252), ('3y', 756), ('5y', 1260))))
print(f"   vs its 200-day average {x[n] / x[n - 199:n + 1].mean() - 1:+.1%}; below its 252-session high {x[n] / x[n - 251:n + 1].max() - 1:+.1%}; below its all-time high (total return) {x[n] / x.max() - 1:+.1%}, set {B.dates[int(x.argmax())]}; trailing 12-month distributions {B.DY['VNQ'][n - 251:n + 1].sum():.1%}")
r = {t: B.R[t][i0 + 1:] for t in ('VNQ', 'VTI', 'IEF', 'TLT')}
print("\n3. Daily-return correlation with VNQ: " + ', '.join(f"{t} {np.corrcoef(r['VNQ'], r[t])[0, 1]:+.2f}" for t in ('VTI', 'IEF', 'TLT')) + f"; since 2022: " + ', '.join(f"{t} {np.corrcoef(B.R['VNQ'][-1230:], B.R[t][-1230:])[0, 1]:+.2f}" for t in ('VTI', 'IEF', 'TLT')))
rows = []
for i in B.me:
    if B.mi[i] < 10 or B.dates[i] < '2007-07-01' or B.mi[i] + 1 >= len(B.me): continue
    j = B.me[B.mi[i] - 6]; cr = np.prod(1 + B.C[j + 1:i + 1]) - 1; rk = sorted(((B.X[t][i] / B.X[t][j] - 1, t) for t in B.ROT), reverse=True)
    m = x[i] / x[j] - 1; k = B.me[B.mi[i] + 1]; k3 = B.me[min(B.mi[i] + 3, len(B.me) - 1)]
    rows.append(dict(d=B.dates[i], m=m, cr=cr, rank=[t for _, t in rk].index('VNQ') + 1, nxt=x[k] / x[i] - 1, n3=x[k3] / x[i] - 1, cash=np.prod(1 + B.C[i + 1:k + 1]) - 1, picked=('VNQ' in [t for mm, t in rk[:2] if mm > cr])))
def grp(nm, e):
    if not e: print(f"   {nm:52s}|   0"); return
    a = np.array([q['nxt'] for q in e]); b = np.array([q['n3'] for q in e]); c = np.array([q['cash'] for q in e])
    print(f"   {nm:52s}| {len(e):3d} | next month avg {a.mean():+5.1%}, median {np.median(a):+5.1%}, up {np.mean(a > 0):4.0%}, beat T-bills {np.mean(a > c):4.0%}, worst {a.min():+6.1%} | next 3 months avg {b.mean():+5.1%}")
print(f"\n4. VNQ at {len(rows)} month-ends, by its 6-month return then")
grp('all months', rows); grp('6-month return above T-bills', [q for q in rows if q['m'] > q['cr']]); grp('positive but below T-bills (as now)', [q for q in rows if 0 < q['m'] <= q['cr']])
grp('within 2 points of T-bills, below', [q for q in rows if q['cr'] - .02 < q['m'] <= q['cr']]); grp('negative', [q for q in rows if q['m'] <= 0])
print("\n5. By its rank among the seven funds"); grp('ranked 1st or 2nd and above T-bills (held by the strategy)', [q for q in rows if q['picked']]); grp('ranked 1st', [q for q in rows if q['rank'] == 1]); grp('ranked 1st or 2nd', [q for q in rows if q['rank'] <= 2]); grp('ranked 3rd to 7th', [q for q in rows if q['rank'] > 2])
p = [q for q in rows if q['picked']]; print(f"\n6. As a strategy holding: {len(p)} of {len(rows)} months ({len(p) / len(rows):.0%}); sum of its monthly returns while held {sum(q['nxt'] for q in p):+.0%}, x 25% slot = {sum(q['nxt'] for q in p) * 25:+.1f} points; by period: " + ', '.join(f"{a}-{b} {sum(1 for q in p if a <= q['d'][:4] <= b)} months {sum(q['nxt'] for q in p if a <= q['d'][:4] <= b):+.0%}" for a, b in (('2007', '2011'), ('2012', '2016'), ('2017', '2021'), ('2022', '2026'))))
print("   last five times held: " + ', '.join(f"{q['d'][:7]} {q['nxt']:+.1%}" for q in p[-5:]))
print("\n7. The whole strategy with one rotation fund left out (all seven tried, so VNQ is not singled out after the fact)")
print("   left out | CAGR Sharpe MaxDD | after tax | 2007-15 pre/after | 2016-26 pre/after")
full = tuple(B.ROT)
for out in (None,) + full:
    B.ROT = tuple(t for t in full if t != out); mk = lambda: B.Live(band=.02, panic=.5)
    a = B.sim(mk); t = B.sim(mk, tax=True); sa, s2 = B.stats(a[0], a[1]), B.stats(t[0], t[1])
    hh = [B.stats(*B.sim(mk, start=x, end=y, tax=tx)[:2])[0] for x, y in (('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')) for tx in (False, True)]
    print(f"   {out or 'none':8s} | {sa[0]:4.1f} {sa[1]:5.2f} {sa[2]:6.1f} | {s2[0]:5.1f}     | {hh[0]:5.1f} / {hh[1]:4.1f}      | {hh[2]:5.1f} / {hh[3]:4.1f}")
B.ROT = full
