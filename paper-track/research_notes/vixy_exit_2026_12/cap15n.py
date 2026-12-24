"""Neighbours of the owner's pick (cap 15 sessions, buy back on any one quick signal), and what it would have changed."""
import contextlib, io
from concurrent.futures import ProcessPoolExecutor
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import cap3 as T
X, U = T.X, T.C.U; A = [None] + [(N, 1, 'fast') for N in (13, 14, 15, 16, 17, 18)]
def job(a):
    a, o = T.C.job(a); b = X.book('real'); return a, o, b['W'][:, b['names'].index('vixy')], [str(d) for d in b['ds']]
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = {a: (o, w, d) for a, o, w, d in ex.map(job, A)}
    L, W0, ds = R[None]; sh = lambda r: X.st(r)['sh']
    for a in A:
        o, w, _ = R[a]; print(f"{str(a):18}{X.f(o['real'])} | " + ' '.join(f"{sh(o[k]) - sh(L[k]):+.3f}" for k in ('15-20', '21-26', '11-15', 'lag')) + f" | trades/yr {o['tr']:.1f}")
    w = R[(15, 1, 'fast')][1]; out = [i for i in range(len(ds) - 1) if ds[i] >= '2015-11-02' and W0[i] > 1e-9 and w[i] <= 1e-9]
    print('sessions out of VIXY under the 15-session cap:', [(ds[i], f"next day {U.PX[ds[i+1]]/U.PX[ds[i]]*100-100:+.1f}%") for i in out]); print('bootstrap dSharpe 5%, 95%, share not better:', [round(float(z), 3) for z in X.boot(R[(15, 1, 'fast')][0]['real'], L['real'])])
