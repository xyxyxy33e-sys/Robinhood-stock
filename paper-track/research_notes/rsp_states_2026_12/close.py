"""The two near misses of sp.py: D with RSP weaker than SPY (cut risk), and D->A waiting for SPY. Neighbours, spells, bootstrap."""
import contextlib, io
import numpy as np
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import sp as Z
X = Z.X; sh = lambda x: X.st(x)['sh']
def score(b): o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]; return o
def job(a):
    if a == 'live': return score(Z.LIVE)
    if a[0] == 'wk': return score(Z.R.books(Z.R.rebuild(Z.R.SQ['macro'], Z.R.SQ['fast'], eff=Z.wait(Z.s, 3, 0, a[1])[None])))
    if a[0] == 'cut': return score(Z.make(('cut', 'RSP<SPY', 3, a[1])))
    sv = Z.r; Z.r = np.where(Z.rk[np.r_[np.full(a[1], Z.r[0]), Z.r[:-a[1]]]] > -1, np.r_[np.full(a[1], Z.r[0]), Z.r[:-a[1]]], 0)      # RSP state read n days late
    o = score(Z.make(('cut', 'RSP<SPY', 3, .5))); Z.r = sv; return o
if __name__ == '__main__':
    A = ['live'] + [('wk', k) for k in (2, 3, 5, 7, 10, 15, 20)] + [('cut', x) for x in (.25, .5, .75)] + [('late', n) for n in (1, 2, 3)]
    with ProcessPoolExecutor(4) as ex: R = dict(zip(A, ex.map(job, A)))
    L = R['live']; name = {'wk': 'D->A wait for SPY, max', 'cut': 'D, RSP<SPY: risk x', 'late': 'D, RSP<SPY x0.5, RSP read late by'}
    for a in A[1:]: print(f"{name[a[0]] + ' ' + str(a[1]):38} {X.f(R[a]['real'])} | " + ' '.join(f'{w} {sh(R[a][w]) - sh(L[w]):+.3f}' for w in L))
    dd = [str(d) for d in X.dates(Z.LIVE['real'], 'real')]
    for a in (('cut', .5), ('wk', 5)):
        g = np.log1p(R[a]['real']) - np.log1p(L['real']); m = np.abs(g) > 1e-6; i = 0; S = []
        while i < len(g):
            if m[i]:
                j = i
                while j < len(g) and m[j:j + 4].any(): j += 1
                S.append((dd[i], j - i, g[i:j].sum() * 100)); i = j
            else: i += 1
        v = np.array([x[2] for x in S]); print(name[a[0]], a[1], 'spells', len(S), 'helped', int((v > .05).sum()), 'hurt', int((v < -.05).sum()), 'sum %+.1f' % v.sum(), 'largest', [(x[0], x[1], round(x[2], 1)) for x in sorted(S, key=lambda x: -abs(x[2]))[:8]])
        print('  bootstrap dSharpe 5%, 95%, share not better', [round(float(z), 3) for z in X.boot(R[a]['real'], L['real'])])
