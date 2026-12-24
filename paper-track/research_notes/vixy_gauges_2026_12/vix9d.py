"""usage: vix9d.py <dir with VVIX.csv SKEW.csv VIX9D.csv>. VIX9D/VIX as entry / daily filter and as an exit signal."""
import contextlib, io, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import gauges as M
U, X, S = M.U, M.X, M.S; N = M.cb('VIX9D'); RT = {d: N[d] / M.VX[d] for d in N if d in M.VX}; M.G['9d/vix'] = RT; M.P['9d/vix'] = M.pct(RT)
def ex(a, only):
    """Exit when VIX9D/VIX > a (only: replaces VIX > VIX3M; else either one). The latch then needs a fresh entry reading with the ratio at or below a."""
    def series(dates, vix, vix3m, qv):
        v3 = {}
        for d in dates:
            v, t = vix.get(d), vix3m.get(d)
            if v is None or t is None: continue
            r = RT.get(d); hot = r is not None and r > a
            v3[d] = v / 1.01 if hot else (max(t, v) if only and r is not None else t)
        return U.ORIG(dates, vix, v3, qv)
    return series
F = [(u, ('9d/vix' + p, l, s)) for u in ('entry', 'daily') for p, L in (('', (.80, .85, .90, .95)), ('%', (.25, .5, .75))) for l in L for s in ('<=', '>=')]
E = [('exit', (a, o)) for o in (False, True) for a in (.95, 1.0, 1.05, 1.10, 1.15)]
def job(a):
    S.vixm_series = U.ORIG if a is None else ex(*a[1]) if a[0] == 'exit' else M.mk(*a)
    b = {t: X.book(t) for t in ('real', 'proxy')}; o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]
    w = b['real']['W'][:, b['real']['names'].index('vixy')] > 1e-9; return a, o, np.mean(w[np.array(b['real']['ds']) >= '2015-11-02'])
if __name__ == '__main__':
    A = [None] + F + E
    with ProcessPoolExecutor(4) as p: R = {a: (o, n) for a, o, n in p.map(job, A, chunksize=5)}
    L = R[None][0]; sh = lambda r: X.st(r)['sh']; D = {}; print('VIX9D from', min(N), '| live', X.f(L['real']))
    for a in A[1:]:
        o, n = R[a]; d = {w: sh(o[w]) - sh(L[w]) for w in (*X.WIN, 'lag')}; d['dd'] = min(X.st(o[w])['m'] - X.st(L[w])['m'] for w in X.WIN); D[a] = d
        lab = f"exit 9D/VIX > {a[1][0]}{' only' if a[1][1] else ' or live'}" if a[0] == 'exit' else f"{a[0]} {a[1][0]} {a[1][2]} {a[1][1]}"
        print(f"{lab:28} {X.f(o['real'])} | {d['15-20']:+.3f} {d['21-26']:+.3f} {d['11-15']:+.3f} | lag1 {d['lag']:+.3f} | on {n*100:4.1f}%")
    print('pass bar:')
    for a, d in D.items():
        f = [x for x in A[1:] if x[0] == a[0] and ((x[1][1] == a[1][1]) if a[0] == 'exit' else (x[1][0] == a[1][0] and x[1][2] == a[1][2]))]; i = f.index(a); nb = f[max(0, i - 1):i] + f[i + 1:i + 2]
        if min(d['15-20'], d['21-26'], d['11-15']) >= .01 and d['dd'] >= -.003 and d['lag'] > 0 and all(D[x]['real'] > 0 for x in nb): print('  PASS', a)
    print('  (end); better than live in real 15-26:', sum(d['real'] > 0 for d in D.values()), 'of', len(D))
    ds = sorted(d for d in U.PX if d in RT); print('\nVIXY next 10 sessions on days VIX <= 18.5, by VIX9D/VIX')
    for lo, hi in ((0, .8), (.8, .85), (.85, .9), (.9, .95), (.95, 1), (1, 9)):
        r = np.array([U.PX[ds[i + 10]] / U.PX[d] - 1 for i, d in enumerate(ds[:-10]) if M.VX[d] <= 18.5 and lo < RT[d] <= hi])
        if len(r): print(f'  {lo:.2f}-{hi:.2f}: n {len(r):4}, median {np.median(r)*100:+5.1f}%, mean {r.mean()*100:+5.1f}%, up {np.mean(r > 0)*100:3.0f}%, jumps of 20%+ {np.mean(r >= .2)*100:4.1f}%')
    print('last', max(RT), round(RT[max(RT)], 3))
