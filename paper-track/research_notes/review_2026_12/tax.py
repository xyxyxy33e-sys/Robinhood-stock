"""Area 3 (tax): per leg on the real 2015-26 path of the current design (SPY core, SQQQ either-or): how often a full exit is at
a loss and re-bought within 30 calendar days (a wash, absent a rotation partner), and how much of each leg's gain came from
holds longer than a year. Spell P&L = compounded leg price return over the held days (size changes inside a spell ignored).
Then BOXX vs T-bills after tax for an NYC resident (arithmetic, assumptions printed). Not tax advice. Research only."""
import contextlib, io, datetime as dt, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import combined as CB
b, t, _ = CB.B['real 2015-26']; ds = b['ds']; W = b['W']; L = b['L']
sq = CB.D.R.sq_rets(ds)
names = list(b['names']) + ['sqqq']; Wx = np.concatenate([W, np.where(t, 0.25, 0.0)[:, None]], 1); Lx = np.concatenate([L, sq[:, None]], 1)
d0 = next(i for i, d in enumerate(ds) if d >= '2015-11-02'); D_ = lambda s: dt.date.fromisoformat(s)
print(f"{'leg':6} {'spells':>6} {'loss exits':>10} {'washed <=30d':>12} {'gain from >1y holds':>20}")
for j, n in enumerate(names):
    if n in ('cash', 'xlu'): continue
    h = Wx[:, j] > 1e-9; sp = []; i = d0
    while i < len(ds):
        if h[i]:
            k = i
            while k + 1 < len(ds) and h[k + 1]: k += 1
            sp.append((i, k, np.prod(1 + Lx[i + 1:k + 2, j]) - 1 if k + 1 < len(ds) else np.prod(1 + Lx[i + 1:, j]) - 1)); i = k + 1
        else: i += 1
    loss = [s for s in sp if s[2] < 0]
    washed = sum(1 for a, z, r in loss if any(0 <= (D_(ds[a2]) - D_(ds[z])).days <= 30 for a2, _, _ in sp if a2 > z))
    long_ = sum(r for a, z, r in sp if (D_(ds[z]) - D_(ds[a])).days > 365 and r > 0); tot = sum(r for a, z, r in sp if r > 0)
    print(f"{n:6} {len(sp):6d} {len(loss):10d} {washed:12d} {long_/tot*100 if tot else 0:19.0f}%")
print("\nBOXX vs T-bills, NYC resident, top bracket (assumptions: federal ST 37% + 3.8% NIIT = 40.8%, LT 20% + 3.8% = 23.8%;"
      " NY state 6.85% and NYC 3.876% on BOXX gains; T-bill interest exempt from state and city; 3.70% T-bill yield; BOXX ~0.19% fee)")
y = 0.037; bx = y - 0.0019
for lab, rate in (('T-bills / SGOV (federal only)', 0.408), ('BOXX sold within a year (ST + state + city)', 0.408 + 0.0685 + 0.03876),
                  ('BOXX held > 1 year (LT + state + city)', 0.238 + 0.0685 + 0.03876)):
    g = y if 'T-bills' in lab else bx
    print(f"  {lab:46} pre-tax {g*100:.2f}%  after tax {g*(1-rate)*100:.2f}%")
print("  (deferral: BOXX tax is due only when sold; with highest-cost lot selling the oldest, cheapest lots stay unsold)")
