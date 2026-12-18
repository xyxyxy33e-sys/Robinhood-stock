"""fentry.py follow-up: the early-F SQQQ gain since 2010 came only on days a deep-E / VIX-panic QQQ leg was held (the SQQQ
offset it). Direct test: move the QQQ leg to BOXX for the first N sessions of F (no SQQQ)."""
import contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import fentry as FE
X, E, D, MC, HL = FE.X, FE.E, FE.D, FE.D.MC, FE.D.HL
print("QQQ leg to cash in the first N days of F: dSharpe (dCAGR pp, dMaxDD pp) real | proxy | untouched 2001-10")
for n in (3, 5, 10):
    cells = []
    for w, (tr, d0, d1, sy) in E.WIN.items():
        b = X.AR[w][0]; t = FE.first_n(b['eff'], n); W = b['W'].copy(); ci = b['names'].index('cash')
        for i, nm in enumerate(b['names']):
            if nm == 'qqq': W[:, ci] += np.where(t, W[:, i], 0); W[:, i] = np.where(t, 0, W[:, i])
        key = b['key'] + t.astype(np.int64) * 10 ** 9
        ds = b['ds']; s0 = next(i for i, d in enumerate(ds) if d >= d0); e = max(i for i, d in enumerate(ds) if d <= d1)
        r, _ = MC.run_strategy(W[None, :e + 1], key[None, :e + 1], b['L'][None, :e + 1], s0)
        r0, _ = MC.run_strategy(b['W'][None, :e + 1], b['key'][None, :e + 1], b['L'][None, :e + 1], s0)
        s, s_ = HL.stats(r[0]), HL.stats(r0[0]); cells.append((s['sh'] - s_['sh'], (s['c'] - s_['c']) * 100, (s['m'] - s_['m']) * 100))
    print(f"  first {n:2d} days: " + ' | '.join(f"{a:+.3f} ({c:+.1f}, {m:+.1f})" for a, c, m in cells))
