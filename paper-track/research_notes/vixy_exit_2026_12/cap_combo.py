"""Owner 2026-12-24 "What about all 4 rules": sell VIXY after N sessions, buy back when at least K of the four cap_reentry.py triggers hold (wait, VIX up, VIXY cheaper, QQQ dip)."""
import contextlib, io
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
X, S = U.X, U.S
SETS = {'fast': (1, .03, .03, .01), 'mid': (3, .05, .05, .02), 'slow': (5, .10, .10, .03)}
def mk(N, K, s):
    w, up, ch, dp = SETS[s]
    def series(dates, vix, vix3m, qv):
        base = U.ORIG(dates, vix, vix3m, qv); out = {}; n = k = 0; off = False; lo = ps = qh = None
        for d in dates:
            if d not in base: continue
            o = dict(base[d]); v, p, q = o['vix'], U.PX.get(d), U.Q.get(d)
            if not o['allowed']: n = 0; off = False; out[d] = o; continue
            if off:
                k += 1; lo = min(lo, v); qh = max(qh, q or qh)
                if (k >= w) + (v >= lo * (1 + up)) + bool(p and ps and p <= ps * (1 - ch)) + bool(q and q <= qh * (1 - dp)) >= K: off = False; n = 0
            if not off:
                if n >= N: off, k, lo, ps, qh = True, 0, v, p, q or 0
                n += 1
            o['allowed'] = not off; out[d] = o
        return out
    return series
ARMS = [None] + [(N, K, s) for N in (5, 10) for K in (1, 2, 3, 4) for s in SETS]
def job(a):
    S.vixm_series = mk(*a) if a else U.ORIG; b = {t: X.book(t) for t in ('real', 'proxy')}; o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'], o['tr'] = X.run(b['real'], 'real', lag=1)[0], X.run(b['real'], 'real')[1]; return a, o
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(job, ARMS, chunksize=3))
    L = R[None]; sh = lambda r: X.st(r)['sh']
    for a in ARMS:
        o = R[a]; print(f"{str(a):18}{X.f(o['real'])} | " + ' '.join(f"{sh(o[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15', 'lag')) + f" | trades/yr {o['tr']:.0f}")
