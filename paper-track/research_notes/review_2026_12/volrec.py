"""Area 5: how fast the core re-sizes after a volatility spike. Live: max(10d, 30d) realized QQQ vol (a spike holds the
size down for ~6 weeks). Arms: 30-day only; 20-day only; 10-day only; max(10d, 20d). Only the sizing estimator changes (the
VIXY stress floor keeps the live reading). Real (SPY core) and proxy 2010-26, untouched 2001-10. Research only."""
import contextlib, io, os, sys, math, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import combined as CB
HL, H, MC, D, E = CB.HL, CB.H, CB.MC, CB.D, CB.E
orig = MC.target_weights
def make(kind):
    def tw(sig, cfg=MC.LIVE):
        q = sig.get('_px'); w = orig(sig, cfg)
        return w
    return tw
def vols(px, n):
    sr = px[:, 1:] / px[:, :-1] - 1; T = px.shape[1]; v = np.full(px.shape, np.nan)
    for t in range(n, T): v[:, t] = sr[:, t - n:t].std(axis=1, ddof=1) * math.sqrt(252)
    return v
MODE = {'k': None}
def tw(sig, cfg=MC.LIVE):
    k = MODE['k']
    if k is None: return orig(sig, cfg)
    s2 = dict(sig); v10, v30 = sig['vol10'], sig['vol']
    v20 = sig.get('_v20')
    if k == '30': s2['vol10'] = v30
    elif k == '10': s2['vol'] = v10
    elif k == '20': s2['vol'] = v20; s2['vol10'] = v20
    elif k == 'max10_20': s2['vol'] = v20
    return orig(s2, cfg)
MC.target_weights = tw
for sgk in ('sig',):
    pass
px_p = np.cumprod(1 + H.p['qqq'])[None]; v20p = vols(px_p, 20); H.sig['_v20'] = v20p
H.sr['_v20'] = v20p[:, H.OFF:] if hasattr(H, 'sr') else None
HL._SG.clear()
def run(k, w):
    MODE['k'] = k; HL._SG.clear(); CB.B[w] = CB.build(w); r0, r1, ds, tpy = CB.path(w, CB.B[w][1]); MODE['k'] = None
    return HL.stats(r1), tpy
print("core/TQQQ/QLD size estimator: current design incl. SQQQ, CAGR / Sharpe / maxDD (trades/yr)")
for k, lab in ((None, 'max(10d, 30d) (live)'), ('30', '30-day only'), ('20', '20-day only'), ('max10_20', 'max(10d, 20d)'), ('10', '10-day only')):
    cells = []
    for w in E.WIN:
        s, t = run(k, w); cells.append(f"{s['c']*100:5.1f}% / {s['sh']:.3f} / {s['m']*100:5.1f}% ({t:.0f})")
    print(f"  {lab:22} " + ' | '.join(cells))
