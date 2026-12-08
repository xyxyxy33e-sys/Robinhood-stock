"""2026-12-01, owner: "any rules can be found from this?" (the SSO holdings study, hold_periods.py). The study's
patterns point at three untested families; symmetric bands, a size cut after re-entry and take-profits are already
logged. Named before running; live rules otherwise (in above +2%, out below -2%, same day):
  conf3 / conf5 / conf10   buy only after SPY has been more than 2% above the 200-day for 3/5/10 sessions in a row
  cool21 / cool42          after an exit, no re-entry for 21/42 sessions (quick re-entries won 2 of 6)
  xconf3 / xconf5          sell only after 3/5 sessions in a row more than 2% below (exits were early 10 of 15 times)
  in3out2 / in4out2        harder to get in: buy above +3% / +4%, sell below -2%
  in2out3 / in2out4        slower to get out: buy above +2%, sell below -3% / -4%
  in1out3                  quicker in, slower out
2026-12-08, owner: "test a faster re-entry after the trend is off" (RULES=in1out2,in0out2,half0,reb10,reb15,reb20):
  in1out2 / in0out2        buy back above +1% / above the average itself; sell below -2% as now
  half0                    half the SSO once SPY is back above the average, the full amount above +2%; sell below -2%
  reb10 / reb15 / reb20    while off, also buy back once SPY closes 10/15/20% above its lowest close since the exit;
                           such a position is sold if SPY closes below that low, and follows the normal rule once SPY
                           is back within 2% of the average
Part B: the trend half alone on 1960 - Jun 2007 (built 2x S&P)."""
import os, sys, json, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
def signal(rule):
    g = B.X['SPY'] / B.sma - 1; on = None; out = [None] * B.n; up = dn = 0; lastexit = -10**6
    i_, o_ = .02, .02; conf = xconf = 1; cool = 0
    if rule:
        if rule.startswith('conf'): conf = int(rule[4:])
        elif rule.startswith('cool'): cool = int(rule[4:])
        elif rule.startswith('xconf'): xconf = int(rule[5:])
        elif rule.startswith('in'): i_ = int(rule[2]) / 100; o_ = int(rule[-1]) / 100
    prev = None
    for i in range(B.n):
        if np.isnan(g[i]): continue
        if rule == 'contrarian':       # 2026-12-02: hold SSO while more than 2% UNDER the average, sell once more than 2% OVER
            on = (g[i] < -.02) if on is None else ((g[i] < .02) if on else (g[i] < -.02)); out[i] = on; continue
        if rule == 'early':            # 2026-12-02: buy when SPY climbs back above -2%, sell when it drops back below +2% (crossings)
            if on is None: on = g[i] > .02
            elif prev is not None and not on and prev <= -.02 < g[i]: on = True
            elif prev is not None and on and prev >= .02 > g[i]: on = False
            prev = g[i]; out[i] = on; continue
        if rule and rule.startswith('reb'):
            th = int(rule[3:]) / 100; p = B.X['SPY'][i]
            if on is None: on = g[i] > .02; low = p; early = False
            elif on and early:
                if g[i] > -.02: early = False
                elif p < low: on = False; low = p
            elif on:
                if g[i] < -.02: on = False; low = p
            else:
                low = min(low, p)
                if g[i] > .02: on = True
                elif p >= low * (1 + th): on = True; early = g[i] <= -.02
            out[i] = on; continue
        up = up + 1 if g[i] > i_ else 0; dn = dn + 1 if g[i] < -o_ else 0
        if on is None: on = g[i] > i_
        elif on and dn >= xconf: on = False; lastexit = i
        elif not on and up >= conf and i - lastexit >= cool: on = True
        out[i] = on
    return out
class S(B.Live):
    def __init__(s, rule=None, **k):
        super().__init__(**k); s.half0 = rule == 'half0'; s.sig = signal('in0out2' if s.half0 else rule); s.hf = 1.0
    def target(s):
        t = super().target()
        if s.on and s.hf != 1.0 and 'SSO' in t: t['SSO'] *= s.hf
        return t
    def step(s, i):
        tr = False; new = s.sig[i]
        if new is not None and new != s.on: s.on = new; tr = True
        hold = B.sma[i]; B.sma[i] = np.nan           # the parent must not recompute the trend state
        try: tr = super().step(i) or tr
        finally: B.sma[i] = hold
        if s.half0 and s.on:
            g = B.X['SPY'][i] / B.sma[i] - 1; hf = 1.0 if (g > .02 or (s.hf == 1.0 and not tr)) else .5
            if tr and g <= .02: hf = .5
            if hf != s.hf: s.hf = hf; tr = True
        elif s.half0: s.hf = .5
        return tr
RULES = tuple(os.environ['RULES'].split(',')) if os.environ.get('RULES') else ('conf3', 'conf5', 'conf10', 'cool21', 'cool42', 'xconf3', 'xconf5', 'in3out2', 'in4out2', 'in2out3', 'in2out4', 'in1out3')
def table(extra, start, end, halves):
    print(f"{'':9s}| before tax: CAGR Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{a[:4]}-{b[:4]} pre/after" for a, b in halves) + " | trend switches/yr")
    for nm, k in [('live', {})] + [(r, dict(rule=r)) for r in RULES]:
        mk = lambda: S(band=.02, **{**dict(panic=.5), **extra, **k})
        a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1])
        h = [B.stats(*B.sim(mk, start=x, end=y, tax=tx)[:2])[0] for x, y in halves for tx in (False, True)]
        sg = signal('in0out2' if k.get('rule') == 'half0' else k.get('rule')); idx = [i for i in range(1, B.n) if start <= B.dates[i] <= end and sg[i] is not None and sg[i - 1] is not None]
        sw = sum(sg[i] != sg[i - 1] for i in idx) / (len(idx) / 252)
        print(f"{nm:9s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {st[0]:5.1f}     | " + ' | '.join(f"{h[2*j]:5.1f} / {h[2*j+1]:5.1f}     " for j in range(len(halves))) + f" | {sw:4.1f}")
print(f"A. Whole strategy, Jul 2007 - {B.dates[-1]}")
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
