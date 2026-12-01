"""2026-12-01, owner: "look into any take profit trigger will be fit". Live rules otherwise (2% band, panic leg 50%,
vol target 30%). The live strategy has no take-profit: SSO is sold on the trend turning off, a vol-target step, or
the 20% drift reset. (Logged before and rejected: a 1x middle step by distance from the 200-day; 1x during a dip.)
Named before running. Each rule scales the SSO weight while the trend is on; what is sold sits in cash:
  gain20h / gain30h / gain50h   once SSO is up 20/30/50% from its close on the day the trend turned on, hold HALF
                                 the SSO until the trend next turns off
  gain30a                       the same at +30%, selling ALL of it
  ladder20                      sell a quarter of the SSO at each +20%, +40%, +60% from entry
  ext10 / ext15                 half SSO while SPY is more than 10/15% above its 200-day (back to full 3 points lower)
  rsi75                         half SSO from SPY's 14-day RSI above 75 until it is back under 55
  trail10 / trail15             sell ALL the SSO once it closes 10/15% below its highest close since entry; back in
                                 when SPY closes above its level at that high, or at the next trend-on
Part B: the trend half alone on 1960 - Jun 2007 (built 2x S&P, as dip_1x.py)."""
import os, sys, json, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
def rsi14(x):
    d = np.diff(x, prepend=x[0]); up = np.where(d > 0, d, 0.0); dn = np.where(d < 0, -d, 0.0); au = ad = 0.0; out = np.full(len(x), 50.0)
    for i in range(1, len(x)):
        au = (au * 13 + up[i]) / 14; ad = (ad * 13 + dn[i]) / 14
        if i > 14 and ad > 0: out[i] = 100 - 100 / (1 + au / ad)
        elif i > 14: out[i] = 100.0
    return out
class T(B.Live):
    def __init__(s, rule=None, **k):
        super().__init__(**k); s.rule = rule; s.m = 1.0; s.entry = None; s.peak = None; s.peakspy = None; s.out = False; s.flag = False
    def step(s, i):
        was = s.on; tr = super().step(i); r = s.rule; p = B.X['SSO'][i]; m = 1.0
        if s.on and not was: s.entry = p; s.peak = p; s.peakspy = B.X['SPY'][i]; s.out = False; s.flag = False; s.m = 1.0
        if s.on and r:
            g = p / s.entry - 1
            if r.startswith('gain'):
                x = int(r[4:6]) / 100
                if g >= x: s.flag = True
                m = (0.0 if r.endswith('a') else 0.5) if s.flag else 1.0
            elif r == 'ladder20':
                lvl = max(getattr(s, 'lvl', 0) if s.flag else 0, min(3, int(g / 0.20))); s.lvl = lvl; s.flag = lvl > 0; m = 1 - 0.25 * lvl
            elif r.startswith('ext'):
                x = int(r[3:]) / 100; e = B.X['SPY'][i] / B.sma[i] - 1
                if e > x: s.flag = True
                elif e < x - 0.03: s.flag = False
                m = 0.5 if s.flag else 1.0
            elif r == 'rsi75':
                if B.RSI[i] > 75: s.flag = True
                elif B.RSI[i] < 55: s.flag = False
                m = 0.5 if s.flag else 1.0
            elif r.startswith('trail'):
                x = int(r[5:]) / 100
                if not s.out:
                    if p > s.peak: s.peak = p; s.peakspy = B.X['SPY'][i]
                    if p / s.peak - 1 <= -x: s.out = True
                elif B.X['SPY'][i] > s.peakspy: s.out = False; s.peak = p; s.peakspy = B.X['SPY'][i]
                m = 0.0 if s.out else 1.0
        if not s.on: m = 1.0
        if m != s.m:
            s.m = m
            if s.on: tr = True
        return tr
    def target(s):
        t = super().target()
        if s.on and 'SSO' in t and s.m != 1.0:
            t['SSO'] *= s.m
            if t['SSO'] <= 0: t.pop('SSO')
        return t
RULES = ('gain20h', 'gain30h', 'gain50h', 'gain30a', 'ladder20', 'ext10', 'ext15', 'rsi75', 'trail10', 'trail15')
def table(extra, start, end, halves):
    print(f"{'':10s}| before tax: CAGR Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{a[:4]}-{b[:4]} pre/after" for a, b in halves) + " | trade days/yr | trend-on days trimmed")
    for nm, k in [('live', {})] + [(r, dict(rule=r)) for r in RULES]:
        mk = lambda: T(band=.02, **{**dict(panic=.5), **extra, **k})
        a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1])
        h = [B.stats(*B.sim(mk, start=x, end=y, tax=tx)[:2])[0] for x, y in halves for tx in (False, True)]
        s = mk(); one = tot = 0
        for i in range(200, B.n):
            s.step(i)
            if start <= B.dates[i] <= end and s.on: tot += 1; one += s.m < 1
        print(f"{nm:10s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {st[0]:5.1f}     | " + ' | '.join(f"{h[2*j]:5.1f} / {h[2*j+1]:5.1f}     " for j in range(len(halves))) + f" | {a[2] / (len(a[1]) / 252):5.1f}         | {one / max(tot, 1):4.0%}")
B.RSI = rsi14(B.X['SPY'])
print("A. Whole strategy, Jul 2007 - 19 Nov 2026")
table({}, '2007-07-02', '9999', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')])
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
B.RSI = rsi14(B.X['SPY'])
print("\nB. Trend half alone, 1960 - Jun 2007")
table(dict(panic=0, rot='none'), '1960-01-04', '2007-06-29', [('1960-01-04', '1983-12-30'), ('1984-01-03', '2007-06-29')])
