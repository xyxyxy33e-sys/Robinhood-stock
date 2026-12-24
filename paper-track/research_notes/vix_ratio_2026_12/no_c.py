"""Owner 2026-12-24 "Also consider no vixy during c": effective C without VIXY (or at a smaller size), on the live rules incl. the 15-session cap."""
import contextlib, io, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'vixy_exit_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
X, P = U.X, U.PX; U.S.vixm_series = U.ORIG; assert U.S.VIXM_CAP_SESSIONS == 15; sh = lambda r: X.st(r)['sh']
B = {t: X.book(t) for t in ('real', 'proxy')}; sg = X.HL.signals(False); mac = {t: np.array(sg[1 if t == 'real' else 0]['macro'][0]) for t in B}
def cut(f, k):
    out = {}
    for t, b in B.items():
        W = b['W'].copy(); vi, ci = b['names'].index('vixy'), b['names'].index('cash'); m = f(np.array(b['eff']), mac[t]) & (W[:, vi] > 1e-9); d = W[m, vi] * (1 - k); W[m, ci] += d; W[m, vi] -= d
        out[t] = dict(b, W=W, key=b['key'] + m.astype(np.int64) * 7 * 10 ** 11)
    return out
L = {w: X.run(B[X.WIN[w][0]], w)[0] for w in X.WIN}; lag = X.run(B['real'], 'real', lag=1)[0]; print('live (with cap)', X.f(L['real']))
C = lambda e, m: e == 2
for lab, f, k in (('no VIXY in C', C, 0), ('no VIXY in full C only', lambda e, m: (e == 2) & (m == 2), 0), ('no VIXY in fast C only', lambda e, m: (e == 2) & (m == 5), 0), ('half size in C', C, .5), ('1.5x size in C', C, 1.5)):
    b = cut(f, k); r = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}
    print(f"{lab:26} {X.f(r['real'])} | " + ' '.join(f"{sh(r[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15')) + f" | lag1 {sh(X.run(b['real'], 'real', lag=1)[0]) - sh(lag):+.3f}")
    if k == 0 and f is C: N = r['real']; bn = b
b = B['real']; ds = [str(d) for d in b['ds']]; vi = b['names'].index('vixy'); co = b['names'].index('core'); m = (np.array(b['eff']) == 2) & (b['W'][:, vi] > 1e-9) & (np.array(ds) >= '2015-11-02'); idx = [i for i in np.where(m)[0] if i + 1 < len(ds)]
runs = np.split(np.array(idx), np.where(np.diff(idx) > 1)[0] + 1); print('days', len(idx), 'stretches', len(runs))
for g in runs:
    v = sum(b['W'][i, vi] * (P[ds[i + 1]] / P[ds[i]] - 1) for i in g); c = sum(b['W'][i, co] * b['L'][i + 1, co] for i in g); print(f"  {ds[g[0]]} to {ds[g[-1] + 1]} {len(g):2}d  VIXY {(P[ds[g[-1] + 1]] / P[ds[g[0]]] - 1)*100:+6.1f}%  effect on account {v*100:+.1f}  core leg {c*100:+.1f}")
print('bootstrap dSharpe 5%, 95%, share not better:', [round(float(z), 3) for z in X.boot(N, L['real'])])
