"""Defensive measures on the CURRENT live design (owner 2026-12-18: "Investigate any other defensive measures").
Real instruments 2015-11..today, same harness/inputs as the dashboard bars (SPMO core in the research panel, VIXY sleeve,
deep-E, VIX-panic). Arms change ONE thing. Crisis windows are compounded strategy returns over the stress episode.
Prior negatives NOT re-run here (see their notes): stops/brakes at -30..-50% (stop_rules_2026_11, nav_brake_study),
SQQQ hedges (sqqq_hedge_study, sqqq_vix_2026_11), credit/rate filters (credit_rates_2026_11, rates_signal), calm VIXY
hedge (vixy_calm_2026_11), take-profit exits. Usage: python3 run.py <Yahoo chart JSON dir>. Research only."""
import contextlib, io, os, sys, numpy as np
PT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, PT)
sys.path.insert(0, os.path.join(PT, 'research_notes', 'core_2026_12'))
DL = sys.argv[1]; sys.argv = sys.argv[:2]
with contextlib.redirect_stdout(io.StringIO()):
    import core_alts as C            # also loads dashboard_years' data patches
HL, H = C.HL, C.H
CRISES = [('2018Q4', '2018-10-01', '2018-12-31'), ('Covid', '2020-02-19', '2020-03-31'), ('2022', '2022-01-01', '2022-12-31'),
          ('Apr25', '2025-02-19', '2025-04-30'), ('Oct-Nov26', '2026-10-06', '2026-11-25')]
def summary(r, d):
    r = np.asarray(r); s = HL.stats(r)
    cr = [np.prod(1 + r[[a <= x <= b for x in d]]) - 1 for _, a, b in CRISES]
    return s, cr
def line(lab, r, d, extra=''):
    s, cr = summary(r, d)
    print(f"{lab:34} {s['c']*100:6.1f}% / {s['sh']:.3f} / {s['m']*100:6.1f}%  " + '  '.join(f"{x*100:+6.1f}" for x in cr) + f"  {extra}")
def run(**kw):
    r, d, tpy = HL.run_live('real', vixy_source='old', **kw); return np.asarray(r), list(d), tpy
print(f"{'arm':34} {'CAGR / Sharpe / maxDD':>24}  " + '  '.join(f"{n:>6}" for n, _, _ in CRISES) + "  trades/yr")
r0, d0, t0 = run(); line('LIVE (current design)', r0, d0, f'{t0:.0f}')
# 1. leverage and risk dials
for gc in (1.5, 1.75): r, d, t = run(gross_cap=gc); line(f'gross cap {gc}x (live 2.0x)', r, d, f'{t:.0f}')
for vt in (0.15, 0.175, 0.25): r, d, t = run(vol_target=vt); line(f'vol target {vt:.1%} (live 20%)', r, d, f'{t:.0f}')
r, d, t = run(a_instr='QLD'); line('A row in QLD instead of TQQQ', r, d, f'{t:.0f}')
r, d, t = run(risky_scale=0.85); line('all risky legs x0.85 (null)', r, d, f'{t:.0f}')
# 2. the E/F cash leg in bonds/gold instead of BOXX (only on effective E/F days; B/C/D cash stays BOXX)
det = HL.run_live_detail('real', vixy_source='old'); ds_all = H.pr['dates']; base_cash = H.pr['cash'].copy()
eff = HL.build('real', vixy_source='old')['eff']; ef = np.isin(eff, (4, 5))
for sym in ('SHY', 'IEF', 'TLT', 'GLD'):
    alt = C.rets(C.yh(sym)); H.pr['cash'] = np.where(np.r_[False, ef[:-1]], alt, base_cash)   # held into day i from day i-1's state
    try: r, d, t = run()
    finally: H.pr['cash'] = base_cash
    line(f'E/F cash leg in {sym} (not BOXX)', r, d, f'{t:.0f}')
H.pr['cash'] = base_cash
# 3. shallower NAV brakes on the live returns (half the risk below X, back above Y); cash = BOXX return
cash = dict(zip(ds_all, base_cash))
for on, off in ((-0.10, -0.05), (-0.15, -0.08), (-0.20, -0.10), (-0.25, -0.12)):
    nav = pk = 1.0; st = False; out = []
    for x, dd in zip(r0, d0):
        cr_ = cash.get(dd, 0.0); y = 0.5 * x + 0.5 * cr_ if st else x
        nav *= 1 + y; pk = max(pk, nav); g = nav / pk - 1
        st = (g <= on) if not st else not (g > off); out.append(y)
    line(f'NAV brake half at {on:.0%} (off {off:.0%})', np.array(out), d0)
