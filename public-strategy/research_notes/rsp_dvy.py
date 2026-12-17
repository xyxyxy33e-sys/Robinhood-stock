"""2026-12-17, owner: "test RSP and DVY together in the rotation". Follows vti_swap.py (each alone in VTI's seat:
DVY +0.39 ± 0.44, RSP +0.16 ± 0.39). Lists named before running; everything else as live:
  RSP+DVY for VTI     EFA EEM TLT GLD DBC RSP DVY (7)
  VTI+RSP+DVY         all six plus both (8)
  VTI+DVY / VTI+RSP   all six plus one (7)
  DVY / RSP for VTI   repeated from vti_swap.py for reference
Run: PUB_CACHE=<dir> PUB_END=<date> python3 rsp_dvy.py"""
import numpy as np, better as B, rh
BASE = list(B.ROT); US = {'VTI', 'RSP', 'DVY'}
class L(B.Live):
    def __init__(s, rl=None, **k): super().__init__(band=.025, panic=.5, **k); s.rl = rl or BASE; s.picks = {}
    def step(s, i):
        B.ROT = s.rl
        try: tr = super().step(i)
        finally: B.ROT = BASE
        if i in B.mes: s.picks[i] = tuple(s.rot)
        return tr
for c in ('RSP', 'DVY'): rh.add(c); B.QUAL.add(c)
NV = [x for x in BASE if x != 'VTI']; i0 = B.dates.index('2007-07-02'); nm_ = sum(1 for m in B.me if m >= i0)
V = [('VTI (live)', BASE), ('RSP+DVY for VTI', NV + ['RSP', 'DVY']), ('VTI+RSP+DVY', BASE + ['RSP', 'DVY']), ('VTI+DVY', BASE + ['DVY']), ('VTI+RSP', BASE + ['RSP']), ('DVY for VTI', NV + ['DVY']), ('RSP for VTI', NV + ['RSP'])]
H = [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')]; base = None
print(f"Jul 2007 - {B.dates[-1]}")
print(f"{'rotation list':16s}| CAGR  Sharpe MaxDD worst yr | after tax | 2007-15 pre / after  DD | 2016-26 pre / after  DD | vs live: diff  s.e.  ahead in | of {nm_} months: a US stock fund held / both slots US stock | months < -5% | 2008   2022   2026")
for nm, rl in V:
    box = {}
    def mk(): box['o'] = L(rl=rl); return box['o']
    a = B.sim(mk); pk = box['o'].picks; t = B.sim(mk, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1]); out = []
    for x, y in H:
        p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
    if base is None: base = rh.lr(a[0])
    d = rh.boot(rh.lr(a[0]) - base) if rl is not BASE else (0, 0, 0)
    one = sum(1 for m, v in pk.items() if m >= i0 and US & set(v)); two = sum(1 for m, v in pk.items() if m >= i0 and len(US & set(v)) == 2)
    nav = np.r_[1.0, a[0]]; mm = {}
    for j, x in enumerate(a[1]): mm.setdefault(x[:7], []).append(nav[j + 1] / nav[j])
    bad = sum(1 for v in mm.values() if np.prod(v) - 1 < -.05); yy = []
    for y in ('2008', '2022', '2026'):
        k = [j for j, x in enumerate(a[1]) if x[:4] == y]; yy.append(f"{(a[0][k[-1]] / a[0][k[0]-1] - 1)*100:+5.1f}")
    print(f"{nm:16s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}   | {st[0]:5.1f}     | " + ' | '.join(out) + f" | {d[0]:+5.2f} {d[1]:5.2f} {d[2]:4.0f}%      | {one:3d} / {two:3d}                                               | {bad:3d}          | " + ' '.join(yy))
