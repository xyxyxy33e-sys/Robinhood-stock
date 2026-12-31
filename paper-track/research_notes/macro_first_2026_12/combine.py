import contextlib, io, itertools, os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'rsp_states_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import scenarios as Z
    S_eff = Z.eff_of
    import rising as U
    U_eff = U.eff_of; Z.X.WIN['07-15'] = Z.X.WIN['10-15']; import sp as SP
X, R, H, T, q, m, rk = Z.X, Z.R, Z.H, Z.T, Z.q, Z.m, Z.rk; X.WIN.pop('04-15', None); X.WIN['01-10'] = ('proxy', '2001-01-02', '2010-02-11'); X.WIN['10-15'] = ('proxy', '2010-02-16', '2015-10-30')
E = {'MD': S_eff(('main on any downgrade',)), 'CD': S_eff(('pair', 2, 3)), 'CA': S_eff(('pair', 2, 0)), 'CF': S_eff(('fast', 2, 5)), 'DU': U_eff(('fast', None, None, 3)), 'EW': U_eff(('main', 4, 3, 5))}; NM = list(E) + ['RD', 'QF']
RS_OK = np.array([d >= '2004-03-01' for d in Z.ds]); QE_OK = np.array([d >= '2007-03-01' for d in Z.ds]); QE = R.lift(R.EM, R.EF)[0]
def make(mix):
    e = q.copy(); mm = m.copy(); done = np.zeros(T, bool)
    for k in E:
        if k in mix: z = (E[k][0] != q) & ~done; e[z] = E[k][0][z]; mm[z] = E[k][1][z]; done |= z
    b = R.books(R.rebuild(mm[None], R.SQ['fast'], eff=e[None]))
    for t in b:
        off = 0 if t == 'proxy' else H.OFF; W = b[t]['W'].copy(); n = b[t]['names']; ci = n.index('cash'); key = b[t]['key'].copy()
        if 'RD' in mix: M = (RS_OK & (e == 3) & (rk[SP.r] > rk[SP.s]))[off:]; ix = [i for i, x in enumerate(n) if x in SP.RI]; c = W[np.ix_(M, ix)] * .5; W[np.ix_(M, ix)] -= c; W[M, ci] += c.sum(1); key = key + M * 7 * 10 ** 11
        if 'QF' in mix: M = (QE_OK & (e == 5) & (QE < 4))[off:] & (W[:, n.index('sqqq')] < 1e-9); x = np.minimum(.5, W[:, ci]) * M; W[:, n.index('core')] += x; W[:, ci] -= x; key = key + M * 3 * 10 ** 12
        b[t] = dict(b[t], W=W, key=key.astype(np.int64))
    return b
def job(mix): b = make(mix); o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]; return mix, o
if __name__ == '__main__':
    MX = [c for k in range(9) for c in itertools.combinations(NM, k)]
    with ProcessPoolExecutor(4) as ex: Y = dict(ex.map(job, MX, chunksize=8))
    sh = lambda x: X.st(x)['sh']; L = Y[()]; WS = list(L); D = {c: {w: sh(o[w]) for w in WS} for c, o in Y.items()}; B = D[()]
    def ln(c): o = Y[c]; return f"{'+'.join(c) or 'live':24} {X.f(o['real'])} | " + ' '.join(f'{w} {D[c][w] - B[w]:+.3f}' for w in WS if w != 'real') + (' PASS' if c and all(D[c][w] - B[w] >= .01 for w in WS) and X.st(o['real'])['m'] >= X.st(L['real'])['m'] - .003 else '')
    print(ln(())); print('singles'); [print(' ', ln((k,))) for k in NM]
    print('top 8 of 256 on 2015-26'); top = sorted(MX, key=lambda c: -D[c]['real']); [print(' ', ln(c)) for c in top[:8]]; print('all eight', ln(tuple(NM))); print('mixes passing', sum('PASS' in ln(c) for c in MX), 'mixes above live on 2015-26', sum(D[c]['real'] > B['real'] for c in MX))
    P = [c for c in MX if 'PASS' in ln(c)]; [print('  pass', ln(c)) for c in sorted(P, key=lambda c: -D[c]['real'])[:5]]
    print('pick on one period, read on another (Sharpe against live)')
    for a, b in (('15-20', '21-26'), ('21-26', '15-20'), ('01-10', 'real'), ('10-15', 'real')):
        c = max(MX, key=lambda c: D[c][a]); t10 = sorted(MX, key=lambda c: -D[c][a])[:10]; r = np.mean([D[x][b] < D[c][b] for x in MX]); print(f"  best on {a}: {'+'.join(c) or 'live'} {D[c][a] - B[a]:+.3f} -> on {b} {D[c][b] - B[b]:+.3f} (better than {r*100:.0f}% of mixes); top 10 average on {b} {np.mean([D[x][b] for x in t10]) - B[b]:+.3f}")
    c = top[0]; g = np.log1p(Y[c]['real']) - np.log1p(L['real']); dd = [str(d) for d in X.dates(Z.Q.make(None)['real'], 'real')]; big = np.argsort(-np.abs(g))[:8]; print('best mix, biggest days', ', '.join(f'{dd[i]} {g[i]*100:+.1f}' for i in big), 'sum %+.1f, days %d' % (g.sum() * 100, (np.abs(g) > 1e-6).sum())); print('years', {y: round(float((np.prod([1 + x for x, d in zip(Y[c]['real'], dd) if d[:4] == y]) - np.prod([1 + x for x, d in zip(L['real'], dd) if d[:4] == y])) * 100), 1) for y in sorted({d[:4] for d in dd})})
    print('bootstrap 5%, 95%, share not better', [round(float(z), 3) for z in X.boot(Y[c]['real'], L['real'])])
