"""2026-12-08, owner: "Do all". 3 of 4: the trend rule, unchanged, on other markets (a robustness check, not a new
rule). The live trend half exactly as on the long S&P history: 2x built from the index (2 x daily return - T-bill -
0.9% a year) while the index is more than 2% above its 200-day average, sold more than 2% below, 30% vol target,
cash when off; no rotation, no panic leg. Against the index held, and against the same rule unlevered (1x when on),
which isolates the signal from the leverage. Yahoo index closes in local currency; price indexes get 2.5% a year
for dividends on both sides (the DAX is a total-return index: none; the S&P 3% as in the earlier long runs); cash is
the US T-bill for every market (a simplification). 5bp a side, before tax.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 other_markets.py"""
import os, json, datetime as dt
import numpy as np, better as B
irx = B._raw('^IRX'); END = os.environ.get('PUB_END', '9999')
def load(sym):
    if sym == 'GSPC_long':
        d = json.load(open(os.path.join(B.CACHE, 'GSPC_long.json')))['chart']['result'][0]
        return {(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if v}
    return B._raw(sym)
def setup(px, div):
    dates = [x for x in sorted(px) if x <= END]; n = len(dates); y = 3.0; C = np.zeros(n)
    for i, x in enumerate(dates): y = irx.get(x, y); C[i] = y / 100 / 252
    p = np.array([px[x] for x in dates]); r1 = np.r_[0, p[1:] / p[:-1] - 1]; r1 = np.clip(r1, -.5, .5) + div / 252; r2 = 2 * r1 - C - 0.009 / 252
    B.dates, B.n, B.C = dates, n, C; B.X = {'SPY': np.cumprod(1 + r1), 'SSO': np.cumprod(1 + r2), 'IEF': np.cumprod(1 + C)}; B.X['VTI'] = B.X['SPY']
    B.R = {s: np.r_[0, v[1:] / v[:-1] - 1] for s, v in B.X.items()}; B.DY = {s: np.zeros(n) for s in B.X}
    c = np.cumsum(np.insert(B.X['SPY'], 0, 0)); B.sma = np.full(n, np.nan); B.sma[199:] = (c[200:] - c[:-200]) / 200
    B.me = [i for i in range(n - 1) if dates[i][:7] != dates[i + 1][:7]]; B.mes = set(B.me); B.mi = {i: k for k, i in enumerate(B.me)}; B.PANIC = np.zeros(n, bool)
    lr = np.log(1 + B.R['SPY']); B._vol = np.full(n, np.nan)
    for i in range(31, n): B._vol[i] = max(lr[i-9:i+1].std(ddof=1), lr[i-29:i+1].std(ddof=1)) * 252 ** .5
    return dates[260]
M = [('S&P 500 1960-', 'GSPC_long', .03), ('Nasdaq Comp', '^IXIC', .01), ('Russell 2000', '^RUT', .015), ('NYSE Comp', '^NYA', .025), ('Canada TSX', '^GSPTSE', .025),
     ('UK FTSE 100', '^FTSE', .035), ('Germany DAX', '^GDAXI', 0.0), ('France CAC', '^FCHI', .03), ('Japan Nikkei', '^N225', .015), ('Hong Kong HSI', '^HSI', .03),
     ('Australia', '^AXJO', .04), ('Korea KOSPI', '^KS11', .015), ('Brazil Bovespa', '^BVSP', .03)]
print(f"{'market':15s} {'from':10s} | index held        | 1x when on, cash off | live rule (2x, vol target) | 2x held            | rule ahead of index? | on-days  switches/yr")
print(f"{'':26s} | CAGR Sharpe MaxDD  | CAGR Sharpe MaxDD    | CAGR Sharpe MaxDD          | CAGR  MaxDD        | 1x rule / 2x rule    |")
tot = [0, 0, 0]
for nm, sym, div in M:
    try: px = load(sym)
    except Exception as e: print(nm, 'no data', e); continue
    st = setup(px, div); k = dict(start=st)
    h = B.stats(*B.sim(lambda: B.Static({'SPY': 1.0}), **k)[:2]); l = B.stats(*B.sim(lambda: B.Static({'SSO': 1.0}), **k)[:2])
    u = B.stats(*B.sim(lambda: B.Live(lev1x=True, rot='none', band=.02, panic=0), **k)[:2]); a = B.sim(lambda: B.Live(rot='none', band=.02, panic=0), **k); r = B.stats(a[0], a[1])
    g = B.X['SPY'] / B.sma - 1; on = None; s = []
    for x in g:
        if not np.isnan(x): on = (x > .02) if on is None else ((x > -.02) if on else (x > .02))
        s.append(on)
    s = [x for x in s[260:] if x is not None]; sw = sum(a_ != b_ for a_, b_ in zip(s, s[1:])) / (len(s) / 252)
    tot[0] += 1; tot[1] += u[0] > h[0]; tot[2] += r[0] > h[0]
    print(f"{nm:15s} {st:10s} | {h[0]:5.1f} {h[1]:5.2f} {h[2]:6.1f} | {u[0]:5.1f} {u[1]:5.2f} {u[2]:6.1f}   | {r[0]:5.1f} {r[1]:5.2f} {r[2]:6.1f}         | {l[0]:5.1f} {l[2]:6.1f}       | {'yes' if u[0] > h[0] else 'no ':3s} / {'yes' if r[0] > h[0] else 'no ':3s}            | {np.mean(s):4.0%}     {sw:4.1f}")
print(f"\n{tot[0]} markets: unlevered rule returns more than the index in {tot[1]}, the live rule in {tot[2]}; see the table for Sharpe and drawdown")
