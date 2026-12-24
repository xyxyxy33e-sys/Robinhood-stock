"""VIX-floor exit in detail (owner 2026-12-24 "What about vix trigger exit like below 15")."""
import contextlib, io
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
X, S = U.X, U.S; sh = lambda r: X.st(r)['sh']
def book(a):
    S.vixm_series = U.mk('floor', a) if a else U.ORIG; b = X.book('real'); return b, X.run(b, 'real')[0], X.run(b, '15-20')[0], X.run(b, '21-26')[0], X.run(b, 'real', lag=1)[0]
L = book(None); ds = np.array(L[0]['ds']); vi = L[0]['names'].index('vixy'); w0 = L[0]['W'][:, vi] > 1e-9; rd = np.array(X.dates(L[0], 'real'))
print('live', X.f(L[1]))
for a in (17, 16.5, 16, 15.5, 15, 14.5, 14):
    b = book(a); w = b[0]['W'][:, vi] > 1e-9; print(f'== VIX <= {a}: {X.f(b[1])} | dSharpe 15-20 {sh(b[2]) - sh(L[2]):+.3f}, 21-26 {sh(b[3]) - sh(L[3]):+.3f}, one day late {sh(b[4]) - sh(L[4]):+.3f}')
    miss = w0 & ~w & (ds >= '2015-11-02'); i = 0; out = []
    while i < len(ds):
        if miss[i]:
            j = i
            while j + 1 < len(ds) and miss[j + 1]: j += 1
            z = ds[min(j + 1, len(ds) - 1)]; k = i
            while k and w0[k - 1]: k -= 1
            out.append((ds[k], ds[i], z, X.H.VIX[ds[i]], U.PX[ds[i]] / U.PX[ds[k]] - 1, U.PX[z] / U.PX[ds[i]] - 1)); i = j
        i += 1
    if a in (15, 16): 
        for o in out: print(f'   bought {o[0]}, floor hit {o[1]} (VIX {o[3]:.1f}, VIXY {o[4]*100:+.0f}% so far), live exit {o[2]}: VIXY {o[5]*100:+.1f}% after the floor')
    r = np.array([o[5] for o in out])
    if len(r): print(f'   triggers {len(r)}, staying in was better {np.sum(r > 0)}, mean after {r.mean()*100:+.1f}%, median {np.median(r)*100:+.1f}%')
