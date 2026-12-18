"""Follow-up (owner 2026-12-18: "Like one at 20 or 23, then second one at 18"): first tranche at a high level (20-25),
second at 18; equal halves and a 1/3 + 2/3 split. Same method as step.py."""
import sys, contextlib, io
sys.argv = sys.argv[:1]
with contextlib.redirect_stdout(io.StringIO()):
    import step as T
arms = [('18 (one step)', (18,)), ('19 (one step, live)', (19,)), ('1/2 at 19, 1/2 at 18', (19, 18)),
        ('1/2 at 20, 1/2 at 18', (20, 18)), ('1/2 at 21, 1/2 at 18', (21, 18)), ('1/2 at 22, 1/2 at 18', (22, 18)),
        ('1/2 at 23, 1/2 at 18', (23, 18)), ('1/2 at 25, 1/2 at 18', (25, 18)),
        ('1/3 at 20, 2/3 at 18', (20, 18, 18)), ('1/3 at 23, 2/3 at 18', (23, 18, 18))]
print(f"{'arm':24} {'CAGR/Sharpe/MDD':>24} {'2015-20':>12} {'2021-now':>12} {'on':>6} {'avg wt':>6} {'tr/yr':>5}  2018 / 2020 / 2022 / 2024 / 2025 / 2026")
for lab, lv in arms:
    s, a, c, y, on, aw, tpy = T.run(lv)
    print(f"{lab:24} {s['c']*100:6.1f}% / {s['sh']:.3f} / {s['m']*100:5.1f}% {a['c']*100:5.1f}/{a['sh']:.2f} {c['c']*100:5.1f}/{c['sh']:.2f} "
          f"{on*100:5.1f}% {aw*100:5.1f}% {tpy:5.1f}  " + ' / '.join(f"{v*100:+.1f}" for v in y.values()))
T.S.VIXM_ENTRY_VIX = 19.0
