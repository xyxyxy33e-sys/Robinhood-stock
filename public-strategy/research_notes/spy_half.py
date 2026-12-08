"""2026-12-08, owner: "test replacing the rotation half with spy". The months-behind-SPY study showed the rotation half
level with half of SPY in return. Logged before: "50% VTI held + 50% live" (a held core next to the WHOLE strategy at
half size, so only 25% in the trend leg), and the 30/70 to 70/30 split. Not the same thing. Named before running, live
trend half unchanged (2% band, vol target, panic leg 50%, IEF/cash fallback):
  spy_reset    the other half in SPY at all times, set back to 50/50 whenever the trend half trades (as live resets)
  spy_drift    half the money in SPY bought once and never touched; the other half runs the trend half on its own
  spy_on       the other half in SPY only while the trend is on, in cash while it is off
  vti_reset    spy_reset with VTI (what the account would hold: SPY belongs to the Robinhood strategy)
  rot+spy      rotation half split: 25% rotation as now, 25% SPY held
Jul 2007 on only: the rotation half cannot be built before that, so there is no long-history baseline.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 spy_half.py"""
import numpy as np, better as B
class H(B.Live):
    def __init__(s, fund='SPY', only_on=False, keep_rot=0.0, **k):
        super().__init__(rot='top2' if keep_rot else 'none', **k); s.fund, s.only_on, s.keep = fund, only_on, keep_rot
    def target(s):
        t = super().target()
        if s.keep:   # parent gives trend 50% + rotation 50%; keep the trend, halve the rotation, add 25% of the fund
            t = {k: (v if k in ('SSO', 'IEF') and k not in s.rot else v * .5 if k in s.rot and k not in ('SSO', 'IEF') else v) for k, v in t.items()}
            t[s.fund] = t.get(s.fund, 0) + .25; return t
        t = {k: v * .5 for k, v in t.items()}
        if not s.only_on or s.on: t[s.fund] = t.get(s.fund, 0) + .5
        return t
if __name__ == "__main__":
    L = lambda **k: B.Live(band=.02, panic=.5, **k)
    C_ = {'live': lambda **k: B.sim(lambda: L(), **k),
          'spy_reset': lambda **k: B.sim(lambda: H(band=.02, panic=.5), **k),
          'spy_drift': lambda **k: B.blend([lambda: L(rot='none'), lambda: B.Static({'SPY': 1.0})], [.5, .5], **k),
          'spy_on': lambda **k: B.sim(lambda: H(only_on=True, band=.02, panic=.5), **k),
          'vti_reset': lambda **k: B.sim(lambda: H(fund='VTI', band=.02, panic=.5), **k),
          'rot+spy': lambda **k: B.sim(lambda: H(keep_rot=.5, band=.02, panic=.5), **k),
          'trend only': lambda **k: B.sim(lambda: L(rot='none'), **k),
          'spy held': lambda **k: B.sim(lambda: B.Static({'SPY': 1.0}), **k)}
    print(f"Jul 2007 - {B.dates[-1]}")
    print(f"{'':11s}| before tax: CAGR Sharpe MaxDD worst yr | after tax CAGR MaxDD | 2007-2015 pre/after  DD | 2016-2026 pre/after  DD | trade days/yr")
    for nm, f in C_.items():
        a = f(); b = f(tax=True); h1 = f(end='2015-12-31'); h1t = f(end='2015-12-31', tax=True); h2 = f(start='2016-01-04'); h2t = f(start='2016-01-04', tax=True)
        sa, sb, s1, s1t, s2, s2t = (B.stats(x[0], x[1]) for x in (a, b, h1, h1t, h2, h2t)); y = len(a[1]) / 252
        print(f"{nm:11s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {sb[0]:5.1f} {sb[2]:6.1f}       | {s1[0]:5.1f} / {s1t[0]:4.1f} {s1[2]:6.1f} | {s2[0]:5.1f} / {s2t[0]:4.1f} {s2[2]:6.1f} | {a[2] / y:4.1f}")
    print("\ncalendar years, before tax")
    res = {nm: f() for nm, f in C_.items() if nm in ('live', 'spy_reset', 'spy_on', 'spy held')}
    ds = list(res['live'][1]); yrs = sorted({d[:4] for d in ds})
    print('year  ' + ''.join(f"{n:>11s}" for n in res))
    for y in yrs:
        ix = [k for k, d in enumerate(ds) if d[:4] == y]; row = ''
        for n, a in res.items():
            nav = np.r_[1.0, a[0]]; row += f"{nav[ix[-1] + 1] / nav[ix[0]] - 1:+11.1%}"
        print(y + '  ' + row)
