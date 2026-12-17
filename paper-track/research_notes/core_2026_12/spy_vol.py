"""Size the core leg on SPY's own volatility instead of QQQ's (owner 2026-12-17: "What about use spy volatility if it's
buying spy"). Live design, real 2015-11..today, SPY (Yahoo total return) as the core in every arm. Only the core
column's vol multiplier changes: min(1, 20% / max(10d, 30d) SPY vol) instead of the same on QQQ. TQQQ/QLD/XLU keep
the QQQ multiplier. Arms also try a higher target on the core alone. Usage: python3 spy_vol.py <Yahoo JSON dir> [SPY|VTI]"""
import sys, math, contextlib, io, numpy as np
SYM = sys.argv[2] if len(sys.argv) > 2 else 'SPY'
sys.argv = sys.argv[:2]
with contextlib.redirect_stdout(io.StringIO()):
    import core_alts as C
HL, H = C.HL, C.H
MC = H.MC
spy_r = C.rets(C.yh(SYM))
H.pr['core'] = spy_r
def vols(r):
    T = len(r); v30 = np.full(T, np.nan); v10 = np.full(T, np.nan)
    for t in range(10, T):
        v10[t] = r[t - 9:t + 1].std(ddof=1) * math.sqrt(252)
        if t >= 30: v30[t] = r[t - 29:t + 1].std(ddof=1) * math.sqrt(252)
    return np.fmax(v30, np.where(np.isnan(v30), np.nan, v10))
VS = vols(H.pr['spy'] if SYM == 'SPY' else spy_r)   # the core's own returns (SPY: price returns), same estimator as QQQ's
orig = MC.target_weights
MODE = dict(on=False, tgt=0.20)
def tw(sig, cfg=MC.LIVE):
    w = orig(sig, cfg)
    if not MODE['on'] or w.shape[1] != len(VS): return w
    v = np.fmax(sig['vol'], np.where(np.isnan(sig['vol']), np.nan, sig['vol10']))[0]
    mq = np.where(np.isnan(v) | (v <= 0), 1.0, np.minimum(1.0, cfg.get('vol_target', 0.20) / np.where(v > 0, v, 1)))
    ms = np.where(np.isnan(VS) | (VS <= 0), 1.0, np.minimum(1.0, MODE['tgt'] / np.where(VS > 0, VS, 1)))
    w[0, :, 0] = w[0, :, 0] / mq * ms
    w[0, :, 4] = 1.0 - w[0, :, :4].sum(-1)
    return w
MC.target_weights = tw
def run(on, tgt=0.20):
    MODE.update(on=on, tgt=tgt)
    r, d, tpy = HL.run_live('real', vixy_source='old'); r = np.asarray(r)
    s = HL.stats(r); w = lambda a, b: HL.stats(r[[a <= x <= b for x in d]])
    y = {yy: np.prod(1 + r[[x[:4] == yy for x in d]]) - 1 for yy in ('2018', '2020', '2022', '2025')}
    return s, w('2015-11-01', '2020-12-31'), w('2021-01-01', '2099'), y, tpy
print(f"{'arm':34} {'full CAGR/Sharpe/MDD':>26} {'15-20':>14} {'21-now':>14}  2018 / 2020 / 2022 / 2025  trades/yr")
for lab, on, t in [(f'{SYM} core on QQQ vol (live)', False, 0.20), (f'{SYM} core on {SYM} vol, 20%', True, 0.20),
                   (f'{SYM} core on {SYM} vol, 15%', True, 0.15), (f'{SYM} core on {SYM} vol, 25%', True, 0.25)]:
    s, a, b, y, tpy = run(on, t)
    print(f"{lab:34} {s['c']*100:6.1f}% / {s['sh']:.3f} / {s['m']*100:5.1f}% {a['c']*100:5.1f}%/{a['sh']:.2f} "
          f"{b['c']*100:5.1f}%/{b['sh']:.2f}  " + ' / '.join(f"{v*100:+.1f}" for v in y.values()) + f"  {tpy:.0f}")
H.pr['core'] = C.base
