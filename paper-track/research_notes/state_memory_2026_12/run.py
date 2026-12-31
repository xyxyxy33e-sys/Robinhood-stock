import contextlib, io, json, os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'qqew_states_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import run as R
X, H, S = R.X, R.H, R.S; X.WIN = {'real': ('real', '2015-11-02', X.D1), '15-20': ('real', '2015-11-02', '2020-12-31'), '21-26': ('real', '2020-12-31', X.D1), '10-15': ('proxy', '2010-02-16', '2015-10-30'), '01-10': ('proxy', '2001-01-02', '2010-02-11')}
P = R.Qp[0]; T = len(P); C = np.r_[0, np.cumsum(P)]; Z_ = np.array(json.load(open(os.path.join(HERE, 'run_to_close_z.json')))); LR = np.r_[0, np.diff(np.log(P))]; V = np.array([LR[max(1, t - 20):t].std() if t > 5 else .01 for t in range(T)]); RK = np.array([0, 2, 2, 1, 3, 4])
def sm(n, r):          # n-day average with today's run price in place of today's close
    a = np.full(T, np.nan); a[n - 1:] = (C[n - 1:T] - np.r_[0, C[:T - n + 1]][1:] if False else np.array([C[t] - C[t - n + 1] for t in range(n - 1, T)]))
    return (a + r) / n
def bits(n, r, memory):
    """buffer bit per day as the run reads it. live: yesterday's bit from closes; memory: yesterday's bit from the run."""
    ac = sm(n, P); ar = sm(n, r); out = np.zeros(T, bool); bc = br = False
    for t in range(n - 1, T):
        prev = br if memory else bc
        now = True if r[t] > ar[t] * 1.01 else False if r[t] < ar[t] * .99 else prev
        out[t] = now; br = now; bc = True if P[t] > ac[t] * 1.01 else False if P[t] < ac[t] * .99 else bc
    return out, ar
def cls(a, b, r, mem):
    s1, m1 = bits(a, r, mem); s2, m2 = bits(b, r, mem); x = m1 > m2; o = np.where(s1 & s2 & x, 0, np.where(s1 & s2, 1, np.where(s1, 2, np.where(s2, 3, np.where(x, 4, 5))))); o[:b - 1] = 5; return o.astype(np.int8)
def latch(m, f, mc, fc, mem):
    """main wins on a downgrade; past days from closes (live) or runs (memory), today from the run."""
    won = np.zeros(T, bool); on = False
    for t in range(1, T):
        pm, pf, po = (m[t - 1], f[t - 1], won[t - 1]) if mem else (mc[t - 1], fc[t - 1], on)
        won[t] = RK[m[t]] > RK[pm] if m[t] != pm else False if f[t] != pf else po
        if not mem: on = RK[mc[t]] > RK[mc[t - 1]] if mc[t] != mc[t - 1] else False if fc[t] != fc[t - 1] else on
    return won
MC_, FC_ = cls(50, 200, P, False), cls(20, 100, P, False)
def path(r, mem):
    m, f = cls(50, 200, r, mem), cls(20, 100, r, mem); w = latch(m, f, MC_, FC_, mem); e = np.where(w, m, R.lift(m[None], f[None])[0]); return m, f, e
def res(m, f, e):
    b = R.books(R.rebuild(m[None], f[None], eff=e[None])); return {w: X.st(X.run(b[X.WIN[w][0]], w)[0]) for w in X.WIN}, X.run(b['real'], 'real')[1]
def one(seed):
    rng = np.random.default_rng(seed); r = P * np.exp(-rng.choice(Z_, T) * V); o = []
    for mem in (False, True):
        m, f, e = path(r, mem); s, tr = res(m, f, e); i0 = 600; back = sum(1 for t in range(i0, T - 1) if e[t] != e[t - 1] and e[t + 1] == e[t - 1]); o.append((s, tr, np.mean(np.diff(e[i0:]) != 0) * 252, back / ((T - i0) / 252)))
    return o
if __name__ == '__main__':
    assert (MC_ == R.SQ['macro'][0]).all() and (FC_ == R.SQ['fast'][0]).all(); m, f, e = path(P, False); assert (path(P, True)[2] == e).all()
    s, tr = res(m, f, e); print('no gap between run and close:', {w: f"{x['c']*100:.1f}/{x['sh']:.3f}/{x['m']*100:.1f}" for w, x in s.items()})
    with ProcessPoolExecutor(4) as ex: Y = list(ex.map(one, range(40)))
    for i, l in enumerate(('live (closes)', 'remember the run')): print(f"{l:18}", ' '.join(f"{w} {np.mean([y[i][0][w]['c'] for y in Y])*100:.1f}/{np.mean([y[i][0][w]['sh'] for y in Y]):.3f}/{np.mean([y[i][0][w]['m'] for y in Y])*100:.1f}" for w in X.WIN), f"| trades/yr {np.mean([y[i][1] for y in Y]):.1f} state changes/yr {np.mean([y[i][2] for y in Y]):.1f} undone next day/yr {np.mean([y[i][3] for y in Y]):.2f}")
    for w in X.WIN: d = np.array([y[1][0][w]['sh'] - y[0][0][w]['sh'] for y in Y]); print(f"{w:6} Sharpe difference mean {d.mean():+.3f} (5-95% {np.percentile(d, 5):+.3f}..{np.percentile(d, 95):+.3f}), better on {np.mean(d > 0)*100:.0f}% of paths")
