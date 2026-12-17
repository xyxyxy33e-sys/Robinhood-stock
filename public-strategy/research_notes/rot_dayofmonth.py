"""2026-12-17, owner: "Why is that.." (why the month-end ranking beats every Friday schedule). Two checks:
A. The rotation ranked once a month on the k-th session of the month (k = 1..19) or on the last session, on the 126
   sessions to that day, traded that day. A real calendar effect should show a smooth pattern around the turn of the
   month in BOTH halves; luck should look jagged and differ between the halves.
B. Ranked every 21 sessions at each of the 21 possible offsets: how much the result moves from the starting day alone.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 rot_dayofmonth.py"""
import io, contextlib
import numpy as np
with contextlib.redirect_stdout(io.StringIO()): import rot_fridays as F
B, rh = F.B, F.rh
dom = {}; c = 0
for i, d in enumerate(B.dates):
    c = 1 if (i == 0 or d[:7] != B.dates[i-1][:7]) else c + 1; dom[i] = c
class N(F.L):
    def step(s, i):
        tr = F.STEP(s, i)
        if i >= 212 and i in s.rd:
            j = i - 126; nr = s.top(i, j, np.prod(1 + B.C[j + 1:i + 1]) - 1)
            if nr != s.rot: s.rot = nr; tr = True
        return tr
def run(rd):
    mk = lambda: N(rd=rd); a = B.stats(*B.sim(mk)[:2]); h1 = B.stats(*B.sim(mk, start='2007-07-02', end='2015-12-31')[:2]); h2 = B.stats(*B.sim(mk, start='2016-01-04')[:2]); return a[0], a[2], h1[0], h2[0]
print("A. Ranked once a month on this session of the month:   CAGR  worst drop | 2007-15  2016-26")
A = []
for k in list(range(1, 20)) + ['last']:
    rd = set(B.me) if k == 'last' else {i for i in range(B.n) if dom[i] == k}; r = run(rd); A.append((k, r)); print(f"   session {str(k):5s}                                      {r[0]:5.1f}  {r[1]:6.1f}     | {r[2]:5.1f}    {r[3]:5.1f}")
v = np.array([r[0] for k, r in A]); h1 = np.array([r[2] for k, r in A]); h2 = np.array([r[3] for k, r in A])
print(f"   all 20: mean {v.mean():.1f}, lowest {v.min():.1f}, highest {v.max():.1f}, st.dev. {v.std(ddof=1):.2f}; last session ranks {int((v > v[-1]).sum()) + 1} of 20 overall, {int((h1 > h1[-1]).sum()) + 1} in 2007-15, {int((h2 > h2[-1]).sum()) + 1} in 2016-26")
print(f"   rank correlation of the 20 days between the two halves: {np.corrcoef(np.argsort(np.argsort(h1)), np.argsort(np.argsort(h2)))[0,1]:+.2f}")
print(f"   last + sessions 1-3 (turn of the month) mean {np.mean([v[-1], v[0], v[1], v[2]]):.1f}; sessions 8-13 mean {v[7:13].mean():.1f}")
print("\nB. Ranked every 21 sessions, by offset:")
W = [run({i for i in range(B.n) if i % 21 == o}) for o in range(21)]; w = np.array([r[0] for r in W])
print("   CAGR by offset: " + ' '.join(f"{x:.1f}" for x in w)); print(f"   mean {w.mean():.1f}, lowest {w.min():.1f}, highest {w.max():.1f}, st.dev. {w.std(ddof=1):.2f}; worst drop mean {np.mean([r[1] for r in W]):.1f}")
