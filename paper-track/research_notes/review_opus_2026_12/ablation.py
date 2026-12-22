"""Ablation: remove one rule at a time from the corrected live design (everything else as is).
dSharpe > 0 means the design is BETTER WITHOUT the rule. CI: paired 60-day block bootstrap, 90%."""
from lib import *
C, X = (1, 0, 0, 0, 0), (0, 0, 0, 0, 1)
NOFADE = dict(VIXM_FADE=9.9)
ARMS = [
 ('fast re-entry overlay (20/100)', dict(cur=dict(fast=False))),
 ('extension trim v2', dict(cur=dict(trim='none'))),
 ('D gate, whole (and SQQQ)', dict(cur=dict(d_gate=False), sq=0)),
 ('D gate, 200-day-gap half', dict(cur=dict(d_gate_mode='breadth'))),
 ('D gate, breadth half (and SQQQ)', dict(cur=dict(d_gate_mode='gap200'), sq=0)),
 ('SQQQ on breadth-gated D', dict(sq=0)),
 ('D ladder (flat 100% QLD)', dict(cur=dict(d_ladder=False))),
 ('D longs (D all cash, SQQQ kept)', dict(st=dict(D_LADDER_ROWS={k: (0., 0., 0.) for k in ('D1', 'D2', 'D3')}))),
 ('D zone buffer 0.5%', dict(cur=dict(d_buffer=0.0))),
 ('1% hysteresis buffer', dict(ctx=lambda: new_signals(0.0))),
 ('vol target (cap stays)', dict(vol_target=99.)),
 ('10-day half of vol estimator', dict(cur=dict(vol='30'))),
 ('gross cap 2.0x', dict(gross_cap=None)),
 ('VIXY sleeve', dict(sleeve_share=0.0)),
 ('VIXY fade exit', dict(st=NOFADE)),
 ('deep-E QQQ leg', dict(st=dict(DEEP_E_CASH_SHARE=0.0))),
 ('deep-E hold through F', dict(st=dict(DEEP_E_HOLD_THROUGH_F=False))),
 ('VIX-panic QQQ leg', dict(st=dict(VIX_PANIC_CASH_SHARE=0.0))),
 ('B row special (B = core 100%)', dict(rows={'B': C})),
 ('C row long (C = cash)', dict(rows={'C': X})),
]
if __name__ == '__main__':
    b0 = pair(); base = res(b0); l0 = res(b0, lag=1); tp = run(b0['real'], 'real 15-26')[1]
    print('LIVE', {w: f(r) for w, r in base.items()}, f'{tp:.0f}/yr')
    print(f"{'removed':34} " + ' | '.join(f'{w:^38}' for w in W3) + ' | 10-15 dSh | lag1 dSh x3 | tr/yr')
    for n, kw in ARMS:
        kw = dict(kw); ctx = kw.pop('ctx', None); b = pair(ctx() if ctx else None, **kw); r = res(b); l = res(b, lag=1); cells = []
        for w in W3:
            s, s0 = st(r[w]), st(base[w]); lo, hi, p = boot(r[w], base[w])
            cells.append(f"{f(r[w])} {s['sh']-s0['sh']:+.3f}[{lo:+.2f},{hi:+.2f}]")
        w = 'proxy 10-15'
        print(f'{n:34} ' + ' | '.join(cells) + f" | {st(r[w])['sh']-st(base[w])['sh']:+.3f} | " + ' '.join(f"{st(l[w])['sh']-st(l0[w])['sh']:+.3f}" for w in W3) + f" | {run(b['real'],'real 15-26')[1]:.0f}", flush=True)
