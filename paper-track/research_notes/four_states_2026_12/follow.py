"""Follow-up chosen after four.log: QQQ D with none of the other three weaker looked strong (+2.9% / 81% after 20 days). More risk there? Compared with the same extra risk on all D days."""
import contextlib, io
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import four as V
Z, X, H = V.Z, V.X, V.H
def mk(M0, k):
    o = {}
    for t, b in Z.LIVE.items():
        W = b['W'].copy(); n = b['names']; ci = n.index('cash'); ix = [i for i, x in enumerate(n) if x in V.RI]; M = M0[0 if t == 'proxy' else H.OFF:]; r = W[:, ix].sum(1); f = np.where(M & (r > 1e-9), np.minimum(k, 1 + W[:, ci] / np.maximum(r, 1e-9)), 1.); a = W[:, ix] * (f - 1)[:, None]; W[:, ix] += a; W[:, ci] -= a.sum(1); o[t] = dict(b, W=W, key=b['key'] + M.astype(np.int64) * 7 * 10 ** 11)
    return o
D = V.IN & (V.q == 3); L = {w: X.run(Z.LIVE[X.WIN[w][0]], w)[0] for w in X.WIN}; sh = lambda x: X.st(x)['sh']; print('live', X.f(L['real']))
for l, m in (('D, none weaker', D & (V.W3 == 0)), ('all D days', D)):
    for k in (1.25, 1.5):
        b = mk(m, k); r = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; print(f'{l:16} risk x{k}', X.f(r['real']), ' '.join(f'{w} {sh(r[w]) - sh(L[w]):+.3f}' for w in r))
s = X.HL.signals(False)[0]; g = s['gate'][0]
for l, m in (('none weaker', V.W3 == 0), ('any weaker', V.W3 > 0)):
    for l2, m2 in (('gate off', ~g), ('gate on', g)):
        z = D & m & m2; v = V.F[20][z]; v = v[~np.isnan(v)]; print(f'QQQ D, {l}, {l2}: {z.sum()}d, 20d {v.mean()*100:+.1f}% up {np.mean(v > 0)*100:.0f}%')
