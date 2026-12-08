"""2026-12-08, owner: "And what about lvhd, look into it". LVHD = Franklin U.S. Low Volatility High Dividend ETF
(listed 28 Dec 2015, so 2016 on only: no first half, no bear market like 2008 in the data). Logged before: utilities
and staples funds in three roles (rejected) and a held SPY/VTI half. The same roles for LVHD, named before running:
  rot8          LVHD added to the rotation list (top 2 of 8)
  for_vnq / for_vti   LVHD in place of VNQ / VTI in the list
  off           the trend half holds LVHD while the trend is off (no IEF / BOXX, no panic leg)
  held50        the rotation half replaced by LVHD held (reset to 50/50 when the trend half trades)
  held20        20% LVHD bought and held, the other 80% on the live rules
All from 2016-01-04 against the live rules on the same days; before the fund has six months of history it cannot be picked.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 lvhd.py"""
import os, datetime as dt
import numpy as np, better as B
import spy_half as SH
def add(sym):
    p = B.yh(sym); raw = B._raw(sym); first = min(d for d in p if d in set(B.dates)); x = np.array([p.get(d, np.nan) for d in B.dates]); i0 = B.dates.index(first)
    x[:i0] = x[i0]; x = np.where(np.isnan(x), np.nan, x)
    for i in range(1, B.n):
        if np.isnan(x[i]): x[i] = x[i - 1]
    B.X[sym] = x; B.R[sym] = np.r_[0, x[1:] / x[:-1] - 1]; a = np.zeros(B.n); rd = sorted(raw)
    for v in ((B._dl(sym).get('events') or {}).get('dividends') or {}).values():
        d = dt.datetime.utcfromtimestamp(v['date']).date().isoformat()
        if d in B.dates:
            prev = [q for q in rd if q < d]
            if prev: a[B.dates.index(d)] += v['amount'] / raw[prev[-1]]
    B.DY[sym] = a; return first
SYM = os.environ.get('SYM', 'LVHD')   # 2026-12-08, owner: "what about lvhi, non us": SYM=LVHI, output lvhi.txt (adds for_efa)
first = add(SYM); B.QUAL.add(SYM); ALL = list(B.ROT); S0 = max('2016-01-04', first); L = dict(band=.02, panic=.5)
if __name__ == "__main__":
    i0 = B.dates.index(first); print(f"{SYM} first session {first}; profile {first} - {B.dates[-1]} (total return)")
    print(f"{'':6s}| CAGR   vol  MaxDD | 2018Q4  2020 Feb19-Mar23  2022  | beta to SPY  corr with SSO | avg return in SPY down / up months | yield now")
    ds = B.dates[i0:]; spy = B.R['SPY'][i0 + 1:]
    def per(x, a, b): ix = [k for k, d in enumerate(B.dates) if a <= d <= b]; return x[ix[-1]] / x[ix[0] - 1] - 1
    for s in (SYM, 'SPY', 'VTI', 'EFA', 'EEM', 'VNQ', 'IEF', 'TLT', 'GLD'):
        x = B.X[s][i0:]; r = x[1:] / x[:-1] - 1; m = {}; ms = {}
        for k, d in enumerate(ds[1:]): m.setdefault(d[:7], []).append(1 + r[k]); ms.setdefault(d[:7], []).append(1 + spy[k])
        mr = np.array([np.prod(v) - 1 for v in m.values()]); sr = np.array([np.prod(v) - 1 for v in ms.values()])
        yl = B.DY[s][-252:].sum()
        print(f"{s:6s}| {((x[-1] / x[0]) ** (252 / len(r)) - 1) * 100:5.1f} {r.std(ddof=1) * 252 ** .5 * 100:5.1f} {(x / np.maximum.accumulate(x) - 1).min() * 100:6.1f} | {per(B.X[s], '2018-10-01', '2018-12-31') * 100:+6.1f}  {per(B.X[s], '2020-02-20', '2020-03-23') * 100:+6.1f}            {per(B.X[s], '2022-01-03', '2022-12-30') * 100:+6.1f} | {np.cov(r, spy)[0, 1] / spy.var(ddof=1):5.2f}        {np.corrcoef(r, B.R['SSO'][i0 + 1:])[0, 1]:5.2f}         | {mr[sr < 0].mean() * 100:+5.1f} / {mr[sr >= 0].mean() * 100:+5.1f}                      | {yl * 100:4.1f}%")
    class Rt(B.Live):
        def __init__(s, u, **k): super().__init__(**k); s.u = u
        def step(s, i):
            B.ROT = s.u
            try: return super().step(i)
            finally: B.ROT = ALL
    class Off(B.Live):
        def target(s):
            t = super().target()
            if s.on is False: t.pop('IEF', None) if 'IEF' not in s.rot else None; t[SYM] = t.get(SYM, 0) + .5
            return t
    class Slice(B.Live):
        def target(s): t = {k: v * .8 for k, v in super().target().items()}; t[SYM] = t.get(SYM, 0) + .2; return t
    V = [('live', lambda: B.Live(**L)), ('rot8', lambda: Rt(ALL + [SYM], **L)), ('for_vnq', lambda: Rt([x for x in ALL if x != 'VNQ'] + [SYM], **L)),
         ('for_vti', lambda: Rt([x for x in ALL if x != 'VTI'] + [SYM], **L)), ('for_efa', lambda: Rt([x for x in ALL if x != 'EFA'] + [SYM], **L)), ('off', lambda: Off(band=.02, panic=0)),
         ('held50', lambda: SH.H(fund=SYM, **L)), ('held20', lambda: Slice(**L)),
         ('VTI held50', lambda: SH.H(fund='VTI', **L)), ('no_vnq', lambda: Rt([x for x in ALL if x != 'VNQ'], **L)), (SYM + ' alone', lambda: B.Static({SYM: 1.0})), ('EFA alone', lambda: B.Static({'EFA': 1.0})), ('SPY alone', lambda: B.Static({'SPY': 1.0}))]
    print(f"\nIn the strategy, {S0} - {B.dates[-1]}")
    print(f"{'':11s}| before tax: CAGR Sharpe MaxDD worst yr | after tax CAGR MaxDD | 2016-2020 / 2021-2026 before tax | months held (the fund in rotation)")
    for nm, mk in V:
        a = B.sim(mk, start=S0); b = B.sim(mk, start=S0, tax=True); sa, sb = B.stats(a[0], a[1]), B.stats(b[0], b[1])
        h1 = B.stats(*B.sim(mk, start=S0, end='2020-12-31')[:2])[0]; h2 = B.stats(*B.sim(mk, start='2021-01-04')[:2])[0]; held = ''
        if nm in ('rot8', 'for_vnq', 'for_vti', 'for_efa'):
            st = mk(); c = 0
            for i in range(200, B.n):
                st.step(i)
                if i in B.mes and B.dates[i] >= S0 and SYM in st.rot: c += 1
            held = f"{c} of {sum(1 for i in B.me if B.dates[i] >= S0)}"
        print(f"{nm:11s}| {sa[0]:5.1f} {sa[1]:5.2f} {sa[2]:6.1f} {sa[3]:6.1f}            | {sb[0]:5.1f} {sb[2]:6.1f}       | {h1:5.1f} / {h2:5.1f}                    | {held}")
