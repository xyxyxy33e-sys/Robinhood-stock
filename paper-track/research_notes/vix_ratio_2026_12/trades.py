"""Owner 2026-12-24 "go through all backtest trade, separate + and - return": every VIXY spell of the live rules (2015-11 on real, 2011-15 on the proxy panel), entry conditions, exit reason, wins vs losses."""
import contextlib, io, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'vixy_exit_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
    import vol_curve as V
X, P, S = U.X, U.PX, U.S; A, B = V.history('VIX')[0], V.history('VIX3M')[0]
Q = U.Q; qd = U.QD; lr = U.LR; v30 = {d: lr[i - 29:i + 1].std(ddof=1) * 252 ** .5 for i, d in enumerate(qd) if i >= 30}; ix = {d: i for i, d in enumerate(qd)}
T = []
for tr, d0, d1 in (('proxy', '2011-01-05', '2015-11-01'), ('real', '2015-11-02', '2099')):
    cap = {}; o0 = S.vixm_series
    def spy(*a):
        x = o0(*a); cap.update(x); return x
    S.vixm_series = spy; b = X.book(tr); S.vixm_series = o0; ds = [str(d) for d in b['ds']]; w = b['W'][:, b['names'].index('vixy')]; i = 0
    while i < len(ds):
        if w[i] > 1e-9 and d0 <= ds[i] <= d1:
            j = i
            while j + 1 < len(ds) and w[j + 1] > 1e-9: j += 1
            e = min(j + 1, len(ds) - 1); a, z = ds[i], ds[e]; op = j + 1 >= len(ds); hi = max(A[d] for d in ds[i:e + 1])
            path = [P[d] / P[a] - 1 for d in ds[i:e + 1] if d in P]
            c = cap.get(z, {}); why = 'open' if op else 'VIX > VIX3M' if c and not c['on'] else 'QQQ vol < 20%' if c and not c['stress'] else 'VIX -25%' if c and c['faded'] else 'state D' if c.get('allowed') else '?'   # the latch's own flags
            r1 = [P[ds[k + 1]] / P[ds[k]] - 1 for k in range(i, e)]; nv = sum(w[k] * (P[ds[k + 1]] / P[ds[k]] - 1) for k in range(i, e))
            T.append(dict(tr=tr, a=a, z=z, n=e - i, r=P[z] / P[a] - 1, vix=A[a], ratio=A[a] / B[a], vol=v30[a], st='ABCDEF'[b['eff'][i]], why=why, w=w[i], worst=min(path), best=max(path), q=Q[a] / Q[qd[ix[a] - 20]] - 1, nav=nv, late=A[a] > S.VIXM_ENTRY_VIX)); i = e
        i += 1
def show(t): print(f"{t['a']} {t['z']} {t['n']:3}d {t['r']*100:+6.1f}% nav {t['nav']*100:+5.1f} | VIX {t['vix']:.1f} ratio {t['ratio']:.2f} vol {t['vol']*100:.0f}% st {t['st']} w {t['w']*100:.0f}% QQQ20d {t['q']*100:+.0f}% | worst {t['worst']*100:+.0f}% best {t['best']*100:+.0f}% | {t['why']}")
for tr in ('real', 'proxy'):
    C = [t for t in T if t['tr'] == tr and t['why'] != 'open']; W, L = [t for t in C if t['r'] > 0], [t for t in C if t['r'] <= 0]
    for lab, G in (('WINS', W), ('LOSSES', L)):
        print(f'\n{tr} {lab} {len(G)}'); [show(t) for t in sorted(G, key=lambda t: -t['r'])]
        if G: m = lambda k: np.median([t[k] for t in G]); print(f"  mean {np.mean([t['r'] for t in G])*100:+.1f}% median {m('r')*100:+.1f}% | sum nav {sum(t['nav'] for t in G)*100:+.1f} | median days {m('n'):.0f} VIX {m('vix'):.1f} ratio {m('ratio'):.2f} vol {m('vol')*100:.0f}% QQQ20d {m('q')*100:+.1f}% | late {sum(t['late'] for t in G)}")
C = [t for t in T if t['tr'] == 'real' and t['why'] != 'open']
print('\nopen:'); [show(t) for t in T if t['why'] == 'open']
print('\nby entry condition, real 2015-26: n, won, mean, median, sum of NAV points')
def cut(lab, f):
    for nm, G in ((lab, [t for t in C if f(t)]), ('   not', [t for t in C if not f(t)])):
        if G: r = np.array([t['r'] for t in G]); print(f"  {nm:26} {len(r):3} {np.mean(r > 0)*100:4.0f}% {r.mean()*100:+6.1f}% {np.median(r)*100:+6.1f}% {sum(t['nav'] for t in G)*100:+6.1f}")
med = {k: np.median([t[k] for t in C]) for k in ('vix', 'ratio', 'vol', 'q')}
for k in med: cut(f'{k} <= median {med[k]:.3g}', lambda t: t[k] <= med[k])
cut('bought with VIX > 18.5', lambda t: t['late']); cut('ratio <= 0.86', lambda t: t['ratio'] <= .86); cut('vol >= 30%', lambda t: t['vol'] >= .3)
for s in 'ABCDEF': cut(f'state {s}', lambda t: t['st'] == s)
for y in sorted({t['a'][:4] for t in C}): G = [t for t in C if t['a'][:4] == y]; print(y, len(G), 'won', sum(t['r'] > 0 for t in G), f"nav {sum(t['nav'] for t in G)*100:+.1f}")
