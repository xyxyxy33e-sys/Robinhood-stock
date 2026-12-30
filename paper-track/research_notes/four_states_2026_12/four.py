import contextlib, io, json, os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'rsp_states_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import sp as Z
R, X, H, N = Z.R, Z.X, Z.H, Z.N; X.WIN['07-15'] = ('proxy', '2007-03-01', '2015-10-30'); X.WIN.pop('04-15'); ds, T, q = Z.ds, Z.T, Z.q; e = R.lift(R.EM, R.EF)[0]; O = dict(QQEW=e, SPY=Z.s, RSP=Z.r); rk = Z.rk
i0 = next(i for i, d in enumerate(ds) if d >= '2007-03-01'); IN = np.arange(T) >= i0; half = next(i for i, d in enumerate(ds) if d >= '2017-01-01'); P = R.Qp[0]; F = {h: np.r_[P[h:] / P[:-h] - 1, np.full(h, np.nan)] for h in (5, 20, 60)}
W3 = sum((rk[v] > rk[q]).astype(int) for v in O.values()); G3 = sum((v < 4).astype(int) for v in O.values()); UP = sum(np.isin(v, (0, 1, 3)).astype(int) for v in [q, *O.values()]); NA = sum((v == 0).astype(int) for v in [q, *O.values()])
ALL = [('avg',), ('major',)] + [('cut', s, n, k) for s in (0, 3) for n in (1, 2, 3) for k in (.5, 0.)] + [('add', s, n) for s in (4, 5) for n in (1, 2, 3)] + [('scale',)]
RI = Z.RI; S4 = {'QQQ': (R.SQ['macro'], R.SQ['fast']), 'QQEW': (R.EM, R.EF), 'SPY': (Z.SM, Z.SF), 'RSP': (Z.RM, Z.RF)}
def make(a):
    if a[0] == 'avg':
        B = [R.books(R.rebuild(*S4[k])) for k in S4]; o = {}
        for t in B[0]:
            k = np.unique(np.stack([b[t]['key'] for b in B], 1), axis=0, return_inverse=True)[1].ravel().astype(np.int64); o[t] = dict(B[0][t], W=sum(b[t]['W'] for b in B) / 4, key=k)
        return o
    if a[0] == 'major':
        V = np.stack([q, e, Z.s, Z.r]); c = np.stack([(V == k).sum(0) for k in range(6)]); x = np.where(c.max(0) >= 3, c.argmax(0), q); x = np.where(IN, x, q); m = R.SQ['macro']; return R.books(R.rebuild(np.where(x == q, m[0], x)[None], R.SQ['fast'], eff=x[None]))
    o = {}
    for t, b in Z.LIVE.items():
        off = 0 if t == 'proxy' else H.OFF; W = b['W'].copy(); n = b['names']; ci = n.index('cash'); ix = [i for i, x in enumerate(n) if x in RI]; tag = 0
        if a[0] == 'add': M = (IN & (q == a[1]) & (G3 >= a[2]))[off:] & (W[:, n.index('sqqq')] < 1e-9); x = np.minimum(.5, W[:, ci]) * M; W[:, n.index('core')] += x; W[:, ci] -= x; tag = M
        else:
            f = np.where(IN & (q == a[1]) & (W3 >= a[2]), a[3], 1.) if a[0] == 'cut' else np.where(IN, 1 - .5 * W3 / 3, 1.); f = f[off:]; c = W[:, ix] * (1 - f)[:, None]; W[:, ix] -= c; W[:, ci] += c.sum(1); tag = np.round((1 - f) * 6)
        o[t] = dict(b, W=W, key=b['key'] + np.asarray(tag).astype(np.int64) * 7 * 10 ** 11)
    return o
def lab(a): return {'avg': lambda: 'average of the four books', 'major': lambda: '3 of 4 agree, else QQQ', 'scale': lambda: 'risk x(1 - n/6)', 'cut': lambda: f'{N[a[1]]}, {a[2]}+ of 3 weaker: risk x{a[3]}', 'add': lambda: f'{N[a[1]]}, {a[2]}+ of 3 in A-D: 50% core', 'live': lambda: 'live'}[a[0]]()
def job(a): b = Z.LIVE if a[0] == 'live' else make(a); o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]; return a, o
def ln(l, m):
    m = m & IN; v = lambda z, h: F[h][z & ~np.isnan(F[h])]
    if m.sum() >= 20: print(f'{l:30} {m.sum():5}d {int(np.sum(np.diff(m.astype(int)) == 1)):3} starts | ' + ' | '.join(f'{h}d {v(m, h).mean()*100:+5.1f}% up {np.mean(v(m, h) > 0)*100:3.0f}%' for h in F) + ' | 20d halves ' + ' / '.join(f'{v(m & z, 20).mean()*100:+.1f}' if (m & z).sum() > 5 else '-' for z in (np.arange(T) < half, np.arange(T) >= half)))
if __name__ == '__main__':
    A = np.ones(T, bool); ln('all days', A); print('all four same state %.0f%%' % (np.mean((q == e) & (q == Z.s) & (q == Z.r) & IN) / IN.mean() * 100))
    for n in range(4): ln(f'{n} of 3 weaker than QQQ', W3 == n)
    for n in range(5): ln(f'{n} of 4 in A', NA == n)
    for n in range(5): ln(f'{n} of 4 above 200-day', UP == n)
    for s in (0, 3):
        for n in range(4): ln(f'QQQ {N[s]}, {n} of 3 weaker', (q == s) & (W3 == n))
    for s in (2, 4, 5):
        for n in range(4): ln(f'QQQ {N[s]}, {n} of 3 in A-D', (q == s) & (G3 == n))
    with ProcessPoolExecutor(4) as ex: Y = dict(ex.map(job, [('live',)] + ALL))
    L = Y[('live',)]; sh = lambda x: X.st(x)['sh']; dd = [str(d) for d in X.dates(Z.LIVE['real'], 'real')]; print('live', {w: X.f(x) for w, x in L.items()})
    for a in ALL:
        o = Y[a]; d = {w: sh(o[w]) - sh(L[w]) for w in o}; ok = all(x >= .01 for x in d.values()) and X.st(o['real'])['m'] >= X.st(L['real'])['m'] - .003; g = np.log1p(o['real']) - np.log1p(L['real']); m = np.abs(g) > 1e-6; S = []; i = 0
        while i < len(g):
            if m[i]:
                j = i
                while j < len(g) and m[j:j + 4].any(): j += 1
                S.append((dd[i], round(float(g[i:j].sum() * 100), 1))); i = j
            else: i += 1
        print(f"{lab(a):36} {X.f(o['real'])} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + ('  PASS' if ok else '') + (f" | {len(S)} spells, helped {sum(x[1] > 0 for x in S)}, {sorted(S, key=lambda x: -abs(x[1]))[:4]}, share not better {X.boot(o['real'], L['real'], B=1000)[2]:.2f}" if d['real'] > .01 else ''))
    print('last 8', [(d[5:], N[a] + N[b] + N[c] + N[g]) for d, a, b, c, g in zip(ds[-8:], q[-8:], e[-8:], Z.s[-8:], Z.r[-8:])], '(QQQ QQEW SPY RSP)')
    json.dump(dict(ds=ds, v={k: x.tolist() for k, x in (('QQQ', q), ('QQEW', e), ('SPY', Z.s), ('RSP', Z.r))}, P=P.tolist()), open(sys.argv[1], 'w'))
