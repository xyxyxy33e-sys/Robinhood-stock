"""2026-12-17, owner: "continue the Friday rebalancing test, every 1/2/3/4 Friday rebalancing". Follows rot_freq.py
and models the live rule adopted that day: on a rotation Friday the six funds are ranked on the 126 sessions ending
at the previous close (Thursday), the T-bill hurdle over the same days, and the trade is at that Friday's close; a
Friday with no session trades at the next session. Every 1, 2, 3 and 4 Fridays, and for 2-4 every possible starting
week (phase), because which Fridays are used is arbitrary. The live schedule (2027-01-01, every 2) is phase A of 2.
Baseline: the monthly month-end rule. Run: PUB_CACHE=<dir> PUB_END=<date> python3 rot_fridays.py"""
import inspect, datetime as dt
import numpy as np, better as B, rh
src = inspect.getsource(B.Live.step); a = src.index("                nr = {}"); b = src.index("            elif s.rot_kind == 'none'")
src = src[:a] + "                nr = s.pick(i, j, cr)\n" + src[b:]; ns = {}; exec("def _wrap():\n" + src + "    return step\n", vars(B), ns); STEP = ns['_wrap']()
A0 = dt.date(2027, 1, 1); D = [dt.date.fromisoformat(x) for x in B.dates]
def days(k, ph):
    out = set(); f = A0 - dt.timedelta(days=7 * 1200); i = 0
    while f <= D[-1]:
        w = (f - A0).days // 7
        if w % k == ph:
            while i < B.n and D[i] < f: i += 1
            if i < B.n and (D[i] - f).days < 7: out.add(i)
        f += dt.timedelta(days=7)
    return out
class L(B.Live):
    def __init__(s, rd=None, **k): super().__init__(band=.025, panic=.5, **k); s.rd = rd; s.nsw = 0
    def top(s, i, j, cr): return {t: 0.5 for m, t in sorted(((B.X[t][i] / B.X[t][j] - 1, t) for t in B.ROT), reverse=True)[:2] if m > cr}
    def pick(s, i, j, cr): return s.top(i, j, cr) if s.rd is None else dict(s.rot)
    def step(s, i):
        old = dict(s.rot); tr = STEP(s, i)
        if s.rd is not None and i >= 212 and i in s.rd:
            e = i - 1; j = e - 126; nr = s.top(e, j, np.prod(1 + B.C[j + 1:e + 1]) - 1)
            if nr != s.rot: s.rot = nr; tr = True
        if s.rot != old: s.nsw += 1
        return tr
H = [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')]; base = None
print(f"Jul 2007 - {B.dates[-1]}")
print(f"{'rotation re-ranked':22s}| CAGR  Sharpe MaxDD worst yr | after tax | 2007-15 pre / after  DD | 2016-26 pre / after  DD | vs monthly: diff  s.e.  ahead in | rotation changes/yr | 2008   2022   2026")
V = [('monthly (was live)', None)] + [(f"every {k} Fridays{'' if k == 1 else ', phase ' + 'ABCD'[ph]}", (k, ph)) for k in (1, 2, 3, 4) for ph in range(k)]; agg = {}
for nm, kp in V:
    rd = days(*kp) if kp else None; box = {}
    def mk(): box['o'] = L(rd=rd); return box['o']
    a = B.sim(mk); nsw = box['o'].nsw; t = B.sim(mk, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1]); out = []; hv = []
    for x, y in H:
        p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     "); hv += [p[0], q[0]]
    if base is None: base = rh.lr(a[0])
    d = rh.boot(rh.lr(a[0]) - base) if kp else (0, 0, 0); yy = []
    for y in ('2008', '2022', '2026'):
        k_ = [j for j, x in enumerate(a[1]) if x[:4] == y]; yy.append(f"{(a[0][k_[-1]] / a[0][k_[0]-1] - 1)*100:+5.1f}")
    print(f"{nm:22s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}   | {st[0]:5.1f}     | " + ' | '.join(out) + f" | {d[0]:+5.2f} {d[1]:5.2f} {d[2]:4.0f}%         | {nsw / (B.n / 252):5.1f}               | " + ' '.join(yy))
    if kp: agg.setdefault(kp[0], []).append((sa[0], sa[1], sa[2], st[0], hv[0], hv[2], d[0], nsw / (B.n / 252), rh.lr(a[0]) - base))
print("\nAverage over the phases:  CAGR Sharpe  worst drop (worst phase)  after tax | 2007-15  2016-26 | vs monthly: diff  s.e. of the average | changes/yr")
for k, v in agg.items():
    m = lambda j: np.mean([x[j] for x in v]); dd = np.mean([x[8] for x in v], axis=0); bt = rh.boot(dd)
    print(f"every {k} Fridays          {m(0):5.1f} {m(1):5.2f}  {m(2):6.1f} ({min(x[2] for x in v):6.1f})        {m(3):5.1f}     | {m(4):5.1f}    {m(5):5.1f}   | {bt[0]:+5.2f} {bt[1]:5.2f} ({bt[2]:.0f}% ahead)        | {m(7):5.1f}")
