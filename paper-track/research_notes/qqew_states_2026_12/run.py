import contextlib, io, os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'review_opus_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import lib as X
MC, H, HL, S = X.MC, X.H, X.HL, X.S
X.WIN = {'real': ('real', '2015-11-02', X.D1), '15-20': ('real', '2015-11-02', '2020-12-31'), '21-26': ('real', '2020-12-31', X.D1), '07-15': ('proxy', '2007-03-01', '2015-10-30')}
Qp = (100 * np.cumprod(1 + H.p['qqq']))[None]; Ep = (100 * np.cumprod(1 + H.p['ew']))[None]
SQ = X._SIG0[0]; EM, EF = MC._classify(Ep, 50, 200), MC._classify(Ep, 20, 100)
def lift(m, f):
    e = m.copy(); e[(m == 1) & (f <= 1)] = 0; e[(m == 2) & (f <= 1)] = 0; e[(m == 5) & (f <= 2)] = 2; return e
def rebuild(m, f, eff=None, base=SQ, extra_gate=None):
    """signals dict with other macro / fast states; trim votes, D gate recomputed the way monte_carlo.signals does."""
    g = {k: v for k, v in base.items() if not isinstance(k, tuple)}; eff = lift(m, f) if eff is None else eff; px = Qp; T = px.shape[1]
    h = 0; gap = 0; held = np.zeros((1, T), np.int8); vt = base['votes'][0]
    for t in range(T):
        a = eff[0, t] == 0; gap = 0 if a else gap + 1
        if not a and gap > S.A_SPELL_GAP_CARRY: h = 0
        if a:
            r = vt[t]; h = r if r > h else h - 1 if h > r and px[0, t] >= px[0, max(0, t - 14):t + 1].max() else h
            held[0, t] = h
    gb = (m == 3) & (base['pct'] < S.D_GATE_BREADTH_PCT); gg = (m == 3) & (base['gaps'][200] < S.D_GATE_GAP200)
    if extra_gate is not None: gg = gg | extra_gate
    g.update(macro=m, fast=f, eff=eff, eff_slow=m.copy(), held=held, gate_b=gb, gate_g=gg, gate=gb | gg); return g
def books(sg):
    HL._SG[(False, True)] = (sg, H.slice_sig(sg, H.OFF)); b = {t: X.book(t) for t in ('real', 'proxy')}; HL._SG[(False, True)] = X._SIG0; return b
def agree():
    q, e = SQ['eff'][0], lift(EM, EF)[0]; out = q.copy(); cur = q[0]
    for t in range(len(q)):
        if q[t] == e[t]: cur = q[t]
        out[t] = cur
    return out[None]
def make(a):
    m, f = SQ['macro'], SQ['fast']
    if a == 'live': return books(rebuild(m, f))
    if a == 'QQEW states only': return books(rebuild(EM, EF))
    if a == 'QQEW everything':
        g = MC.signals(Ep, Ep); g.update(vol=SQ['vol'], vol10=SQ['vol10'], pct=SQ['pct']); g['gate_b'] = (EM == 3) & (SQ['pct'] < S.D_GATE_BREADTH_PCT); g['gate'] = g['gate_b'] | g['gate_g']; return books(g)
    if a == 'QQEW macro only': return books(rebuild(EM, f))
    if a == 'QQEW fast only': return books(rebuild(m, EF))
    if a == 'move only when both agree': x = agree(); return books(rebuild(np.where(x == SQ['eff'], m, x), f, eff=x))
    if a == 'A needs QQEW A, else B': e = SQ['eff'].copy(); e[(e == 0) & (lift(EM, EF) != 0)] = 1; return books(rebuild(m, f, eff=e))
    if a == 'D to cash when QQEW E/F': return books(rebuild(m, f, extra_gate=(m == 3) & (EM >= 4)))
    if a == 'F to C when QQEW macro A-C': e = SQ['eff'].copy(); e[(e == 5) & (EM <= 2)] = 2; return books(rebuild(m, f, eff=e))
    q, e = make('live'), make('QQEW states only'); o = {}
    for t in q:
        x, y = q[t], e[t]; assert x['names'] == y['names']; gx = np.array([dict(core=1, tqqq=3, qld=2, xlu=1, qqq=1, sqqq=-3).get(n, 0) for n in x['names']])
        A, B = x['W'] @ gx, y['W'] @ gx
        if a.startswith('half'): W = (x['W'] + y['W']) / 2; k = np.unique(np.c_[x['key'], y['key']], axis=0, return_inverse=True)[1].ravel()
        else: s = (B < A) if 'cautious' in a else (B > A); W = np.where(s[:, None], y['W'], x['W']); k = np.where(s, y['key'], x['key'])
        o[t] = dict(x, W=W, key=k.astype(np.int64))
    return o
ARMS = ['live', 'QQEW states only', 'QQEW everything', 'QQEW macro only', 'QQEW fast only', 'half the account on each', 'more cautious of the two', 'more aggressive of the two',
        'move only when both agree', 'A needs QQEW A, else B', 'D to cash when QQEW E/F', 'F to C when QQEW macro A-C']
def job(a):
    b = make(a); r = {w: X.run(b[X.WIN[w][0]], w) for w in X.WIN}; r['lag'] = X.run(b['real'], 'real', lag=1); return a, r
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(job, ARMS))
    chk = X.run(X.book('real'), 'real')[0]; assert np.allclose(chk, R['live']['real'][0]), 'rebuild differs from live'
    L = {w: X.st(x[0]) for w, x in R['live'].items()}
    for a in ARMS:
        s = {w: X.st(x[0]) for w, x in R[a].items()}; ok = all(s[w]['sh'] - L[w]['sh'] >= .01 for w in s) and s['real']['m'] >= L['real']['m'] - .003
        print(f"{a:28} {X.f(R[a]['real'][0])} trades/yr {R[a]['real'][1]:3.0f} | " + ' '.join(f"{w} {s[w]['sh']-L[w]['sh']:+.3f}" for w in ('15-20', '21-26', '07-15', 'lag')) + ('' if a == 'live' else ' PASS' if ok else ' fail'))
    print('live by window', {w: X.f(x[0]) for w, x in R['live'].items()})
    ds = H.PD; q, e = SQ['eff'][0], lift(EM, EF)[0]; i0 = next(i for i, d in enumerate(ds) if d >= '2007-03-01'); N = 'ABCDEF'
    print('days same state %.1f%%' % (np.mean(q[i0:] == e[i0:]) * 100)); r = Qp[0, 1:] / Qp[0, :-1] - 1
    for a, l in ((q, 'QQQ '), (e, 'QQEW')):
        n = np.r_[r, np.nan]; print(l, 'state: share, QQQ next-day annualised:', {N[k]: (f"{np.mean(a[i0:] == k)*100:.0f}%", f"{np.nanmean(n[i0:][a[i0:] == k])*252*100:+.0f}%") for k in range(6)}, 'switches/yr %.1f' % (np.mean(np.diff(a[i0:]) != 0) * 252))
    i = len(ds) - 1; print('latest', ds[i], 'QQQ macro/fast/eff', *(N[int(SQ[k][0, i])] for k in ('macro', 'fast', 'eff')), '| QQEW', N[EM[0, i]], N[EF[0, i]], N[e[i]])
    for n in (50, 200): print(f'QQEW vs {n}d {(Ep[0, -1] / Ep[0, -n:].mean() - 1) * 100:+.1f}%')
    print('last 12 sessions', [(d[5:], N[a], N[b]) for d, a, b in zip(ds[-12:], q[-12:], e[-12:])])
