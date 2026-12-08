"""2026-12-08, owner: "Do all". 4 of 4: tax handling instead of signals. Live rules; the engine of better.py (average
cost per ticker, 38.8% short-term and ordinary, 18.8% long-term, tax paid each year end, losses carried forward
without limit and without the $3,000 ordinary offset) with two additions, named before running:
  harvest_ye       on the last session of each year, every holding below its cost is sold and replaced at once by a
                   similar fund (VTI->ITOT, EFA->IEFA, EEM->IEMG, TLT->SPTL, GLD->IAU, DBC->PDBC, VNQ->SCHH, IEF->
                   SCHR, SSO->SPUU; modelled as the same return), 5bp each way; the loss is booked that year and the
                   holding period starts again
  harvest_mo5      the same at any month-end when a holding is more than 5% below its cost
  lt_wait          a rotation fund that is to be dropped while it shows a gain and was opened 300-365 days ago is
                   kept until day 366 (long-term rate), then the pending rotation is applied
  both             harvest_ye + lt_wait
Not testable here: choosing lots (the engine keeps one average cost; live already sells highest-cost lots first).
Run: PUB_CACHE=<dir> PUB_END=<date> python3 tax_handling.py"""
import numpy as np, better as B
dates, R, C, DY, QUAL = B.dates, B.R, B.C, B.DY, B.QUAL
class LW(B.Live):
    def __init__(s, **k): super().__init__(**k); s.op = {}; s.want = {}; s.nw = 0; s.wait = False
    def step(s, i):
        held = dict(s.rot); s.rot = s.want; tr = super().step(i); s.want = dict(s.rot); new = s.want
        if new != held:
            age = lambda f: (np.datetime64(dates[i]) - np.datetime64(s.op[f][0])).astype(int)
            keep = [f for f in held if f not in new and f in s.op and 300 <= age(f) <= 365 and B.X[f][i] > s.op[f][1]]
            if keep:
                fill = [f for f in new if f not in keep][:max(0, 2 - len(keep))]; new = {f: .5 for f in keep + fill}
                if not s.wait: s.nw += 1
            s.wait = bool(keep)
        else: s.wait = False
        if new != held: tr = True
        s.rot = new
        for f in new:
            if f not in s.op: s.op[f] = (dates[i], B.X[f][i])
        for f in list(s.op):
            if f not in new: del s.op[f]
        return tr
def simh(mk, start='2007-07-02', end='9999', tax=True, harvest=None, thr=0.0):
    st_ = mk(); s0 = next(i for i, d in enumerate(dates) if d >= start); e0 = max(i for i, d in enumerate(dates) if d <= end)
    for i in range(200, s0): st_.step(i)
    w = {}; V = 1.0; out = []; basis = {}; opened = {}; gst = glt = ordi = qd = cf = 0.0; yr = dates[s0][:4]; ntr = 0; nh = 0; hl = 0.0; paid = 0.0
    for i in range(s0, e0 + 1):
        if i > s0:
            r = sum(w[s] * R[s][i] for s in w) + (1 - sum(w.values())) * C[i]; ordi += V * (1 - sum(w.values())) * C[i]
            for s in w:
                if DY[s][i]:
                    if s in QUAL: qd += V * w[s] * DY[s][i]
                    else: ordi += V * w[s] * DY[s][i]
            V *= 1 + r; w = {s: w[s] * (1 + R[s][i]) / (1 + r) for s in w}
            if tax and dates[i][:4] != yr:
                nst = gst + cf; t = max(nst, 0) * 0.388 + max(glt + min(nst, 0), 0) * 0.188 + max(ordi, 0) * 0.388 + qd * 0.188
                cf = min(nst + glt, 0) if nst + glt < 0 else 0.0
                for s in list(basis): basis[s] *= (1 - t / V) if V > 0 else 1
                paid += t / V; V -= t; gst = glt = ordi = qd = 0.0; yr = dates[i][:4]
            out.append(V)
        if st_.step(i) or i == s0:
            t = st_.target()
            if i > s0: ntr += 1
            for s in set(w) | set(t):
                a, b = w.get(s, 0) * V, t.get(s, 0) * V
                if b < a - 1e-12:
                    frac = (a - b) / a; gain = (a - basis.get(s, a)) * frac
                    if (np.datetime64(dates[i]) - np.datetime64(opened.get(s, dates[i]))).astype(int) > 365: glt += gain
                    else: gst += gain
                    basis[s] = basis.get(s, a) * (1 - frac)
                elif b > a + 1e-12:
                    if a <= 1e-12: opened[s] = dates[i]
                    basis[s] = basis.get(s, 0) + (b - a)
                V -= 0.0005 * abs(b - a)
            w = {s: v for s, v in t.items() if v > 0}
        last_y = i < e0 and dates[i + 1][:4] != dates[i][:4]; last_m = i in B.mes
        if tax and harvest and ((harvest == 'ye' and last_y) or (harvest == 'mo' and last_m)):
            for s in w:
                a = w[s] * V; b0 = basis.get(s, a)
                if a < b0 * (1 - thr) - 1e-12:
                    if (np.datetime64(dates[i]) - np.datetime64(opened.get(s, dates[i]))).astype(int) > 365: glt += a - b0
                    else: gst += a - b0
                    hl += (b0 - a) / V; basis[s] = a; opened[s] = dates[i]; V -= 0.001 * a; nh += 1
    if tax:
        un = sum(w[s] * V - basis.get(s, 0) for s in w)
        V -= max(un + glt + min(gst + cf, 0), 0) * 0.188 + max(gst + cf, 0) * 0.388 + max(ordi, 0) * 0.388 + qd * 0.188; out[-1] = V
    return np.array(out), dates[s0 + 1:e0 + 1], ntr, (nh, hl, paid, getattr(st_, 'nw', 0))
L = dict(band=.02, panic=.5)
V_ = [('live', lambda: B.Live(**L), {}), ('harvest_ye', lambda: B.Live(**L), dict(harvest='ye')), ('harvest_mo5', lambda: B.Live(**L), dict(harvest='mo', thr=.05)),
      ('lt_wait', lambda: LW(**L), {}), ('both', lambda: LW(**L), dict(harvest='ye'))]
print(f"Jul 2007 - {dates[-1]}, after tax")
print(f"{'':12s}| before tax CAGR | after tax: CAGR MaxDD | 2007-2015 | 2016-2026 | harvests  losses booked (% of value, summed)  tax paid (% of value, summed) | rotations delayed")
for nm, mk, k in V_:
    p = B.stats(*simh(mk, tax=False)[:2]); a = simh(mk, **k); sa = B.stats(a[0], a[1])
    h1 = B.stats(*simh(mk, end='2015-12-31', **k)[:2]); h2 = B.stats(*simh(mk, start='2016-01-04', **k)[:2])
    print(f"{nm:12s}| {p[0]:5.1f}           | {sa[0]:5.2f} {sa[2]:6.1f}       | {h1[0]:5.2f}     | {h2[0]:5.2f}     | {a[3][0]:4d}      {a[3][1] * 100:6.1f}                                 {a[3][2] * 100:6.1f}                      | {a[3][3]}")
