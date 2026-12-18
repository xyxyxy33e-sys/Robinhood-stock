"""Stepped VIXY entry (owner 2026-12-18: "Look into stepping buy"): split the 35% sleeve into tranches, each with its own
entry level (same exit, fade, vol floor). Built exactly by averaging the weight paths of single-level runs (every other leg
is identical across them), with a combined regime key so the engine sees each tranche change as a trade.
Real 2015-11..today, current design. Research only."""
import contextlib, io, os, sys, numpy as np
PT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, PT)
with contextlib.redirect_stdout(io.StringIO()):
    import dashboard_years  # noqa: F401
import harness_live as HL
S, MC = HL.S, HL.MC
_B = {}
def b(v):
    if v not in _B:
        S.VIXM_ENTRY_VIX = v; HL._VXA.clear(); _B[v] = HL.build('real', vixy_source='old')
    return _B[v]
def run(levels, d0='2015-11-02'):
    bs = [b(v) for v in levels]
    W = sum(x['W'] for x in bs) / len(bs); key = np.zeros_like(bs[0]['key'])
    for i, x in enumerate(bs): key = key * 1000003 + x['key']
    ds = bs[0]['ds']; s0 = next(i for i, d in enumerate(ds) if d >= d0); e = len(ds) - 1
    r, tr = MC.run_strategy(W[None, :e + 1], key[None, :e + 1], bs[0]['L'][None, :e + 1], s0)
    r = r[0]; dd = ds[s0 + 1:e + 1]; vi = bs[0]['names'].index('vixy'); sl = W[s0:e, vi]
    y = {yy: np.prod(1 + r[[x[:4] == yy for x in dd]]) - 1 for yy in ('2018', '2020', '2022', '2024', '2025', '2026')}
    w = lambda a, z: HL.stats(r[[a <= x <= z for x in dd]])
    return HL.stats(r), w('2015-11-01', '2020-12-31'), w('2021-01-01', '2099'), y, (sl > 0).mean(), sl[sl > 0].mean() if (sl > 0).any() else 0, tr[0] / ((e - s0) / 252)
arms = [('18 (one step)', (18,)), ('19 (one step, live)', (19,)), ('1/2 at 19, 1/2 at 18', (19, 18)),
        ('1/2 at 20, 1/2 at 18', (20, 18)), ('1/2 at 19, 1/2 at 17', (19, 17)), ('1/3 at 19, 18, 17', (19, 18, 17)),
        ('1/3 at 20, 19, 18', (20, 19, 18)), ('1/4 at 20, 19, 18, 17', (20, 19, 18, 17))]
print(f"{'arm':24} {'CAGR/Sharpe/MDD':>24} {'2015-20':>12} {'2021-now':>12} {'on':>6} {'avg wt':>6} {'tr/yr':>5}  2018 / 2020 / 2022 / 2024 / 2025 / 2026")
for lab, lv in arms:
    s, a, c, y, on, aw, tpy = run(lv)
    print(f"{lab:24} {s['c']*100:6.1f}% / {s['sh']:.3f} / {s['m']*100:5.1f}% {a['c']*100:5.1f}/{a['sh']:.2f} {c['c']*100:5.1f}/{c['sh']:.2f} "
          f"{on*100:5.1f}% {aw*100:5.1f}% {tpy:5.1f}  " + ' / '.join(f"{v*100:+.1f}" for v in y.values()))
S.VIXM_ENTRY_VIX = 19.0
