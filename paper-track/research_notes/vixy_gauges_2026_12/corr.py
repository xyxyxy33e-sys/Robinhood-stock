"""Owner 2026-12-24 "I feel vvix and skew should have some correlation": levels, daily and 20-day changes, by era, and joint highs vs later VIX jumps.
usage: corr.py <dir with VVIX.csv SKEW.csv>"""
import csv, sys, os
import numpy as np
D = sys.argv[1]; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../data')
def iso(d):
    if '/' in d: m, a, y = d.split('/'); return f'{y}-{int(m):02d}-{int(a):02d}'
    return d
def rd(p):
    o = {}
    for r in list(csv.reader(open(p)))[1:]:
        try: o[iso(r[0])] = float(r[-1])
        except (ValueError, IndexError): pass
    return o
V, K, X = rd(f'{D}/VVIX.csv'), rd(f'{D}/SKEW.csv'), rd(f'{R}/vixcls_full.csv')
ds = sorted(set(V) & set(K) & set(X)); v, k, x = (np.array([m[d] for d in ds]) for m in (V, K, X)); yr = np.array([int(d[:4]) for d in ds])
rk = lambda a: np.argsort(np.argsort(a)); c = lambda a, b: np.corrcoef(a, b)[0, 1]
print(ds[0], ds[-1], len(ds))
for lab, a, b in (('VVIX-SKEW', v, k), ('VVIX-VIX', v, x), ('SKEW-VIX', k, x)):
    print(f'{lab:10} level {c(a, b):+.2f} (rank {c(rk(a), rk(b)):+.2f}) | daily change {c(np.diff(a), np.diff(b)):+.2f} | 20-day change {c(a[20:] - a[:-20], b[20:] - b[:-20]):+.2f}')
for lo, hi in ((2006, 2010), (2011, 2014), (2015, 2020), (2021, 2026)):
    m = (yr >= lo) & (yr <= hi); print(f'VVIX-SKEW {lo}-{hi}: level {c(v[m], k[m]):+.2f}, daily change {c(np.diff(v[m]), np.diff(k[m])):+.2f}')
A = np.c_[np.ones(len(x)), x]; res = lambda y: y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
print(f'VVIX-SKEW level with VIX held constant: {c(res(v), res(k)):+.2f}')
n = 252; pv, pk = (np.array([np.nan if i < n else np.mean(a[i - n:i] < a[i]) for i in range(len(a))]) for a in (v, k))
h = 21; f = np.array([x[i + 1:i + 1 + h].max() / x[i] - 1 if i + h < len(x) else np.nan for i in range(len(x))])
print('VIX up 30%+ at some close within 21 sessions, when VIX <= 18.5 (percentiles vs past year):')
b = (x <= 18.5) & ~np.isnan(f) & ~np.isnan(pv)
for lab, m in (('all', b), ('SKEW high, VVIX high', b & (pk >= .67) & (pv >= .67)), ('SKEW high, VVIX low (now)', b & (pk >= .67) & (pv <= .33)), ('SKEW low, VVIX high', b & (pk <= .33) & (pv >= .67)), ('SKEW low, VVIX low', b & (pk <= .33) & (pv <= .33))):
    print(f'  {lab:26} n {m.sum():4}: {np.mean(f[m] >= .3)*100:3.0f}%   ' + ' '.join(f'{lo}-{hi}: {np.mean(f[m & (yr >= lo) & (yr <= hi)] >= .3)*100:.0f}%' for lo, hi in ((2007, 2014), (2015, 2020), (2021, 2026)) if (m & (yr >= lo) & (yr <= hi)).any()))
print('latest', ds[-1], 'VVIX', v[-1], f'{pv[-1]*100:.0f}th', 'SKEW', k[-1], f'{pk[-1]*100:.0f}th', 'VIX', x[-1])
