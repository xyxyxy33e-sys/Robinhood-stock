"""Follow-up to core_alts.py: each candidate's strategy against the SPY-core strategy, day by day.
Mean daily return difference (annualized) with a t-stat, years won (calendar return), and a 21-day block-bootstrap
of the Sharpe difference (share of 2,000 resamples where the candidate's Sharpe is higher). Usage as core_alts.py."""
import sys, numpy as np, contextlib, io
sys.argv = sys.argv[:2]
with contextlib.redirect_stdout(io.StringIO()):
    import core_alts as C
HL, H = C.HL, C.H
def run(s):
    H.pr['core'] = C.rets(C.yh(s))
    try: r, d, _ = HL.run_live('real', vixy_source='old')
    finally: H.pr['core'] = C.base
    return np.asarray(r), list(d)
rs, d = run('SPY'); yrs = sorted({x[:4] for x in d})
rng = np.random.default_rng(7); n = len(rs); B = 21
idx = [np.concatenate([np.arange(s, min(s + B, n)) for s in rng.integers(0, n - B, n // B + 1)])[:n] for _ in range(2000)]
sh = lambda r: r.mean() / r.std() * np.sqrt(252)
print(f"{'core':6} {'diff/yr':>8} {'t':>6} {'yrs won':>8} {'P(Sharpe>SPY)':>14}")
for s in ['SPMO', 'VOO', 'RSP', 'USMV', 'SPLV', 'SCHD', 'VTV', 'DIA', 'BRK-B', 'SPHQ', 'QUAL', 'VUG', 'QQQ']:
    r, _ = run(s); x = r - rs
    t = x.mean() / x.std() * np.sqrt(n)
    won = sum(np.prod(1 + r[[k for k, z in enumerate(d) if z[:4] == y]]) > np.prod(1 + rs[[k for k, z in enumerate(d) if z[:4] == y]]) for y in yrs)
    p = np.mean([sh(r[i]) > sh(rs[i]) for i in idx])
    print(f"{s:6} {x.mean()*252*100:+7.2f}% {t:6.2f} {won:>4}/{len(yrs)} {p:13.0%}")
