"""The seven pre-registered improvement arms of PLAN.md."""
from lib import *
from ablation import C
def pct_of(x, n=252):
    out = np.full(len(x), np.nan)
    for t in range(n - 1, len(x)):
        w = x[t - n + 1:t + 1]
        if not np.isnan(w).any(): out[t] = ((w < x[t]).sum() + .5 * (w == x[t]).sum()) / n
    return out
L_ = np.log(np.cumprod(1 + H.p['ew']) / np.cumprod(1 + H.p['qqq'])); V = np.zeros(len(L_))
for k in (40, 60, 80):
    x = np.full(len(L_), np.nan); x[k:] = L_[k:] - L_[:-k]; p_ = pct_of(x)
    for q in (.15, .20, .25): V += (p_ < q) / 9
def ens(track):
    """Blend of the ungated-by-breadth book and the fully gated (SQQQ) book by the vote share."""
    v = V if track == 'proxy' else V[H.OFF:]
    def e(on):
        def ed(sg):
            sg['gate_b'] = (sg['macro'] == 3) & on; sg['gate'] = sg['gate_b'] | sg['gate_g']
        return ed
    with new_signals(edit=e(True)): a = book(track)
    with new_signals(edit=e(False)): c = book(track)
    n = len(a['ds']); s = np.where(a['eff'] == 3, v[:n], 0.0); d = dict(a)
    d['W'] = a['W'] * s[:, None] + c['W'] * (1 - s[:, None])
    # key: everything but the breadth bit, plus the vote count
    d['key'] = c['key'] + np.round(s * 9).astype(np.int64) * 10 ** 11; return d
def gapcore(track):
    vt = {}
    def hk(b, sg):
        g = (b['eff'] == 3) & sg['gate_g'][0] & ~sg['gate_b'][0]; v = np.fmax(sg['vol'][0], sg['vol10'][0]); m = np.minimum(1, .2 / v)
        W = b['W']; n = b['names']; q = [i for i, x in enumerate(n) if x == 'qqq']; ci, vi = n.index('cash'), n.index('vixy')
        W[g] = 0; W[g, 0] = m[g]; c = 1 - m[g]; W[g, vi] = c * .35 * (vixy_on[track][g]); W[g, ci] = c - W[g, vi]
    b0 = book(track, sq=0.0); vixy_on = {track: b0['W'][:, b0['names'].index('vixy')] > 0}
    return book(track, hook=hk)
SLIM3 = dict(st=dict(VIXM_FADE=9.9, DEEP_E_HOLD_THROUGH_F=False), rows={'B': C})
ALL = dict(st=dict(VIXM_FADE=9.9, DEEP_E_HOLD_THROUGH_F=False, VIX_PANIC_CASH_SHARE=0.0), rows={'B': C}, cur=dict(vol='30'))
ARMS = {'live': (pair(), {}), '1 no VIX-panic': (pair(st=dict(VIX_PANIC_CASH_SHARE=0.0)), {}), '2 30-day vol only': (pair(cur=dict(vol='30')), {}),
        '3 no fade/hold/B row': (pair(**SLIM3), {}), '4 breadth ensemble': ({t: ens(t) for t in ('real', 'proxy')}, {}),
        '5 gap-only days in core': ({t: gapcore(t) for t in ('real', 'proxy')}, {}),
        '6a band 10%': (pair(), dict(band=.10)), '6b band 15%': (pair(), dict(band=.15))}
KS = [('lag0', {}), ('lag1', dict(lag=1)), ('10bp', dict(cost=.001))]
if __name__ == '__main__':
    B = {k: res(ARMS['live'][0], **kw) for k, kw in KS}
    for n, (b, x) in ARMS.items():
        ok_add = ok_rem = True; print(f"{n:24} tr/yr {run(b['real'], 'real 15-26', **x)[1]:.0f}")
        for k, kw in KS:
            r = res(b, **kw, **x); c = []
            for w in WIN:
                s, s0 = st(r[w]), st(B[k][w]); d = s['sh'] - s0['sh']; dm = (s['m'] - s0['m']) * 100
                if w in W3:
                    ok_rem &= d >= -.02 and dm >= -1; ok_add &= d > 0 and (k != 'lag0' or dm >= -.1)
                c.append(f"{f(r[w])} ({d:+.3f})" + ('' if k != 'lag0' or n == 'live' else ' P(<=0) %.2f' % boot(r[w], B[k][w])[2]))
            print(f'    {k:5}', ' | '.join(c))
        if n != 'live': print('    removal bar:', 'PASS' if ok_rem else 'fail', '| improvement bar:', 'PASS' if ok_add else 'fail')
