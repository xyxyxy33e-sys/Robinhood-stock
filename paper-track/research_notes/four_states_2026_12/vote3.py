import contextlib, io
import numpy as np
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import vote2 as W2
T_, X, q, rk, T, U, K, i0, OP = W2.T_, W2.X, W2.q, W2.rk, W2.T, W2.U, W2.K, W2.i0, W2.OP
def path(a):
    kd, ku = a; out = q.copy(); cur = q[i0 - 1]; ref = K[:, i0 - 1].copy()
    for t in range(i0, T):
        k = K[:, t]; dn = k > ref; up = k < ref; new = None
        if (dn[0] and k[0] > rk[cur]) if kd == 0 else dn.sum() >= kd:
            m = np.where(dn)[0]; z = q[t] if dn[0] else U[m[k[m].argmin()], t]; new = z if rk[z] > rk[cur] else None
        if new is None and ((up[0] and k[0] < rk[cur]) if ku == 0 else up.sum() >= ku):
            m = np.where(up)[0]; z = q[t] if up[0] else U[m[k[m].argmax()], t]; new = z if rk[z] < rk[cur] else None
        if new is None and (U[:, t] == U[0, t]).all() and cur != q[t]: new = q[t]
        if new is None and kd == 0 and ku == 0: new = q[t]
        if new is not None: cur = new; ref = k.copy()
        elif k[0] == rk[cur]: cur = q[t]
        out[t] = cur
    return out
W2.path = path
def job(a): return W2.job(a)
if __name__ == '__main__':
    assert (path((0, 0)) == q).all(); L = T_.job('live')[1]; sh = lambda x: X.st(x)['sh']; nm = lambda k: 'QQQ' if k == 0 else f'{k} of 4'
    with ProcessPoolExecutor(4) as ex: Y = {a: z for a, *z in ex.map(job, [(d, u) for d in OP for u in OP])}
    print('live', X.f(L['real'])); print('Sharpe 2015-26, down (rows) x up (columns): ' + ' '.join(f'{nm(u):>7}' for u in OP))
    for d in OP: print(f'{nm(d):>44} ' + ' '.join(f"{sh(Y[d, u][0]['real']):7.3f}" for u in OP))
    for (d_, u), (o, df, sw) in sorted(Y.items(), key=lambda z: -sh(z[1][0]['real'])):
        d = {w: sh(o[w]) - sh(L[w]) for w in o}; print(f"down {nm(d_):7} up {nm(u):7} {X.f(o['real'])} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + f' | differs {df*100:4.1f}% shifts/yr {sw:4.1f}' + (' PASS' if all(z >= .01 for z in d.values()) and X.st(o['real'])['m'] >= X.st(L['real'])['m'] - .003 else ''))
