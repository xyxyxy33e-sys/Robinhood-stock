import contextlib, io
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import vote as T_
V, X, q, N = T_.V, T_.X, T_.q, T_.N; ds = V.ds
L = X.run(V.Z.LIVE['real'], 'real')[0]; dd = [str(d) for d in X.dates(V.Z.LIVE['real'], 'real')]
for a in (('confirm', '4', 2, 'both', 5), ('confirm', '4', 3, 'both', 5)):
    x = T_.path(a); g = np.log1p(T_.job(a)[1]['real']) - np.log1p(L); m = (x != q); i = next(k for k, d in enumerate(ds) if d >= '2015-11-02'); S = []; ix = {d: k for k, d in enumerate(dd)}
    while i < len(ds) - 1:
        if m[i]:
            j = i
            while j < len(ds) and m[j]: j += 1
            w = [ix[d] for d in ds[i + 1:min(j + 2, len(ds))] if d in ix]; S.append((ds[i], j - i, f'QQQ {N[q[i]]}, held {N[x[i]]}', f"votes {N[V.e[i]]}{N[V.Z.s[i]]}{N[V.Z.r[i]]}", round(float((V.P[min(j, len(ds) - 1)] / V.P[i] - 1) * 100), 1), round(float(g[w].sum() * 100), 1))); i = j
        else: i += 1
    v = np.array([s[5] for s in S]); print(T_.lab(a), 'waits', len(S), 'helped', (v > .1).sum(), 'hurt', (v < -.1).sum(), 'sum of all days %+.1f' % (g.sum() * 100), 'in the waits %+.1f' % v.sum())
    for s in sorted(S, key=lambda s: -abs(s[5]))[:9]: print('  ', s)
