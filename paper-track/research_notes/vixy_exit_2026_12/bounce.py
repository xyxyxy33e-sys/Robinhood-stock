"""How often does VIX bounce after dipping to 15 or below (owner 2026-12-24)? data/vixcls_full.csv closes; vxvcls.csv for VIX3M; VIXY from lib."""
import contextlib, csv, io, os
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import run as U
D = U.X.DATA
rd = lambda f: {r[0]: float(r[1]) for r in list(csv.reader(open(os.path.join(D, f))))[1:] if r[1] not in ('', '.')}
V, V3 = rd('vixcls_full.csv'), rd('vxvcls.csv'); ds = sorted(V); v = np.array([V[d] for d in ds]); n = len(v)
hv = {d: U.LR[i - 29:i + 1].std(ddof=1) * 252 ** .5 for i, d in enumerate(U.QD) if i >= 30}
print('data', ds[0], ds[-1], f'; VIX closes at or below 15: {np.mean(v <= 15)*100:.0f}% of days')
allb = [i for i in range(1, n) if v[i] <= 15]
first = []; armed = False                        # first close <= 15 after VIX was above 18.5
for i in range(n):
    if v[i] > 18.5: armed = True
    elif armed and v[i] <= 15: first.append(i); armed = False
quick = [i for i in first if v[max(0, i - 10):i].max() > 18.5]
stress = [i for i in first if hv.get(ds[i], 0) >= .20]
sets = {'every day at or below 15': allb, 'first dip to 15 from above 18.5': first, '...falling there within 10 sessions': quick, '...with QQQ 30-day vol at 20%+ (as now)': stress}
for k, I in sets.items():
    print(f'\n{k}: {len(I)}')
    for H in (5, 10, 20, 40, 60):
        J = [i for i in I if i + H < n]; m = np.array([v[i + 1:i + H + 1].max() for i in J]); s = np.array([v[i] for i in J]); e = np.array([v[i + H] for i in J])
        x3 = [any(V3.get(ds[j]) and v[j] > V3[ds[j]] for j in range(i + 1, i + H + 1)) for i in J if ds[i] >= min(V3)]
        print(f'  within {H:2} sessions (n {len(J):4}): touches 16.5+ {np.mean(m >= 16.5)*100:3.0f}%, 18.5+ {np.mean(m >= 18.5)*100:3.0f}%, 20+ {np.mean(m >= 20)*100:3.0f}%, 25+ {np.mean(m >= 25)*100:3.0f}%; '
              f'falls to 13 or less {np.mean([v[i+1:i+H+1].min() <= 13 for i in J])*100:3.0f}%; closes above VIX3M {np.mean(x3)*100:3.0f}% (n {len(x3)}); higher at the end {np.mean(e > s)*100:3.0f}%')
print('\nVIX back over 18.5 before 13.0, after a first dip:')
for k in list(sets)[1:]:
    w = []; t = []
    for i in sets[k]:
        for j in range(i + 1, n):
            if v[j] >= 18.5 or v[j] <= 13.0: w.append(v[j] >= 18.5); t.append(j - i); break
    print(f'  {k}: {np.mean(w)*100:.0f}% of {len(w)}; median {np.median(t):.0f} sessions to either')
print('\nVIXY return after the first dip (2011 on)')
for k in list(sets)[1:]:
    for H in (5, 10, 20, 40):
        r = np.array([U.PX[ds[i + H]] / U.PX[ds[i]] - 1 for i in sets[k] if i + H < n and ds[i] in U.PX and ds[i + H] in U.PX])
        print(f'  {k:42} {H:2} sessions: n {len(r):2}, up {np.mean(r > 0)*100:3.0f}%, median {np.median(r)*100:+5.1f}%, mean {r.mean()*100:+5.1f}%, best {r.max()*100:+.0f}%')
print('dates, QQQ vol 20%+:', ', '.join(f'{ds[i]} ({v[i]:.1f})' for i in stress))
