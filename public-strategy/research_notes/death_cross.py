"""2026-12-15, owner: "study spy's death crossing of 50 dma vs 200 dma". Logged before: the golden/death cross as the
trend half's SIGNAL was rejected twice (fifty.py, fifty_long.py: fewer trades, -59% drawdown). Not done before: an
event study of the death cross itself. S&P 500 price index, daily closes from 1928 (no dividends: forward returns are
price returns, and the 'live rule' here is the 2.5% band on the price index, close to but not exactly the live signal).
Death cross = 50-day average closes below the 200-day after being at or above it; golden cross the reverse.
Run: PUB_CACHE=<dir with a fresh GSPC_long.json> python3 death_cross.py"""
import os, json, datetime as dt
import numpy as np
d = json.load(open(os.path.join(os.environ['PUB_CACHE'], 'GSPC_long.json')))['chart']['result'][0]
gs = {(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if v}
D = sorted(gs); p = np.array([gs[x] for x in D]); n = len(p)
def ma(k):
    c = np.cumsum(np.insert(p, 0, 0)); o = np.full(n, np.nan); o[k-1:] = (c[k:] - c[:-k]) / k; return o
m50, m200 = ma(50), ma(200); below = m50 < m200
dc = [i for i in range(200, n) if below[i] and not below[i-1]]; gc = [i for i in range(200, n) if not below[i] and below[i-1]]
g = p / m200 - 1; live = np.zeros(n, bool); on = False            # live rule on the price index, 2.5% band
for i in range(199, n):
    if on and g[i] < -.025: on = False
    elif not on and g[i] > .025: on = True
    live[i] = on
H = [21, 63, 126, 252]
def fwd(i, h): return p[i+h] / p[i] - 1 if i + h < n else np.nan
def row(v): v = np.array(v); v = v[~np.isnan(v)]; return f"{np.mean(v)*100:+6.1f} {np.median(v)*100:+6.1f} {np.mean(v>0)*100:4.0f}%"
def summary(name, ev):
    print(f"{name:34s} n={len(ev):3d} | " + ' | '.join(row([fwd(i, h) for i in ev]) for h in H))
print(f"S&P 500 price index {D[0]} - {D[-1]}. Columns per horizon: mean, median, share positive.")
print(f"{'':34s}       | " + ' | '.join(f"{h:3d} sessions        " for h in H))
allv = list(range(200, n)); summary('Any day', allv)
summary('Death crosses', dc); summary('Golden crosses', gc)
for a, b in [('1928', '1959'), ('1960', '1989'), ('1990', '2026')]:
    summary(f'Death crosses {a}-{b}', [i for i in dc if a <= D[i][:4] <= b])
summary('Any day with 50 below 200', [i for i in allv if below[i]]); summary('Any day with 50 above 200', [i for i in allv if not below[i]])
print(f"\nDays with the 50 below the 200: {below[200:].mean()*100:.0f}%.  Annualised price return on those days {((1+np.mean(np.diff(p)[199:][below[200:][:-1] if False else below[199:-1]]/p[199:-1][below[199:-1]]))**252-1)*100:+.1f}%, on the others {((1+np.mean((np.diff(p)/p[:-1])[199:][~below[199:-1]]))**252-1)*100:+.1f}%")
print("\nEach death cross: drop from the 1-year high at the cross; further fall to the low before the next golden cross; sessions to that low and to the golden cross;")
print("price at the golden cross against the death cross (negative = selling at the death cross and buying back at the golden cross was right); days the live rule had already been off")
print("date        off high | further low  days | to golden  price then | +3m    +6m    +12m  | live off since (sessions before the cross)")
rec = []
for i in dc:
    j = next((k for k in gc if k > i), None); e = j if j else n - 1
    hi = p[max(0, i-252):i+1].max(); lo = p[i:e+1].min(); kl = i + int(np.argmin(p[i:e+1]))
    k = i
    while k > 0 and not live[k]: k -= 1
    lead = i - k if not live[i] else -1
    rec.append((D[i], p[i]/hi-1, lo/p[i]-1, kl-i, (e-i) if j else None, p[e]/p[i]-1 if j else None, fwd(i,63), fwd(i,126), fwd(i,252), lead))
    f = lambda x: '   n/a' if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:+6.1f}"
    print(f"{D[i]}  {f(rec[-1][1])} |  {f(rec[-1][2])}   {kl-i:4d} | {(str(e-i) if j else 'open'):>6s}    {f(rec[-1][5])}    | {f(rec[-1][6])} {f(rec[-1][7])} {f(rec[-1][8])} | " + ('still on' if lead < 0 else str(lead)))
R = [r for r in rec if r[5] is not None]
fl = np.array([r[2] for r in R]); bb = np.array([r[5] for r in R]); oh = np.array([r[1] for r in rec])
print(f"\nCompleted death crosses: {len(R)}.  Drop already taken at the cross: mean {oh.mean()*100:.1f}%, median {np.median(oh)*100:.1f}%")
print(f"Further fall after the cross: median {np.median(fl)*100:.1f}%, mean {fl.mean()*100:.1f}%; under 5% in {np.mean(fl>-.05)*100:.0f}%, 5-10% in {np.mean((fl<=-.05)&(fl>-.10))*100:.0f}%, 10-20% in {np.mean((fl<=-.10)&(fl>-.20))*100:.0f}%, over 20% in {np.mean(fl<=-.20)*100:.0f}%")
print(f"Golden cross came at a LOWER price than the death cross (the round trip paid) in {np.mean(bb<0)*100:.0f}% of cases; mean {bb.mean()*100:+.1f}%, median {np.median(bb)*100:+.1f}%")
print(f"Sessions from death cross to golden cross: median {np.median([r[4] for r in R]):.0f}, shortest {min(r[4] for r in R)}, longest {max(r[4] for r in R)}")
ld = [r[9] for r in rec]; print(f"Live rule (2.5% band on the index) already OFF at the death cross in {np.mean([x>=0 for x in ld])*100:.0f}% of cases, by a median of {np.median([x for x in ld if x>=0]):.0f} sessions")
big = [r for r in R if r[2] <= -.20]; print("Further fall over 20%: " + ', '.join(r[0][:4] for r in big))
print(f"\nNow ({D[-1]}): close {p[-1]:.2f}, 50-day {m50[-1]:.2f}, 200-day {m200[-1]:.2f}; 50-day is {(m50[-1]/m200[-1]-1)*100:+.2f}% against the 200-day; close is {(p[-1]/m200[-1]-1)*100:+.2f}% against the 200-day")
sl = (m50[-1]-m50[-6])/5 - (m200[-1]-m200[-6])/5
print(f"Gap between the two averages is closing by {-sl:.2f} points a session (last 5); at that pace they cross in about {((m50[-1]-m200[-1])/-sl):.0f} sessions" if sl < 0 and m50[-1] > m200[-1] else "No approach")
# if price stays flat at today's close, when does the 50 cross below the 200?
q = list(p); k = 0
while k < 300:
    q.append(p[-1]); k += 1
    if np.mean(q[-50:]) < np.mean(q[-200:]): break
print(f"If the index simply stays at today's close, the 50-day crosses below the 200-day in {k} sessions" if k < 300 else "Flat price: no cross within 300 sessions")
last = max(dc); print(f"Last death cross {D[last]}, last golden cross {D[max(gc)]}")
