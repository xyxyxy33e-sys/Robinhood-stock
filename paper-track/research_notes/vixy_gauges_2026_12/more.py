"""Owner 2026-12-24 "Then we should buy more?": bigger VIXY share of the cash leg on days VIX is under SPY's 20-day realized vol (VRP <= level); same
average size held all the time as the fair comparison."""
import contextlib, io
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import gauges as M
U, X, S = M.U, M.X, M.S; S.vixm_series = U.ORIG; sh = lambda r: X.st(r)['sh']
B = {t: X.book(t) for t in ('real', 'proxy')}; L = {w: X.run(B[X.WIN[w][0]], w)[0] for w in X.WIN}
def size(f):
    out = {}
    for t, b in B.items():
        c = dict(b); W = b['W'].copy(); vi, ci = b['names'].index('vixy'), b['names'].index('cash'); m = np.array([f(d) for d in b['ds']]); v = W[:, vi]; new = np.minimum(v * m, v + W[:, ci])
        W[:, ci] -= new - v; W[:, vi] = new; c['W'] = W; c['key'] = b['key'] + ((m != 1) & (v > 0)).astype(np.int64) * 7 * 10 ** 11; out[t] = c
    return out
on = B['real']['W'][:, B['real']['names'].index('vixy')] > 1e-9; ds = np.array(B['real']['ds']); held = on & (ds >= '2015-11-02')
print('live', X.f(L['real']))
def row(lab, b):
    r = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; print(f"{lab:44} {X.f(r['real'])} | " + ' '.join(f"{sh(r[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15')) + f" | lag1 {sh(X.run(b['real'], 'real', lag=1)[0]) - sh(X.run(B['real'], 'real', lag=1)[0]):+.3f}")
for lv in (-5, -3, 0):
    c = lambda d: M.G['vrp'].get(d, 9) <= lv
    sh_on = np.mean([c(d) for d in ds[held]])
    for k in (1.5, 2.0):
        row(f'x{k} when VIX - SPY vol <= {lv} ({sh_on*100:.0f}% of held days)', size(lambda d: k if c(d) else 1.)); row(f'   same average, always (x{1 + (k-1)*sh_on:.2f})', size(lambda d: 1 + (k - 1) * sh_on))
for k in (.5, .7, 1.4, 2.0): row(f'always x{k} ({35*k:.0f}% of the cash part)', size(lambda d: k))
print('vrp on the last day', max(M.G['vrp']), round(M.G['vrp'][max(M.G['vrp'])], 1))
