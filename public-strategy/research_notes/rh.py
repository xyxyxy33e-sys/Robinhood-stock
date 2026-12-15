"""Shared helpers for the 2026-12-15 studies (mf.py, nonprice.py, spuu.py, puts.py): paired block bootstrap and the
switch of the better.py engine onto the long S&P history (trend half alone), as written out in uneven_band.py."""
import os, json, csv, datetime as dt
import numpy as np, better as B
def boot(d, BL=63, K=4000):
    m = len(d); rng = np.random.default_rng(7)
    idx = (rng.integers(0, m, (K, m // BL + 1))[:, :, None] + np.arange(BL)[None, None, :]).reshape(K, -1)[:, :m] % m
    bt = d[idx].mean(axis=1) * 252; return d.mean() * 25200, bt.std() * 100, (bt > 0).mean() * 100
def lr(nav): return np.diff(np.log(np.r_[1.0, nav]))
def add(sym, name=None):
    """adjusted closes of another fund on the engine's dates; flat before its first price"""
    p = B.yh(sym); k = sorted(p); v = []; last = p[k[0]]
    for d in B.dates:
        last = p.get(d, last); v.append(last)
    nm = name or sym; B.X[nm] = np.array(v); B.R[nm] = np.r_[0, B.X[nm][1:] / B.X[nm][:-1] - 1]; B.DY[nm] = np.zeros(B.n); return k[0]
def long_setup(end='2007-06-29'):
    d = json.load(open(os.path.join(B.CACHE, 'GSPC_long.json')))['chart']['result'][0]
    gs = {(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date().isoformat(): v for t, v in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if v}
    tb = {r[0][:7]: float(r[1]) for r in list(csv.reader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'TB3MS.csv'))))[1:] if r[1] not in ('', '.')}
    early = {'1927': 3.3, '1928': 3.9, '1929': 4.4, '1930': 2.2, '1931': 1.4, '1932': 0.9, '1933': 0.5}
    dates = [x for x in sorted(gs) if x <= end]; n = len(dates)
    C = np.array([tb.get(x[:7], early.get(x[:4], 3.0)) / 100 / 252 for x in dates]); dv = np.array([(.045 if x < '1960' else .03 if x < '1990' else .02) / 252 for x in dates])
    p = np.array([gs[x] for x in dates]); r1 = np.r_[0, p[1:] / p[:-1] - 1] + dv; r2 = 2 * r1 - C - 0.009 / 252
    B.dates, B.n, B.C = dates, n, C; B.X = {'SPY': np.cumprod(1 + r1), 'SSO': np.cumprod(1 + r2), 'IEF': np.cumprod(1 + C)}; B.X['VTI'] = B.X['SPY']
    B.R = {s: np.r_[0, v[1:] / v[:-1] - 1] for s, v in B.X.items()}; B.DY = {s: np.zeros(n) for s in B.X}
    c = np.cumsum(np.insert(B.X['SPY'], 0, 0)); B.sma = np.full(n, np.nan); B.sma[199:] = (c[200:] - c[:-200]) / 200
    B.me = [i for i in range(n - 1) if dates[i][:7] != dates[i + 1][:7]]; B.mes = set(B.me); B.mi = {i: k for k, i in enumerate(B.me)}; B.PANIC = np.zeros(n, bool)
    l_ = np.log(1 + B.R['SPY']); B._vol = np.full(n, np.nan)
    for i in range(31, n): B._vol[i] = max(l_[i-9:i+1].std(ddof=1), l_[i-29:i+1].std(ddof=1)) * 252 ** .5
    return p
