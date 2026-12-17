"""2026-12-17, owner: "Switch vti from the rotation with other candidates". Logged before: VTI simply removed (0.4
ahead overall, 1.6 behind in 2007-2015 once VNQ is out), LVHD / LVHI in its place (noise). Not tested: other funds in
VTI's seat. Fourteen replacements, named before running; all have prices from mid-2006 or earlier, none is on the
forbidden list (SPY TQQQ QLD QQQ VIXY VIXM XLU SPMO):
  none   five funds                     VNQ   real estate back in
  IWM small caps   MDY mid caps   RSP equal-weight S&P   VUG growth   VTV value   VIG dividend growth   DVY high dividend
  EWJ Japan   VGK Europe          IEF 7-10y Treasuries   LQD corporate bonds   TIP inflation-linked Treasuries
Everything else as live (2.5% band, top 2 by 6-month return, each must beat T-bills). The added funds' dividends are
not taxed yearly here (adjusted prices), which flatters them slightly after tax. With 14 tries the best one will look
good by luck alone: judge by the bootstrap and by both halves. Run: PUB_CACHE=<dir> PUB_END=<date> python3 vti_swap.py"""
import numpy as np, better as B, rh
BASE = list(B.ROT)
class L(B.Live):
    def __init__(s, rl=None, **k): super().__init__(band=.025, panic=.5, **k); s.rl = rl or BASE; s.picks = {}
    def step(s, i):
        B.ROT = s.rl
        try: tr = super().step(i)
        finally: B.ROT = BASE
        if i in B.mes: s.picks[i] = tuple(s.rot)
        return tr
C = ['none', 'VNQ', 'IWM', 'MDY', 'RSP', 'VUG', 'VTV', 'VIG', 'DVY', 'EWJ', 'VGK', 'IEF', 'LQD', 'TIP']
for c in C:
    if c not in ('none',) and c not in B.X: print(c, 'first price', rh.add(c))
    if c in ('IWM', 'MDY', 'RSP', 'VUG', 'VTV', 'VIG', 'DVY', 'EWJ', 'VGK'): B.QUAL.add(c)
H = [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')]; base = None; i0 = B.dates.index('2007-07-02')
print(f"\nJul 2007 - {B.dates[-1]}")
print(f"{'in VTI seat':12s}| CAGR  Sharpe MaxDD worst yr | after tax | 2007-15 pre / after  DD | 2016-26 pre / after  DD | vs live: diff  s.e.  ahead in | months the seat's fund was held, of {sum(1 for m in B.me if m >= i0)} | 2008   2022   2026")
for c in ['VTI'] + C:
    rl = BASE if c == 'VTI' else [x for x in BASE if x != 'VTI'] + ([] if c == 'none' else [c]); box = {}
    def mk(): box['o'] = L(rl=rl); return box['o']
    a = B.sim(mk); pk = box['o'].picks; t = B.sim(mk, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1]); out = []
    for x, y in H:
        p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
    if base is None: base = rh.lr(a[0])
    d = rh.boot(rh.lr(a[0]) - base) if c != 'VTI' else (0, 0, 0); held = sum(1 for m, v in pk.items() if m >= i0 and c in v); yy = []
    for y in ('2008', '2022', '2026'):
        k = [j for j, x in enumerate(a[1]) if x[:4] == y]; yy.append(f"{(a[0][k[-1]] / a[0][k[0]-1] - 1)*100:+5.1f}")
    print(f"{('VTI (live)' if c == 'VTI' else c):12s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}   | {st[0]:5.1f}     | " + ' | '.join(out) + f" | {d[0]:+5.2f} {d[1]:5.2f} {d[2]:4.0f}%      | {held:3d}                                    | " + ' '.join(yy))
