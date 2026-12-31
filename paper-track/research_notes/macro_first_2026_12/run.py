import contextlib, io, os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'qqew_states_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as R
X, H = R.X, R.H; N = 'ABCDEF'; ds = [str(d) for d in H.PD]; T = len(ds); m, f, q = (R.SQ[k][0] for k in ('macro', 'fast', 'eff')); P = R.Qp[0]
X.WIN = {'real': ('real', '2015-11-02', X.D1), '15-20': ('real', '2015-11-02', '2020-12-31'), '21-26': ('real', '2020-12-31', X.D1), '01-10': ('proxy', '2001-01-02', '2010-02-11'), '10-15': ('proxy', '2010-02-16', '2015-10-30')}
def held(n=None, only_c=False):
    """days in macro F lifted by a fast read that was already up when macro turned F; n: only the first n sessions"""
    out = np.zeros(T, bool); on = False; k = 0
    for t in range(1, T):
        if m[t] != 5 or f[t] > 2: on = False
        elif m[t - 1] != 5: on = (f[t - 1] <= 2) and (not only_c or m[t - 1] == 2); k = 0
        if on and (n is None or k < n): out[t] = True
        k += 1
    return out
ARMS = {'live': None, 'F until fast turns again': ('st', None, False), 'same, only from C': ('st', None, True), 'F for 3 sessions': ('st', 3, False), 'F for 5 sessions': ('st', 5, False), 'F for 10 sessions': ('st', 10, False), 'half the core': ('half',), 'no F->C lift at all': ('none',)}
def make(a):
    if a is None: return R.books(R.rebuild(R.SQ['macro'], R.SQ['fast']))
    e = q.copy()
    if a[0] == 'st': e[held(a[1], a[2])] = 5
    if a[0] == 'none': e[(m == 5) & (q == 2)] = 5
    if a[0] != 'half': return R.books(R.rebuild(R.SQ['macro'], R.SQ['fast'], eff=e[None]))
    o = {}; M0 = held()
    for t, b in make(None).items():
        M = M0[0 if t == 'proxy' else H.OFF:]; W = b['W'].copy(); n = b['names']; c = W[:, n.index('core')] * .5 * M; W[:, n.index('core')] -= c; W[:, n.index('cash')] += c; o[t] = dict(b, W=W, key=b['key'] + M.astype(np.int64) * 7 * 10 ** 11)
    return o
def job(k): b = make(ARMS[k]); o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]; return k, o
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: Y = dict(ex.map(job, ARMS))
    L = Y['live']; sh = lambda x: X.st(x)['sh']; dd = [str(d) for d in X.dates(make(None)['real'], 'real')]
    for k, o in Y.items():
        d = {w: sh(o[w]) - sh(L[w]) for w in o}; g = np.log1p(o['real']) - np.log1p(L['real']); print(f"{k:26} {X.f(o['real'])} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + f" | days differing {np.sum(np.abs(g) > 1e-6)}, sum {g.sum()*100:+.1f}" + (' PASS' if k != 'live' and all(z >= .01 for z in d.values()) else ''))
    M = held(); i = 1; S = []; print('cases: macro turns F with the fast read already up')
    while i < T:
        if M[i]:
            j = i
            while j < T and M[j]: j += 1
            j = min(j, T - 1); S.append((ds[i], N[m[i - 1]], j - i, (P[j] / P[i] - 1) * 100, N[m[j]] + '/' + N[f[j]], [(P[min(i + h, T - 1)] / P[i] - 1) * 100 for h in (5, 20)])); i = j
        i += 1
    for s in S: print(f'  {s[0]} from {s[1]} {s[2]:3}d QQQ {s[3]:+5.1f}% then {s[4]} | 5d {s[5][0]:+5.1f}% 20d {s[5][1]:+5.1f}%')
    v = np.array([s[3] for s in S]); a5, a20 = (np.array([s[5][k] for s in S]) for k in (0, 1)); up = [s for s in S if s[4][0] != 'F']
    print('n', len(S), 'while held C: mean %+.1f%% up %d' % (v.mean(), (v > 0).sum()), '| 5d mean %+.1f%% up %d | 20d mean %+.1f%% up %d' % (a5.mean(), (a5 > 0).sum(), a20.mean(), (a20 > 0).sum()), '| macro came back', len(up))
    nw = np.array([m[t] == 5 and q[t] == 2 and not M[t] for t in range(T)]); r = np.r_[P[1:] / P[:-1] - 1, 0]
    for l, z in (('fast already up (your case)', M), ('fast turned up later (bounce)', nw)): print(l, z.sum(), 'days, QQQ next day %+.3f%%' % (r[z].mean() * 100))
