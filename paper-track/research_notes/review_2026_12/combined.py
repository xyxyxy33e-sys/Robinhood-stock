"""Area 1 (owner 2026-12-18, "Do all 5"): the CURRENT live design end to end, with the SPY core (Yahoo total return) on the real
panel and the SQQQ leg (25% on breadth-gated D days, either-or with the long legs). XLU retired (weight 0 everywhere anyway).
Reference figures for the monthly tracking check; yearly table; worst days; trades/yr.
Area 2a: SQQQ tail rule candidates -- drop the SQQQ for the day after QQQ already rose >= X% on the signal day (a reversal
already under way), and the gate-day QQQ moves that the SQQQ actually met. Research only."""
import contextlib, io, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); RN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(RN, 'sqqq_def_2026_12')); sys.path.insert(0, os.path.join(RN, 'core_2026_12'))
DL = '/tmp/claude-0/s/076869904063/scratchpad/core/dl'; sys.argv = [sys.argv[0], DL]
with contextlib.redirect_stdout(io.StringIO()):
    import ef as E
    import core_alts as C
D, MC, HL = E.D, E.MC, E.HL; H = D.H
spy = C.rets(C.yh('SPY')); base_core = H.pr['core'].copy()
def build(w):
    tr = E.WIN[w][0]
    if tr == 'real': H.pr['core'] = spy
    try:
        b, T, sg = D.trig_arrays(tr)
    finally:
        H.pr['core'] = base_core
    longs = [i for i, n in enumerate(b['names']) if n in ('core', 'tqqq', 'qld', 'xlu', 'qqq')]
    return b, T['gb'] & ~(b['W'][:, longs].sum(1) > 1e-9), sg
def path(w, t, h=0.25):
    tr, d0, d1, sy = E.WIN[w]; b = B[w][0]
    dsh, dr, ds, tt = D.pnl(b, t, h, d0, d1, sy)
    s0 = next(i for i, d in enumerate(b['ds']) if d >= d0); e = max(i for i, d in enumerate(b['ds']) if d <= d1)
    r0, tr0 = MC.run_strategy(b['W'][None, :e + 1], b['key'][None, :e + 1], b['L'][None, :e + 1], s0)
    return r0[0], r0[0] + dr, list(ds), tr0[0] / ((e - s0) / 252)
B = {w: build(w) for w in E.WIN}
f = lambda s: f"{s['c']*100:5.1f}% / {s['sh']:.3f} / {s['m']*100:5.1f}%"
print("== 1. Current design (SPY core on real; SQQQ 25% on breadth-gated D, either-or)")
for w in E.WIN:
    r0, r1, ds, tpy = path(w, B[w][1])
    print(f"  {w:18} before SQQQ {f(HL.stats(r0))}   CURRENT {f(HL.stats(r1))}   trades/yr {tpy:.0f}   worst day {r1.min()*100:+.2f}%   days SQQQ {B[w][1].mean()*100:.1f}%")
r0, r1, ds, _ = path('real 2015-26', B['real 2015-26'][1])
print("  real, by year (current):", ' '.join(f"{y}:{(np.prod(1 + r1[[d[:4] == y for d in ds]]) - 1)*100:+.1f}%" for y in sorted({d[:4] for d in ds})))
m = np.array([d >= '2021-12-17' for d in ds]); print(f"  real, last 5 years: {f(HL.stats(r1[m]))}; month-level stdev {np.std([np.prod(1 + r1[[d[:7] == mm for d in ds]]) - 1 for mm in sorted({d[:7] for d in ds})])*100:.1f}%")
print("\n== 2a. SQQQ tail rule: skip SQQQ when QQQ already rose >= X% on the signal day (dSharpe vs the current design)")
for w in E.WIN:
    b, t, sg = B[w]; q = np.cumprod(1 + (H.pr if E.WIN[w][0] == 'real' else H.p)['qqq']); r1d = np.r_[0, q[1:] / q[:-1] - 1]
    _, cur, _, _ = path(w, t); sc = HL.stats(cur)['sh']; cells = []
    for x in (0.01, 0.02, 0.03):
        _, rr, _, _ = path(w, t & ~(r1d >= x)); cells.append(f"X={x:.0%}: {HL.stats(rr)['sh'] - sc:+.3f}")
    nxt = np.r_[r1d[1:], 0][t]
    print(f"  {w:18} " + '  '.join(cells) + f"   | QQQ next day while SQQQ held: worst {nxt.max()*100:+.2f}%, best for SQQQ {nxt.min()*100:+.2f}%, mean {nxt.mean()*100:+.2f}% (n {t.sum()})")
