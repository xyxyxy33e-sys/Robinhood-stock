"""vix_ratio_chart.py -- the `const RATIO = {...};` line of the dashboard and the weekly report: VIX / VIX3M and VIX closes for
the past 12 months, the spells VIXY (VIXM before 11 Nov 2026) was held, the live VIX buy level while held the
calm-market sale level, and the spells today's rules would have held VIXY in the backtest (harness_live 'real', closes).

    python3 paper-track/vix_ratio_chart.py 2026-12-24                       # print the line
    python3 paper-track/vix_ratio_chart.py 2026-12-24 dashboard.html w.html # replace it in saved pages (each must have it once)

Closes come from vol_curve.history (CBOE, then FRED). A session whose close is not published yet uses that day's saved run
reading and is listed in `run`; the next call replaces it. Holdings come from data/runs/<date>.json. Read-only apart from the pages."""
import contextlib, datetime as dt, glob, io, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import state as S
import vol_curve as V
RUNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'runs')
VOL = ('VIXY', 'VIXM')


def runs(end):
    out = {}
    for f in sorted(glob.glob(os.path.join(RUNS, '20*.json'))):
        d = os.path.basename(f)[:-5]
        if re.fullmatch(r'\d{4}-\d\d-\d\d', d) and d <= end:
            out[d] = json.load(open(f))
    return out


def held_at_run(r):
    p = r.get('positions')
    return isinstance(p, dict) and any((p.get(s) or 0) > 0 for s in VOL)


def spells(rs):
    """[[first session held overnight, session it was sold]], the last one open-ended (null) while still held."""
    ds, out, on = sorted(rs), [], None
    for i, d in enumerate(ds):
        if i + 1 < len(ds):
            h = held_at_run(rs[ds[i + 1]])
        else:
            legs, t = rs[d].get('legs') or [], rs[d].get('target') or []
            h = any(w > 1e-6 for s, w in zip(legs, t) if s in VOL)
        if h and on is None:
            on = d
        elif not h and on is not None:
            out.append([on, d]); on = None
    return out + ([[on, None]] if on else [])


def model_spells(start, end):
    """(spells, last session modelled) of the live rules on past closes, same convention as spells(); (None, None) if the harness cannot run."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            import dashboard_years                      # noqa: F401 -- its VIX/VIX3M fill for sessions not posted yet
            import harness_live as HL
            b = HL.build('real', vixy_source='old')
        ds, w = [str(d) for d in b['ds']], b['W'][:, b['names'].index('vixy')]
    except Exception as e:                              # the chart still works without the backtest bands
        print(f'WARNING: no backtest spells ({type(e).__name__}: {e})', file=sys.stderr)
        return None, None
    out, on = [], None
    for d, x in zip(ds, w):
        if not start <= d <= end:
            continue
        if x > 1e-9 and on is None:
            on = d
        elif x <= 1e-9 and on is not None:
            out.append([on, d]); on = None
    return out + ([[on, None]] if on else []), max(d for d in ds if d <= end)


def line(end):
    rs = runs(end)
    a, b = V.history('VIX')[0], V.history('VIX3M')[0]
    start = (dt.date.fromisoformat(end) - dt.timedelta(days=366)).isoformat()
    r = {d: (a[d] / b[d], a[d]) for d in a if d in b and start <= d <= end and b[d] > 0}
    late = []
    for d, x in rs.items():
        v = x.get('vixm') or {}
        if d >= start and d not in r and v.get('ratio') and v.get('as_of') == d:
            r[d] = (v['ratio'], v['vix']); late.append(d)
    if end not in r:
        raise SystemExit(f'no VIX/VIX3M reading for {end}; leave the chart line as it is')
    held = spells(rs)
    v = (rs.get(end) or {}).get('vixm') or {}
    hi = max(v.get('vix_high') or 0, r[end][1]) if held and held[-1][1] is None and v.get('allowed') else None
    out = dict(d=[[d, round(r[d][0], 3), round(r[d][1], 2)] for d in sorted(r)], held=held, run=late, buy=S.VIXM_ENTRY_VIX,
               calm=round(hi * (1 - S.VIXM_FADE), 2) if hi else None, cap=S.VIXM_CAP_SESSIONS, day=None)
    x = (rs.get(end) or {}).get('reading') or {}            # full C: no VIXY from the next run (VIXM_OFF_FULL_C)
    out['off'] = bool(S.VIXM_OFF_FULL_C and x.get('state') == 'C' and x.get('eff') == 'C')
    if hi and S.VIXM_CAP_SESSIONS:                      # sessions since VIXY came on; runs before 2026-12-24 15:50 have no cap_n
        out['day'] = v['cap_n'] if v.get('cap_n') is not None else sum(held[-1][0] < d <= end for d in rs)
    out['bt'], out['btEnd'] = model_spells(start, end)
    return 'const RATIO = ' + json.dumps(out, separators=(',', ':')) + ';'


def main(end, *pages):
    s = line(end)
    if not pages:
        print(s)
    for p in pages:
        h = open(p, encoding='utf-8').read()
        h, n = re.subn(r'const RATIO = \{.*?\};', lambda m: s, h)
        if n != 1:
            raise SystemExit(f'{p}: expected one RATIO line, found {n}; page not changed')
        open(p, 'w', encoding='utf-8').write(h)
        print(p, 'updated through', end)


if __name__ == '__main__':
    main(*sys.argv[1:])
