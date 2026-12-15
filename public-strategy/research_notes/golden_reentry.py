"""2026-12-15, owner: "test golden cross for re-entry". Logged before: the 50/200 cross as the whole trend signal
(rejected, -59% drawdown), quicker and harder re-entry levels (level or behind). Not tested: keeping the live exit
(-2.5% below the 200-day) and using the golden cross only to get back in. Named before running; 50- and 200-day
averages of SPY's adjusted price, exit always at -2.5%:
  live          re-enter above +2.5%
  gc and        re-enter above +2.5% only while the 50-day is above the 200-day (later)
  gc or         re-enter above +2.5%, or on the day the 50-day crosses above the 200-day with SPY above the 200-day (earlier)
  gc after dc   if a death cross happened since the exit, wait for the golden cross (SPY above the 200-day); else +2.5%
  gc state 0    re-enter once SPY is above the 200-day and the 50-day is above the 200-day (no band on the way in)
  gc only       re-enter only on 50-day above 200-day with SPY above the 200-day, exit at -2.5% or on a death cross
Whole strategy (six funds, 2.5% band) Jul 2007 on; trend half alone 1960 - Jun 2007 and 1929 - 1959. Paired block
bootstrap against live. Run: PUB_CACHE=<dir> PUB_END=<date> python3 golden_reentry.py"""
import os, json, csv, datetime as dt
import numpy as np, better as B
def signal(mode='live'):
    x = B.X['SPY']; cs = np.cumsum(np.insert(x, 0, 0)); m50 = np.full(B.n, np.nan); m50[49:] = (cs[50:] - cs[:-50]) / 50
    g = x / B.sma - 1; up = m50 > B.sma; on = None; out = [None] * B.n; dc = False
    for i in range(B.n):
        if np.isnan(g[i]): continue
        gx = bool(up[i]) and not bool(up[i-1])
        if on is None: on = g[i] > .025
        elif on:
            if g[i] < -.025 or (mode == 'gc only' and not up[i]): on = False; dc = not up[i]
        else:
            if not up[i]: dc = True
            if mode == 'live': e = g[i] > .025
            elif mode == 'gc and': e = g[i] > .025 and up[i]
            elif mode == 'gc or': e = g[i] > .025 or (gx and g[i] > 0)
            elif mode == 'gc after dc': e = (up[i] and g[i] > 0) if dc else g[i] > .025
            elif mode == 'gc state 0': e = up[i] and g[i] > 0
            elif mode == 'gc only': e = up[i] and g[i] > 0
            if e: on = True; dc = False
        out[i] = on
    return out
class S(B.Live):
    def __init__(s, mode='live', **k): super().__init__(**k); s.sig = signal(mode)
    def step(s, i):
        tr = False; new = s.sig[i]
        if new is not None and new != s.on: s.on = new; tr = True
        hold = B.sma[i]; B.sma[i] = np.nan
        try: tr = super().step(i) or tr
        finally: B.sma[i] = hold
        return tr
V = [(m, dict(mode=m)) for m in ('live', 'gc and', 'gc or', 'gc after dc', 'gc state 0', 'gc only')]
def table(extra, start, end, halves):
    lr = lambda mk: np.diff(np.log(np.r_[1.0, B.sim(mk, start=start, end=end)[0]])); base = lr(lambda: S(**extra)); m = len(base); rng = np.random.default_rng(7); BL = 63; K = 4000
    idx = (rng.integers(0, m, (K, m // BL + 1))[:, :, None] + np.arange(BL)[None, None, :]).reshape(K, -1)[:, :m] % m
    print(f"{'':14s}| before tax: CAGR Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{a[:4]}-{b[:4]} pre/after  DD" for a, b in halves) + " | switches/yr  avg SSO holding, sessions | vs live: diff  s.e.  ahead in")
    for nm, k in V:
        mk = lambda: S(**extra, **k); a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1]); out = []
        for x, y in halves:
            p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
        sg = [x for i, x in enumerate(signal(k['mode'])) if start <= B.dates[i] <= end and x is not None]
        sw = sum(p_ != q_ for p_, q_ in zip(sg, sg[1:])); ent = max(1, sum((not p_) and q_ for p_, q_ in zip(sg, sg[1:])) + (1 if sg[0] else 0))
        d = np.diff(np.log(np.r_[1.0, a[0]])) - base; bt = d[idx].mean(axis=1) * 252
        print(f"{nm:14s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {st[0]:5.1f}     | " + ' | '.join(out) + f" | {sw / (len(sg) / 252):4.1f}         {sum(sg) / ent:5.0f}                   | {d.mean() * 25200:+5.2f} {bt.std() * 100:5.2f}  {(bt > 0).mean():4.0%}")
print(f"A. Whole strategy, six-fund rotation, Jul 2007 - {B.dates[-1]}")
table(dict(band=.025, panic=.5), '2007-07-02', '9999', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')])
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
print("\nB. Trend half alone, 1960 - Jun 2007 (T-bill from FRED here, so live differs by 0.1 from the ^IRX runs)")
table(dict(band=.025, panic=0, rot='none'), '1960-01-04', '2007-06-29', [('1960-01-04', '1983-12-30'), ('1984-01-03', '2007-06-29')])
print("\nC. Trend half alone, 1929 - 1959")
table(dict(band=.025, panic=0, rot='none'), '1929-01-02', '1959-12-31', [('1929-01-02', '1942-12-31'), ('1943-01-04', '1959-12-31')])
