"""Follow-up to trades.py (patterns found there, so in-sample): no VIXY in state C; no VIXY spell that starts with QQQ up over N sessions."""
import contextlib, io
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import trades as T
X, Q, qd, ix = T.X, T.Q, T.qd, T.ix; sh = lambda r: X.st(r)['sh']; B = {t: X.book(t) for t in ('real', 'proxy')}
def drop(f, daily):
    out = {}
    for t, b in B.items():
        W = b['W'].copy(); vi, ci = b['names'].index('vixy'), b['names'].index('cash'); on = keep = False; off = np.zeros(len(W), bool)
        for i, d in enumerate(b['ds']):
            h = W[i, vi] > 1e-9
            if h and (daily or not on): keep = not f(str(d), b['eff'][i])
            on = h; off[i] = h and not keep
        W[off, ci] += W[off, vi]; W[off, vi] = 0; c = dict(b, W=W, key=b['key'] + off.astype(np.int64) * 7 * 10 ** 11); out[t] = c
    return out
L = {w: X.run(B[X.WIN[w][0]], w)[0] for w in X.WIN}; lag = X.run(B['real'], 'real', lag=1)[0]; print('live', X.f(L['real']))
up = lambda n, k: (lambda d, e: ix[d] >= n and Q[d] / Q[qd[ix[d] - n]] - 1 > k)
R = [('no VIXY in state C, any day', lambda d, e: e == 2, True), ('skip spells starting in C', lambda d, e: e == 2, False), ('skip spells starting in A', lambda d, e: e == 0, False)] + \
    [(f'skip if QQQ {n}d > {k*100:+.0f}% at start', up(n, k), False) for n in (10, 20, 30) for k in (0., .02, .05)]
for lab, f, dy in R:
    b = drop(f, dy); r = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}
    print(f"{lab:38} {X.f(r['real'])} | " + ' '.join(f"{sh(r[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15')) + f" | lag1 {sh(X.run(b['real'], 'real', lag=1)[0]) - sh(lag):+.3f}")
