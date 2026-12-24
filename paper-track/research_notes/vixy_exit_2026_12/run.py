import contextlib, io, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'review_opus_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import lib as X
S, HL = X.S, X.HL; ORIG = S.vixm_series; PX = X.VIXY
Q = X.rd(os.path.join(X.DATA, 'qqq_long_history.csv'), k='d', v='c'); QD = sorted(Q); QA = np.array([Q[d] for d in QD]); LR = np.r_[0, np.diff(np.log(QA))]
S50 = {d: QA[i - 49:i + 1].mean() for i, d in enumerate(QD) if i >= 49}; V10 = {d: LR[i - 9:i + 1].std(ddof=1) * 252 ** .5 for i, d in enumerate(QD) if i >= 10}
def mk(kind, a):
    def series(dates, vix, vix3m, qv):
        """state.vixm_series plus one exit rule; identical to it when kind is None (checked below)."""
        on = killed = False; hi = None; out = {}; n = 0; p0 = ph = None
        for d in dates:
            v, v3 = vix.get(d), vix3m.get(d)
            if v is None or v3 is None or v3 <= 0: continue
            r = v / v3
            if not on and v <= S.VIXM_ENTRY_VIX and r <= S.VIXM_EXIT_RATIO: on, killed, hi, n, p0, ph = True, False, None, 0, None, None
            elif on and r > S.VIXM_EXIT_RATIO: on = False
            rv = qv.get(d); st = rv is not None and rv >= S.VIXM_MIN_VOL
            if not st: killed, hi, n, p0, ph = False, None, 0, None, None
            al = on and not killed and st
            if al:
                hi = v if hi is None else max(hi, v); p = PX.get(d)
                if p0 is None: p0 = ph = p
                if p and ph: ph = max(ph, p)
                g = p / p0 - 1 if p and p0 else 0.
                x = v <= hi * (1 - (a if kind == 'fade' else S.VIXM_FADE))
                if n >= 1 and kind:
                    x = x or (kind == 'stop' and g <= -a) or (kind == 'trail' and p and p <= ph * (1 - a)) or (kind == 'time' and n >= a) or \
                        (kind == 'lose' and n >= a and g < 0) or (kind == 'floor' and v <= a) or (kind == 'cont' and r <= a) or \
                        (kind == 'q50' and Q.get(d, 0) > S50.get(d, 9e9) * (1 + a)) or (kind == 'v10' and V10.get(d, 1) < a)
                if x: killed, al = True, False
                n += 1
            out[d] = dict(on=on, stress=st, allowed=al, faded=killed, vix=v, vix3m=v3, ratio=r, vol=rv, vix_high=hi)
        return out
    return series
X.WIN = {'real': ('real', '2015-11-02', X.D1), '15-20': ('real', '2015-11-02', '2020-12-31'), '21-26': ('real', '2020-12-31', X.D1), '11-15': ('proxy', '2011-01-05', '2015-10-30')}
ARMS = [(None, 0)] + [('stop', x) for x in (.03, .05, .075, .10, .15)] + [('trail', x) for x in (.05, .10, .15, .20)] + [('time', x) for x in (3, 5, 10, 15, 20, 30)] + \
       [('lose', x) for x in (3, 5, 10, 15, 20)] + [('floor', x) for x in (16, 15, 14, 13)] + [('cont', x) for x in (.92, .90, .88, .86, .84, .80)] + \
       [('q50', x) for x in (0., .01, .02)] + [('v10', x) for x in (.15, .175, .20, .225)] + [('fade', x) for x in (.10, .15, .20, .30)]
def job(a):
    S.vixm_series = mk(*a); b = {t: X.book(t) for t in ('real', 'proxy')}; o = {w: X.run(b[X.WIN[w][0]], w)[0] for w in X.WIN}; o['lag'] = X.run(b['real'], 'real', lag=1)[0]
    i = b['real']['names'].index('vixy'); return a, o, b['real']['W'][:, i]
if __name__ == '__main__':
    b = X.book('real'); S.vixm_series = mk(None, 0); c = X.book('real'); assert np.array_equal(b['W'], c['W']); S.vixm_series = ORIG
    ds = np.array(b['ds']); rd = np.array(X.dates(b, 'real'))
    with ProcessPoolExecutor(4) as ex: R = {a: (o, w) for a, o, w in ex.map(job, ARMS)}
    L, W0 = R[(None, 0)]; st = X.st
    # live spells, by date held overnight
    h = W0 > 1e-9; sp = []; i = 0
    while i < len(h):
        if h[i] and ds[i] >= '2015-11-02':
            j = i
            while j + 1 < len(h) and h[j + 1]: j += 1
            sp.append((ds[i], ds[min(j + 1, len(ds) - 1)])); i = j
        i += 1
    ret = [PX[z] / PX[a] - 1 for a, z in sp]; k = [np.sum((ds > a) & (ds <= z)) for a, z in sp]
    print(f'live VIXY spells 2015-26: {len(sp)}, won {np.mean(np.array(ret) > 0)*100:.0f}%, median {np.median(ret)*100:+.1f}%, mean {np.mean(ret)*100:+.1f}%, median length {np.median(k):.0f}d; '
          f'best {max(ret)*100:+.0f}%, worst {min(ret)*100:+.0f}%')
    ex2 = {sp[int(np.argmax(ret))], sp[int(np.argmin(ret))]}; keep = ~np.any([(rd > a) & (rd <= z) for a, z in ex2], 0)
    print(f"{'arm':12}{'real 15-26':>19} | dSharpe 15-20  21-26  11-15 | lag1 | ex best+worst | days on"); D = {}
    for a in ARMS:
        o, w = R[a]; d = {x: st(o[x])['sh'] - st(L[x])['sh'] for x in X.WIN}; d['lag'] = st(o['lag'])['sh'] - st(L['lag'])['sh']; d['ex'] = st(o['real'][keep])['sh'] - st(L['real'][keep])['sh']
        d['dd'] = min(st(o[x])['m'] - st(L[x])['m'] for x in X.WIN); D[a] = d
        print(f"{str(a[0]) + ' ' + str(a[1]):12}{X.f(o['real']):>19} | {d['15-20']:+.3f} {d['21-26']:+.3f} {d['11-15']:+.3f} | {d['lag']:+.3f} | {d['ex']:+.3f} | {np.mean(w[(ds >= '2015-11-02')] > 1e-9)*100:4.1f}%")
    print('\npass bar:')
    for a in ARMS[1:]:
        f = [x for x in ARMS if x[0] == a[0]]; i = f.index(a); nb = f[max(0, i - 1):i] + f[i + 1:i + 2]; d = D[a]
        if min(d['15-20'], d['21-26'], d['11-15']) >= .01 and d['dd'] >= -.003 and d['lag'] > 0 and d['ex'] > 0 and all(D[x]['real'] > 0 for x in nb): print('  PASS', a)
    print('  (end)')
    # what calm spells did next: by day held and whether losing
    print('\nVIXY after N days held in a live spell, by whether it was down: forward return to the live exit')
    for n in (3, 4, 5, 10, 15):
        for lab, c_ in (('down', lambda g: g < 0), ('up', lambda g: g >= 0)):
            f = []
            for (a, z), kk in zip(sp, k):
                if kk <= n: continue
                ii = np.where(ds == a)[0][0]; g = PX[ds[ii + n]] / PX[a] - 1
                if c_(g): f.append(PX[z] / PX[ds[ii + n]] - 1)
            if f: print(f'  day {n:2} {lab:4}: n {len(f):2}, mean {np.mean(f)*100:+5.1f}%, median {np.median(f)*100:+5.1f}%, up {np.mean(np.array(f) > 0)*100:.0f}%, without the best {np.mean(sorted(f)[:-1])*100 if len(f) > 1 else 0:+5.1f}%')
