"""SQQQ only at confirming triggers inside D/E/F (owner 2026-12-18: "Look into sqqq only at certain triggers during d/e/f").
Earlier negatives NOT repeated: SQQQ across all E/F or F at 25/50% (sqqq_hedge_study), and by VIX level / E-F with VIX>=25
(sqqq_vix_2026_11, 0 of 39 arms pass). New here: triggers that require a CONFIRMED down-move (both reads in downtrend, price
under its 20-day, falling momentum, fresh lows, the D gate, a calm-VIX grind). SQQQ (real, Yahoo adjclose) is funded only
from the BOXX cash column (capped at what BOXX holds that day), so the control is the live design itself (the same dollars
in T-bills). Trigger read on the close of t, held into t+1 (harness convention). Windows: real 2015-11..today; proxy panel
2010-02-12..today (real SQQQ from its launch; proxy legs). Pass bar (set before running): Sharpe >= live + 0.02 on BOTH
windows and max DD not deeper on either. Research only."""
import contextlib, io, os, sys, csv, numpy as np
PT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, PT)
with contextlib.redirect_stdout(io.StringIO()):
    import dashboard_years  # noqa: F401
import harness_live as HL
H, MC, S = HL.H, HL.MC, HL.S
SQ = {r['d']: float(r['adjclose']) for r in csv.DictReader(open(os.path.join(PT, 'research_notes', 'sqqq_vix_2026_11', 'sqqq_yahoo_full.csv'))) if r['adjclose']}
def sq_rets(ds):
    out = np.zeros(len(ds)); last = None
    for i, d in enumerate(ds):
        v = SQ.get(d)
        if v is not None and last is not None: out[i] = v / last - 1
        if v is not None: last = v
    return out
def sma(x, n):
    c = np.cumsum(np.r_[0, x]); o = np.full(len(x), np.nan); o[n - 1:] = (c[n:] - c[:-n]) / n; return o
def triggers(track):
    b = HL.build(track, vixy_source='old'); ds = b['ds']
    sgp, sgr = HL.signals(HL.DEFAULTS['l1'], HL.DEFAULTS['use_live_highs']); sg = sgr if track == 'real' else sgp
    macro, fast, eff = sg['macro'][0], sg['fast'][0], b['eff']
    px = np.cumprod(1 + (H.pr if track == 'real' else H.p)['qqq'])
    s20 = sma(px, 20); r20 = np.r_[np.full(20, np.nan), px[20:] / px[:-20] - 1]
    lo50 = np.array([px[i] <= px[max(0, i - 49):i + 1].min() for i in range(len(px))])
    g200 = np.nan_to_num(sg['gaps'][200][0], nan=0.0)
    vix = np.array([H.VIX.get(d, np.nan) for d in ds]); v5 = np.r_[np.full(5, np.nan), vix[5:] - vix[:-5]]
    DEF = np.isin(eff, (3, 4, 5)); EF = np.isin(eff, (4, 5)); F = eff == 5
    T = {
        'F, fast read F too': F & (fast == 5),
        'E/F, QQQ >2% under its 20-day': EF & (px < s20 * 0.98),
        'E/F, 20-day return <= -5%': EF & (r20 <= -0.05),
        'E/F, new 50-day closing low': EF & lo50,
        'D/E/F, new 50-day closing low': DEF & lo50,
        'D gated (gate on)': (eff == 3) & b['gate'],
        'F and VIX < 25 (calm grind)': F & (vix < 25),
        'E/F, VIX up 5d and VIX < 30': EF & (v5 > 0) & (vix < 30),
        'F, 200d gap -5..-12% (not oversold)': F & (g200 <= -0.05) & (g200 >= -0.12),
        'F, fast F, under 20-day, VIX<25': F & (fast == 5) & (px < s20) & (vix < 25),
    }
    return b, T
def run(b, trig, h, d0):
    W = b['W'].copy(); key = b['key'].copy(); ci = b['names'].index('cash')
    x = np.where(trig, np.minimum(h, np.maximum(W[:, ci], 0.0)), 0.0)
    W[:, ci] -= x; W = np.concatenate([W, x[:, None]], 1)
    L = np.concatenate([b['L'], sq_rets(b['ds'])[:, None]], 1); key = key + trig.astype(np.int64) * 10 ** 9
    ds = b['ds']; s0 = next(i for i, d in enumerate(ds) if d >= d0); e = len(ds) - 1
    r, tr = MC.run_strategy(W[None, :e + 1], key[None, :e + 1], L[None, :e + 1], s0)
    return HL.stats(r[0]), (x[s0:e] > 0).mean()
res = {}
for track, d0 in (('real', '2015-11-02'), ('proxy', '2010-02-16')):
    b, T = triggers(track)
    base, _ = run(b, np.zeros(len(b['ds']), bool), 0.0, d0); res[(track, 'live')] = base
    for name, t in T.items():
        for h in (0.10, 0.20):
            res[(track, name, h)] = run(b, t, h, d0)
print(f"{'arm':40} {'h':>4} | {'real 2015-26 CAGR/Sh/DD':>25} {'dSh':>6} {'on':>5} | {'proxy 2010-26':>25} {'dSh':>6} {'on':>5} | pass")
for k in ('real', 'proxy'):
    s = res[(k, 'live')]
print(f"{'live (no SQQQ)':40} {'':>4} | {res[('real','live')]['c']*100:6.1f}% / {res[('real','live')]['sh']:.3f} / {res[('real','live')]['m']*100:5.1f}% {'':>6} {'':>5} | "
      f"{res[('proxy','live')]['c']*100:6.1f}% / {res[('proxy','live')]['sh']:.3f} / {res[('proxy','live')]['m']*100:5.1f}%")
_, T = triggers('real')
for name in T:
    for h in (0.10, 0.20):
        (sr, onr), (sp, onp) = res[('real', name, h)], res[('proxy', name, h)]
        br, bp = res[('real', 'live')], res[('proxy', 'live')]
        ok = sr['sh'] >= br['sh'] + 0.02 and sp['sh'] >= bp['sh'] + 0.02 and sr['m'] >= br['m'] - 1e-9 and sp['m'] >= bp['m'] - 1e-9
        print(f"{name:40} {h:4.0%} | {sr['c']*100:6.1f}% / {sr['sh']:.3f} / {sr['m']*100:5.1f}% {sr['sh']-br['sh']:+6.3f} {onr*100:4.1f}% | "
              f"{sp['c']*100:6.1f}% / {sp['sh']:.3f} / {sp['m']*100:5.1f}% {sp['sh']-bp['sh']:+6.3f} {onp*100:4.1f}% | {'PASS' if ok else 'fail'}")
