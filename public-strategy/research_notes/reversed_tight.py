"""2026-12-09, owner: "What about reversed in a tighter band". Logged 2026-12-02: the reversed 2% band (hold SSO while
SPY is more than 2% UNDER its 200-day average, sell once more than 2% OVER) 6.8% / -27.3% and 2.2% / -62.1%.
Here the same reversed rule at 2.5 / 2 / 1.5 / 1 / 0.5 / 0% (0% = SSO whenever SPY is below the average), everything
else live (six funds, vol target, no panic leg since the off state is above the average). Live = buy above +2.5%,
sell below -2.5%. Whole strategy Jul 2007 on; trend half alone 1960 - Jun 2007 and 1929 - 1959.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 reversed_tight.py"""
import os, json, csv, datetime as dt
import numpy as np, better as B
def rev(b):
    g = B.X['SPY'] / B.sma - 1; on = None; out = [None] * B.n
    for i in range(B.n):
        if np.isnan(g[i]): continue
        on = (g[i] < -b) if on is None else ((g[i] < b) if on else (g[i] < -b)); out[i] = on
    return out
class S(B.Live):
    def __init__(s, b, **k): super().__init__(**k); s.sig = rev(b)
    def step(s, i):
        tr = False; new = s.sig[i]
        if new is not None and new != s.on: s.on = new; tr = True
        hold = B.sma[i]; B.sma[i] = np.nan
        try: tr = super().step(i) or tr
        finally: B.sma[i] = hold
        return tr
def table(extra, lv, start, end, halves):
    print(f"{'':14s}| before tax: CAGR Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{a[:4]}-{b[:4]} CAGR  DD" for a, b in halves) + " | switches/yr | days in SSO")
    rows = [('live +2.5/-2.5', lambda: B.Live(band=.025, **lv), None)] + [(f"reversed {b * 100:.1f}%", (lambda b=b: S(b, **extra)), b) for b in (.025, .02, .015, .01, .005, 0.0)] + [('index held', lambda: B.Static({'SPY': 1.0}), None)]
    for nm, mk, b in rows:
        a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1])
        out = [f"{p[0]:5.1f} {p[2]:6.1f}     " for p in (B.stats(*B.sim(mk, start=x, end=y)[:2]) for x, y in halves)]; sw = dz = ''
        if b is not None:
            sg = [x for i, x in enumerate(rev(b)) if start <= B.dates[i] <= end and x is not None]; sw = f"{sum(p != q for p, q in zip(sg, sg[1:])) / (len(sg) / 252):4.1f}"; dz = f"{np.mean(sg):4.0%}"
        print(f"{nm:14s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {st[0]:5.1f}     | " + ' | '.join(out) + f" | {sw:11s} | {dz}")
print(f"A. Whole strategy, six funds, Jul 2007 - {B.dates[-1]}")
table(dict(panic=0), dict(panic=.5), '2007-07-02', '9999', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')])
d = json.load(open(os.path.join(B.CACHE, 'GSPC_long.json')))['chart']['result'][0]
gs = {(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if v}
tb = {r[0][:7]: float(r[1]) for r in list(csv.reader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'TB3MS.csv'))))[1:] if r[1] not in ('', '.')}
early = {'1927': 3.3, '1928': 3.9, '1929': 4.4, '1930': 2.2, '1931': 1.4, '1932': 0.9, '1933': 0.5}
dates = [x for x in sorted(gs) if x <= '2007-06-29']; n = len(dates)
C = np.array([tb.get(x[:7], early.get(x[:4], 3.0)) / 100 / 252 for x in dates]); dv = np.array([(.045 if x < '1960' else .03) / 252 for x in dates])
p = np.array([gs[x] for x in dates]); r1 = np.r_[0, p[1:] / p[:-1] - 1] + dv; r2 = 2 * r1 - C - 0.009 / 252
B.dates, B.n, B.C = dates, n, C; B.X = {'SPY': np.cumprod(1 + r1), 'SSO': np.cumprod(1 + r2), 'IEF': np.cumprod(1 + C)}; B.X['VTI'] = B.X['SPY']; B.R = {s: np.r_[0, v[1:] / v[:-1] - 1] for s, v in B.X.items()}; B.DY = {s: np.zeros(n) for s in B.X}
c = np.cumsum(np.insert(B.X['SPY'], 0, 0)); B.sma = np.full(n, np.nan); B.sma[199:] = (c[200:] - c[:-200]) / 200
B.me = [i for i in range(n - 1) if dates[i][:7] != dates[i + 1][:7]]; B.mes = set(B.me); B.mi = {i: k for k, i in enumerate(B.me)}; B.PANIC = np.zeros(n, bool)
lr_ = np.log(1 + B.R['SPY']); B._vol = np.full(n, np.nan)
for i in range(31, n): B._vol[i] = max(lr_[i-9:i+1].std(ddof=1), lr_[i-29:i+1].std(ddof=1)) * 252 ** .5
X = dict(panic=0, rot='none')
print("\nB. Trend half alone, 1960 - Jun 2007"); table(X, X, '1960-01-04', '2007-06-29', [('1960-01-04', '1983-12-30'), ('1984-01-03', '2007-06-29')])
print("\nC. Trend half alone, 1929 - 1959"); table(X, X, '1929-01-02', '1959-12-31', [('1929-01-02', '1942-12-31'), ('1943-01-04', '1959-12-31')])
