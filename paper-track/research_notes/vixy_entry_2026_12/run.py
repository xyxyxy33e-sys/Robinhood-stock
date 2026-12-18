"""VIXY sleeve entry level (state.VIXM_ENTRY_VIX, 18) sensitivity on the CURRENT live design (owner 2026-12-18: "Check 18 rule
sensitivity"). Refresh of vixy_sleeve_sweep_2026_11 part 2 (17 Nov) with deep-E hold-through-F, VIX-panic and data to the
latest close. Only the entry level moves; ratio <= 1.0, exit > 1.0, fade 25%, vol floor 20%, 35% of the cash leg unchanged.
Real instruments 2015-11..today, the same harness and inputs as the dashboard's yearly bars. Research only."""
import contextlib, io, os, sys, numpy as np
PT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, PT)
with contextlib.redirect_stdout(io.StringIO()):
    import dashboard_years  # noqa: F401  same VIX fill and data patches as the daily bars
import harness_live as HL
S = HL.S
def run(v):
    S.VIXM_ENTRY_VIX = v; HL._VXA.clear()
    d = HL.run_live_detail('real', vixy_source='old'); r = np.asarray(d['r']); ds = d['ds']
    held = (d['W'][:, d['names'].index('vixy')] > 0) if 'vixy' in d['names'] else np.zeros(len(ds), bool)
    s = HL.stats(r); w = lambda a, b: HL.stats(r[[a <= x <= b for x in ds]])
    y = {yy: np.prod(1 + r[[x[:4] == yy for x in ds]]) - 1 for yy in ('2018', '2020', '2022', '2024', '2025', '2026')}
    spells = int(np.sum(held[1:] & ~held[:-1]) + held[0])
    return s, w('2015-11-01', '2020-12-31'), w('2021-01-01', '2099'), y, held.mean(), spells
print(f"{'entry':>6} {'CAGR/Sharpe/MDD':>24} {'2015-20':>13} {'2021-now':>13} {'days on':>8} {'spells':>6}   " + ' / '.join(('2018', '2020', '2022', '2024', '2025', '2026')))
base = None
for v in (15, 16, 17, 17.5, 18, 18.5, 19, 20, 22, 25):
    s, a, b, y, on, sp = run(v)
    base = base or None
    print(f"{v:6.1f} {s['c']*100:6.1f}% / {s['sh']:.3f} / {s['m']*100:5.1f}% {a['c']*100:5.1f}/{a['sh']:.2f} {b['c']*100:5.1f}/{b['sh']:.2f} "
          f"{on*100:7.1f}% {sp:6d}   " + ' / '.join(f"{x*100:+.1f}" for x in y.values()))
S.VIXM_ENTRY_VIX = 18.0
