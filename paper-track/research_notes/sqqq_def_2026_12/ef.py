"""Owner 2026-12-18 ("Live 25% and then look into e and f"): does the breadth signal that works in gated D also work as an
SQQQ trigger in E and F? SQQQ funded from BOXX only (E/F are mostly cash), 25% (and 10%); matched control = live. Variants
by breadth threshold, by state, and excluding days when the deep-E / VIX-panic QQQ legs are held (no long and short QQQ at
once). Three windows incl. the untouched 2001-10 (synthetic SQQQ). Research only."""
import contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import deeper as D
MC, HL = D.MC, D.HL
WIN = {'real 2015-26': ('real', '2015-11-02', '2099', False), 'proxy 2010-26': ('proxy', '2010-02-16', '2099', False),
       'untouched 2001-10': ('proxy', '2001-01-02', '2010-02-11', True)}
def arms(track):
    b, T, sg = D.trig_arrays(track); eff = b['eff']; pct = sg['pct'][0]; pct = np.where(np.isnan(pct), 1.0, pct)
    qi = [i for i, n in enumerate(b['names']) if n == 'qqq']; qheld = b['W'][:, qi].sum(1) > 0 if qi else np.zeros(len(eff), bool)
    E, F, EF = eff == 4, eff == 5, np.isin(eff, (4, 5))
    return b, {'D gate breadth (live, reference)': T['gb'],
               'E, breadth < 0.20': E & (pct < 0.20), 'F, breadth < 0.20': F & (pct < 0.20), 'E/F, breadth < 0.20': EF & (pct < 0.20),
               'E/F, breadth < 0.10': EF & (pct < 0.10), 'E/F, breadth < 0.30': EF & (pct < 0.30),
               'E/F, breadth < 0.20, no QQQ leg held': EF & (pct < 0.20) & ~qheld,
               'D gate breadth + E/F breadth < 0.20': T['gb'] | (EF & (pct < 0.20))}
A = {w: arms(v[0]) for w, v in WIN.items()}
def go(w, t, h):
    tr, d0, d1, sy = WIN[w]; b = A[w][0]; dsh, dr, ds, tt = D.pnl(b, t, h, d0, d1, sy)
    s0 = next(i for i, d in enumerate(b['ds']) if d >= d0); e = max(i for i, d in enumerate(b['ds']) if d <= d1)
    r0, _ = MC.run_strategy(b['W'][None, :e + 1], b['key'][None, :e + 1], b['L'][None, :e + 1], s0)
    s, s_ = HL.stats(r0[0] + dr), HL.stats(r0[0]); return s['sh'] - s_['sh'], (s['c'] - s_['c']) * 100, (s['m'] - s_['m']) * 100, tt.mean() * 100
print("dSharpe vs live (dCAGR pp, dMaxDD pp, days on %)")
for name in A['real 2015-26'][1]:
    for h in (0.25, 0.10):
        cells = [go(w, A[w][1][name], h) for w in WIN]
        print(f"  {name:38} {h:4.0%} " + ' | '.join(f"{a:+.3f} ({c:+.1f}, {m:+.1f}, {o:.1f}%)" for a, c, m, o in cells))
