"""Robustness for the refined arm from deeper.py: SQQQ only on D days gated by BREADTH (pct < 0.20, and < 0.15)."""
import contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import deeper as D
MC = D.MC
def go(track, key, h, d0, d1='2099', lag=0, cost=None, synth=False):
    b, T, _ = D.trig_arrays(track); t = T[key].copy()
    if lag: t = np.r_[np.zeros(lag, bool), t[:-lag]]
    old = MC.COST
    if cost is not None: MC.COST = cost
    try: dsh, dr, _, tt = D.pnl(b, t, h, d0, d1, synth)
    finally: MC.COST = old
    return dsh, dr.sum() * 100 / ((len(dr)) / 252)
for key, lab in (('gb', 'breadth pct < 0.20'), ('b15', 'breadth pct < 0.15 (within the gate)')):
    print(f"== SQQQ on {lab}: dSharpe vs live (added return pp/yr)")
    for wl, (tr, d0, d1, sy) in {'real 2015-26': ('real', '2015-11-02', '2099', False), 'proxy 2010-26': ('proxy', '2010-02-16', '2099', False),
                                 'untouched 2001-10': ('proxy', '2001-01-02', '2010-02-11', True)}.items():
        cells = []
        for kw in (dict(h=0.05), dict(h=0.10), dict(h=0.15), dict(h=0.10, lag=1), dict(h=0.10, cost=0.0020)):
            s, a = go(tr, key, d0=d0, d1=d1, synth=sy, **kw); cells.append(f"{s:+.3f} ({a:+.2f})")
        print(f"  {wl:18} h5 {cells[0]}  h10 {cells[1]}  h15 {cells[2]}  h10 lag1 {cells[3]}  h10 20bp {cells[4]}")
