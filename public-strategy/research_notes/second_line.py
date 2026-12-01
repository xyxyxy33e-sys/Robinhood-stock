"""2026-12-01, owner: "what about a second dma line". The 50-day line is already logged as rejected (seven rules, incl.
golden cross). Here: a second, slower or mid-length line next to the 200-day, each with the same 2% band. Named before
running; N = 100, 150, 300 sessions; live rules otherwise:
  splitN   half the trend half follows the 200-day, half follows the N-day (each SSO at the vol-target size, else fallback)
  andN     SSO only while SPY is above BOTH lines
  orN      SSO while SPY is above EITHER line
Part B: the trend half alone on 1960 - Jun 2007 (built 2x S&P)."""
import os, sys, json, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
def line(N, ema=False):
    x = B.X['SPY']; c = np.cumsum(np.insert(x, 0, 0)); m = np.full(B.n, np.nan); m[N - 1:] = (c[N:] - c[:-N]) / N
    if ema:                                   # EMA with span N (alpha 2/(N+1)), seeded with the first N-day SMA
        k = 2 / (N + 1)
        for i in range(N, B.n): m[i] = m[i - 1] + k * (x[i] - m[i - 1])
    g = x / m - 1; on = None; out = [None] * B.n
    for i in range(B.n):
        if np.isnan(g[i]) or np.isnan(B.sma[i]): continue
        on = (g[i] > .02) if on is None else ((g[i] > -.02) if on else (g[i] > .02)); out[i] = on
    return out
class S(B.Live):
    def __init__(s, rule=None, **k):
        super().__init__(**k); e = bool(rule) and rule.startswith('e'); rule = rule[1:] if e else rule       # 'e' prefix: the second line is an EMA; 'main' + N: one EMA line in place of the 200-day SMA
        s.mode = rule.rstrip('0123456789') if rule else None; N = int(rule[len(s.mode):]) if rule else 200
        if s.mode == 'main': s.a = line(N, True); s.b = s.a; s.mode = None
        else: s.a = line(200); s.b = line(N, e) if rule else s.a
        s.m = 1.0
    def step(s, i):
        tr = False; a, b = s.a[i], s.b[i]
        if a is not None:
            a = bool(a); b = a if b is None else bool(b)
            new = a if not s.mode else (a and b) if s.mode == 'and' else (a or b); m = (int(a) + int(b)) / 2 if s.mode == 'split' and new else 1.0
            if new != s.on: s.on = new; tr = True
            if m != s.m: s.m = m; tr = True
        hold = B.sma[i]; B.sma[i] = np.nan
        try: tr = super().step(i) or tr
        finally: B.sma[i] = hold
        return tr
    def target(s):
        t = super().target()
        if s.on and s.m < 1 and 'SSO' in t:
            th = 0.5 if s.rot_kind != 'none' else 1.0; t['SSO'] *= s.m
            if s.iefok: t['IEF'] = t.get('IEF', 0) + th * (1 - s.m)
        return t
RULES = tuple(f"{m}{n}" for n in os.environ.get('LINES', '100,150,300').split(',') for m in ('split', 'and', 'or')) if not os.environ.get('EMA') else tuple(f'emain{n}' for n in ('100', '150', '200', '250', '300')) + tuple(f"e{m}{n}" for n in os.environ['EMA'].split(',') for m in ('split', 'and', 'or'))   # LINES=10,15,20,30,50: owner's second run, same day
def table(extra, start, end, halves):
    print(f"{'':10s}| before tax: CAGR Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{a[:4]}-{b[:4]} pre/after" for a, b in halves) + " | trade days/yr")
    for nm, k in [('live', {})] + [(r, dict(rule=r)) for r in RULES]:
        mk = lambda: S(band=.02, **{**dict(panic=.5), **extra, **k})
        a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1])
        h = [B.stats(*B.sim(mk, start=x, end=y, tax=tx)[:2])[0] for x, y in halves for tx in (False, True)]
        print(f"{nm:10s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {st[0]:5.1f}     | " + ' | '.join(f"{h[2*j]:5.1f} / {h[2*j+1]:5.1f}     " for j in range(len(halves))) + f" | {a[2] / (len(a[1]) / 252):5.1f}")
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
print("\nB. Trend half alone, 1960 - Jun 2007")
table(dict(panic=0, rot='none'), '1960-01-04', '2007-06-29', [('1960-01-04', '1983-12-30'), ('1984-01-03', '2007-06-29')])
