"""2026-12-15, owner: "Do all 5" (3 of 5): signals that are not SPY's price or VIX. Never tested before.
Credit: HYG against IEF (total-return ratio; junk bonds losing to Treasuries = spreads widening), from 2007 only.
  (FRED was unreachable on the day, so no Moody's spread history; credit has no pre-2007 check here.)
Yield curve: 10-year yield (^TNX) minus 3-month bill (^IRX), Yahoo, from 1962.
Rules, named before running; everything else as live (2.5% band, six funds):
  credit and     SSO only while the trend is on AND the ratio is above its 200-day average; else the trend-off holding
  credit half    SSO at half size while the ratio is below its 200-day average
  credit 50d     as 'credit and' with the ratio's 50-day average (faster)
  credit entry   exit as live; re-enter once SPY is above its 200-day (no band) and the ratio is above its 200-day, or at +2.5%
  curve half     SSO at half size while the curve is inverted (10y below 3m)
  curve 12m      SSO at half size if the curve was inverted on any day of the last 252 sessions
  curve steep    SSO at half size in the 252 sessions AFTER an inversion ends (the usual recession window)
Run: PUB_CACHE=<dir> PUB_END=<date> python3 nonprice.py"""
import numpy as np, better as B, rh
def ser(sym, dates, kind='raw'):
    p = (B._raw if kind == 'raw' else B.yh)(sym); k = sorted(p); last = np.nan; v = []
    for d in dates:
        last = p.get(d, last); v.append(last)
    return np.array(v, float)
def ma(x, k):
    o = np.full(len(x), np.nan)
    for i in range(k - 1, len(x)):
        w = x[i-k+1:i+1]; o[i] = w.mean() if not np.isnan(w).any() else np.nan
    return o
def caps():
    hy = ser('HYG', B.dates, 'adj'); ratio = hy / B.X['IEF']; c = {}
    for nm, k in (('credit and', 200), ('credit 50d', 50)):
        m = ma(ratio, k); c[nm] = np.where(np.isnan(m) | (ratio >= m), 1.0, 0.0)
    m = ma(ratio, 200); c['credit half'] = np.where(np.isnan(m) | (ratio >= m), 1.0, 0.5); c['_cr_ok'] = ~np.isnan(m) & (ratio >= m)
    return c
def curve_caps(dates):
    sp = ser('^TNX', dates) - ser('^IRX', dates); inv = np.nan_to_num(sp, nan=1.0) < 0; n = len(dates); c = {}
    c['curve half'] = np.where(inv, .5, 1.0); a = np.zeros(n, bool); b = np.zeros(n, bool); last = -10**9; ended = -10**9
    for i in range(n):
        if inv[i]: last = i
        if i and inv[i-1] and not inv[i]: ended = i
        a[i] = i - last < 252; b[i] = (not inv[i]) and i - ended < 252
    c['curve 12m'] = np.where(a, .5, 1.0); c['curve steep'] = np.where(b, .5, 1.0); return c, inv
class N(B.Live):
    def __init__(s, cap=None, entry=None, **k): super().__init__(band=.025, **k); s.cap, s.entry, s.cp = cap, entry, 1.0
    def step(s, i):
        tr = False
        if s.entry is not None and s.on is False and not np.isnan(B.sma[i]) and B.X['SPY'][i] > B.sma[i] and s.entry[i]: s.on = True; tr = True
        tr = super().step(i) or tr
        c = 1.0 if s.cap is None else float(s.cap[i])
        if c != s.cp: s.cp = c; tr = tr or bool(s.on)
        return tr
    def target(s):
        t = super().target()
        if s.on and s.cp < 1 and 'SSO' in t:
            x = t.pop('SSO'); 
            if s.cp > 0: t['SSO'] = x * s.cp
            if s.iefok: t['IEF'] = t.get('IEF', 0) + x * (1 - s.cp)
        return t
def table(V, extra, start, end, halves):
    base = None
    print(f"{'':13s}| CAGR  Sharpe MaxDD worst yr | after tax | " + ' | '.join(f"{a[:4]}-{b[:4]} CAGR / after  DD" for a, b in halves) + " | trades/yr | vs live: diff  s.e.  ahead in")
    for nm, k in V:
        mk = lambda: N(**extra, **k); a = B.sim(mk, start=start, end=end); t = B.sim(mk, start=start, end=end, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1]); out = []
        for x, y in halves:
            p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}       ")
        if base is None: base = rh.lr(a[0])
        d = rh.boot(rh.lr(a[0]) - base)
        print(f"{nm:13s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}   | {st[0]:5.1f}     | " + ' | '.join(out) + f" | {a[2] / (len(a[0]) / 252):5.1f}     | {d[0]:+5.2f} {d[1]:5.2f} {d[2]:4.0f}%")
c = caps(); cc, inv = curve_caps(B.dates)
i0 = B.dates.index('2007-07-02'); print(f"Since Jul 2007: HYG/IEF below its 200-day on {(c['credit and'][i0:] == 0).mean()*100:.0f}% of days; curve inverted on {inv[i0:].mean()*100:.0f}%")
V = [('live', {})] + [(k, dict(cap=c[k])) for k in ('credit and', 'credit half', 'credit 50d')] + [('credit entry', dict(entry=c['_cr_ok']))] + [(k, dict(cap=cc[k])) for k in cc]
print(f"\nA. Whole strategy, Jul 2007 - {B.dates[-1]}"); table(V, dict(panic=.5), '2007-07-02', '9999', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')])
rh.long_setup(); cc, inv = curve_caps(B.dates); i0 = B.dates.index('1963-01-02'); print(f"\nB. Trend half alone, 1963 - Jun 2007 (yield curve only; inverted on {inv[i0:].mean()*100:.0f}% of days)")
table([('live', {})] + [(k, dict(cap=cc[k])) for k in cc], dict(panic=0, rot='none'), '1963-01-02', '2007-06-29', [('1963-01-02', '1984-12-31'), ('1985-01-02', '2007-06-29')])
