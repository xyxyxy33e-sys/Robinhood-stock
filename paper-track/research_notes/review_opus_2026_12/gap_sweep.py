"""D gate, 200-day-gap line sweep (owner 2026-12-22 "Try 1% 1.5%"): cash in D when QQQ is less than x above its 200-day.
Breadth half, SQQQ and everything else as live. 'off' = breadth half only. Also: without the Nov 2026 episode, one day late,
and each line's three largest wins."""
from lib import *
GS = [None, 0.0, 0.005, 0.01, 0.0125, 0.015, 0.0175, 0.02, 0.0225, 0.025, 0.03, 0.04]
def ctx(x):
    def e(sg):
        sg['gate_g'] = (sg['macro'] == 3) & (sg['gaps'][200] < (-9 if x is None else x)); sg['gate'] = sg['gate_b'] | sg['gate_g']
    return new_signals(edit=e)
B = {x: pair(ctx(x)) for x in GS}; R = {x: res(b) for x, b in B.items()}; L1 = {x: res(b, lag=1) for x, b in B.items()}
live = pair(); assert all(np.allclose(R[0.02][w], v) for w, v in res(live).items()), 'the 2% arm must equal live'
W4 = ['real 15-26', 'proxy 10-26', 'proxy 01-10', 'proxy 10-15']
print('line  ' + ' | '.join(f'{w:>18}' for w in W4) + ' | real ex Nov-26 | one day late x3 (Sharpe) | gap-only days real/01-10')
for x in GS:
    r = R[x]; ds = dates(B[x]['real'], 'real 15-26'); k = np.array([not ('2026-11-02' <= d <= '2026-11-16') for d in ds])
    n = [int(((np.abs(B[x][t]['W'] - B[None][t]['W']).sum(1) > 1e-9) & np.array([WIN[w][1] <= d <= WIN[w][2] for d in B[x][t]['ds']])).sum()) for t, w in (('real', W4[0]), ('proxy', W4[2]))]
    print(f"{'off' if x is None else f'{x*100:.2f}%':6}" + ' | '.join(f'{f(r[w]):>18}' for w in W4) + f" | {st(r[W4[0]][k])['sh']:.3f}          | " + ' '.join(f"{st(L1[x][w])['sh']:.3f}" for w in W3) + f"      | {n[0]}/{n[1]}")
for x in (0.01, 0.015):
    for w in W3:
        lo, hi, p = boot(R[x][w], R[0.02][w]); print(f'{x:.1%} vs 2% {w}: dSharpe {st(R[x][w])["sh"]-st(R[0.02][w])["sh"]:+.3f} 90% CI [{lo:+.3f},{hi:+.3f}]')
ds = dates(B[None]['real'], 'real 15-26')
print('real days where 1% / 1.5% differ from 2% in D: total effect, log-pp, by month')
for x in (0.01, 0.015):
    d = (np.log1p(R[x]['real 15-26']) - np.log1p(R[0.02]['real 15-26'])) * 100; m = {}
    for a, v in zip(ds, d):
        if abs(v) > 1e-9: m[a[:7]] = m.get(a[:7], 0) + v
    print(f'{x:.1%}: sum {d.sum():+.1f}; ' + ', '.join(f'{a} {v:+.1f}' for a, v in sorted(m.items(), key=lambda t: -abs(t[1]))[:8]))
sg = HL.signals(False)[1]; dd = B[None]['real']['ds']
print('Nov 2026 gaps to the 200-day at the close:', {d: round(float(sg['gaps'][200][0][i]) * 100, 2) for i, d in enumerate(dd) if '2026-10-28' <= d <= '2026-11-16'})
