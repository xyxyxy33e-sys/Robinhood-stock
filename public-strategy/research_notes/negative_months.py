"""2026-12-08, owner: "list all the negative month from the strategy vs spy, since 2000, and analyze causes".
Live rules (2% band, panic leg 50%), before tax, same engine as better.py, Jul 2007 on (the funds do not all exist
before that). Each month's return is split by holding: trend leg = SSO + IEF fallback, rotation = the 7 funds.
REL=1: months where the strategy trailed SPY; each half is compared with half of SPY.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 negative_months.py"""
import numpy as np, better as B
dates, R, C = B.dates, B.R, B.C
st = B.Live(band=.02, panic=.5); s0 = next(i for i, d in enumerate(dates) if d >= '2007-07-02')
for i in range(200, s0): st.step(i)
w = {}; V = 1.0; M = {}
for i in range(s0, len(dates)):
    mo = dates[i][:7]
    if i > s0:
        m = M.setdefault(mo, dict(V0=V, con={}, on0=st.on, sso0=w.get('SSO', 0), w0=dict(w), spy=1.0, flips=[], pan=False, cost=0.0))
        r = sum(w[s] * R[s][i] for s in w) + (1 - sum(w.values())) * C[i]
        for s in w: m['con'][s] = m['con'].get(s, 0) + V * w[s] * R[s][i] / m['V0']
        m['con']['cash'] = m['con'].get('cash', 0) + V * (1 - sum(w.values())) * C[i] / m['V0']
        m['spy'] *= 1 + R['SPY'][i]; V *= 1 + r; w = {s: w[s] * (1 + R[s][i]) / (1 + r) for s in w}
    was = st.on
    if st.step(i) or i == s0:
        t = st.target(); c = sum(0.0005 * abs(w.get(s, 0) - t.get(s, 0)) for s in set(w) | set(t)); V *= 1 - c
        if mo in M: M[mo]['cost'] += c
        w = {s: v for s, v in t.items() if v > 0}
    if mo in M:
        if was is not None and st.on != was: M[mo]['flips'].append(('on' if st.on else 'off') + dates[i][7:])
        M[mo]['pan'] |= st.pan
    if mo in M: M[mo]['V1'] = V
rows = []
for mo, m in M.items():
    r = m['V1'] / m['V0'] - 1; c = m['con']; tr = c.get('SSO', 0) + c.get('IEF', 0); ro = sum(v for k, v in c.items() if k in B.ROT)
    rows.append(dict(mo=mo, r=r, spy=m['spy'] - 1, tr=tr, ro=ro, on0=m['on0'], sso0=m['sso0'], flips=m['flips'], pan=m['pan'], w0=m['w0'], con=c))

def rel():
    for x in rows: x['d'] = x['r'] - x['spy']; x['te'] = x['tr'] - .5 * x['spy']; x['re'] = x['ro'] - .5 * x['spy']
    beh = [x for x in rows if x['d'] < 0]; ah = [x for x in rows if x['d'] >= 0]
    def cause(x):
        up = x['spy'] >= 0; f = ' '.join(x['flips']); t = x['te'] <= x['re']
        if not up:
            if not t: return 'SPY down: rotation fell more than SPY'
            return 'SPY down: 2x SSO' + (', sold after the fall' if 'off' in f else '') if x['on0'] else 'SPY down: panic-leg SSO / IEF / re-entry'
        if not t: return 'SPY up: rotation lagged SPY'
        if not x['on0']: return 'SPY up: trend off, out of the rally' + (' (re-entered late)' if 'on' in f else '')
        if 'off' in f: return 'SPY up: whipsaw (sold, SPY recovered)'
        return 'SPY up: SSO cut by the vol target' if x['sso0'] < .45 else 'SPY up: SSO resized mid-month / costs'
    print(f"months {len(rows)} ({rows[0]['mo']} to {rows[-1]['mo']}); strategy behind SPY in {len(beh)}, ahead in {len(ah)}")
    print(f"avg when behind {np.mean([x['d'] for x in beh]):+.1%}, avg when ahead {np.mean([x['d'] for x in ah]):+.1%}; median month {np.median([x['d'] for x in rows]):+.2%}, mean {np.mean([x['d'] for x in rows]):+.2%}")
    print(f"behind when SPY up: {sum(x['spy'] >= 0 for x in beh)} of {sum(x['spy'] >= 0 for x in rows)} up-months; behind when SPY down: {sum(x['spy'] < 0 for x in beh)} of {sum(x['spy'] < 0 for x in rows)} down-months")
    for k in (-.02, -.05): print(f"behind by more than {-k:.0%}: {sum(x['d'] < k for x in rows)}; ahead by more than {-k:.0%}: {sum(x['d'] > -k for x in rows)}")
    cs = {}
    for x in beh: a = cs.setdefault(cause(x), [0, 0.0]); a[0] += 1; a[1] += x['d']
    print("\ncause                                          months  sum of shortfall  avg")
    for k, (a, b) in sorted(cs.items(), key=lambda z: z[1][1]): print(f"{k:47s}{a:5d}   {b:+8.1%}   {b / a:+.1%}")
    print(f"\nacross months behind: trend half vs half of SPY {sum(x['te'] for x in beh):+.1%}, rotation half vs half of SPY {sum(x['re'] for x in beh):+.1%}")
    print(f"across months ahead:  trend half {sum(x['te'] for x in ah):+.1%}, rotation half {sum(x['re'] for x in ah):+.1%}")
    print(f"all months:           trend half {sum(x['te'] for x in rows):+.1%}, rotation half {sum(x['re'] for x in rows):+.1%}")
    print(f"by trend state at month start: on-months behind {sum(bool(x['on0']) for x in beh)} of {sum(bool(x['on0']) for x in rows)}, sum {sum(x['d'] for x in rows if x['on0']):+.1%}; off-months behind {sum(not x['on0'] for x in beh)} of {sum(not x['on0'] for x in rows)}, sum {sum(x['d'] for x in rows if not x['on0']):+.1%}")
    yr = {}
    for x in rows: a = yr.setdefault(x['mo'][:4], [0, 0, 1.0, 1.0]); a[0] += x['d'] < 0; a[1] += 1; a[2] *= 1 + x['r']; a[3] *= 1 + x['spy']
    print("\nyear  behind/months  strategy  SPY"); [print(f"{y}   {a[0]:2d}/{a[1]:2d}       {a[2] - 1:+7.1%} {a[3] - 1:+7.1%}") for y, a in yr.items()]
    print("\nmonth    strat    SPY   diff | trend-half rot-half vs half SPY | start: trend SSO% rotation        | switches   | cause")
    for x in beh:
        rot = '+'.join(k for k in x['w0'] if k in B.ROT) or 'cash'
        print(f"{x['mo']} {x['r']:+6.1%} {x['spy']:+6.1%} {x['d']:+6.1%} | {x['te'] * 100:+5.1f} {x['re'] * 100:+5.1f} | {'on ' if x['on0'] else 'off'} {x['sso0'] * 100:4.0f}% {rot:15s} | {' '.join(x['flips']):10s} | {cause(x)}")
import os
if os.environ.get('REL'): rel(); raise SystemExit
neg = [x for x in rows if x['r'] < 0]; sneg = [x for x in rows if x['spy'] < 0]
def cause(x):
    f = ' '.join(x['flips'])
    if x['spy'] >= 0: return 'SPY up: ' + ('rotation' if x['ro'] < x['tr'] else 'trend leg (whipsaw/vol cut)' if x['flips'] else 'trend leg')
    if x['tr'] <= x['ro']:
        if x['on0'] and 'off' in f: return 'SSO held into the fall, then exit'
        if x['on0']: return 'SSO held through a dip (no exit)'
        if 'on' in f: return 'bad re-entry into SSO'
        return 'panic-leg SSO / IEF fallback' if x['pan'] else 'IEF fallback'
    return 'rotation funds' + (' (trend off)' if not x['on0'] else '')
print(f"months {len(rows)} ({rows[0]['mo']} to {rows[-1]['mo']}); strategy negative {len(neg)}, SPY negative {len(sneg)}")
print(f"avg negative month: strategy {np.mean([x['r'] for x in neg]):+.1%}, SPY {np.mean([x['spy'] for x in sneg]):+.1%}; worst: strategy {min(x['r'] for x in rows):+.1%}, SPY {min(x['spy'] for x in rows):+.1%}")
print(f"strategy negative while SPY up: {sum(x['spy'] >= 0 for x in neg)}; SPY negative while strategy up or flat: {sum(x['r'] >= 0 for x in sneg)}; both negative: {sum(x['spy'] < 0 for x in neg)}, of which strategy worse: {sum(x['spy'] < 0 and x['r'] < x['spy'] for x in neg)}")
for lab, k in (('below -5%', -.05), ('below -10%', -.10)): print(f"months {lab}: strategy {sum(x['r'] < k for x in rows)}, SPY {sum(x['spy'] < k for x in rows)}")
cs = {}
for x in neg: a = cs.setdefault(cause(x), [0, 0.0]); a[0] += 1; a[1] += x['r']
print("\ncause                                   months  sum of losses  avg")
for k, (a, b) in sorted(cs.items(), key=lambda z: z[1][1]): print(f"{k:40s}{a:5d}   {b:+8.1%}   {b / a:+.1%}")
tl = sum(x['r'] for x in neg); print(f"\nacross all negative months: trend leg {sum(x['tr'] for x in neg):+.1%}, rotation {sum(x['ro'] for x in neg):+.1%} (sum of monthly points; total {tl:+.1%})")
print(f"negative months by trend state at month start: on {sum(bool(x['on0']) for x in neg)} of {sum(bool(x['on0']) for x in rows)} on-months, off {sum(not x['on0'] for x in neg)} of {sum(not x['on0'] for x in rows)} off-months")
print("\nmonth    strat    SPY   diff | trend  rotat | start: trend SSO% rotation        | switches   | cause")
for x in neg:
    rot = '+'.join(k for k in x['w0'] if k in B.ROT) or 'cash'
    print(f"{x['mo']} {x['r']:+6.1%} {x['spy']:+6.1%} {x['r'] - x['spy']:+6.1%} | {x['tr'] * 100:+5.1f} {x['ro'] * 100:+5.1f} | {'on ' if x['on0'] else 'off'} {x['sso0'] * 100:4.0f}% {rot:15s} | {' '.join(x['flips']):10s} | {cause(x)}")
