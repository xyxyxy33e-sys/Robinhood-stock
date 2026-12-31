import contextlib, io
import numpy as np
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import scenarios as Z
R, X, N, T, m, f, q, P, ds, rk, i0, IN = Z.R, Z.X, Z.N, Z.T, Z.m, Z.f, Z.q, Z.P, Z.ds, Z.rk, Z.i0, Z.IN
def eff_of(a):
    e = q.copy(); mm = m.copy()
    if a[0] == 'fast':                                   # a[1], a[2] = fast shift (None any); a[3] = main state (None any)
        on = False
        for t in range(i0, T):
            if m[t] != m[t - 1]: on = False
            if f[t] != f[t - 1]:
                up = rk[f[t]] < rk[f[t - 1]]; hit = up and (a[1] is None or (f[t - 1], f[t]) == (a[1], a[2])) and (a[3] is None or m[t] == a[3]); on = hit or (on and up)
            if on and rk[f[t]] < rk[q[t]]: e[t] = f[t]; mm[t] = f[t]
    if a[0] == 'main':                                   # wait for the fast read after main a1->a2 (None any)
        cur = None; k = 0
        for t in range(i0, T):
            if q[t] != q[t - 1]:
                w = rk[q[t]] < rk[q[t - 1]] and (a[1] is None or (q[t - 1], q[t]) == (a[1], a[2])); cur = (e[t - 1] if w else None); k = 0
            if cur is not None and (rk[f[t]] <= rk[q[t]] or k >= a[3]): cur = None
            if cur is not None: e[t] = cur; mm[t] = cur if q[t] == m[t] else m[t]; k += 1
    if a[0] == 'no lift to A': z = IN & (q == 0) & (m != 0); e[z] = m[z]
    if a[0] == 'no lift to C': z = IN & (q == 2) & (m == 5); e[z] = 5
    return e, mm
Z.eff_of = eff_of
def lab(a):
    if a[0] == 'fast': return ('fast ' + (f'{N[a[1]]}->{N[a[2]]}' if a[1] is not None else 'any rise') + (f', main {N[a[3]]}' if a[3] is not None else '') + ': follow fast')
    if a[0] == 'main': return ('state ' + (f'{N[a[1]]}->{N[a[2]]}' if a[1] is not None else 'any rise') + f': wait for fast, max {a[3]}')
    return a[0]
n_ = lambda a: int((eff_of(a)[0] != q).sum())
FA = [a for a in [('fast', x, y, None) for x in range(6) for y in range(6) if rk[y] < rk[x]] + [('fast', None, None, s) for s in range(6)] + [('fast', None, None, None)] if n_(a) >= 10]
MA = [a for a in [('main', x, y, k) for x in range(6) for y in range(6) if rk[y] < rk[x] for k in (5, 10)] + [('main', None, None, k) for k in (5, 10)] if n_(a) >= 5]
def job(a): return Z.job(a)
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: Y = list(ex.map(job, [('live',)] + FA + MA + [('no lift to A',), ('no lift to C',)]))
    L = Y[0][1]; sh = lambda x: X.st(x)['sh']; dd = [str(d) for d in X.dates(Z.Q.make(None)['real'], 'real')]; print('live', X.f(L['real']))
    for a, o, n, s, r in Y[1:]:
        d = {w: sh(o[w]) - sh(L[w]) for w in o}; g = np.log1p(o['real']) - np.log1p(L['real']); big = np.argsort(-np.abs(g))[:3]; ok = all(z >= .01 for z in d.values()) and X.st(o['real'])['m'] >= X.st(L['real'])['m'] - .003
        print(f"{lab(a):36} {n:4}d {s:3}x QQQ/day {r:+.2f}% | {X.f(o['real'])} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + (' PASS' if ok else '') + (' | ' + ', '.join(f'{dd[i]} {g[i]*100:+.1f}' for i in big) if d['real'] > .008 else ''))
