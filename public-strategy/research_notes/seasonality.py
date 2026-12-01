"""2026-12-01, owner: "each fund's performance in every month". Descriptive. Total return by calendar month for the
strategy's funds, Jul 2007 - Oct 2026 (19-20 observations per cell). A cell is marked * only if its t-statistic is
beyond 2 AND its average has the same sign in 2007-2015 and 2016-2026; with 108 cells about 5 would pass t alone by
chance. Part B: the S&P 500 index (price only) by month for 1960-2006 and 2007-2026, as a longer check."""
import os, sys, json, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
F = ('VTI', 'EFA', 'EEM', 'TLT', 'GLD', 'DBC', 'VNQ', 'IEF', 'SSO')
def monthly(x, dates, start='2007-07'):
    out = {}
    for k in range(1, len(B.me)):
        i, j = B.me[k - 1], B.me[k]
        if dates[j][:7] >= start: out[dates[j][:7]] = x[j] / x[i] - 1
    return out
M = {t: monthly(B.X[t], B.dates) for t in F}
names = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(); stars = []
print("A. Average total return by calendar month, Jul 2007 - Oct 2026 (* = t beyond 2 and same sign in both halves)")
print("      " + ''.join(f"{n:>8s}" for n in names) + "   | all months")
for t in F:
    row = f"{t:5s} "
    for m in range(1, 13):
        v = np.array([r for ym, r in M[t].items() if int(ym[5:]) == m]); a = np.array([r for ym, r in M[t].items() if int(ym[5:]) == m and ym < '2016']); b = np.array([r for ym, r in M[t].items() if int(ym[5:]) == m and ym >= '2016'])
        ts = v.mean() / (v.std(ddof=1) / len(v) ** .5); ok = abs(ts) > 2 and np.sign(a.mean()) == np.sign(b.mean())
        if ok: stars.append((t, names[m - 1], v.mean(), ts, np.mean(v > 0), a.mean(), b.mean(), len(v)))
        row += f"{v.mean():+7.1%}{'*' if ok else ' '}"
    print(row + f"  | {np.mean(list(M[t].values())):+.1%}")
print("\n   share of years the month was up")
for t in F: print(f"{t:5s} " + ''.join(f"{np.mean([r > 0 for ym, r in M[t].items() if int(ym[5:]) == m]):>7.0%} " for m in range(1, 13)))
print("\n   marked cells: fund, month, average, t, years up, 2007-15 average, 2016-26 average, n")
for s in stars: print(f"   {s[0]:4s} {s[1]}  {s[2]:+.1%}  t {s[3]:+.1f}  up {s[4]:.0%}  {s[5]:+.1%} / {s[6]:+.1%}  n {s[7]}")
d = json.load(open(os.path.join(B.CACHE, 'GSPC_long.json')))['chart']['result'][0]
gs = {(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if v}
ds = sorted(gs); last = {}
for x in ds: last[x[:7]] = gs[x]
ym = sorted(last); mr = {ym[k]: last[ym[k]] / last[ym[k - 1]] - 1 for k in range(1, len(ym))}
print("\nB. S&P 500 index by month (price only)")
for a, b in (('1960', '2006'), ('2007', '2026')):
    print(f"   {a}-{b} " + ''.join(f"{np.mean([r for k, r in mr.items() if a <= k[:4] <= b and int(k[5:]) == m]):+7.1%} " for m in range(1, 13)))
print("   up, 1960-2026 " + ''.join(f"{np.mean([r > 0 for k, r in mr.items() if '1960' <= k[:4] and int(k[5:]) == m]):>7.0%} " for m in range(1, 13)))
