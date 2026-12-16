"""Core-leg alternatives inside the live design (owner 2026-12-16: "Investigate other core options").

The live design (harness_live, real instruments 2015-11..today) with only the 'core' leg swapped. The core is held in
A (with TQQQ), B (with BOXX), C (100%) and the D1 rung (with QLD). Every candidate, SPMO and SPY included, uses Yahoo
adjusted closes (total return), so the comparison is like for like. Signals, TQQQ/QLD/VIXY/QQQ/cash legs, costs: unchanged.
Usage: python3 core_alts.py <dir of Yahoo chart JSON files>
Research only: reads data/ and the given directory, writes nothing.
"""
import json, os, sys, datetime as dt
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, PT)
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import dashboard_years  # noqa: F401  same VIX/VIX3M fill + XLU extension the daily bars use
import harness_live as HL
H = HL.H
DL = sys.argv[1]
CANDS = ['SPMO', 'SPY', 'VOO', 'IVV', 'VTI', 'RSP', 'MTUM', 'QUAL', 'SPHQ', 'USMV', 'SPLV', 'SCHD', 'VTV', 'VUG', 'SCHG',
         'DIA', 'IWM', 'XLV', 'BRK-B', 'QQEW', 'QQQ']

def yh(s):
    d = json.load(open(os.path.join(DL, s + '.json')))['chart']['result'][0]
    a = d['indicators']['adjclose'][0]['adjclose']
    return {dt.datetime.utcfromtimestamp(t - 4 * 3600).date().isoformat(): v for t, v in zip(d['timestamp'], a) if v}

ds = H.pr['dates']; base = H.pr['core'].copy(); tq = H.pr['tqqq']
def rets(px):
    miss = [d for d in ds if d not in px]
    if len(miss) > 3: raise ValueError(f'{len(miss)} panel dates missing, first {miss[0]}')
    out = np.zeros(len(ds)); last = None
    for i, d in enumerate(ds):
        v = px.get(d)
        if v is not None and last is not None: out[i] = v / last - 1
        if v is not None: last = v
    return out

def st(r, d):
    x = HL.stats(np.asarray(r)); return dict(cagr=x['c'], sharpe=x['sh'], mdd=x['m'])

def window(r, d, a, b):
    m = np.array([a <= x <= b for x in d]); return r[m], [x for x, k in zip(d, m) if k]

det = HL.run_live_detail('real', vixy_source='old'); ci = det['names'].index('core')
held = det['W'][:, ci]
print(f"panel {det['ds'][0]}..{det['ds'][-1]}; core held on {np.mean(held > 0):.0%} of sessions, avg weight {held.mean():.0%}")
print(f"{'core':6} {'2015-11..now':>28} {'2015-11..2020':>22} {'2021..now':>22} {'2022':>7} {'corr TQQQ':>9} {'core-days':>9}")
rows = []
for s in CANDS:
    try: r_c = rets(yh(s))
    except Exception as e: print(s, 'skip:', e); continue
    H.pr['core'] = r_c
    try:
        r, d, tpy = HL.run_live('real', vixy_source='old')
    finally:
        H.pr['core'] = base
    full = st(r, d); a = st(*window(r, d, '2015-11-01', '2020-12-31')); b = st(*window(r, d, '2021-01-01', '2099'))
    y22 = np.prod(1 + window(r, d, '2022-01-01', '2022-12-31')[0]) - 1
    m = held > 0
    c = np.corrcoef(r_c[det['s0'] + 1:det['e'] + 1][m[:len(r_c[det['s0'] + 1:det['e'] + 1])]], tq[det['s0'] + 1:det['e'] + 1][m[:len(r_c[det['s0'] + 1:det['e'] + 1])]])[0, 1]
    cr = np.prod(1 + r_c[det['s0'] + 1:det['e'] + 1][m[:len(r_c[det['s0'] + 1:det['e'] + 1])]]) - 1
    rows.append((s, full))
    f = lambda x: f"{x['cagr']*100:5.1f}% / {x['sharpe']:.3f} / {x['mdd']*100:5.1f}%"
    g = lambda x: f"{x['cagr']*100:5.1f}% / {x['sharpe']:.2f}"
    print(f"{s:6} {f(full):>28} {g(a):>22} {g(b):>22} {y22*100:6.1f}% {c:9.2f} {cr*100:8.0f}%")
