"""Owner 2026-12-24 "What about 15 day": cap at 15 sessions (20 as neighbour), single re-entry triggers and the three combined."""
import contextlib, io
from concurrent.futures import ProcessPoolExecutor
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import cap_reentry as C, cap3 as T
X, U = C.X, C.U
A1 = [(N, h, b) for N in (15, 20) for h in C.F for b in C.F[h]] + [(15, 'cheap', 9.), (20, 'cheap', 9.)]      # 9. = never buys back
A2 = [(N, K, s) for N in (15, 20) for K in (1, 2, 3) for s in T.W0]
def job(a): return C.job(a) if a is None or isinstance(a[1], str) else T.C.job(a)
if __name__ == '__main__':
    A = [None] + A1 + A2
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(job, A, chunksize=4))
    L = R[None]; sh = lambda r: X.st(r)['sh']
    for a in A:
        o = R[a]; print(f"{str(a):20}{X.f(o['real'])} | " + ' '.join(f"{sh(o[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15', 'lag')) + f" | trades/yr {o['tr']:.1f}")
    print('better than live:', {N: f"{sum(sh(R[a]['real']) > sh(L['real']) for a in A[1:] if a[0] == N)} of {sum(a[0] == N for a in A[1:])}" for N in (15, 20)})
    U.S.vixm_series = U.ORIG; b = X.book('real'); ds = [str(d) for d in b['ds']]; h = b['W'][:, b['names'].index('vixy')] > 1e-9; i = 0
    while i < len(ds):
        if h[i] and ds[i] >= '2015-11-02':
            j = i
            while j + 1 < len(ds) and h[j + 1]: j += 1
            e = min(j + 1, len(ds) - 1)
            if e - i > 15: print('longer than 15:', ds[i], ds[e], e - i, f"day 15 {U.PX[ds[i+15]]/U.PX[ds[i]]*100-100:+.1f}%, rest {U.PX[ds[e]]/U.PX[ds[i+15]]*100-100:+.1f}%")
            i = j
        i += 1
