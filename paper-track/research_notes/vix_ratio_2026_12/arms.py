import contextlib, io, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'vixy_exit_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
X, S = U.X, U.S
def mk(kind, a):
    def series(dates, vix, vix3m, qv):
        on = killed = False; hi = None; out = {}; hv, hr = [], []
        for d in dates:
            v, v3 = vix.get(d), vix3m.get(d)
            if v is None or v3 is None or v3 <= 0: continue
            r = v / v3; full = len(hv) >= 252; rel = v / np.mean(hv[-252:]) if full else None; pc = np.mean(np.array(hr[-252:]) < r) if full else None; hv.append(v); hr.append(r)
            en, ex = v <= S.VIXM_ENTRY_VIX and r <= 1.0, r > 1.0
            if kind == 'exit': ex = r > a; en = en and not ex
            elif kind == 'exitpct' and full: ex = pc > a; en = en and not ex
            elif kind == 'rel' and full: en = rel <= a and r <= 1.0
            elif kind == 'reland' and full: en = en and rel <= a
            elif kind == 'relor' and full: en = en or (rel <= a and r <= 1.0)
            elif kind == 'curve': en = r <= a
            if not on and en: on, killed, hi = True, False, None
            elif on and ex: on = False
            rv = qv.get(d); st = rv is not None and rv >= S.VIXM_MIN_VOL
            if not st: killed, hi = False, None
            al = on and not killed and st
            if al:
                hi = v if hi is None else max(hi, v)
                if v <= hi * (1 - S.VIXM_FADE): killed, al = True, False
            out[d] = dict(on=on, stress=st, allowed=al, faded=killed, vix=v, vix3m=v3, ratio=r, vol=rv, vix_high=hi)
        return out
    return series
F = {'exit': (.90, .95, .975, 1.025, 1.05, 1.10), 'exitpct': (.85, .90, .95, .975), 'rel': (.8, .9, 1.0, 1.1, 1.2), 'reland': (.8, .9, 1.0, 1.1), 'relor': (.7, .8, .9, 1.0), 'curve': (.80, .85, .90, .95)}
ARMS = [None] + [(k, x) for k, v in F.items() for x in v]
def job(a):
    S.vixm_series = mk(*a) if a else mk(None, 0); b = {t: X.book(t) for t in ('real', 'proxy')}; o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]
    w = b['real']['W'][:, b['real']['names'].index('vixy')]; return a, o, np.mean(w[np.array(b['real']['ds']) >= '2015-11-02'] > 1e-9), w
if __name__ == '__main__':
    S.vixm_series = U.ORIG; W0 = X.book('real')['W']
    with ProcessPoolExecutor(4) as ex: R = {a: r for a, *r in ex.map(job, ARMS, chunksize=3)}
    assert np.array_equal(W0[:, X.book('real')['names'].index('vixy')], R[None][2]); print('replica == live latch')
    L = R[None][0]; sh = lambda r: X.st(r)['sh']; D = {}; print('live', X.f(L['real']), f'on {R[None][1]*100:.1f}%')
    for a in ARMS[1:]:
        o, n, _ = R[a]; d = {w: sh(o[w]) - sh(L[w]) for w in (*X.WIN, 'lag')}; d['dd'] = min(X.st(o[w])['m'] - X.st(L[w])['m'] for w in X.WIN); D[a] = d
        print(f"{a[0]:8}{a[1]:<6} {X.f(o['real'])} | {d['15-20']:+.3f} {d['21-26']:+.3f} {d['11-15']:+.3f} | lag1 {d['lag']:+.3f} | on {n*100:4.1f}%")
    for a, d in D.items():
        f = list(F[a[0]]); f = sorted(f + [1.0]) if a[0] == 'exit' else f; i = f.index(a[1]); nb = [(a[0], x) for x in f[max(0, i - 1):i] + f[i + 1:i + 2] if (a[0], x) in D]
        if min(d['15-20'], d['21-26'], d['11-15']) >= .01 and d['dd'] >= -.003 and d['lag'] > 0 and all(D[x]['real'] > 0 for x in nb): print('  PASS', a)
    print('(end of passes); better than live 15-26:', sum(d['real'] > 0 for d in D.values()), 'of', len(D))
