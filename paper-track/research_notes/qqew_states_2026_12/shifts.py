import contextlib, io, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import run as R
X = R.X; N = 'ABCDEF'; ds = [str(d) for d in R.H.PD]; T = len(ds); i0 = next(i for i, d in enumerate(ds) if d >= '2007-03-01'); q = R.SQ['eff'][0].copy(); E0 = R.lift(R.EM, R.EF)[0]
rk = np.array([0, 2, 2, 1, 3, 4]); P = R.Qp[0]; F = {h: np.r_[P[h:] / P[:-h] - 1, np.full(h, np.nan)] for h in (5, 20)}; half = next(i for i, d in enumerate(ds) if d >= '2017-01-01')
SH = [(a, b, n) for a in range(6) for b in range(6) if a != b for n in [sum(1 for i in range(i0 + 1, T) if q[i - 1] == a and q[i] == b)] if n >= 8]
def wait(e, a, b, k):
    """keep state a after a QQQ shift a->b until QQEW has moved the same way (rank), QQQ leaves b, or k sessions pass"""
    out = q.copy(); worse = rk[b] > rk[a]; i = 1
    while i < T:
        if q[i - 1] == a and q[i] == b:
            j = i
            while j < T and j - i < k and q[j] == b and not (rk[e[j]] >= rk[b] if worse else rk[e[j]] <= rk[b]): out[j] = a; j += 1
            i = max(j, i + 1)
        else: i += 1
    out[:i0] = q[:i0]; return out
LIVE = R.make('live')
def make(arm, e):
    k = arm[0]
    if k == 'wait': return R.books(R.rebuild(R.SQ['macro'], R.SQ['fast'], eff=wait(e, *arm[1:])[None]))
    o = {}
    for t, b in LIVE.items():
        off = 0 if t == 'proxy' else R.H.OFF; qq, ee = q[off:], e[off:]; W = b['W'].copy(); n = b['names']; ci = n.index('cash'); s = arm[1]
        if k == 'cut': m = (qq == s) & (rk[ee] > rk[qq]); ix = [i for i, x in enumerate(n) if x in ('core', 'tqqq', 'qld', 'qqq')]; cut = W[np.ix_(m, ix)] * (1 - arm[2]); W[np.ix_(m, ix)] -= cut; W[m, ci] += cut.sum(1)
        else: m = (qq == s) & (ee < 4) & (W[:, [i for i, x in enumerate(n) if x == 'sqqq']].sum(1) < 1e-9); x = np.minimum(.5, W[:, ci]) * m; W[:, n.index('core')] += x; W[:, ci] -= x
        o[t] = dict(b, W=W, key=b['key'] + m.astype(np.int64) * 7 * 10 ** 11)
    return o
def score(b): r = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; r['lag'] = X.run(b['real'], 'real', lag=1)[0]; return {w: (X.st(x)['sh'], X.st(x)['m'], X.f(x)) for w, x in r.items()}
def job(z):
    arm, sh = z; e = E0 if not sh else np.r_[E0[:i0], np.roll(E0[i0:], sh)]; return arm, sh, score(make(arm, e))
ARMS = [('cut', s, x) for s in (0, 2, 3) for x in (.5, 0.)] + [('add', s) for s in (4, 5)] + [('wait', a, b, k) for a, b, n in SH for k in (5, 10)]
def lab(a): return {'cut': lambda: f'{N[a[1]]}, QQEW weaker: risk x{a[2]}', 'add': lambda: f'{N[a[1]]}, QQEW A-D: 50% core', 'wait': lambda: f'{N[a[1]]}->{N[a[2]]}: wait for QQEW, max {a[3]}'}[a[0]]()
if __name__ == '__main__':
    e = E0; print('--- inside each QQQ state: QQQ next 20 days, mean / share up / days / starts, halves')
    for s in range(6):
        for n, m in (('weaker', rk[e] > rk[q]), ('same or equal', rk[e] == rk[q]), ('stronger', rk[e] < rk[q])):
            m = m & (q == s) & (np.arange(T) >= i0); v = F[20][m]; v = v[~np.isnan(v)]
            if m.sum() < 20: continue
            h1, h2 = np.nanmean(F[20][m & (np.arange(T) < half)]) if (m[:half]).any() else np.nan, np.nanmean(F[20][m & (np.arange(T) >= half)]) if m[half:].any() else np.nan
            print(f"{N[s]} QQEW {n:14} {v.mean()*100:+5.1f}% up {np.mean(v > 0)*100:3.0f}% {m.sum():5}d {int(np.sum(np.diff(m.astype(int)) == 1)):3} | {h1*100:+.1f} / {h2*100:+.1f}")
    print('--- at each QQQ shift: had QQEW already moved that way? QQQ after 5 and 20 days (mean, share up, n)')
    for a, b, n in SH:
        s = [i for i in range(i0 + 1, T) if q[i - 1] == a and q[i] == b]; w = rk[b] > rk[a]; y = [i for i in s if (rk[e[i]] >= rk[b] if w else rk[e[i]] <= rk[b])]; z = [i for i in s if i not in y]
        g = lambda l: ' '.join(f"{h}d {np.nanmean(F[h][l])*100:+5.1f}% {np.mean(F[h][l][~np.isnan(F[h][l])] > 0)*100:3.0f}%" for h in F) + f' n{len(l):3}' if l else '-'
        print(f'{N[a]}->{N[b]}  QQEW there: {g(y):40} | not yet: {g(z)}')
    with ProcessPoolExecutor(4) as ex:
        L = score(LIVE); print('--- as trades, live', L['real'][2]); ok = []
        for a, _, r in ex.map(job, [(a, 0) for a in ARMS]):
            d = {w: r[w][0] - L[w][0] for w in r}; p = all(x >= .01 for x in d.values()) and r['real'][1] >= L['real'][1] - .003
            if p or (d['real'] >= .01 and sum(x >= .0 for x in d.values()) >= 4): ok.append((a, d['real'], min(d.values())))
            print(f"{lab(a):34} {r['real'][2]} | " + ' '.join(f'{w} {d[w]:+.3f}' for w in d) + ('  PASS' if p else ''))
        rng = np.random.default_rng(3)
        for a, dr, dm in ok[:4]:
            z = [r for _, _, r in ex.map(job, [(a, int(s)) for s in rng.integers(150, T - i0 - 150, 100)])]; x = np.array([r['real'][0] - L['real'][0] for r in z]); y = np.array([min(r[w][0] - L[w][0] for w in r) for r in z])
            print('time-shifted QQEW,', lab(a), f'share at least as good: 2015-26 {np.mean(x >= dr)*100:.0f}%, worst window {np.mean(y >= dm)*100:.0f}%')
