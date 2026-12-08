"""2026-12-08, owner: "test the 4% band on the six-fund list" (VNQ left the rotation today). Logged before, on seven
funds: 4% was 13.6% / 0.87 / -17.5%, 9.6% after tax against 13.1% / 9.0% for 2%, and 14.8% against 14.1% on 1960-2007,
0.1 to 0.2 behind in the first half of each period; the order 4 > 2 > 2.5 > 3 called noise. Here: bands 2 / 2.5 / 3 /
3.5 / 4 / 4.5 / 5 / 6 on the six-fund list, with the paired block bootstrap of noise_band.py against 2%. The long
history has no rotation half, so it is the same as before; repeated for the fuller set of widths.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 band4_six.py"""
import os, json, datetime as dt
import numpy as np, better as B
BANDS = (.02, .025, .03, .035, .04, .045, .05, .06)
def lr(mk, **k): a = B.sim(mk, **k); return np.diff(np.log(np.r_[1.0, a[0]]))
def table(extra, start, end, halves):
    base = lr(lambda: B.Live(band=.02, **extra), start=start, end=end); n = len(base); rng = np.random.default_rng(7); BL = 63; K = 4000
    idx = (rng.integers(0, n, (K, n // BL + 1))[:, :, None] + np.arange(BL)[None, None, :]).reshape(K, -1)[:, :n] % n
    print(f"{'band':6s}| before tax: CAGR Sharpe MaxDD worst yr | after tax CAGR MaxDD | " + ' | '.join(f"{a[:4]}-{b[:4]} pre/after  DD" for a, b in halves) + " | switches/yr | vs 2%: diff  s.e.  90% interval    ahead in")
    for b_ in BANDS:
        mk = lambda: B.Live(band=b_, **extra); a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1]); out = []
        for x, y in halves:
            p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
        g = B.X['SPY'] / B.sma - 1; on = None; s = []
        for i, x in enumerate(g):
            if not np.isnan(x): on = (x > b_) if on is None else ((x > -b_) if on else (x > b_))
            if start <= B.dates[i] <= end and on is not None: s.append(on)
        sw = sum(p_ != q_ for p_, q_ in zip(s, s[1:])) / (len(s) / 252)
        d = np.diff(np.log(np.r_[1.0, a[0]])) - base; bt = d[idx].mean(axis=1) * 252
        print(f"{b_ * 100:4.1f}% | {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {st[0]:5.1f} {st[2]:6.1f}       | " + ' | '.join(out) + f" | {sw:4.1f}        | {d.mean() * 25200:+5.2f} {bt.std() * 100:5.2f}  {np.percentile(bt, 5) * 100:+5.2f} to {np.percentile(bt, 95) * 100:+5.2f}   {(bt > 0).mean():4.0%}")
print(f"A. Whole strategy, six-fund rotation, Jul 2007 - {B.dates[-1]}")
table(dict(panic=.5), '2007-07-02', '9999', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')])
d = json.load(open(os.path.join(B.CACHE, 'GSPC_long.json')))['chart']['result'][0]
gs = {(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if v}
irx = B._raw('^IRX'); dates = [x for x in sorted(gs) if '1958-06-01' <= x <= '2007-06-29']; n = len(dates); y = 3.0; C = np.zeros(n)
for i, x in enumerate(dates): y = irx.get(x, y); C[i] = y / 100 / 252
p = np.array([gs[x] for x in dates]); r1 = np.r_[0, p[1:] / p[:-1] - 1] + 0.03 / 252; r2 = 2 * r1 - C - 0.009 / 252
B.dates, B.n, B.C = dates, n, C; B.X = {'SPY': np.cumprod(1 + r1), 'SSO': np.cumprod(1 + r2), 'IEF': np.cumprod(1 + C)}; B.X['VTI'] = B.X['SPY']; B.R = {s: np.r_[0, v[1:] / v[:-1] - 1] for s, v in B.X.items()}; B.DY = {s: np.zeros(n) for s in B.X}
c = np.cumsum(np.insert(B.X['SPY'], 0, 0)); B.sma = np.full(n, np.nan); B.sma[199:] = (c[200:] - c[:-200]) / 200
B.me = [i for i in range(n - 1) if dates[i][:7] != dates[i + 1][:7]]; B.mes = set(B.me); B.mi = {i: k for k, i in enumerate(B.me)}; B.PANIC = np.zeros(n, bool)
lr_ = np.log(1 + B.R['SPY']); B._vol = np.full(n, np.nan)
for i in range(31, n): B._vol[i] = max(lr_[i-9:i+1].std(ddof=1), lr_[i-29:i+1].std(ddof=1)) * 252 ** .5
print("\nB. Trend half alone, 1960 - Jun 2007")
table(dict(panic=0, rot='none'), '1960-01-04', '2007-06-29', [('1960-01-04', '1983-12-30'), ('1984-01-03', '2007-06-29')])
