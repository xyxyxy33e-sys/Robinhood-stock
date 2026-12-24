"""Is the 'fade the day' result real? Concentration, price sensitivity, and best-of-many luck. Modelled prices."""
from long_model import *
fs = np.where(SIG['fade the day'] == 0, 1, SIG['fade the day']); x, a = trade(fs, 0)
print('ATM fade: mean', round(x.mean(), 3), 't-stat vs break-even', round((x.mean() - 1) / x.std() * len(x) ** .5, 2))
print('by half year', {h: (int(m.sum()), round(x[m].mean(), 2)) for h in ('2024H1', '2024H2', '2025H1', '2025H2', '2026H1', '2026H2') for m in [np.array([d[:4] + ('H1' if d[5:7] < '07' else 'H2') == h for d in D])]})
print('without its best 5 / 10 / 20 days of', len(x), [round(np.sort(x)[:-k].mean(), 2) for k in (5, 10, 20)])
m = D < '2026-11-01'; print('before Nov 2026 only', round(x[m].mean(), 2), '| since', round(x[~m].mean(), 2))
print('options dearer by 0/5/10/15%', [round(trade(fs, 0, c)[0].mean(), 2) for c in (1, 1.05, 1.1, 1.15)])
rng = np.random.default_rng(2); T = np.stack([np.stack([trade(np.ones(len(S)), o)[0], trade(-np.ones(len(S)), o)[0]]) for o in (0, 5, 10)])
best = []
for _ in range(3000):       # 7 signals with no skill x 3 strikes: how good does the best look?
    s = rng.integers(0, 2, (7, len(S))); best.append(max(np.where(s == 0, T[o, 0], T[o, 1])[:, TR].mean(1).max() for o in range(3)))
print('best of 21 settings in 2024-25: seen', round(max(trade(np.where(g_ == 0, 1, g_), o)[0][TR].mean() for g_ in SIG.values() for o in (0, 5, 10)), 2), '| skill-free coin flips reach that in', f'{np.mean(np.array(best) >= x[TR].mean()) * 100:.0f}% of tries')
