"""2026-12-17, owner: "Actually included all state streets sector etf into this, all the xl". Never tested. The
Select Sector SPDRs in the rotation. Logged the same day: two US stock funds in the list double up next to SSO and
cost 0.4 to 0.8 a year, so capped versions are included. XLU is a reserved ticker (Robinhood strategy): a list that
could go live cannot hold it. Lists named before running; baseline = live (DVY EFA EEM TLT GLD DBC):
  +9 sectors          live list + XLB XLE XLF XLI XLK XLP XLU XLV XLY, top 2 of 15
  +8 (no XLU)         the same without XLU
  +8, one US          the same, at most ONE US stock fund (DVY or a sector) among the two picks
  8 for DVY           EFA EEM TLT GLD DBC + 8 sectors, top 2
  8 for DVY, one US   the same, at most one sector among the two picks (the best sector takes the US stock seat)
  +10, one US         live list + 8 + XLRE (2015) + XLC (2018), at most one US stock fund
  sectors only        top 2 of the 8 sectors, nothing else
The sectors' dividends are not taxed yearly here (adjusted prices). Run: PUB_CACHE=<dir> PUB_END=<date> python3 sectors_rot.py"""
import inspect
import numpy as np, better as B, rh
src = inspect.getsource(B.Live.step); a = src.index("                nr = {}"); b = src.index("            elif s.rot_kind == 'none'")
src = src[:a] + "                nr = s.pick(i, j, cr)\n" + src[b:]; ns = {}; exec("def _wrap():\n" + src + "    return step\n", vars(B), ns); STEP = ns['_wrap']()
BASE = list(B.ROT); S9 = ['XLB', 'XLE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLU', 'XLV', 'XLY']; S8 = [x for x in S9 if x != 'XLU']; US = set(S9) | {'DVY', 'VTI', 'XLRE', 'XLC'}
for c in S9 + ['XLRE', 'XLC']: rh.add(c); B.QUAL.add(c)
class L(B.Live):
    def __init__(s, rl=None, cap=False, **k): super().__init__(band=.025, panic=.5, **k); s.rl, s.cap, s.picks = rl or BASE, cap, {}
    def pick(s, i, j, cr):
        out = []; us = 0
        for m, t in sorted(((B.X[t][i] / B.X[t][j] - 1, t) for t in s.rl), reverse=True):
            if t in US:
                if s.cap and us >= 1: continue
                us += 1
            out.append((m, t))
            if len(out) == 2: break
        return {t: 0.5 for m, t in out if m > cr}
    def step(s, i):
        tr = STEP(s, i)
        if i in B.mes: s.picks[i] = tuple(s.rot)
        return tr
NV = [x for x in BASE if x != 'DVY']; i0 = B.dates.index('2007-07-02'); nm_ = sum(1 for m in B.me if m >= i0)
V = [('live (DVY)', BASE, False), ('+9 sectors', BASE + S9, False), ('+8 (no XLU)', BASE + S8, False), ('+8, one US', BASE + S8, True), ('8 for DVY', NV + S8, False), ('8 for DVY, one US', NV + S8, True),
     ('+10, one US', BASE + S8 + ['XLRE', 'XLC'], True), ('sectors only', S8, False)]
H = [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')]; base = None
print(f"Jul 2007 - {B.dates[-1]}")
print(f"{'rotation list':18s}| CAGR  Sharpe MaxDD worst yr | after tax | 2007-15 pre / after  DD | 2016-26 pre / after  DD | vs live: diff  s.e.  ahead in | of {nm_} months: US stock held / both slots US | trades/yr | months < -5% | 2008   2022   2026")
for nm, rl, cap in V:
    box = {}
    def mk(): box['o'] = L(rl=rl, cap=cap); return box['o']
    a = B.sim(mk); pk = box['o'].picks; t = B.sim(mk, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1]); out = []
    for x, y in H:
        p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
    if base is None: base = rh.lr(a[0])
    d = rh.boot(rh.lr(a[0]) - base) if nm != 'live (DVY)' else (0, 0, 0)
    one = sum(1 for m, v in pk.items() if m >= i0 and US & set(v)); two = sum(1 for m, v in pk.items() if m >= i0 and len(US & set(v)) == 2)
    nav = np.r_[1.0, a[0]]; mm = {}
    for j, x in enumerate(a[1]): mm.setdefault(x[:7], []).append(nav[j + 1] / nav[j])
    bad = sum(1 for v in mm.values() if np.prod(v) - 1 < -.05); yy = []
    for y in ('2008', '2022', '2026'):
        k = [j for j, x in enumerate(a[1]) if x[:4] == y]; yy.append(f"{(a[0][k[-1]] / a[0][k[0]-1] - 1)*100:+5.1f}")
    print(f"{nm:18s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}   | {st[0]:5.1f}     | " + ' | '.join(out) + f" | {d[0]:+5.2f} {d[1]:5.2f} {d[2]:4.0f}%      | {one:3d} / {two:3d}                                  | {a[2] / (len(a[0]) / 252):5.1f}     | {bad:3d}          | " + ' '.join(yy))
j = B.me[-7]; i = B.me[-1]; print(f"\n6-month return {B.dates[j]} to {B.dates[i]}: " + ', '.join(f"{t} {(B.X[t][i]/B.X[t][j]-1)*100:+.1f}" for t in sorted(BASE + S9 + ['XLRE', 'XLC'], key=lambda t: -(B.X[t][i]/B.X[t][j]))))
