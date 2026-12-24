"""usage: facts9d.py <dir with VIX9D.csv>. VIX9D/VIX: what followed by level, and does it cross 1.0 before VIX/VIX3M does?"""
import csv, os, sys, contextlib, io
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import facts as F
N = {}
for r in list(csv.reader(open(os.path.join(sys.argv[1], 'VIX9D.csv'))))[1:]:
    m, d, y = r[0].split('/'); N[f'{y}-{int(m):02d}-{int(d):02d}'] = float(r[-1])
ds = [d for d in F.ds if d in N]; n = len(ds); A = np.array([N[d] / F.V[d] for d in ds]); B = np.array([F.V[d] / F.T[d] for d in ds])
def fw(P, h): return np.array([P[ds[i + h]] / P[ds[i]] - 1 if i + h < n and ds[i] in P and ds[i + h] in P else np.nan for i in range(n)])
s, y = fw(F.SP, 21), fw(F.PX, 10); hit = lambda h: np.array([float((B[i + 1:i + 1 + h] > 1).any()) if i + h < n else np.nan for i in range(n)]); h5, h21 = hit(5), hit(21); q = lambda a, m: a[m & ~np.isnan(a)]
def row(l, m): a, b = q(s, m), q(y, m); print(f'{l:34} n {m.sum():4} | S&P 21d mean {a.mean()*100:+.1f}% | VIXY 10d median {np.median(b)*100:+.1f}%, mean {b.mean()*100:+.1f}%, 20%+ {np.mean(b >= .2)*100:.0f}% | VIX>VIX3M within 5d {q(h5, m).mean()*100:.0f}%, 21d {q(h21, m).mean()*100:.0f}%')
print(ds[0], ds[-1], n, 'corr of the two ratios', round(np.corrcoef(A, B)[0, 1], 2), 'median 9D/VIX', round(np.median(A), 3))
for lo, hi in ((0, .8), (.8, .85), (.85, .9), (.9, .95), (.95, 1), (1, 1.1), (1.1, 9)): row(f'{lo:.2f}-{hi:.2f}', (A > lo) & (A <= hi))
c = B <= 1; row('all', A > 0); print('while VIX is still <= VIX3M:'); row('  9D/VIX <= 1', c & (A <= 1)); row('  9D/VIX > 1', c & (A > 1))
print('same VIX/VIX3M band, does 9D add anything?')
for lo, hi in ((.8, .85), (.85, .9), (.9, .95), (.95, 1)):
    m = (B > lo) & (B <= hi); row(f'  VIX/3M {lo:.2f}-{hi:.2f}, 9D/VIX <= 1', m & (A <= 1)); row(f'  VIX/3M {lo:.2f}-{hi:.2f}, 9D/VIX > 1', m & (A > 1))
x = [i for i in range(6, n) if B[i] > 1 and (B[i - 5:i] <= 1).all()]; print('fresh crossings of VIX above VIX3M (none in the 5 sessions before):', len(x))
print('  9D already above VIX the day before:', sum(A[i - 1] > 1 for i in x), '| first above 1 the same day:', sum(A[i] > 1 and A[i - 1] <= 1 for i in x), '| not above even then:', sum(A[i] <= 1 and A[i - 1] <= 1 for i in x))
z = [i for i in range(6, n - 5) if A[i] > 1 and (A[i - 5:i] <= 1).all() and B[i] <= 1]; print('fresh 9D/VIX crossings while VIX <= VIX3M:', len(z), '| VIX above VIX3M within 5 sessions:', round(np.mean([(B[i + 1:i + 6] > 1).any() for i in z]), 2))
