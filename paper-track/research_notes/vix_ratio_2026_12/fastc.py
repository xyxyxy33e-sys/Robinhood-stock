"""Owner 2026-12-24 "fast c is implying fast bounce back which will lead to a lower vix": VIX / VIXY / S&P after fast-C starts (macro F lifted to C by the 20/100 read), and the sleeve without VIXY in fast C."""
import contextlib, io, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'vixy_exit_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
X, P = U.X, U.PX; V, SP = X.H.VIX, X.SPYTR; sh = lambda r: X.st(r)['sh']; sg = X.HL.signals(False); B = {t: X.book(t) for t in ('real', 'proxy')}
def fc(t): return (np.array(sg[1 if t == 'real' else 0]['macro'][0]) == 5) & (np.array(B[t]['eff']) == 2)
b = B['proxy']; ds = [str(d) for d in b['ds']]; m = fc('proxy'); n = len(ds); ok = lambda d: d in V and d in SP
st = [i for i in range(1, n) if m[i] and not m[i - 1]]; print('panel', ds[0], ds[-1], '| fast-C days', m.sum(), 'starts', len(st))
def tab(lab, I):
    for h in (5, 10, 21):
        J = [i for i in I if i + h < n and ok(ds[i]) and ok(ds[i + h])]; v = np.array([V[ds[i + h]] / V[ds[i]] - 1 for i in J]); pk = np.array([max(V[ds[k]] for k in range(i + 1, i + h + 1) if ds[k] in V) / V[ds[i]] - 1 for i in J]); s = np.array([SP[ds[i + h]] / SP[ds[i]] - 1 for i in J])
        y = np.array([P[ds[i + h]] / P[ds[i]] - 1 for i in J if ds[i] in P and ds[i + h] in P])
        print(f'{lab:32} {h:2}d n {len(J):4}: VIX lower {np.mean(v < 0)*100:3.0f}%, median {np.median(v)*100:+5.1f}%, 25%+ spike on the way {np.mean(pk >= .25)*100:3.0f}% | S&P mean {s.mean()*100:+.1f}% up {np.mean(s > 0)*100:.0f}% worst {s.min()*100:+.0f}% | VIXY n {len(y):4} ' + (f'up {np.mean(y > 0)*100:3.0f}%, median {np.median(y)*100:+.1f}%, mean {y.mean()*100:+.1f}%' if len(y) else ''))
tab('fast C starts', st); tab('fast C starts, VIX <= 18.5', [i for i in st if V.get(ds[i], 99) <= 18.5])
one = lambda I: [i for k, i in enumerate(I) if True]
tab('every fast-C day', [i for i in range(n) if m[i]]); tab('every fast-C day, VIX <= 18.5', [i for i in range(n) if m[i] and V.get(ds[i], 99) <= 18.5]); tab('all days', list(range(n))); tab('all days, VIX <= 18.5', [i for i in range(n) if V.get(ds[i], 99) <= 18.5])
end = [next((k for k in range(i, n) if not m[k]), None) for i in st]; print('what followed fast C:', {q: sum(1 for e in end if e is not None and 'ABCDEF'[b['eff'][e]] == q) for q in 'ABCDEF'}, '| median length', np.median([e - i for i, e in zip(st, end) if e]))
print('starts since 2015 (date, VIX):', ' '.join(f'{ds[i]}({V[ds[i]]:.0f})' for i in st if ds[i] >= '2015-11'))
L = {w: X.run(B[X.WIN[w][0]], w)[0] for w in X.WIN}; lag = X.run(B['real'], 'real', lag=1)[0]
c = {}
for t, q in B.items():
    W = q['W'].copy(); vi, ci = q['names'].index('vixy'), q['names'].index('cash'); off = fc(t) & (W[:, vi] > 1e-9); W[off, ci] += W[off, vi]; W[off, vi] = 0; c[t] = dict(q, W=W, key=q['key'] + off.astype(np.int64) * 7 * 10 ** 11); print(t, 'days VIXY held in fast C', off.sum(), [str(x) for x in np.array(q['ds'])[off]][:40])
r = {w: X.run(c[X.WIN[w][0]], w)[0] for w in X.WIN}; print('live', X.f(L['real']), '| no VIXY in fast C', X.f(r['real']), ' '.join(f"{w} {sh(r[w]) - sh(L[w]):+.3f}" for w in ('15-20', '21-26', '11-15')), f"lag1 {sh(X.run(c['real'], 'real', lag=1)[0]) - sh(lag):+.3f}")
