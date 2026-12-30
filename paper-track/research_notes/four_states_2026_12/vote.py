import contextlib, io, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import four as V
R, X, q, rk, T, N = V.R, V.X, V.q, V.rk, V.T, V.N; i0 = V.i0; SETS = {'4': [q, V.e, V.Z.s, V.Z.r], '3': [q, V.e, V.Z.s]}
def path(a):
    kind, vs, k = a[:3]; U = np.stack(SETS[vs]); K = rk[U]
    if kind == 'lead':
        out = q.copy(); cur = q[i0 - 1]
        for t in range(i0, T):
            c = np.bincount(U[:, t], minlength=6); b = [s for s in range(6) if c[s] >= k]
            if cur not in b and b: cur = q[t] if q[t] in b else max(b, key=lambda s: c[s])
            out[t] = cur
        return out
    if kind == 'rank':
        o = np.argsort(K, axis=0, kind='stable')[k - 1]; x = U[o, np.arange(T)]; same = rk[x] == rk[q]; return np.where((np.arange(T) < i0) | same, q, x)
    side, mx = a[3], a[4]; out = q.copy(); cur = q[i0 - 1]; w = 0
    for t in range(i0, T):
        if q[t] == cur: w = 0
        else:
            d = np.sign(rk[q[t]] - rk[cur]); n = (K[:, t] >= rk[q[t]]).sum() if d > 0 else (K[:, t] <= rk[q[t]]).sum()
            if d == 0 or (side == 'down' and d < 0) or (side == 'up' and d > 0) or n >= k or w >= mx: cur = q[t]; w = 0
            else: w += 1
        out[t] = cur
    return out
def lab(a): return f"{a[0]} {a[2]} of {a[1]}" + (f", {a[3]}, wait max {a[4] if a[4] < 999 else 'none'}" if a[0] == 'confirm' else '')
ARMS = [('confirm', '4', k, s, m) for k in (2, 3, 4) for s in ('both', 'down', 'up') for m in (5, 10, 999)] + [('confirm', '3', k, 'both', m) for k in (2, 3) for m in (5, 999)] + [(f, v, k) for f in ('lead', 'rank') for v, ks in (('4', (2, 3)), ('3', (2,))) for k in ks]
def job(a):
    if a == 'live': b = V.Z.LIVE; x = q
    else: x = path(a); m = R.SQ['macro'][0]; b = R.books(R.rebuild(np.where(x == q, m, x)[None], R.SQ['fast'], eff=x[None]))
    o = {w: X.run(b[X.WIN[w][0]], w) for w in X.WIN}; tr = o['real'][1]; o = {w: v[0] for w, v in o.items()}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]; return a, o, tr, np.mean(x[i0:] != q[i0:]), np.mean(np.diff(x[i0:]) != 0) * 252
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: Y = list(ex.map(job, ['live'] + ARMS))
    L = Y[0][1]; sh = lambda x: X.st(x)['sh']; dd = [str(d) for d in X.dates(V.Z.LIVE['real'], 'real')]; print(f"live {X.f(L['real'])} state shifts/yr {Y[0][4]:.1f}")
    for a, o, tr, df, sw in Y[1:]:
        d = {w: sh(o[w]) - sh(L[w]) for w in o}; ok = all(x >= .01 for x in d.values()) and X.st(o['real'])['m'] >= X.st(L['real'])['m'] - .003; g = np.log1p(o['real']) - np.log1p(L['real']); big = np.argsort(-np.abs(g))[:4]
        print(f"{lab(a):36} {X.f(o['real'])} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + f" | differs {df*100:4.1f}% shifts/yr {sw:4.1f}" + (' PASS' if ok else '') + ('' if d['real'] < .005 else f" | {', '.join(f'{dd[i]} {g[i]*100:+.1f}' for i in big)}; not better {X.boot(o['real'], L['real'], B=1000)[2]:.2f}"))
