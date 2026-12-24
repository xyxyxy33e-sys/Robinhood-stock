"""Owner 2026-12-24 "take out the one day passed rule": cap_combo.py without the waiting trigger: at least K of VIX up, VIXY cheaper, QQQ dip."""
import contextlib, io
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import cap_combo as C
X = C.X; W0 = dict(C.SETS); C.SETS.update({k: (10 ** 6,) + v[1:] for k, v in W0.items()})      # the wait never counts
ARMS = [None] + [(N, K, s) for N in (10, 8, 12, 5) for K in (1, 2, 3) for s in W0]
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(C.job, ARMS, chunksize=4))
    L = R[None]; sh = lambda r: X.st(r)['sh']
    for a in ARMS:
        o = R[a]; print(f"{str(a):18}{X.f(o['real'])} | " + ' '.join(f"{sh(o[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15', 'lag')) + f" | trades/yr {o['tr']:.1f}")
