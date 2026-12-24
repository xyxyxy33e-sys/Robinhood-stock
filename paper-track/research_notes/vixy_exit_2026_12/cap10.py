"""Owner 2026-12-24 "Try cap to 10 days with reentry": the full cap_reentry.py grid at 10 sessions, with 8 and 12 as neighbours."""
import contextlib, io
from concurrent.futures import ProcessPoolExecutor
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import cap_reentry as C
X, S, U = C.X, C.S, C.U
ARMS = [None] + [(N, h, b) for N in (10, 8, 12) for h in C.F for b in C.F[h]]
def job(a):
    a, o = C.job(a); b = X.book('real'); return a, o, b['W'][:, b['names'].index('vixy')] > 1e-9
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = {a: (o, h) for a, o, h in ex.map(job, ARMS, chunksize=4)}
    L, H = R[None]; sh = lambda r: X.st(r)['sh']; ds = np.array(X.book('real')['ds'])
    for a in ARMS:
        o, h = R[a]; print(f"{str(a):20}{X.f(o['real'])} | " + ' '.join(f"{sh(o[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15', 'lag')) + f" | trades/yr {o['tr']:.1f} | sessions out vs live {int((H & ~h & (ds >= '2015-11-02')).sum())}")
    print('better than live 15-26, by cap:', {N: f"{sum(sh(R[a][0]['real']) > sh(L['real']) for a in ARMS[1:] if a[0] == N)} of {sum(a[0] == N for a in ARMS[1:])}" for N in (8, 10, 12)})
