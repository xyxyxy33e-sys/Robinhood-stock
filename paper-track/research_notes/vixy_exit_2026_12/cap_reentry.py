"""Owner 2026-12-24 "after 5 days exit, allow reentry": sell VIXY after N sessions, buy back while the latch is still on when
wait: k sessions have passed | up: VIX +b from its low since the sale | cheap: VIXY b below the sale price | dip: QQQ b below its high since the sale. A re-entry restarts the N-session clock."""
import contextlib, io
from concurrent.futures import ProcessPoolExecutor
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
X, S = U.X, U.S
def mk(N, how, b):
    def series(dates, vix, vix3m, qv):
        base = U.ORIG(dates, vix, vix3m, qv); out = {}; n = k = 0; off = False; lo = ps = qh = None
        for d in dates:
            if d not in base: continue
            o = dict(base[d]); v, p, q = o['vix'], U.PX.get(d), U.Q.get(d)
            if not o['allowed']: n = 0; off = False; out[d] = o; continue
            if off:
                k += 1; lo = min(lo, v); qh = max(qh, q or qh)
                if (how == 'wait' and k >= b) or (how == 'up' and v >= lo * (1 + b)) or (how == 'cheap' and p and ps and p <= ps * (1 - b)) or (how == 'dip' and q and q <= qh * (1 - b)): off = False; n = 0
            if not off:
                if n >= N: off, k, lo, ps, qh = True, 0, v, p, q or 0
                n += 1
            o['allowed'] = not off; out[d] = o
        return out
    return series
F = {'wait': (1, 2, 3, 5, 10), 'up': (.03, .05, .10, .15), 'cheap': (.03, .05, .10), 'dip': (.01, .02, .03)}
ARMS = [None] + [(5, h, b) for h in F for b in F[h]] + [(N, h, b) for N in (3, 10) for h, b in (('wait', 3), ('up', .05), ('cheap', .05), ('dip', .02))]
def job(a):
    S.vixm_series = mk(*a) if a else U.ORIG; b = {t: X.book(t) for t in ('real', 'proxy')}; o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'], o['tr'] = X.run(b['real'], 'real', lag=1)[0], X.run(b['real'], 'real')[1]; return a, o
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(job, ARMS, chunksize=3))
    L = R[None]; sh = lambda r: X.st(r)['sh']
    for a in ARMS:
        o = R[a]; print(f"{str(a):20}{X.f(o['real'])} | " + ' '.join(f"{sh(o[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15', 'lag')) + f" | trades/yr {o['tr']:.0f}")
