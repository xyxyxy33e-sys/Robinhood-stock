"""Robustness for the one arm that passed run.py: SQQQ on D-gated days (and the near-miss F 200d gap -5..-12%).
Checks: size 5/10/15%; one session late; 20 bp costs; the untouched 2001-2010 window with synthetic SQQQ (-3x QQQ TR + 4x
T-bill - 0.95%/yr, which sqqq_vix_2026_11 found ~2%/yr generous); spell-by-spell P&L (is it one episode?)."""
import contextlib, io, sys, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import run as R
HL, H, MC = R.HL, R.H, R.MC
def go(track, name, h, d0, d1='2099', lag=0, cost=None, synth=False):
    b, T = R.triggers(track); t = T[name].copy()
    if lag: t = np.r_[np.zeros(lag, bool), t[:-lag]]
    W = b['W'].copy(); ci = b['names'].index('cash'); x = np.where(t, np.minimum(h, np.maximum(W[:, ci], 0)), 0.0)
    W[:, ci] -= x; W = np.concatenate([W, x[:, None]], 1)
    sq = R.sq_rets(b['ds'])
    if synth:
        p = H.p; fee = 0.0095 / 252
        syn = -3 * p['qqq_tr'] + 4 * p['cash'] - fee
        sq = np.where(np.array([d < '2010-02-12' for d in b['ds']]), syn, sq)
    L = np.concatenate([b['L'], sq[:, None]], 1); key = b['key'] + t.astype(np.int64) * 10 ** 9
    ds = b['ds']; s0 = next(i for i, d in enumerate(ds) if d >= d0); e = max(i for i, d in enumerate(ds) if d <= d1)
    old = MC.COST
    if cost is not None: MC.COST = cost
    try:
        r, _ = MC.run_strategy(W[None, :e + 1], key[None, :e + 1], L[None, :e + 1], s0)
        r0, _ = MC.run_strategy(b['W'][None, :e + 1], b['key'][None, :e + 1], b['L'][None, :e + 1], s0)
    finally: MC.COST = old
    return HL.stats(r[0]), HL.stats(r0[0]), r[0] - r0[0], ds[s0 + 1:e + 1], t[s0:e]
f = lambda s: f"{s['c']*100:5.1f}% / {s['sh']:.3f} / {s['m']*100:5.1f}%"
for name in ('D gated (gate on)', 'F, 200d gap -5..-12% (not oversold)'):
    print(f"\n== {name}")
    for lab, kw in [('real h5%', dict(track='real', h=0.05, d0='2015-11-02')), ('real h10%', dict(track='real', h=0.10, d0='2015-11-02')),
                    ('real h15%', dict(track='real', h=0.15, d0='2015-11-02')), ('real h10% lag 1', dict(track='real', h=0.10, d0='2015-11-02', lag=1)),
                    ('real h10% 20bp', dict(track='real', h=0.10, d0='2015-11-02', cost=0.0020)),
                    ('proxy 2010- h10%', dict(track='proxy', h=0.10, d0='2010-02-16')), ('proxy 2010- h10% lag 1', dict(track='proxy', h=0.10, d0='2010-02-16', lag=1)),
                    ('UNTOUCHED 2001-2010 h10% (synthetic SQQQ)', dict(track='proxy', h=0.10, d0='2001-01-02', d1='2010-02-11', synth=True))]:
        s, s0_, dr, ds, t = go(name=name, **kw)
        print(f"{lab:44} arm {f(s)}  live {f(s0_)}  dSh {s['sh']-s0_['sh']:+.3f}  days on {t.mean()*100:.1f}%")
    s, s0_, dr, ds, t = go('real', name, 0.10, '2015-11-02')
    sp, cur = [], None
    for i in range(len(t)):
        if t[i] and cur is None: cur = [ds[i], 0.0, 0]
        if cur is not None:
            cur[1] += dr[i]; cur[2] += 1
            if not t[i]: sp.append(cur); cur = None
    if cur: sp.append(cur)
    tot = sum(x[1] for x in sp); sp.sort(key=lambda x: -abs(x[1]))
    print(f"spells {len(sp)}, sum of daily return difference {tot*100:+.2f} pp; positive spells {sum(x[1] > 0 for x in sp)}/{len(sp)}")
    print('largest:', ', '.join(f"{a} ({n}d) {v*100:+.2f}" for a, v, n in sp[:6]))
