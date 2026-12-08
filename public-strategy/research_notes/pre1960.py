"""2026-12-08, owner: "And is there longer history to test?". The S&P index has daily closes from 30 Dec 1927; the
long runs so far start in 1960 only because the T-bill series used (^IRX) does. Here 1929 - 1959 is added as a period
no rule was ever fitted on: cash from FRED TB3MS (monthly 3-month bill rate, 1934 on; 1928-1933 set by year from the
historical record: 3.9, 4.4, 2.2, 1.4, 0.9, 0.5%), dividends 4.5% a year before 1960 (the index is price only), 2x built
as before (2 x daily return - bill rate - 0.9%), 5bp a side. The trend half alone: no rotation, no panic leg.
Bands 2% to 6%, the rule unlevered, and the index held. Caveats: daily data of the 1930s is index closes nobody
could trade at, a 2x daily-reset fund did not exist, and the 1929-32 fall is one event.
Run: PUB_CACHE=<dir> python3 pre1960.py"""
import os, json, csv, datetime as dt
import numpy as np, better as B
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
def lr(mk, **k): a = B.sim(mk, **k); return np.diff(np.log(np.r_[1.0, a[0]]))
def table(start, end, halves):
    X = dict(panic=0, rot='none'); base = lr(lambda: B.Live(band=.02, **X), start=start, end=end); m = len(base); rng = np.random.default_rng(7); BL = 63; K = 4000
    idx = (rng.integers(0, m, (K, m // BL + 1))[:, :, None] + np.arange(BL)[None, None, :]).reshape(K, -1)[:, :m] % m
    print(f"{'':12s}| before tax: CAGR Sharpe MaxDD worst yr | after tax CAGR | " + ' | '.join(f"{a[:4]}-{b[:4]} CAGR  DD" for a, b in halves) + " | trades/yr | vs 2% band: diff  s.e.  ahead in")
    rows = [(f"band {b_ * 100:.1f}%", (lambda b_=b_: B.Live(band=b_, **X))) for b_ in (.02, .025, .03, .035, .04, .045, .05, .06)]
    rows += [('no vol tgt', lambda: B.Live(band=.02, vt=None, **X)), ('1x rule', lambda: B.Live(band=.02, lev1x=True, **X)), ('index held', lambda: B.Static({'SPY': 1.0})), ('2x held', lambda: B.Static({'SSO': 1.0}))]
    for nm, mk in rows:
        a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1])
        out = [f"{p_[0]:5.1f} {p_[2]:6.1f}     " for p_ in (B.stats(*B.sim(mk, start=x, end=y)[:2]) for x, y in halves)]
        dd = np.diff(np.log(np.r_[1.0, a[0]])) - base; bt = dd[idx].mean(axis=1) * 252
        print(f"{nm:12s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {st[0]:5.1f}          | " + ' | '.join(out) + f" | {a[2] / (len(a[1]) / 252):4.1f}      | {dd.mean() * 25200:+5.2f} {bt.std() * 100:5.2f}  {(bt > 0).mean():4.0%}")
print("A. 1929 - 1959 (never used before)"); table('1929-01-02', '1959-12-31', [('1929-01-02', '1942-12-31'), ('1943-01-04', '1959-12-31')])
print("\nB. 1929 - Jun 2007, the whole long history"); table('1929-01-02', '2007-06-29', [('1929-01-02', '1959-12-31'), ('1960-01-04', '2007-06-29')])
a = B.sim(lambda: B.Live(band=.02, panic=0, rot='none'), start='1929-01-02', end='1959-12-31'); h = B.sim(lambda: B.Static({'SPY': 1.0}), start='1929-01-02', end='1959-12-31'); ds = list(a[1])
print("\ncalendar years 1929-1942, live trend rule / index held"); na, nh = np.r_[1.0, a[0]], np.r_[1.0, h[0]]
print('  '.join(f"{y}: {na[ix[-1] + 1] / na[ix[0]] - 1:+.0%} / {nh[ix[-1] + 1] / nh[ix[0]] - 1:+.0%}" for y in map(str, range(1929, 1943)) for ix in [[k for k, d_ in enumerate(ds) if d_[:4] == y]]))
