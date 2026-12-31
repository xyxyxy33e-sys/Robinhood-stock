import contextlib, io, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import cfirst as Q
R, X, H, N, T, m, f, q, P, ds = Q.R, Q.X, Q.H, Q.N, Q.T, Q.m, Q.f, Q.q, Q.P, Q.ds; rk = np.array([0, 2, 2, 1, 3, 4]); i0 = next(i for i, d in enumerate(ds) if d >= '2001-01-02'); IN = np.arange(T) >= i0
def eff_of(a):
    e = q.copy(); mm = m.copy()
    def setf(z): e[z] = f[z]; mm[z] = f[z]
    if a[0] == 'pair':
        z = IN & (m == a[1]) & (f == a[2]); lift = q[z][0] != m[z][0]
        if lift: e[z] = m[z]
        else: setf(z)
    if a[0] == 'shift':                                              # main moved a1->a2 while fast disagrees with the live-followed state: follow main until fast changes
        on = False
        for t in range(i0, T):
            if m[t] != m[t - 1]: on = (m[t - 1], m[t]) == (a[1], a[2]) and f[t] == f[t - 1]
            elif f[t] != f[t - 1]: on = False
            if on: e[t] = m[t]
    if a[0] == 'fast':                                               # fast moved a1->a2 (weaker) with main unchanged: follow fast until main changes or fast recovers
        on = False
        for t in range(i0, T):
            if m[t] != m[t - 1]: on = False
            elif f[t] != f[t - 1]: on = (f[t - 1], f[t]) == (a[1], a[2]) and rk[f[t]] > rk[q[t]]
            if on: e[t] = f[t]; mm[t] = f[t]
    w = lambda z: IN & z
    if a[0] == 'main always': e = np.where(IN, m, q)
    if a[0] == 'fast always': setf(IN)
    if a[0] == 'weaker wins': z = w(rk[f] > rk[m]); e = np.where(IN, m, q); setf(z)
    if a[0] == 'stronger wins': z = w(rk[f] < rk[m]); e = np.where(IN, m, q); setf(z)
    if a[0] in ('main on any downgrade', 'fast on any downgrade'):
        on = False; u, v = (m, f) if a[0][0] == 'm' else (f, m)
        for t in range(i0, T):
            if u[t] != u[t - 1]: on = rk[u[t]] > rk[u[t - 1]]
            elif v[t] != v[t - 1]: on = False
            if on:
                if a[0][0] == 'm': e[t] = m[t]
                elif rk[f[t]] > rk[q[t]]: e[t] = f[t]; mm[t] = f[t]
    return e, mm
def job(a):
    if a[0] == 'live': e, mm = q, m
    else: e, mm = eff_of(a)
    b = R.books(R.rebuild(mm[None], R.SQ['fast'], eff=e[None])); o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]
    z = (e != q) & IN; r = np.r_[P[1:] / P[:-1] - 1, 0]; return a, o, int(z.sum()), int(np.sum(np.diff(z.astype(int)) == 1)), r[z].mean() * 100 if z.any() else np.nan
def lab(a): return {'pair': lambda: f'main {N[a[1]]}, fast {N[a[2]]}: follow ' + ('main' if q[(m == a[1]) & (f == a[2])][0] != a[1] else 'fast'), 'shift': lambda: f'main {N[a[1]]}->{N[a[2]]}: main wins', 'fast': lambda: f'fast {N[a[1]]}->{N[a[2]]}: fast wins'}.get(a[0], lambda: a[0])()
PA = [('pair', a, b) for a in range(6) for b in range(6) if a != b and (IN & (m == a) & (f == b)).sum() >= 20 and not (a in (1, 2) and b == 1 and False)]
SH = [a for a in [('shift', x, y) for x in range(6) for y in range(6) if x != y] if (eff_of(a)[0] != q).any()]; FA = [a for a in [('fast', x, y) for x in range(6) for y in range(6) if rk[y] > rk[x]] if (eff_of(a)[0] != q).sum() >= 10]
BL = [(x,) for x in ('main always', 'fast always', 'weaker wins', 'stronger wins', 'main on any downgrade', 'fast on any downgrade')]
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: Y = list(ex.map(job, [('live',)] + PA + SH + FA + BL))
    L = Y[0][1]; sh = lambda x: X.st(x)['sh']; dd = [str(d) for d in X.dates(Q.make(None)['real'], 'real')]; print('live', X.f(L['real'])); last = None
    for a, o, n, s, r in Y[1:]:
        if a[0] != last and a[0] in ('pair', 'shift', 'fast', 'main always'): print('---', {'pair': 'pairs: the opposite of the live rule', 'shift': 'main-state shifts', 'fast': 'fast-read downgrades'}.get(a[0], 'blanket'))
        last = a[0]; d = {w: sh(o[w]) - sh(L[w]) for w in o}; g = np.log1p(o['real']) - np.log1p(L['real']); ok = all(z >= .01 for z in d.values()) and X.st(o['real'])['m'] >= X.st(L['real'])['m'] - .003; big = np.argsort(-np.abs(g))[:3]
        print(f"{lab(a):34} {n:4}d {s:3}x QQQ/day {r:+.2f}% | {X.f(o['real'])} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + (' PASS' if ok else '') + (' | ' + ', '.join(f'{dd[i]} {g[i]*100:+.1f}' for i in big) if d['real'] > .008 else ''))
    print('now', ds[-1], N[m[-1]], N[f[-1]])
