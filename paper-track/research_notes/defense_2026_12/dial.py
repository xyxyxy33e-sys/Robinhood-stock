"""Follow-up: the plain size dial (all risky legs x k; VIXY and the QQQ cash legs unchanged) as the reference defence."""
import sys, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import run as R
print(f"{'risky_scale':12} {'CAGR / Sharpe / maxDD':>24}  " + '  '.join(f"{n:>6}" for n, _, _ in R.CRISES))
for k in (1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7):
    r, d, t = R.run(risky_scale=k); R.line(f'x{k:.2f}', r, d)
