"""2026-12-09, owner: "Also I want uneven band maybe, lock down profit early". Logged before: harder in (+3/+4 in,
-2 out), slower out (+2 in, -3/-4 out), quicker in (+1/0 in), take-profits and trailing stops on SSO (all rejected or
level). Not tested: a TIGHTER sell side, i.e. selling earlier. Named before running; buy level / sell level are SPY
against its 200-day average, live is +2 / -2:
  +2/-1, +2/0, +2/+1     sell when SPY closes less than 1% below the average / below the average / below +1%
  +3/-1, +3/0, +4/0      the same with a higher buy level, so the gap between the two stays 3 to 4 points
  +2.5/-1.5              a slightly tighter sell on the 2.5% width
  ratchet 5>0, 8>0, 10>0, 10>+2   sell at -2% as now, but once SPY has closed 5 / 8 / 10% above the average during
                         the holding, the sell level moves up to the average itself (or to +2%): a profit lock
Whole strategy (six funds) Jul 2007 on; trend half alone 1960 - Jun 2007 and 1929 - 1959. Paired block bootstrap
against live as in noise_band.py. Run: PUB_CACHE=<dir> PUB_END=<date> python3 uneven_band.py"""
import os, json, csv, datetime as dt
import numpy as np, better as B
def signal(i_, o_, rat=None):
    g = B.X['SPY'] / B.sma - 1; on = None; out = [None] * B.n; hi = False
    for i in range(B.n):
        if np.isnan(g[i]): continue
        if on is None: on = g[i] > i_; hi = False
        elif on:
            if rat and g[i] >= rat[0]: hi = True
            if g[i] < (rat[1] if (rat and hi) else o_): on = False; hi = False
        elif g[i] > i_: on = True; hi = False
        out[i] = on
    return out
class S(B.Live):
    def __init__(s, io=(.02, -.02), rat=None, **k): super().__init__(**k); s.sig = signal(io[0], io[1], rat)
    def step(s, i):
        tr = False; new = s.sig[i]
        if new is not None and new != s.on: s.on = new; tr = True
        hold = B.sma[i]; B.sma[i] = np.nan
        try: tr = super().step(i) or tr
        finally: B.sma[i] = hold
        return tr
V = [('live +2/-2', {}), ('+2/-1', dict(io=(.02, -.01))), ('+2/0', dict(io=(.02, 0.0))), ('+2/+1', dict(io=(.02, .01))), ('+3/-1', dict(io=(.03, -.01))), ('+3/0', dict(io=(.03, 0.0))),
     ('+4/0', dict(io=(.04, 0.0))), ('+2.5/-1.5', dict(io=(.025, -.015))), ('ratchet 5>0', dict(rat=(.05, 0.0))), ('ratchet 8>0', dict(rat=(.08, 0.0))),
     ('ratchet 10>0', dict(rat=(.10, 0.0))), ('ratchet 10>+2', dict(rat=(.10, .02)))]
def table(extra, start, end, halves):
    lr = lambda mk: np.diff(np.log(np.r_[1.0, B.sim(mk, start=start, end=end)[0]])); base = lr(lambda: S(**extra)); m = len(base); rng = np.random.default_rng(7); BL = 63; K = 4000
    idx = (rng.integers(0, m, (K, m // BL + 1))[:, :, None] + np.arange(BL)[None, None, :]).reshape(K, -1)[:, :m] % m
    print(f"{'':14s}| before tax: CAGR Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{a[:4]}-{b[:4]} pre/after  DD" for a, b in halves) + " | switches/yr  avg SSO holding, sessions | vs live: diff  s.e.  ahead in")
    for nm, k in V:
        mk = lambda: S(**extra, **k); a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1]); out = []
        for x, y in halves:
            p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
        sg = [x for i, x in enumerate(signal(*k.get('io', (.02, -.02)), k.get('rat'))) if start <= B.dates[i] <= end and x is not None]
        sw = sum(p_ != q_ for p_, q_ in zip(sg, sg[1:])); ent = max(1, sum((not p_) and q_ for p_, q_ in zip(sg, sg[1:])) + (1 if sg[0] else 0))
        d = np.diff(np.log(np.r_[1.0, a[0]])) - base; bt = d[idx].mean(axis=1) * 252
        print(f"{nm:14s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {st[0]:5.1f}     | " + ' | '.join(out) + f" | {sw / (len(sg) / 252):4.1f}         {sum(sg) / ent:5.0f}                   | {d.mean() * 25200:+5.2f} {bt.std() * 100:5.2f}  {(bt > 0).mean():4.0%}")
print(f"A. Whole strategy, six-fund rotation, Jul 2007 - {B.dates[-1]}")
table(dict(band=.02, panic=.5), '2007-07-02', '9999', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')])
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
table(dict(band=.02, panic=0, rot='none'), '1960-01-04', '2007-06-29', [('1960-01-04', '1983-12-30'), ('1984-01-03', '2007-06-29')])
print("\nC. Trend half alone, 1929 - 1959")
table(dict(band=.02, panic=0, rot='none'), '1929-01-02', '1959-12-31', [('1929-01-02', '1942-12-31'), ('1943-01-04', '1959-12-31')])
