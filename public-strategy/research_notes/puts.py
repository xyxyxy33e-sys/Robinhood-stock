"""2026-12-15, owner: "Do all 5" (5 of 5): buying SPY puts as protection on the SSO position. Never tested.
There is no option price history here, so puts are PRICED BY MODEL: Black-Scholes, implied vol = that day's VIX times
(1 + 2 x how far out of the money), so a 10%-out put is priced at 1.2 x VIX; 3-month puts bought and rolled every 21
sessions, 3% of premium lost on each buy and each sale. Hedge size = the SSO position's S&P exposure (2 x its weight).
This is an estimate, not a record of tradable prices; option gains and losses are not taxed here (before tax only).
Variants, named before running:
  live              the live rules
  live + 5% puts    live, plus puts 5% out of the money whenever SSO is held
  live + 10% puts   the same with puts 10% out
  no exit           trend half always in SSO at the vol target, never sold on the 200-day rule (reference)
  no exit + 5% / 10% puts   puts in place of the exit
Whole strategy Jul 2007 on; trend half alone 1990 - Jun 2007 (VIX starts 1990).
Run: PUB_CACHE=<dir> PUB_END=<date> python3 puts.py"""
import math
import numpy as np, better as B, rh
VX = dict(B._vx)
def bs(S, K, T, r, v):
    if T <= 0: return max(K - S, 0.0)
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / (v * math.sqrt(T)); d2 = d1 - v * math.sqrt(T); N = lambda x: .5 * (1 + math.erf(x / math.sqrt(2)))
    return K * math.exp(-r * T) * N(-d2) - S * N(-d1)
def overlay(otm):
    """daily P&L of the rolling put per $1 of S&P exposure, and the yearly premium cost"""
    n = B.n; px = B.X['SPY']; ov = np.zeros(n); K = None; left = 0; last = 20.0; prev = 0.0
    for i in range(1, n):
        last = VX.get(B.dates[i], last); v = last / 100 * (1 + 2 * otm); r = B.C[i] * 252
        if K is None:
            K = px[i] * (1 - otm); left = 63; prev = bs(px[i], K, left / 252, r, v); ov[i] -= .03 * prev / px[i]; held = 0; continue
        left -= 1; held += 1; cur = bs(px[i], K, left / 252, r, v); ov[i] += (cur - prev) / px[i-1]; prev = cur
        if held >= 21:
            ov[i] -= .03 * cur / px[i]; K = px[i] * (1 - otm); left = 63; prev = bs(px[i], K, left / 252, r, v); ov[i] -= .03 * prev / px[i]; held = 0
    return ov
class P(B.Live):
    def __init__(s, always=False, **k): super().__init__(band=.025, **k); s.always = always; s.w = {}
    def step(s, i):
        if s.always:
            hold = B.sma[i]; B.sma[i] = np.nan
            try: tr = super().step(i)
            finally: B.sma[i] = hold
            if s.on is None and not np.isnan(hold): s.on = True; tr = True
        else: tr = super().step(i)
        s.w[i] = super().target().get('SSO', 0.0) if s.on else 0.0
        return tr
def run(extra, start, end, always, otm):
    box = {}
    def mk(): box['o'] = P(always=always, **extra); return box['o']
    nav, ds, *_ = B.sim(mk, start=start, end=end); r = np.diff(np.log(np.r_[1.0, nav]))
    if otm:
        ov = overlay(otm); i0 = B.dates.index(ds[0]); w = box['o'].w
        add = np.array([2 * w.get(i0 + k - 1, 0.0) * ov[i0 + k] for k in range(len(ds))]); r = np.log(np.exp(r) + add)
    return np.exp(np.cumsum(r)), ds
def table(extra, start, end, halves, yrs):
    base = None
    print(f"{'':20s}| CAGR  Sharpe MaxDD worst yr | " + ' | '.join(f"{a[:4]}-{b[:4]} CAGR  DD" for a, b in halves) + " | vs live: diff  s.e.  ahead in | " + '   '.join(yrs))
    for nm, al, otm in (('live', False, 0), ('live + 5% puts', False, .05), ('live + 10% puts', False, .10), ('no exit', True, 0), ('no exit + 5% puts', True, .05), ('no exit + 10% puts', True, .10)):
        nav, ds = run(extra, start, end, al, otm); s = B.stats(nav, ds); h = [B.stats(*run(extra, a, b, al, otm)) for a, b in halves]
        if base is None: base = rh.lr(nav)
        d = rh.boot(rh.lr(nav) - base) if nm != 'live' else (0, 0, 0); yy = []
        for y in yrs:
            k = [i for i, x in enumerate(ds) if x[:4] == y]; yy.append(f"{(nav[k[-1]] / (nav[k[0]-1] if k[0] else 1) - 1)*100:+5.1f}")
        print(f"{nm:20s}| {s[0]:5.1f} {s[1]:5.2f} {s[2]:6.1f} {s[3]:6.1f}   | " + ' | '.join(f"{z[0]:5.1f} {z[2]:6.1f}      " for z in h) + f" | {d[0]:+5.2f} {d[1]:5.2f} {d[2]:4.0f}%      | " + ' '.join(yy))
for otm in (.05, .10):
    ov = overlay(otm); i0 = B.dates.index('2007-07-02'); print(f"Cost of holding a {otm:.0%}-out 3-month put all the time since Jul 2007: {ov[i0:].mean()*25200:+.1f}% of the hedged amount a year (2008: {ov[[i for i,x in enumerate(B.dates) if x[:4]=='2008']].sum()*100:+.1f}%, 2020 Q1: {ov[[i for i,x in enumerate(B.dates) if '2020-01'<=x[:7]<='2020-03']].sum()*100:+.1f}%)")
print(f"\nA. Whole strategy, Jul 2007 - {B.dates[-1]}, before tax"); table(dict(panic=.5), '2007-07-02', '9999', [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')], ['2008', '2011', '2018', '2020', '2022', '2026'])
rh.long_setup(); print("\nB. Trend half alone, 1990 - Jun 2007, before tax"); table(dict(panic=0, rot='none'), '1990-01-02', '2007-06-29', [('1990-01-02', '1998-12-31'), ('1999-01-04', '2007-06-29')], ['1990', '1994', '1998', '2000', '2001', '2002'])
