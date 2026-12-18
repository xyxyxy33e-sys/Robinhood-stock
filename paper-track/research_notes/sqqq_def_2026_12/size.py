"""Breadth-gate SQQQ: does a bigger size work? (owner 2026-12-18). h = share of the account in SQQQ on breadth-gated D days,
funded from BOXX (gated D holds ~100% cash, so h is fully funded). Three windows; lag-1 check; worst single day."""
import contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import deeper as D
MC, HL = D.MC, D.HL
WIN = {'real 2015-26': ('real', '2015-11-02', '2099', False), 'proxy 2010-26': ('proxy', '2010-02-16', '2099', False),
       'untouched 2001-10': ('proxy', '2001-01-02', '2010-02-11', True)}
TA = {w: D.trig_arrays(v[0]) for w, v in WIN.items()}
def stats(w, h, lag=0):
    tr, d0, d1, sy = WIN[w]; b, T, _ = TA[w]; t = T['gb'].copy()
    if lag: t = np.r_[np.zeros(lag, bool), t[:-lag]]
    _, dr, ds, tt = D.pnl(b, t, h, d0, d1, sy)
    s0 = next(i for i, d in enumerate(b['ds']) if d >= d0); e = max(i for i, d in enumerate(b['ds']) if d <= d1)
    r0, _ = MC.run_strategy(b['W'][None, :e + 1], b['key'][None, :e + 1], b['L'][None, :e + 1], s0); r = r0[0] + dr
    s = HL.stats(r); return s, dr.min()
for w in WIN:
    print(f"== {w}")
    for h in (0.0, 0.10, 0.20, 0.25, 0.30, 0.40, 0.50, 0.75, 1.00):
        s, wd = stats(w, h); s1, _ = stats(w, h, lag=1) if h else (s, 0)
        print(f"  SQQQ {h:4.0%}: {s['c']*100:5.1f}% / {s['sh']:.3f} / {s['m']*100:6.1f}%   worst SQQQ day {wd*100:+5.2f}% of NAV   lag-1 Sharpe {s1['sh']:.3f}")
