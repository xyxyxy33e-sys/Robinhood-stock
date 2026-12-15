"""2026-12-15, owner: "Do all 5" (4 of 5): SPUU (Direxion Daily S&P 500 Bull 2X) in place of SSO. Never tested.
Adjusted prices from SPUU's first full month (Jun 2014). Run: PUB_CACHE=<dir> PUB_END=<date> python3 spuu.py"""
import numpy as np, better as B, rh
rh.add('SPUU'); a = '2014-06-02'; i0 = B.dates.index(a); d = B._dl('SPUU'); q = d['indicators']['quote'][0]
vol = [(c or 0) * (v or 0) for c, v in zip(q['close'], q['volume'])]; d2 = B._dl('SSO'); q2 = d2['indicators']['quote'][0]; vol2 = [(c or 0) * (v or 0) for c, v in zip(q2['close'], q2['volume'])]
print(f"Dollar volume, last 60 sessions, daily median: SPUU ${np.median(vol[-60:])/1e6:.1f}M, SSO ${np.median(vol2[-60:])/1e6:.0f}M")
print("window              | SPUU CAGR  vol  MaxDD | SSO CAGR  vol  MaxDD | SPUU minus SSO per year | daily corr | tracking gap (daily return difference, annualised st.dev.)")
for p, q_ in ((a, '9999'), (a, '2019-12-31'), ('2020-01-02', '9999'), ('2023-01-03', '9999')):
    k = [i for i, x in enumerate(B.dates) if p <= x <= q_][1:]; ru, rs = B.R['SPUU'][k], B.R['SSO'][k]; f = lambda r: (np.prod(1 + r) ** (252 / len(r)) - 1) * 100
    dd = lambda r: ((np.cumprod(1 + r) / np.maximum.accumulate(np.cumprod(1 + r))) - 1).min() * 100
    print(f"{p} - {B.dates[k[-1]]} | {f(ru):6.2f} {ru.std()*1587:5.1f} {dd(ru):6.1f} | {f(rs):6.2f} {rs.std()*1587:5.1f} {dd(rs):6.1f} | {f(ru)-f(rs):+5.2f}                   | {np.corrcoef(ru, rs)[0,1]:.4f}     | {(ru-rs).std()*1587:.2f}%")
yrs = sorted({x[:4] for x in B.dates[i0:]}); print("By year, SPUU minus SSO: " + ' '.join(f"{y}:{(np.prod(1+B.R['SPUU'][[i for i,x in enumerate(B.dates) if x[:4]==y and i>i0]])/np.prod(1+B.R['SSO'][[i for i,x in enumerate(B.dates) if x[:4]==y and i>i0]])-1)*100:+.2f}" for y in yrs))
class U(B.Live):
    def target(s):
        t = super().target()
        if 'SSO' in t: t['SPUU'] = t.pop('SSO')
        return t
B.QUAL.add('SPUU'); base = None
print(f"\nWhole strategy {a} - {B.dates[-1]}:      CAGR  Sharpe MaxDD | after tax | vs live: diff  s.e.  ahead in")
for nm, mk in (('live (SSO)', lambda: B.Live(band=.025, panic=.5)), ('SPUU', lambda: U(band=.025, panic=.5))):
    x = B.sim(mk, start=a); s = B.stats(x[0], x[1]); t = B.stats(*B.sim(mk, start=a, tax=True)[:2])
    if base is None: base = rh.lr(x[0])
    e = rh.boot(rh.lr(x[0]) - base); print(f"{nm:38s} {s[0]:5.2f} {s[1]:5.2f} {s[2]:6.1f} | {t[0]:5.2f}     | {e[0]:+5.2f} {e[1]:5.2f} {e[2]:4.0f}%")
