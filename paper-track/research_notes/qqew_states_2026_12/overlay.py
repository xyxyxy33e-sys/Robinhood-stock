"""Owner 2026-12-29 "overlay the states see if there can be some indication": QQQ after each (QQQ state, QQEW state) pair, episode starts, lead/lag."""
import contextlib, io, json, sys
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import run as R
N = 'ABCDEF'; ds = [str(d) for d in R.H.PD]; q = R.SQ['eff'][0]; e = R.lift(R.EM, R.EF)[0]; P = R.Qp[0]; E = R.Ep[0]; T = len(ds); i0 = next(i for i, d in enumerate(ds) if d >= '2007-03-01')
Hs = (5, 20, 60); F = {h: np.r_[P[h:] / P[:-h] - 1, np.full(h, np.nan)] for h in Hs}; rng = np.random.default_rng(1)
half = next(i for i, d in enumerate(ds) if d >= '2017-01-01')
base = {h: np.nanmean(F[h][i0:]) for h in Hs}; print('all days: mean', {h: f'{base[h]*100:+.1f}%' for h in Hs}, 'up', {h: f'{np.nanmean(F[h][i0:][~np.isnan(F[h][i0:])] > 0)*100:.0f}%' for h in Hs})
def starts(m): return [i for i in range(i0 + 1, T) if m[i] and not m[i - 1]]
def line(lab, m, ref=None):
    """ref: compare with other days of the same QQQ state (mask)"""
    s = starts(m); mm = m.copy(); mm[:i0] = False; out = f'{lab:34} {mm.sum():4}d {len(s):3} starts |'
    for h in Hs:
        x = F[h][mm]; x = x[~np.isnan(x)]; r = F[h][ref & ~mm & (np.arange(T) >= i0)] if ref is not None else F[h][i0:]; r = r[~np.isnan(r)]
        v = F[h][i0:]; k = mm[i0:]; ok = ~np.isnan(v); sh = [np.nanmean(v[np.roll(k, s_)]) for s_ in rng.integers(100, T - i0 - 100, 1000)]; pv = np.mean(np.array(sh) <= x.mean()) if len(x) else np.nan
        a = F[h][mm & (np.arange(T) < half)]; b = F[h][mm & (np.arange(T) >= half)]
        out += f' {h}d {x.mean()*100:+5.1f}% up {np.mean(x > 0)*100:3.0f}% (ref {r.mean()*100:+.1f}%, pctile {pv*100:3.0f}, halves {np.nanmean(a)*100 if len(a) else np.nan:+.1f}/{np.nanmean(b)*100 if len(b) else np.nan:+.1f}) |'
    print(out)
print('--- by pair (QQQ state / QQEW state), at least 30 days'); 
for a in range(6):
    for b in range(6):
        m = (q == a) & (e == b)
        if m[i0:].sum() >= 30: line(f'{N[a]} / {N[b]}' + ('  same' if a == b else ''), m, q == a)
risk = np.array([0, 2, 2, 1, 3, 4]); w = risk[e] > risk[q]; b_ = risk[e] < risk[q]   # A best, D, then B/C, E, F worst
print('--- direction'); line('QQEW weaker', w); line('QQEW stronger', b_); line('same state', q == e); line('QQQ A, QQEW not A', (q == 0) & (e != 0), q == 0); line('QQQ E/F, QQEW A-D', (q >= 4) & (e < 4), q >= 4); line('QQQ B/C, QQEW A/D', (q > 0) & (q < 3) & ((e == 0) | (e == 3)), (q > 0) & (q < 3))
print('--- first day of the gap only')
def ev(lab, s):
    print(f'{lab:44} n {len(s):3}', ' | '.join(f"{h}d mean {np.nanmean(F[h][s])*100:+.1f}% median {np.nanmedian(F[h][s])*100:+.1f}% up {np.mean(F[h][s][~np.isnan(F[h][s])] > 0)*100:.0f}%" for h in Hs))
ev('QQEW drops out of A while QQQ stays A', [i for i in range(i0 + 1, T) if q[i] == 0 and q[i - 1] == 0 and e[i] != 0 and e[i - 1] == 0])
ev('QQQ drops out of A while QQEW stays A', [i for i in range(i0 + 1, T) if e[i] == 0 and e[i - 1] == 0 and q[i] != 0 and q[i - 1] == 0])
ev('QQEW leaves E/F first (QQQ still E/F)', [i for i in range(i0 + 1, T) if q[i] >= 4 and e[i] < 4 and e[i - 1] >= 4 and q[i - 1] >= 4])
ev('QQQ leaves E/F first (QQEW still E/F)', [i for i in range(i0 + 1, T) if e[i] >= 4 and q[i] < 4 and e[i - 1] >= 4 and q[i - 1] >= 4])
ev('any QQQ drop out of A', [i for i in range(i0 + 1, T) if q[i] != 0 and q[i - 1] == 0])
print('--- after QQEW leaves A first: what QQQ does'); s = [i for i in range(i0 + 1, T) if q[i] == 0 and q[i - 1] == 0 and e[i] != 0 and e[i - 1] == 0]
o = {'QQQ follows': 0, 'QQEW comes back': 0, 'open': 0}; d_ = []
for i in s:
    j = i
    while j < T and q[j] == 0 and e[j] != 0: j += 1
    k = 'open' if j == T else 'QQQ follows' if q[j] != 0 else 'QQEW comes back'; o[k] += 1; d_.append(j - i)
print(o, 'median days', np.median(d_))
s = [i for i in range(i0 + 1, T) if q[i] >= 4 and e[i] < 4 and e[i - 1] >= 4 and q[i - 1] >= 4]; o = {'QQQ follows up': 0, 'QQEW falls back': 0, 'open': 0}
for i in s:
    j = i
    while j < T and q[j] >= 4 and e[j] < 4: j += 1
    o['open' if j == T else 'QQQ follows up' if q[j] < 4 else 'QQEW falls back'] += 1
print('after QQEW leaves E/F first:', o)
print('--- QQQ C with QQEW B, starts:'); m = (q == 2) & (e == 1)
for i in starts(m):
    j = i
    while j < T and m[j]: j += 1
    print(' ', ds[i], f'{j - i}d', 'then', (N[q[j]] + '/' + N[e[j]]) if j < T else 'running', ' '.join(f'{h}d {F[h][i]*100:+.1f}%' for h in Hs))
json.dump(dict(ds=ds, q=q.tolist(), e=e.tolist(), P=P.tolist(), E=E.tolist()), open(sys.argv[1], 'w'))
