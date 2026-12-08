"""2026-12-08, owner: "Do all" (four follow-ups). 1 of 4: a rotation half that does not double up on US stock.
The months study showed the rotation picks are usually stock funds that fall with SSO. Logged before: VNQ alone
(dropping it a candidate), top-N, lookback, cash rule, cash below the 200-day (rejected). Named before running:
  no_vti / no_vnq / no_vti_vnq   the fund(s) removed from the seven, always
  nonus_on       while the trend is on, picks only from EFA EEM TLT GLD DBC (no US stock next to SSO); all seven when off
  nonstock_on    while the trend is on, picks only from TLT GLD DBC; all seven when off
  nonstock       picks only from TLT GLD DBC, always
The universe is chosen at each month-end from the trend state that day; top 2 by 6-month return, each must beat T-bills.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 rot_overlap.py"""
import numpy as np, better as B
ALL = list(B.ROT)
class U(B.Live):
    def __init__(s, on_u=None, off_u=None, **k): super().__init__(**k); s.on_u, s.off_u = on_u or ALL, off_u or ALL
    def step(s, i):
        on = s.on
        if not np.isnan(B.sma[i]):
            g = B.X['SPY'][i] / B.sma[i] - 1; on = (g > s.band) if on is None else ((g > -s.band) if on else (g > s.band))
        B.ROT = s.on_u if on else s.off_u
        try: return super().step(i)
        finally: B.ROT = ALL
L = dict(band=.02, panic=.5); NS = ['TLT', 'GLD', 'DBC']; NU = ['EFA', 'EEM', 'TLT', 'GLD', 'DBC']
V = [('live', {}), ('no_vti', dict(on_u=[x for x in ALL if x != 'VTI'], off_u=[x for x in ALL if x != 'VTI'])),
     ('no_vnq', dict(on_u=[x for x in ALL if x != 'VNQ'], off_u=[x for x in ALL if x != 'VNQ'])),
     ('no_vti_vnq', dict(on_u=NU, off_u=NU)), ('nonus_on', dict(on_u=NU)), ('nonstock_on', dict(on_u=NS)), ('nonstock', dict(on_u=NS, off_u=NS))]
if __name__ == "__main__":
    print(f"Jul 2007 - {B.dates[-1]}")
    print(f"{'':12s}| before tax: CAGR Sharpe MaxDD worst yr | after tax CAGR MaxDD | 2007-2015 pre/after  DD | 2016-2026 pre/after  DD | trade days/yr | months <-5% | corr of rotation half with SSO")
    for nm, k in V:
        mk = lambda: U(**L, **k); a = B.sim(mk); b = B.sim(mk, tax=True); sa, sb = B.stats(a[0], a[1]), B.stats(b[0], b[1]); out = []
        for x, y in (('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')):
            p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
        nav = np.r_[1.0, a[0]]; ds = list(a[1]); m = {}
        for j, d in enumerate(ds): m.setdefault(d[:7], []).append(nav[j + 1] / nav[j])
        mr = np.array([np.prod(v) - 1 for v in m.values()])
        st = mk(); s0 = next(i for i, d in enumerate(B.dates) if d >= '2007-07-02'); rr = []; w = {}
        for i in range(200, B.n):
            if i > s0 and st.on: rr.append((sum(w.get(t, 0) * B.R[t][i] for t in w) / max(sum(w.values()), 1e-9) if w else B.C[i], B.R['SSO'][i]))
            if st.step(i) or i == s0: w = dict(st.rot)
        rr = np.array(rr); cor = np.corrcoef(rr[:, 0], rr[:, 1])[0, 1]
        print(f"{nm:12s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {sb[0]:5.1f} {sb[2]:6.1f}       | " + ' | '.join(out) + f" | {a[2] / (len(a[1]) / 252):4.1f}          | {(mr < -.05).sum():3d}         | {cor:.2f}")
