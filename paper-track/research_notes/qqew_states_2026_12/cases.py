"""The cases behind the two shift rules that looked good in shifts.py (D->E and E->D waiting for QQEW)."""
import contextlib, io
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import shifts as Z
X = Z.X; L = X.run(Z.LIVE['real'], 'real')[0]; dd = [str(d) for d in X.dates(Z.LIVE['real'], 'real')]
for a, b in ((3, 4), (4, 3)):
    w = Z.wait(Z.E0, a, b, 5); r = X.run(Z.make(('wait', a, b, 5), Z.E0)['real'], 'real')[0]; m = w != Z.q; st = [i for i in range(1, Z.T) if m[i] and not m[i - 1]]
    print(Z.N[a] + '->' + Z.N[b], 'cases', len(st), 'of', sum(1 for i in range(Z.i0 + 1, Z.T) if Z.q[i - 1] == a and Z.q[i] == b))
    for i in st:
        j = i
        while j < Z.T and m[j]: j += 1
        k = [n for n, d in enumerate(dd) if Z.ds[i] < d <= Z.ds[min(j + 1, Z.T - 1)]]; g = (np.prod(1 + r[k]) / np.prod(1 + L[k]) - 1) * 100 if k else float('nan')
        print('  ', Z.ds[i], f'{j - i}d held old state, QQQ meanwhile {(Z.P[j] / Z.P[i] - 1)*100:+.1f}%, strategy effect {g:+.1f}%', 'QQEW', Z.N[Z.E0[i]], '| QQQ then', Z.N[Z.q[min(j, Z.T - 1)]])
