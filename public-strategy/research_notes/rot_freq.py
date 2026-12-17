"""2026-12-17, owner: "What about a biweekly rotation rebalancing". The rotation is re-ranked at each month-end on
the 6 months to that day. Here it is re-ranked more often, each time on the 126 sessions to that day (and the T-bill
hurdle over the same days). Named before running; everything else as live (DVY list, 2.5% band):
  monthly (live)    calendar month-ends, month-end to month-end 6 months back
  every 21          every 21 sessions on a 126-session window (the same pace off the calendar; shows what the window change alone does)
  twice a month     month-end and the 10th session of each month
  every 10          every 10 sessions (biweekly)
  every 5           weekly
  daily
Run: PUB_CACHE=<dir> PUB_END=<date> python3 rot_freq.py"""
import inspect
import numpy as np, better as B, rh
src = inspect.getsource(B.Live.step); a = src.index("                nr = {}"); b = src.index("            elif s.rot_kind == 'none'")
src = src[:a] + "                nr = s.pick(i, j, cr)\n" + src[b:]; ns = {}; exec("def _wrap():\n" + src + "    return step\n", vars(B), ns); STEP = ns['_wrap']()
dom = {}; cnt = 0
for i, d in enumerate(B.dates):
    cnt = 1 if (i == 0 or d[:7] != B.dates[i-1][:7]) else cnt + 1; dom[i] = cnt
class L(B.Live):
    def __init__(s, mode='monthly', **k): super().__init__(band=.025, panic=.5, **k); s.mode = mode; s.nsw = 0
    def top(s, i, j, cr):
        return {t: 0.5 for m, t in sorted(((B.X[t][i] / B.X[t][j] - 1, t) for t in B.ROT), reverse=True)[:2] if m > cr}
    def pick(s, i, j, cr): return s.top(i, j, cr) if s.mode == 'monthly' else dict(s.rot)
    def due(s, i):
        m = s.mode
        return (m == 'daily') or (m == 'every 5' and i % 5 == 0) or (m == 'every 10' and i % 10 == 0) or (m == 'every 21' and i % 21 == 0) or (m == 'twice a month' and (i in B.mes or dom[i] == 10))
    def step(s, i):
        old = dict(s.rot); tr = STEP(s, i)
        if s.mode != 'monthly' and i >= 210 and s.due(i):
            j = i - 126; nr = s.top(i, j, np.prod(1 + B.C[j + 1:i + 1]) - 1)
            if nr != s.rot: s.rot = nr; tr = True
        if s.rot != old: s.nsw += 1
        return tr
H = [('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')]; base = None
print(f"Jul 2007 - {B.dates[-1]}")
print(f"{'rotation re-ranked':18s}| CAGR  Sharpe MaxDD worst yr | after tax | 2007-15 pre / after  DD | 2016-26 pre / after  DD | vs live: diff  s.e.  ahead in | rotation changes/yr | trade days/yr | 2008   2022   2026")
for mode in ('monthly', 'every 21', 'twice a month', 'every 10', 'every 5', 'daily'):
    box = {}
    def mk(): box['o'] = L(mode=mode); return box['o']
    a = B.sim(mk); nsw = box['o'].nsw; t = B.sim(mk, tax=True); sa, st = B.stats(a[0], a[1]), B.stats(t[0], t[1]); out = []
    for x, y in H:
        p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
    if base is None: base = rh.lr(a[0])
    d = rh.boot(rh.lr(a[0]) - base) if mode != 'monthly' else (0, 0, 0); yy = []
    for y in ('2008', '2022', '2026'):
        k = [j for j, x in enumerate(a[1]) if x[:4] == y]; yy.append(f"{(a[0][k[-1]] / a[0][k[0]-1] - 1)*100:+5.1f}")
    print(f"{mode + (' (live)' if mode == 'monthly' else ''):18s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}   | {st[0]:5.1f}     | " + ' | '.join(out) + f" | {d[0]:+5.2f} {d[1]:5.2f} {d[2]:4.0f}%      | {nsw / (B.n / 252):5.1f}               | {a[2] / (len(a[0]) / 252):5.1f}         | " + ' '.join(yy))
