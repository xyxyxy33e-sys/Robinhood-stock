import contextlib, io
import numpy as np
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import vote as T_
V, R, X, q, rk, T = T_.V, T_.R, T_.X, T_.q, T_.rk, T_.T; i0 = T_.i0; S = dict(T_.SETS); S['QQQ+QQEW'] = [q, V.e]
def path(a):
    k, vs = a; U = np.stack(S[vs]); K = rk[U]; out = q.copy()
    if k in ('weakest', 'strongest'):
        x = U[(K.argmax(0) if k == 'weakest' else K.argmin(0)), np.arange(T)]; return np.where((np.arange(T) < i0) | (rk[x] == rk[q]), q, x)
    cur = q[i0 - 1]
    for t in range(i0, T):
        ch = [U[v, t] for v in range(len(U)) if U[v, t] != U[v, t - 1]]; side = k.split()[-1]
        if U[0, t] != U[0, t - 1]: cur = q[t]                        # QQQ's own change always counts
        elif ch:
            z = max(ch, key=lambda s: rk[s]) if side != 'up' else min(ch, key=lambda s: rk[s])
            if side == 'mover' or (side == 'down' and rk[z] > rk[cur]) or (side == 'up' and rk[z] < rk[cur]): cur = z
            elif side in ('down', 'up') and all(U[v, t] == q[t] for v in range(len(U))): cur = q[t]
        out[t] = cur
    return out
ARMS = [(k, v) for k in ('first mover', 'first mover down', 'first mover up', 'weakest', 'strongest') for v in S]
def job(a):
    x = path(a); m = R.SQ['macro'][0]; b = R.books(R.rebuild(np.where(x == q, m, x)[None], R.SQ['fast'], eff=x[None])); o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]
    return a, o, np.mean(x[i0:] != q[i0:]), np.mean(np.diff(x[i0:]) != 0) * 252
if __name__ == '__main__':
    L = T_.job('live')[1]; sh = lambda x: X.st(x)['sh']; print('live', X.f(L['real']))
    with ProcessPoolExecutor(4) as ex:
        for a, o, df, sw in ex.map(job, ARMS):
            d = {w: sh(o[w]) - sh(L[w]) for w in o}; print(f"{a[0]:18} {'of ' + a[1]:12} {X.f(o['real'])} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + f' | differs {df*100:4.1f}% shifts/yr {sw:4.1f}' + (' PASS' if all(z >= .01 for z in d.values()) and X.st(o['real'])['m'] >= X.st(L['real'])['m'] - .003 else ''))
