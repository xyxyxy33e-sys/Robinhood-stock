"""usage: gauges.py <dir with VVIX.csv SKEW.csv from cdn.cboe.com daily_prices/*_History.csv>"""
import contextlib, csv, io, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'vixy_exit_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
X, S = U.X, U.S; DIR = sys.argv[1]
def cb(s):
    o = {}
    for r in list(csv.reader(open(os.path.join(DIR, s + '.csv'))))[1:]:
        m, d, y = r[0].split('/'); o[f'{y}-{int(m):02d}-{int(d):02d}'] = float(r[-1])
    return o
VV, SK = cb('VVIX'), cb('SKEW'); VX = X.H.VIX; SP = X.SPYTR; sd = sorted(SP); sl = np.r_[0, np.diff(np.log([SP[d] for d in sd]))]
RV = {d: sl[i - 19:i + 1].std(ddof=1) * 252 ** .5 * 100 for i, d in enumerate(sd) if i >= 20}
G = {'vvix': VV, 'skew': SK, 'vv/vix': {d: VV[d] / VX[d] for d in VV if d in VX}, 'vrp': {d: VX[d] - RV[d] for d in RV if d in VX}}
def pct(g):
    k = sorted(g); a = np.array([g[d] for d in k]); return {k[i]: np.mean(a[i - 251:i + 1] <= a[i]) for i in range(251, len(k))}
P = {n: pct(g) for n, g in G.items()}
def ok(a, d, last):
    g, lv, sgn = a; src = P[g[:-1]] if g.endswith('%') else G[g]; x = src.get(d)
    if x is None: return last                                  # gauge missing that day: keep yesterday's answer
    return x >= lv if sgn == '>=' else x <= lv
def mk(use, a):
    def series(dates, vix, vix3m, qv):
        b = U.ORIG(dates, vix, vix3m, qv); o = {}; prev = keep = False; c = True
        for d in dates:
            if d not in b: continue
            r = dict(b[d]); c = ok(a, d, c)
            if r['allowed'] and not prev: keep = c
            prev = r['allowed']; r['allowed'] = prev and (keep if use == 'entry' else c); o[d] = r
        return o
    return series
LV = {'vvix': (80, 90, 100), 'skew': (130, 140, 150), 'vv/vix': (5.0, 5.5, 6.0), 'vrp': (-3, 0, 3)}
C = [(g, l, s) for g in LV for l in LV[g] for s in ('<=', '>=')] + [(g + '%', l, s) for g in LV for l in (.25, .5, .75) for s in ('<=', '>=')]
ARMS = [None] + [(u, c) for u in ('entry', 'daily') for c in C]
def job(a):
    S.vixm_series = mk(*a) if a else U.ORIG; b = {t: X.book(t) for t in ('real', 'proxy')}; o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]
    w = b['real']['W'][:, b['real']['names'].index('vixy')] > 1e-9; return a, o, np.mean(w[np.array(b['real']['ds']) >= '2015-11-02'])
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = {a: (o, n) for a, o, n in ex.map(job, ARMS, chunksize=6)}
    L = R[None][0]; sh = lambda r: X.st(r)['sh']; D = {}; print('live', X.f(L['real']), f'{R[None][1]*100:.1f}% of days')
    for a in ARMS[1:]:
        o, n = R[a]; d = {w: sh(o[w]) - sh(L[w]) for w in (*X.WIN, 'lag')}; d['dd'] = min(X.st(o[w])['m'] - X.st(L[w])['m'] for w in X.WIN); D[a] = d
        print(f"{a[0]:5} {a[1][0]:7}{a[1][2]} {a[1][1]:<5} {X.f(o['real'])} | {d['15-20']:+.3f} {d['21-26']:+.3f} {d['11-15']:+.3f} | lag1 {d['lag']:+.3f} | on {n*100:4.1f}%")
    print('pass bar:')
    for (u, c), d in D.items():
        f = [x for x in ARMS[1:] if x[0] == u and x[1][0] == c[0] and x[1][2] == c[2]]; i = f.index((u, c)); nb = f[max(0, i - 1):i] + f[i + 1:i + 2]
        if min(d['15-20'], d['21-26'], d['11-15']) >= .01 and d['dd'] >= -.003 and d['lag'] > 0 and all(D[x]['real'] > 0 for x in nb): print('  PASS', u, c)
    print('  (end); better than live in real 15-26:', sum(d['real'] > 0 for d in D.values()), 'of', len(D))
    # what the gauges say about VIXY on its own: 10-session forward return on days VIX <= 18.5, by third of each gauge's own trailing year
    print('\nVIXY next 10 sessions (all days with VIX <= 18.5, 2011-26), by where the gauge sits in its own past year')
    ds = sorted(d for d in U.PX if d in VX)
    for g in LV:
        for lo, hi, lab in ((0, 1 / 3, 'low'), (1 / 3, 2 / 3, 'middle'), (2 / 3, 1.01, 'high')):
            r = np.array([U.PX[ds[i + 10]] / U.PX[d] - 1 for i, d in enumerate(ds[:-10]) if VX[d] <= 18.5 and P[g].get(d) is not None and lo < P[g][d] <= hi])
            print(f'  {g:7} {lab:7} n {len(r):4}: median {np.median(r)*100:+5.1f}%, mean {r.mean()*100:+5.1f}%, up {np.mean(r > 0)*100:3.0f}%, jumps of 20%+ {np.mean(r >= .2)*100:4.1f}%')
    e = max(VV); print('\nlast', e, {n: (round(G[n][max(G[n])], 1), f'{P[n][max(P[n])]*100:.0f}th pct') for n in G})
