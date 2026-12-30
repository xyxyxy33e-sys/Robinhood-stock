import contextlib, csv, io, json, os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'qqew_states_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as R
X, MC, H = R.X, R.MC, R.H; X.WIN['04-15'] = ('proxy', '2004-03-01', '2015-10-30'); X.WIN.pop('07-15'); N = 'ABCDEF'; ds = [str(d) for d in H.PD]; T = len(ds)
SP = X.rd(os.path.join(X.DATA, 'spy_long_history.csv')); SP.update({d: v for d, v in X.LC['SPY'].items() if d > max(SP)}); RS = X.rd(os.path.join(HERE, 'rsp_yahoo.csv'))
def al(px, first):
    miss = [d for d in ds if d >= first and d not in px]; assert not miss, miss[:5]
    return np.array([px.get(d, px[min(px)]) for d in ds])
S1, R1 = al(SP, min(SP)), al(RS, min(RS)); st = lambda p: (MC._classify(p[None], 50, 200), MC._classify(p[None], 20, 100)); (SM, SF), (RM, RF) = st(S1), st(R1)
s, r = R.lift(SM, SF)[0], R.lift(RM, RF)[0]; q = R.SQ['eff'][0]; i0 = next(i for i, d in enumerate(ds) if d >= '2004-03-01'); half = next(i for i, d in enumerate(ds) if d >= '2015-06-01'); rk = np.array([0, 2, 2, 1, 3, 4]); IN = np.arange(T) >= i0
F = {h: np.r_[S1[h:] / S1[:-h] - 1, np.full(h, np.nan)] for h in (5, 20, 60)}
def wait(e, a, b, k=5):
    out = q.copy(); worse = rk[b] > rk[a]; i = i0
    while i < T:
        if q[i - 1] == a and q[i] == b:
            j = i
            while j < T and j - i < k and q[j] == b and not (rk[e[j]] >= rk[b] if worse else rk[e[j]] <= rk[b]): out[j] = a; j += 1
            i = max(j, i + 1)
        else: i += 1
    return out
LIVE = R.make('live'); RI = ('core', 'tqqq', 'qld', 'qqq')
def make(a):
    m, f = R.SQ['macro'], R.SQ['fast']
    if a[0] == 'replace': return R.books(R.rebuild(*((SM, SF) if a[1] == 'SPY' else (RM, RF))))
    if a[0] == 'wait': return R.books(R.rebuild(m, f, eff=wait(s if a[1] == 'SPY' else r, a[2], a[3])[None]))
    o = {}
    for t, b in LIVE.items():
        off = 0 if t == 'proxy' else H.OFF; W = b['W'].copy(); n = b['names']; ci = n.index('cash')
        if a[0] == 'cut': M = IN & (q == a[2]) & ((rk[r] > rk[s]) if a[1] == 'RSP<SPY' else (rk[s] > rk[q])); M = M[off:]; ix = [i for i, x in enumerate(n) if x in RI]; c = W[np.ix_(M, ix)] * (1 - a[3]); W[np.ix_(M, ix)] -= c; W[M, ci] += c.sum(1)
        else: M = (IN & (q == a[2]) & ((s if a[1] == 'SPY' else r) < 4))[off:] & (W[:, n.index('sqqq')] < 1e-9); x = np.minimum(.5, W[:, ci]) * M; W[:, n.index('core')] += x; W[:, ci] -= x
        o[t] = dict(b, W=W, key=b['key'] + M.astype(np.int64) * 7 * 10 ** 11)
    return o
def lab(a): return {'replace': lambda: f'{a[1]} states replace QQQ', 'wait': lambda: f'{N[a[2]]}->{N[a[3]]}: wait for {a[1]}', 'cut': lambda: f'{N[a[2]]}, {a[1]}: risk x{a[3]}', 'add': lambda: f'{N[a[2]]}, {a[1]} A-D: 50% core', 'live': lambda: 'live'}[a[0]]()
SH = [(a, b) for a in range(6) for b in range(6) if a != b and sum(1 for i in range(i0 + 1, T) if q[i - 1] == a and q[i] == b) >= 8]
ARMS = [('replace', x) for x in ('SPY', 'RSP')] + [('cut', c, z, k) for c in ('RSP<SPY', 'SPY<QQQ') for z in (0, 2, 3) for k in (.5, 0.)] + [('add', x, z) for x in ('SPY', 'RSP') for z in (4, 5)] + [('wait', x, a, b) for x in ('SPY', 'RSP') for a, b in SH]
def job(a):
    b = LIVE if a[0] == 'live' else make(a); o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]; return a, o
def part1():
    print('days', IN.sum(), 'SPY and RSP same state %.0f%%' % (np.mean(s[i0:] == r[i0:]) * 100), 'SPY and QQQ %.0f%%' % (np.mean(s[i0:] == q[i0:]) * 100))
    v = lambda m, h: F[h][m & ~np.isnan(F[h])]
    def ln(l, m):
        m = m & IN
        if m.sum() >= 20: print(f'{l:26} {m.sum():5}d {int(np.sum(np.diff(m.astype(int)) == 1)):3} starts | ' + ' | '.join(f'{h}d {v(m, h).mean()*100:+5.1f}% up {np.mean(v(m, h) > 0)*100:3.0f}%' for h in F) + ' | 20d halves ' + ' / '.join(f'{v(m & z, 20).mean()*100:+.1f}' if (m & z).sum() > 5 else '-' for z in (np.arange(T) < half, np.arange(T) >= half)))
    A = np.ones(T, bool); ln('all days', A); ln('RSP weaker', rk[r] > rk[s]); ln('RSP stronger', rk[r] < rk[s])
    for k in range(6):
        for l, m in (('weaker', rk[r] > rk[s]), ('same or equal', rk[r] == rk[s]), ('stronger', rk[r] < rk[s])): ln(f'SPY {N[k]}, RSP {l}', (s == k) & m)
    print('--- shifts of SPY: RSP already there / not yet (SPY after 20d)')
    for a in range(6):
        for b in range(6):
            i_ = [i for i in range(i0 + 1, T) if s[i - 1] == a and s[i] == b]
            if a == b or len(i_) < 8: continue
            w = rk[b] > rk[a]; y = [i for i in i_ if (rk[r[i]] >= rk[b] if w else rk[r[i]] <= rk[b])]; z = [i for i in i_ if i not in y]; g = lambda l: f"{np.nanmean(F[20][l])*100:+5.1f}% up {np.mean(F[20][l] > 0)*100:3.0f}% n{len(l):3}" if l else '-'
            print(f'{N[a]}->{N[b]}  {g(y)} | {g(z)}')
    for l, A_, B_ in (('RSP leaves A first', s, r), ('SPY leaves A first', r, s)):
        i_ = [i for i in range(i0 + 1, T) if A_[i] == 0 and A_[i - 1] == 0 and B_[i] != 0 and B_[i - 1] == 0]; k = 0
        for i in i_:
            j = i
            while j < T and A_[j] == 0 and B_[j] != 0: j += 1
            k += j < T and A_[j] != 0
        print(l, len(i_), 'times, the other followed', k, '| SPY 20d', f'{np.nanmean(F[20][i_])*100:+.1f}% up {np.mean(F[20][i_] > 0)*100:.0f}%')
    print('last 10', [(d[5:], N[a] + N[b] + N[c]) for d, a, b, c in zip(ds[-10:], q[-10:], s[-10:], r[-10:])], '(QQQ SPY RSP)')
    for nm, p in (('SPY', S1), ('RSP', R1)): print(nm, ' '.join(f'vs {n}d {(p[-1] / p[-n:].mean() - 1)*100:+.1f}%' for n in (50, 200)))
def part2():
    with ProcessPoolExecutor(4) as ex: Z = dict(ex.map(job, [('live',)] + ARMS))
    L = Z[('live',)]; sh = lambda x: X.st(x)['sh']; print('live', {w: X.f(x) for w, x in L.items()}); dd = [str(d) for d in X.dates(LIVE['real'], 'real')]
    for a in ARMS:
        o = Z[a]; d = {w: sh(o[w]) - sh(L[w]) for w in o}; ok = all(x >= .01 for x in d.values()) and X.st(o['real'])['m'] >= X.st(L['real'])['m'] - .003
        g = np.log1p(o['real']) - np.log1p(L['real']); big = np.argsort(-np.abs(g))[:3]
        print(f"{lab(a):30} {X.f(o['real'])} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + f" | days differing {np.sum(np.abs(g) > 1e-6)}, total {g.sum()*100:+.1f}, biggest " + ', '.join(f'{dd[i]} {g[i]*100:+.1f}' for i in big) + ('  PASS' if ok else ''))
if __name__ == '__main__':
    if sys.argv[1] == '1': part1(); json.dump(dict(ds=ds, q=s.tolist(), e=r.tolist(), P=S1.tolist(), E=R1.tolist()), open(sys.argv[2], 'w'))
    else: part2()
