"""Is `more.py`'s gain (x1.5 VIXY when VIX <= realized vol) broad or a few spells? Other vol windows; years; leave-out of the best spells."""
import contextlib, io
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import more as Z
M, X, U = Z.M, Z.X, Z.U; sh = Z.sh; ds = Z.ds
def rv(px, n):
    k = sorted(px); l = np.r_[0, np.diff(np.log([px[d] for d in k]))]; return {d: l[i - n + 1:i + 1].std(ddof=1) * 252 ** .5 * 100 for i, d in enumerate(k) if i >= n}
def go(c, k=1.5):
    s = np.mean([c(d) for d in ds[Z.held]]); a, b = Z.size(lambda d: k if c(d) else 1.)['real'], Z.size(lambda d: 1 + (k - 1) * s)['real']; return s, X.run(a, 'real')[0], X.run(b, 'real')[0]
print('live', X.f(Z.L['real'])); L = Z.L['real']
for nm, px in (('SPY', X.SPYTR), ('QQQ', U.Q)):
    for n in (10, 20, 30, 60):
        g = rv(px, n); off = 0 if nm == 'SPY' else 0
        s, a, b = go(lambda d: M.VX.get(d, 99) - g.get(d, 0) <= off); print(f'{nm} {n:2}d vol, on {s*100:3.0f}% of held days: {X.f(a)} | vs live {sh(a) - sh(L):+.3f} | vs same average size {sh(a) - sh(b):+.3f}')
s, a, b = go(lambda d: M.G['vrp'].get(d, 9) <= 0); rd = np.array(X.dates(Z.B['real'], 'real'))
w = np.isin(rd, ds[1:][Z.held[:-1]]); lab = np.cumsum(np.r_[w[0], w[1:] & ~w[:-1]]) * w; x = np.log1p(a) - np.log1p(b); t = {k: x[lab == k].sum() for k in range(1, lab.max() + 1)}
o = sorted(t, key=t.get, reverse=True); print('\nextra gain over the same average size, by spell (log points):', ', '.join(f"{rd[lab == k][0]} {t[k]*100:+.2f}" for k in o[:4]), '...', ', '.join(f"{rd[lab == k][0]} {t[k]*100:+.2f}" for k in o[-4:]))
print(f'helped in {sum(v > 0 for v in t.values())} of {len(t)} spells, total {sum(t.values())*100:+.1f}')
for k in (1, 2, 3):
    m = ~np.isin(lab, o[:k]); print(f'without the best {k}: Sharpe vs same average size {sh(a[m]) - sh(b[m]):+.3f}, vs live {sh(a[m]) - sh(L[m]):+.3f}')
print('bootstrap vs same average size (5%, 95%, share not better):', [round(float(z), 3) for z in X.boot(a, b)])
y = np.array([d[:4] for d in rd]); print('years, x1.5 rule minus live, pts:', ' '.join(f"{q} {(np.prod(1 + a[y == q]) - np.prod(1 + L[y == q]))*100:+.1f}" for q in sorted(set(y))))
