"""2026-12-08, owner: "test dropping rotation, whole account sso when on". The live trend half run on the whole account:
SSO (vol target 30%) while SPY is above its 200-day with the 2% band, else IEF if it beats T-bills, else cash, with
the VIX-panic leg. Logged before: splits 30/70 to 70/30 (a straight line of return for drawdown); 100/0 is the end of
that line. Also 75/25 for the step in between. Run: PUB_CACHE=<dir> PUB_END=<date> python3 trend_only.py"""
import numpy as np, better as B
class W(B.Live):
    def __init__(s, tw, **k): super().__init__(**k); s.tw = tw
    def target(s):
        t = super().target(); return {k: v * (2 * (1 - s.tw) if k in s.rot else 2 * s.tw) for k, v in t.items()}
L = dict(band=.02, panic=.5)
if __name__ == "__main__":
    rows = [('live 50/50', lambda: B.Live(**L)), ('75/25', lambda: W(.75, **L)), ('trend 100', lambda: B.Live(rot='none', **L)), ('spy held', lambda: B.Static({'SPY': 1.0}))]
    print(f"Jul 2007 - {B.dates[-1]}")
    print(f"{'':11s}| before tax: CAGR Sharpe MaxDD worst yr | after tax CAGR MaxDD | 2007-2015 pre/after  DD | 2016-2026 pre/after  DD | trade days/yr | months <-5% <-10% worst | vol")
    res = {}
    for nm, mk in rows:
        a = B.sim(mk); b = B.sim(mk, tax=True); sa, sb = B.stats(a[0], a[1]), B.stats(b[0], b[1]); out = []; res[nm] = a
        for x, y in (('2007-07-02', '2015-12-31'), ('2016-01-04', '9999')):
            p = B.stats(*B.sim(mk, start=x, end=y)[:2]); q = B.stats(*B.sim(mk, start=x, end=y, tax=True)[:2]); out.append(f"{p[0]:5.1f} / {q[0]:4.1f} {p[2]:6.1f}     ")
        nav = np.r_[1.0, a[0]]; ds = list(a[1]); m = {}
        for k, d in enumerate(ds): m.setdefault(d[:7], []).append(nav[k + 1] / nav[k])
        mr = np.array([np.prod(v) - 1 for v in m.values()]); r = nav[1:] / nav[:-1] - 1
        print(f"{nm:11s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {sb[0]:5.1f} {sb[2]:6.1f}       | " + ' | '.join(out) + f" | {a[2] / (len(a[1]) / 252):4.1f}          | {(mr < -.05).sum():3d} {(mr < -.10).sum():3d} {mr.min():+.1%} | {r.std(ddof=1) * 252 ** .5:.1%}")
    print("\ncalendar years, before tax"); ds = list(res['live 50/50'][1]); print('year  ' + ''.join(f"{n:>11s}" for n in res))
    for y in sorted({d[:4] for d in ds}):
        ix = [k for k, d in enumerate(ds) if d[:4] == y]; print(y + '  ' + ''.join(f"{np.r_[1.0, a[0]][ix[-1] + 1] / np.r_[1.0, a[0]][ix[0]] - 1:+11.1%}" for a in res.values()))
    print("\ndrawdowns deeper than 15%, trend 100 (peak, trough, depth, days to recover)")
    nav = np.r_[1.0, res['trend 100'][0]]; pk = 0; i = 1
    while i < len(nav):
        if nav[i] >= nav[pk]: pk = i; i += 1; continue
        j = i
        while j < len(nav) and nav[j] < nav[pk]: j += 1
        lo = pk + int(np.argmin(nav[pk:j])); dd = nav[lo] / nav[pk] - 1
        if dd < -.15: print(f"  {ds[pk - 1] if pk else ds[0]}  {ds[lo - 1]}  {dd:+.1%}  {'not yet' if j >= len(nav) else str(j - pk) + ' sessions'}")
        pk = j if j < len(nav) else pk; i = j + 1
