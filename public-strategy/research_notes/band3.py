"""2026-12-02, owner: "test a 3% band" (buy above +3%, sell below -3%). Logged 2026-11-20 under the rules of that day
(12.9% / 0.83 / -20.0%, 9.0% after tax; worse than 2% and 4% on 1960-2007). Re-run here under today's rules (panic leg
50%, vol-target buffer), with 2.5% and 4% beside it to show whether 3% sits on a smooth curve.
Part B: trend half alone, 1960 - Jun 2007 (built 2x S&P)."""
import os, sys, json, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
def switches(band, start, end):
    on = None; k = 0; days = 0
    for i in range(B.n):
        if np.isnan(B.sma[i]): continue
        g = B.X['SPY'][i] / B.sma[i] - 1; new = (g > band) if on is None else ((g > -band) if on else (g > band))
        if start <= B.dates[i] <= end:
            days += 1; k += (on is not None and new != on)
        on = new
    return k / (days / 252)
def table(extra, start, end, halves):
    print(f"{'band':6s}| before tax: CAGR Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{a[:4]}-{b[:4]} pre/after" for a, b in halves) + " | switches/yr")
    for b in (.02, .025, .03, .04):
        mk = lambda: B.Live(band=b, **{**dict(panic=.5), **extra})
        a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1])
        h = [B.stats(*B.sim(mk, start=x, end=y, tax=tx)[:2])[0] for x, y in halves for tx in (False, True)]
        print(f"{b:5.1%}{' live' if b == .02 else '     '}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}       | {st[0]:5.1f}     | " + ' | '.join(f"{h[2*j]:5.1f} / {h[2*j+1]:5.1f}     " for j in range(len(halves))) + f" | {switches(b, start, end):4.1f}")
print("A. Whole strategy, Jul 2007 - 19 Nov 2026")
table({}, '2007-07-02', '9999', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')])
g = B.X['SPY'][-1] / B.sma[-1] - 1; on2 = on3 = None
for i in range(B.n):
    if np.isnan(B.sma[i]): continue
    q = B.X['SPY'][i] / B.sma[i] - 1
    on2 = (q > .02) if on2 is None else ((q > -.02) if on2 else (q > .02)); on3 = (q > .03) if on3 is None else ((q > -.03) if on3 else (q > .03))
print(f"   state on {B.dates[-1]}: 2% band {'on' if on2 else 'off'}, 3% band {'on' if on3 else 'off'}")
d = json.load(open(os.path.join(B.CACHE, 'GSPC_long.json')))['chart']['result'][0]
gs = {(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if v}
irx = B._raw('^IRX'); dates = [x for x in sorted(gs) if '1958-06-01' <= x <= '2007-06-29']; n = len(dates); y = 3.0; C = np.zeros(n)
for i, x in enumerate(dates): y = irx.get(x, y); C[i] = y / 100 / 252
p = np.array([gs[x] for x in dates]); r1 = np.r_[0, p[1:] / p[:-1] - 1] + 0.03 / 252; r2 = 2 * r1 - C - 0.009 / 252
B.dates, B.n, B.C = dates, n, C; B.X = {'SPY': np.cumprod(1 + r1), 'SSO': np.cumprod(1 + r2), 'IEF': np.cumprod(1 + C)}; B.X['VTI'] = B.X['SPY']; B.R = {s: np.r_[0, v[1:] / v[:-1] - 1] for s, v in B.X.items()}; B.DY = {s: np.zeros(n) for s in B.X}
c = np.cumsum(np.insert(B.X['SPY'], 0, 0)); B.sma = np.full(n, np.nan); B.sma[199:] = (c[200:] - c[:-200]) / 200
B.me = [i for i in range(n - 1) if dates[i][:7] != dates[i + 1][:7]]; B.mes = set(B.me); B.mi = {i: k for k, i in enumerate(B.me)}; B.PANIC = np.zeros(n, bool)
lr = np.log(1 + B.R['SPY']); B._vol = np.full(n, np.nan)
for i in range(31, n): B._vol[i] = max(lr[i-9:i+1].std(ddof=1), lr[i-29:i+1].std(ddof=1)) * 252 ** .5
print("\nB. Trend half alone, 1960 - Jun 2007")
table(dict(panic=0, rot='none'), '1960-01-04', '2007-06-29', [('1960-01-04', '1983-12-30'), ('1984-01-03', '2007-06-29')])
