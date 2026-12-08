"""2026-12-08, owner: "What about spy when trend is off than sso when its on". Logged before: 1x in place of SSO at
various times while the trend is ON (rejected), and a held SPY half (spy_half.py). New here: 1x S&P in place of cash
/ bonds while the trend is OFF. Three readings, named before running (SSO keeps its vol target; no panic leg, since
the off state already holds stock):
  trend_spy   trend half: SSO when on, SPY when off (no IEF / BOXX fallback); rotation half as live
  all         whole account: SSO when on, SPY when off; no rotation
  half_spy    trend half as live (SSO / IEF or BOXX / panic leg); the other half SSO when on, SPY when off
Part B: 'all' against the live trend half alone on 1960 - Jun 2007 (S&P index as the 1x fund, 2x built).
Run: PUB_CACHE=<dir> PUB_END=<date> python3 spy_off.py"""
import os, json, datetime as dt
import numpy as np, better as B
class T(B.Live):
    def __init__(s, kind, **k):
        s.kind = kind; super().__init__(**{**k, **(dict(panic=0) if kind != 'half_spy' else {}), **(dict(rot='none') if kind != 'trend_spy' else {})})
    def target(s):
        t = super().target()
        if s.on is None: return t
        if s.kind == 'trend_spy':
            if not s.on: t.pop('IEF', None) if 'IEF' not in s.rot else None; t['SPY'] = t.get('SPY', 0) + .5
        elif s.kind == 'all':
            if not s.on: t = {'SPY': 1.0}
        else:
            t = {k: v * .5 for k, v in t.items()}
            if s.on: t['SSO'] = t.get('SSO', 0) + .5 * s.vsp
            else: t['SPY'] = t.get('SPY', 0) + .5
        return t
def table(rows, start, end, halves):
    print(f"{'':11s}| before tax: CAGR Sharpe MaxDD worst yr | after tax CAGR MaxDD | " + ' | '.join(f"{a[:4]}-{b[:4]} pre/after  DD" for a, b in halves) + " | trade days/yr")
    for nm, mk in rows:
        a = B.sim(mk, start=start, end=end); b = B.sim(mk, start=start, end=end, tax=True); sa, sb = B.stats(a[0], a[1]), B.stats(b[0], b[1]); out = []
        for x, y in halves:
            p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
        print(f"{nm:11s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {sb[0]:5.1f} {sb[2]:6.1f}       | " + ' | '.join(out) + f" | {a[2] / (len(a[1]) / 252):4.1f}")
L = dict(band=.02, panic=.5)
print(f"A. Jul 2007 - {B.dates[-1]}")
table([('live', lambda: B.Live(**L)), ('trend_spy', lambda: T('trend_spy', **L)), ('all', lambda: T('all', **L)), ('half_spy', lambda: T('half_spy', **L)),
       ('trend only', lambda: B.Live(rot='none', **L)), ('spy held', lambda: B.Static({'SPY': 1.0}))], '2007-07-02', '9999', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')])
print("\ncalendar years, before tax"); res = {nm: B.sim(mk) for nm, mk in [('live', lambda: B.Live(**L)), ('trend_spy', lambda: T('trend_spy', **L)), ('all', lambda: T('all', **L)), ('spy held', lambda: B.Static({'SPY': 1.0}))]}
ds = list(res['live'][1]); print('year  ' + ''.join(f"{n:>11s}" for n in res))
for y in sorted({d[:4] for d in ds}):
    ix = [k for k, d in enumerate(ds) if d[:4] == y]; print(y + '  ' + ''.join(f"{np.r_[1.0, a[0]][ix[-1] + 1] / np.r_[1.0, a[0]][ix[0]] - 1:+11.1%}" for a in res.values()))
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
print("\nB. 1960 - Jun 2007, no rotation half on either side")
table([('trend only', lambda: B.Live(rot='none', band=.02, panic=0)), ('all', lambda: T('all', band=.02)), ('S&P held', lambda: B.Static({'SPY': 1.0}))], '1960-01-04', '2007-06-29', [('1960-01-04', '1983-12-30'), ('1984-01-03', '2007-06-29')])
