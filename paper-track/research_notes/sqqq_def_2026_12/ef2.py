"""Other SQQQ triggers in E/F (owner 2026-12-18: "Find other trigger in e and f"). Earlier negatives not repeated (VIX levels,
falling momentum, new lows, fast read, breadth). New idea tested here: SELL THE RALLY inside a downtrend (fade bounces into
resistance) rather than shorting after drops. Pass bar, set before running: dSharpe >= +0.02 on ALL THREE windows (real 2015-26,
proxy 2010-26, untouched 2001-10) at 25%, max DD not deeper on any, and still >= +0.01 on all three one session late.
SQQQ funded from BOXX. Research only."""
import contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import ef as E
D, MC, HL = E.D, E.MC, E.HL
def rsi(px, n=14):
    d = np.r_[0, np.diff(px)]; up = np.where(d > 0, d, 0.0); dn = np.where(d < 0, -d, 0.0); out = np.full(len(px), np.nan)
    au, ad = up[1:n + 1].mean(), dn[1:n + 1].mean()
    for i in range(n + 1, len(px)):
        au = (au * (n - 1) + up[i]) / n; ad = (ad * (n - 1) + dn[i]) / n; out[i] = 100 - 100 / (1 + au / ad) if ad > 0 else 100
    return out
def arms(w):
    b, _ = E.A[w]; _, T, sg = D.trig_arrays(E.WIN[w][0]); eff = b['eff']; EF = np.isin(eff, (4, 5)); F = eff == 5
    px = np.cumprod(1 + (D.H.pr if E.WIN[w][0] == 'real' else D.H.p)['qqq'])
    s20, s50 = D.R.sma(px, 20), D.R.sma(px, 50); r5 = np.r_[np.full(5, np.nan), px[5:] / px[:-5] - 1]; rs = rsi(px)
    g200 = np.nan_to_num(sg['gaps'][200][0], nan=0.0)
    trans = np.zeros(len(eff), bool)
    for i in range(5, len(eff)): trans[i] = F[i] and (eff[i - 5:i] != 5).any()
    qi = [i for i, n in enumerate(b['names']) if n == 'qqq']; qheld = b['W'][:, qi].sum(1) > 0
    with np.errstate(invalid='ignore'):
        return b, {
        'E/F, 5d rally >= +4%': EF & (r5 >= 0.04), 'E/F, 5d rally >= +6%': EF & (r5 >= 0.06),
        'E/F, back within 2% under the 50-day': EF & (px < s50) & (px >= s50 * 0.98),
        'E/F, back above the 20-day, under the 50-day': EF & (px > s20) & (px < s50),
        'E/F, RSI14 >= 55': EF & (rs >= 55), 'E/F, RSI14 >= 60': EF & (rs >= 60),
        'F, 200d gap -3..-8% (rallied near the 200-day)': F & (g200 >= -0.08) & (g200 <= -0.03),
        'F within 5 sessions of entering F': trans,
        'E/F, 5d rally >= +4%, no QQQ leg held': EF & (r5 >= 0.04) & ~qheld,
        'E/F, near the 50-day, no QQQ leg held': EF & (px < s50) & (px >= s50 * 0.98) & ~qheld}
AR = {w: arms(w) for w in E.WIN}
def go(w, t, h, lag=0):
    tt = np.r_[np.zeros(lag, bool), t[:-lag]] if lag else t
    E.A[w] = (AR[w][0], E.A[w][1]); return E.go(w, tt, h)
print("SQQQ 25%: dSharpe (dCAGR pp, dMaxDD pp, days on) real | proxy | untouched 2001-10 ; lag-1 dSharpe ; verdict")
for name in AR['real 2015-26'][1]:
    c = [go(w, AR[w][1][name], 0.25) for w in E.WIN]; l1 = [go(w, AR[w][1][name], 0.25, lag=1)[0] for w in E.WIN]
    ok = all(x[0] >= 0.02 and x[2] >= -1e-9 for x in c) and all(x >= 0.01 for x in l1)
    print(f"  {name:46} " + ' | '.join(f"{a:+.3f} ({cg:+.1f}, {m:+.1f}, {o:.1f}%)" for a, cg, m, o in c)
          + ' ; ' + ' / '.join(f"{x:+.3f}" for x in l1) + f" ; {'PASS' if ok else 'fail'}")
