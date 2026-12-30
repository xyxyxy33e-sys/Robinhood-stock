import contextlib, io
import numpy as np
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import vote as T_
V, R, X, q, rk, T = T_.V, T_.R, T_.X, T_.q, T_.rk, T_.T; i0 = T_.i0; U = np.stack(T_.SETS['4']); K = rk[U]; OP = (0, 1, 2, 3, 4)   # 0 = QQQ alone
def path(a):
    kd, ku = a; out = q.copy(); cur = q[i0 - 1]
    for t in range(i0, T):
        r = rk[cur]; k = K[:, t]; o = np.argsort(k, kind='stable'); dn = k[0] > r if kd == 0 else (k > r).sum() >= kd; up = k[0] < r if ku == 0 else (k < r).sum() >= ku
        if dn: cur = q[t] if kd == 0 or (k[0] == k[o[-kd]]) else U[o[-kd], t]
        elif up: cur = q[t] if ku == 0 or (k[0] == k[o[ku - 1]]) else U[o[ku - 1], t]
        elif k[0] == r: cur = q[t]
        out[t] = cur
    return out
def job(a):
    x = path(a); m = R.SQ['macro'][0]; b = R.books(R.rebuild(np.where(x == q, m, x)[None], R.SQ['fast'], eff=x[None])); o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]
    return a, o, np.mean(x[i0:] != q[i0:]), np.mean(np.diff(x[i0:]) != 0) * 252
if __name__ == '__main__':
    assert (path((0, 0)) == q).all(); L = T_.job('live')[1]; sh = lambda x: X.st(x)['sh']; nm = lambda k: 'QQQ' if k == 0 else f'{k} of 4'
    with ProcessPoolExecutor(4) as ex: Y = {a: z for a, *z in ex.map(job, [(d, u) for d in OP for u in OP])}
    print('live', X.f(L['real'])); print('Sharpe 2015-26, down (rows) x up (columns): ' + ' '.join(f'{nm(u):>7}' for u in OP))
    for d in OP: print(f'{nm(d):>44} ' + ' '.join(f"{sh(Y[d, u][0]['real']):7.3f}" for u in OP))
    for (d_, u), (o, df, sw) in sorted(Y.items(), key=lambda z: -sh(z[1][0]['real'])):
        d = {w: sh(o[w]) - sh(L[w]) for w in o}; print(f"down {nm(d_):7} up {nm(u):7} {X.f(o['real'])} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + f' | differs {df*100:4.1f}% shifts/yr {sw:4.1f}' + (' PASS' if all(z >= .01 for z in d.values()) and X.st(o['real'])['m'] >= X.st(L['real'])['m'] - .003 else ''))
