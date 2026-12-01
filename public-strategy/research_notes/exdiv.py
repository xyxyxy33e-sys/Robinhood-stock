"""2026-12-01, owner: "research dividend payout to funds price on the period" (after asking whether holding VNQ for
December earns its payout). Descriptive. For each strategy fund that pays, every ex-dividend date since Jul 2007:
the payout as a share of the prior close; the ex-day PRICE change (close to close, unadjusted); the ex-day TOTAL
return (price change + payout), which is about an ordinary day's return if the price falls by the payout; and total
return over the 10 sessions before, and the 10 sessions after, against the fund's average 10-session return.
'capture' = buy at the close 5 sessions before, sell at the close 5 sessions after (ex-day inside), total return,
against the average 11-session return. VNQ also by calendar month and for its December payout alone."""
import os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
def series(s):
    raw = B._raw(s); ds = [d for d in sorted(raw) if d >= '2007-06-01']; p = np.array([raw[d] for d in ds]); dv = np.zeros(len(ds)); ix = {d: i for i, d in enumerate(ds)}
    for v in ((B._dl(s).get('events') or {}).get('dividends') or {}).values():
        d = dt.datetime.utcfromtimestamp(v['date']).date().isoformat()
        if d in ix: dv[ix[d]] += v['amount']
    tr = np.r_[0, (p[1:] + dv[1:]) / p[:-1] - 1]; pr = np.r_[0, p[1:] / p[:-1] - 1]
    return ds, p, dv, tr, pr
def win(tr, a, b): return np.prod(1 + tr[a:b + 1]) - 1
print("fund | ex-dates | payout % of price | ex-day price | ex-day total | ordinary day | share of payout the price gave up | 10 before | 10 after | avg 10 sessions | capture 11 | avg 11 | t of ex-day total vs ordinary")
keep = {}
for s in ('VNQ', 'VTI', 'EFA', 'EEM', 'IEF', 'TLT', 'DBC', 'SSO', 'BOXX', 'SPY'):
    ds, p, dv, tr, pr = series(s); ex = [i for i in range(11, len(ds) - 11) if dv[i] > 0]; keep[s] = (ds, p, dv, tr, pr, ex)
    if not ex: print(f"{s:4s} | no payouts"); continue
    y = np.array([dv[i] / p[i - 1] for i in ex]); e_tr = tr[ex]; e_pr = pr[ex]; other = np.delete(tr[1:], [i - 1 for i in ex]); base = other.mean()
    drop = np.median((base - e_pr) / y)          # 1.0 = the price fell by the whole payout, relative to an ordinary day
    b10 = np.mean([win(tr, i - 10, i - 1) for i in ex]); a10 = np.mean([win(tr, i + 1, i + 10) for i in ex]); all10 = np.mean([win(tr, k, k + 9) for k in range(1, len(tr) - 10)])
    cap = np.mean([win(tr, i - 4, i + 5) * 1 + 0 for i in ex]); cap = np.mean([np.prod(1 + tr[i - 4:i + 6]) - 1 for i in ex]); all11 = np.mean([np.prod(1 + tr[k:k + 10]) - 1 for k in range(1, len(tr) - 10)])
    t = (e_tr.mean() - base) / (e_tr.std(ddof=1) / len(ex) ** .5)
    print(f"{s:4s} | {len(ex):3d} | {y.mean():6.2%} | {e_pr.mean():+6.2%} | {e_tr.mean():+6.2%} | {base:+6.3%} | {drop:5.0%} | {b10:+6.2%} | {a10:+6.2%} | {all10:+6.2%} | {cap:+6.2%} | {all11:+6.2%} | {t:+5.1f}")
ds, p, dv, tr, pr, ex = keep['VNQ']
print("\nVNQ by calendar month (total return, Jul 2007 - Nov 2026): " + ', '.join(f"{m:02d} {np.mean([np.prod(1 + tr[[i for i, d in enumerate(ds) if d[:7] == ym]]) - 1 for ym in sorted({d[:7] for d in ds if d[5:7] == f'{m:02d}' and d >= '2007-07'})]):+.1%}" for m in range(1, 13)))
print("VNQ, each December payout: ex-date, payout, % of price, ex-day price, ex-day total, 5 sessions before, 5 after, whole December")
for i in ex:
    if ds[i][5:7] == '12':
        mm = [k for k, d in enumerate(ds) if d[:7] == ds[i][:7]]
        print(f"  {ds[i]}  ${dv[i]:.3f}  {dv[i] / p[i - 1]:.2%}  {pr[i]:+.2%}  {tr[i]:+.2%}  {win(tr, i - 5, i - 1):+.1%}  {win(tr, i + 1, i + 5):+.1%}  {np.prod(1 + tr[mm]) - 1:+.1%}")
