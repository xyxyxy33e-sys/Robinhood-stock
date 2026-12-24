"""Follow-up to run.py: take the calm exit, but buy back while the latch is still on once VIX is up `b` from its low since the exit.
Also: how live spells that ended by the 25% rule did, and how live spells ended by reason."""
import contextlib, io
from concurrent.futures import ProcessPoolExecutor
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
X, S = U.X, U.S
def mk(kind, a, b):
    def series(dates, vix, vix3m, qv):
        base = U.ORIG(dates, vix, vix3m, qv); out = {}; n = 0; p0 = None; off = False; lo = None
        for d in dates:
            if d not in base: continue
            o = dict(base[d]); v = o['vix']; p = U.PX.get(d)
            if not o['allowed']: n = 0; p0 = None; off = False; out[d] = o; continue
            if off:
                lo = min(lo, v)
                if v >= lo * (1 + b): off = False; n = 0; p0 = None
            if not off:
                if p0 is None: p0 = p
                g = p / p0 - 1 if p and p0 else 0.
                if n >= 1 and ((kind == 'stop' and g <= -a) or (kind == 'time' and n >= a) or (kind == 'lose' and n >= a and g < 0) or (kind == 'floor' and v <= a) or (kind == 'cont' and o['ratio'] <= a)): off, lo = True, v
                n += 1
            o['allowed'] = not off; out[d] = o
        return out
    return series
ARMS = [None] + [(k, a, b) for k, a in (('stop', .05), ('time', 5), ('lose', 5), ('floor', 15), ('cont', .86)) for b in (.05, .10, .15)]
def job(a):
    S.vixm_series = mk(*a) if a else U.ORIG; b = {t: X.book(t) for t in ('real', 'proxy')}; o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'], o['tr'] = X.run(b['real'], 'real', lag=1)[0], X.run(b['real'], 'real')[1]; return a, o
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(job, ARMS))
    L = R[None]; sh = lambda r: X.st(r)['sh']
    for a in ARMS:
        o = R[a]; print(f"{str(a):22}{X.f(o['real'])} | " + ' '.join(f"{sh(o[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15', 'lag')) + f" | trades/yr {o['tr']:.0f}")
    S.vixm_series = U.ORIG; b = X.book('real'); ds = np.array(b['ds']); h = b['W'][:, b['names'].index('vixy')] > 1e-9
    with contextlib.redirect_stdout(io.StringIO()): sg = X.HL.signals(False)[1]
    H = X.H; vd = {d: float(v) for d, v in zip(ds, sg['vol'][0])}; q = U.ORIG(list(ds), H.VIX, H.VIX3M, vd); T = {}
    i = 0
    while i < len(h):
        if h[i] and ds[i] >= '2015-11-02':
            j = i
            while j + 1 < len(h) and h[j + 1]: j += 1
            e = ds[min(j + 1, len(ds) - 1)]; x = q.get(e, {}); why = 'open' if j + 1 >= len(ds) else 'VIX > VIX3M' if not x.get('on') else '25% rule' if x.get('faded') else 'QQQ vol < 20%' if not x.get('stress') else 'D2'
            T.setdefault(why, []).append((ds[i], e, U.PX[e] / U.PX[ds[i]] - 1)); i = j
        i += 1
    for k, v in T.items():
        r = np.array([z[2] for z in v]); print(f"ended by {k:14} n {len(r):2}, won {np.mean(r > 0)*100:3.0f}%, mean {r.mean()*100:+5.1f}%, worst {r.min()*100:+.0f}%, best {r.max()*100:+.0f}%" + ('  ' + ', '.join(f'{z[0]}>{z[1]} {z[2]*100:+.0f}%' for z in v) if k == '25% rule' else ''))
