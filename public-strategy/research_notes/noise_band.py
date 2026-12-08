"""2026-12-08, owner: "Do all". 2 of 4: how large a difference has to be before it is more than noise.
Paired circular block bootstrap (blocks of 63 sessions, 4000 draws) of the daily log-return difference between a
variant and the live rules, Jul 2007 on, before tax. For each pair: the difference in annual return, its standard
error, a 90% interval and the share of draws in which the variant is ahead. Variants are ones already logged, chosen
to span small and large changes. Also the live rules against SPY, and a placebo: the 200-day window moved to 180..220
(a choice nobody would defend as different), whose spread is a direct reading of specification noise.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 noise_band.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, better as B
import rot_overlap as RO, trend_only as TO
L = dict(band=.02, panic=.5); ALL = RO.ALL
def lr(mk): a = B.sim(mk); return np.diff(np.log(np.r_[1.0, a[0]]))
base = lr(lambda: B.Live(**L)); n = len(base); rng = np.random.default_rng(7); BL = 63; K = 4000
idx = (rng.integers(0, n, (K, n // BL + 1))[:, :, None] + np.arange(BL)[None, None, :]).reshape(K, -1)[:, :n] % n
def boot(d): return d[idx].mean(axis=1) * 252
def row(nm, x, ref=base):
    d = x - ref; b = boot(d); print(f"{nm:34s}| {d.mean() * 252 * 100:+5.2f} | {b.std() * 100:4.2f} | {np.percentile(b, 5) * 100:+5.2f} to {np.percentile(b, 95) * 100:+5.2f} | {(b > 0).mean():4.0%}")
print(f"Jul 2007 - {B.dates[-1]}, {n} sessions; difference in annual log return against the live rules, points")
print(f"{'variant':34s}| diff  | s.e. | 90% interval   | ahead in")
V = [('1% band', lambda: B.Live(band=.01, panic=.5)), ('3% band', lambda: B.Live(band=.03, panic=.5)), ('4% band', lambda: B.Live(band=.04, panic=.5)),
     ('no vol target', lambda: B.Live(vt=None, **L)), ('no panic leg', lambda: B.Live(band=.02, panic=0)),
     ('rotation without VTI', lambda: RO.U(**L, on_u=[x for x in ALL if x != 'VTI'], off_u=[x for x in ALL if x != 'VTI'])),
     ('rotation without VNQ', lambda: RO.U(**L, on_u=[x for x in ALL if x != 'VNQ'], off_u=[x for x in ALL if x != 'VNQ'])),
     ('rotation TLT GLD DBC only', lambda: RO.U(**L, on_u=RO.NS, off_u=RO.NS)),
     ('75 trend / 25 rotation', lambda: TO.W(.75, **L)), ('trend on the whole account', lambda: B.Live(rot='none', **L)),
     ('unlevered trend (VTI) + rotation', lambda: B.Live(lev1x=True, **L))]
for nm, mk in V: row(nm, lr(mk))
spy = lr(lambda: B.Static({'SPY': 1.0})); print(); row('live rules minus SPY held', base, spy)
b = boot(base); print(f"{'live rules, annual log return':34s}| {base.mean() * 252 * 100:5.2f} | {b.std() * 100:4.2f} | {np.percentile(b, 5) * 100:+5.2f} to {np.percentile(b, 95) * 100:+5.2f} |")
print("\nplacebo: the average's window, everything else live (CAGR %, difference from 200)")
sma0 = B.sma.copy(); c = np.cumsum(np.insert(B.X['SPY'], 0, 0)); out = []
for w in (180, 185, 190, 195, 200, 205, 210, 215, 220):
    B.sma = np.full(B.n, np.nan); B.sma[w - 1:] = (c[w:] - c[:-w]) / w; B.sma[:199] = np.nan
    a = B.sim(lambda: B.Live(**L)); out.append((w, B.stats(a[0], a[1])[0]))
B.sma = sma0; ref = dict(out)[200]
print('  '.join(f"{w}:{v:.1f}({v - ref:+.1f})" for w, v in out)); v = np.array([x[1] for x in out]); print(f"range {v.min():.1f} to {v.max():.1f}, standard deviation {v.std(ddof=1):.2f} points")
