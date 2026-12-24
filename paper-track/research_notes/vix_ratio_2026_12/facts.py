import contextlib, csv, io, json, os, sys, datetime as dt
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'vixy_exit_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
D = os.path.join(HERE, '../../../data')
def rd(f): return {r[0]: float(r[1]) for r in list(csv.reader(open(os.path.join(D, f))))[1:] if r[1] not in ('', '.')}
V, T = rd('vixcls_full.csv'), rd('vxvcls.csv'); SP, PX = U.X.SPYTR, U.PX
ds = sorted(d for d in V if d in T and d in SP and d >= '2008-01-01'); R = np.array([V[d] / T[d] for d in ds]); n = len(ds)
def fwd(P, h): return np.array([P[ds[i + h]] / P[ds[i]] - 1 if i + h < n and ds[i] in P and ds[i + h] in P else np.nan for i in range(n)])
def hit(h): return np.array([float((R[i + 1:i + 1 + h] > 1).any()) if i + h < n else np.nan for i in range(n)])
s21, y10, y21, h21, h63 = fwd(SP, 21), fwd(PX, 10), fwd(PX, 21), hit(21), hit(63); q = lambda a, m: a[m & ~np.isnan(a)]
def row(l, m):
    a, b, c = q(s21, m), q(y10, m), q(y21, m)
    print(f'{l:14} n {m.sum():4} | S&P 21d mean {a.mean()*100:+.1f}%, up {np.mean(a > 0)*100:.0f}%, worst {a.min()*100:+.0f}% | VIXY 10d median {np.median(b)*100:+.1f}%, mean {b.mean()*100:+.1f}%; 21d median {np.median(c)*100:+.1f}%, mean {c.mean()*100:+.1f}%, 20%+ {np.mean(c >= .2)*100:.0f}% | above 1.0 within 21d {q(h21, m).mean()*100:.0f}%, 63d {q(h63, m).mean()*100:.0f}%')
print(ds[0], ds[-1], n)
for lo, hi in ((0, .8), (.8, .85), (.85, .9), (.9, .95), (.95, 1), (1, 1.05), (1.05, 9)): row(f'{lo:.2f}-{hi:.2f}', (R > lo) & (R <= hi))
row('all', R > 0)
print('days at 0.80 or lower by year:', {y: int(sum(1 for d, r in zip(ds, R) if d[:4] == y and r <= .8)) for y in sorted({d[:4] for d in ds})})
f = np.zeros(n, bool); last = -99
for i in range(n):
    if R[i] <= .8:
        if i - last > 21: f[i] = True
        last = i
row('first <=0.80', f)
# fresh from stress, as now: first dip to 0.80 or lower within 21 sessions of a close above 1.0
g = np.array([R[i] <= .8 and (R[max(0, i - 21):i] > 1).any() and not (R[max(0, i - 5):i] <= .8).any() for i in range(n)]); row('fresh calm', g); print('  dates', [ds[i] for i in np.where(g)[0]])
w = np.array([next((k for k in range(1, 400) if i + k < n and R[i + k] > 1), -1) for i in np.where(f)[0]]); w = w[w > 0]; print('sessions from first <=0.80 to first close above 1.0: median', np.median(w), 'fastest', w.min(), 'quartiles', np.percentile(w, (25, 75)))
c = (R[1:] > 1) & (R[:-1] <= 1); print('crossings above 1.0:', c.sum(), '| ratio the day before: median', round(np.median(R[:-1][c]), 3), '| share from below 0.90', round(np.mean(R[:-1][c] < .9), 2)); k = np.where(c)[0] + 1
m = np.zeros(n, bool); m[k] = True; row('cross above 1', m); m2 = np.zeros(n, bool); m2[np.where((R[1:] <= 1) & (R[:-1] > 1))[0] + 1] = True; row('back below 1', m2)
