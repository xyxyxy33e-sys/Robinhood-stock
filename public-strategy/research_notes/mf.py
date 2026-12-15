"""2026-12-15, owner: "Do all 5" (2 of 5): a managed-futures (trend-following futures) fund in the strategy. Never
tested before. ETFs are young (DBMF May 2019, KMLM Dec 2020), so three funds on three windows, each against the live
rules on the same days: RYMFX (Guggenheim, from 2007, the only one covering 2008), AQMIX (AQR, from 2010), DBMF.
Roles, named before running:
  in list      added to the six rotation funds
  25 held      trend 50 / rotation 25 / fund 25 held
  half held    fund held in place of the whole rotation half
  trend off    fund held by the trend half while the trend is off (in place of IEF / BOXX)
  20 held      20% fund held + 80% live rules
Mutual-fund distributions are not taxed here (adjusted prices), so after-tax figures flatter the fund.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 mf.py"""
import numpy as np, better as B, rh
class L(B.Live):
    def __init__(s, f=None, role=None, **k): super().__init__(band=.025, panic=.5, **k); s.f, s.role = f, role
    def step(s, i):
        if s.role == 'in list':
            old = B.ROT; B.ROT = list(old) + [s.f]
            try: return super().step(i)
            finally: B.ROT = old
        return super().step(i)
    def target(s):
        t = super().target()
        if s.role == '25 held':
            for k in s.rot: t[k] -= s.rot[k] * .25
            t = {k: v for k, v in t.items() if v > 1e-9}; t[s.f] = .25
        elif s.role == 'half held':
            for k in s.rot: t[k] -= s.rot[k] * .5
            t = {k: v for k, v in t.items() if v > 1e-9}; t[s.f] = .5
        elif s.role == 'trend off' and s.on is not None and not s.on:
            t.pop('IEF', None); t[s.f] = .5 * (1 - s.panic if s.pan else 1)
        return t
def run(mk, a, b='9999'):
    x = B.sim(mk, start=a, end=b); y = B.sim(mk, start=a, end=b, tax=True); return x, B.stats(x[0], x[1]), B.stats(y[0], y[1])
for f in ('RYMFX', 'AQMIX', 'DBMF', 'KMLM'): print(f, 'first price', rh.add(f))
spy = B.R['SPY']
print("\nThe funds alone, each from its own start to", B.dates[-1])
print("fund   from       | CAGR  Sharpe MaxDD | SPY same days | daily corr SPY / SSO | 2008   2020Q1  2022   2023   2024   2025   2026")
def yr(nav, ds, a, b): 
    k = [i for i, d in enumerate(ds) if a <= d <= b]; return (nav[k[-1]] / (nav[k[0] - 1] if k[0] else 1.0) - 1) * 100 if k else float('nan')
for f, a in (('RYMFX', '2007-07-02'), ('AQMIX', '2010-02-01'), ('DBMF', '2019-06-03'), ('KMLM', '2021-01-04')):
    x = B.sim(lambda: B.Static({f: 1.0}), start=a); s = B.stats(x[0], x[1]); q = B.stats(*B.sim(lambda: B.Static({'SPY': 1.0}), start=a)[:2])
    i0 = B.dates.index(x[1][0]); c = np.corrcoef(B.R[f][i0:], spy[i0:])[0, 1]
    print(f"{f:6s} {a} | {s[0]:5.1f} {s[1]:5.2f} {s[2]:6.1f} | {q[0]:5.1f} {q[2]:6.1f} | {c:5.2f}                | " + ' '.join(f"{yr(x[0], x[1], p, q_):+6.1f}" for p, q_ in (('2008-01-01','2008-12-31'),('2020-01-01','2020-03-31'),('2022-01-01','2022-12-31'),('2023-01-01','2023-12-31'),('2024-01-01','2024-12-31'),('2025-01-01','2025-12-31'),('2026-01-01','2026-12-31'))))
for f, a, hv in (('RYMFX', '2007-07-02', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')]), ('AQMIX', '2010-02-01', [('2010-02-01', '2017-12-29'), ('2018-01-02', '9999')]), ('DBMF', '2019-06-03', [('2019-06-03', '2022-12-30'), ('2023-01-03', '9999')])):
    print(f"\n{f} in the strategy, {a} - {B.dates[-1]}")
    print(f"{'':12s}| CAGR  Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{p[:4]}-{q[:4]} CAGR  DD" for p, q in hv) + " | vs live: diff  s.e.  ahead in | 2008   2022")
    base = None
    for role in (None, 'in list', '25 held', 'half held', 'trend off', '20 held'):
        if role == '20 held':
            def R_(p, q='9999', tax=False):
                u = B.sim(lambda: L(), start=p, end=q, tax=tax); v = B.sim(lambda: B.Static({f: 1.0}), start=p, end=q, tax=tax); return (.8 * u[0] + .2 * v[0], u[1])
        else:
            def R_(p, q='9999', tax=False, role=role):
                u = B.sim(lambda: L(f=f, role=role), start=p, end=q, tax=tax); return (u[0], u[1])
        x = R_(a); s = B.stats(*x); t = B.stats(*R_(a, tax=True)); h = [B.stats(*R_(p, q)) for p, q in hv]
        if base is None: base = rh.lr(x[0])
        d = rh.boot(rh.lr(x[0]) - base) if role else (0, 0, 0)
        print(f"{role or 'live':12s}| {s[0]:5.1f} {s[1]:5.2f} {s[2]:6.1f} {s[3]:6.1f}   | {t[0]:5.1f}     | " + ' | '.join(f"{z[0]:5.1f} {z[2]:6.1f}      " for z in h) + f" | {d[0]:+5.2f} {d[1]:5.2f} {d[2]:4.0f}%      | {yr(x[0], x[1], '2008-01-01', '2008-12-31'):+6.1f} {yr(x[0], x[1], '2022-01-01', '2022-12-31'):+6.1f}")
