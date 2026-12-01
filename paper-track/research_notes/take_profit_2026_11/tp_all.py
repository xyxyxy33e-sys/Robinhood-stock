import os
"""Take-profit (sell on the intraday HIGH) exits for every sell-on-rise rule. Research only.
Live design = harness_live.build(track, vixy_source='old') (live code untouched).
Hypothetical-state engine: for a price p on day t, re-evaluate the whole signal chain (50/200 + 20/100 hysteresis states with
the one-step update from the t-1 memory, SMAs incl. p, trim v2 held votes, D gate, buffered D zone) with MC.target_weights."""
import sys, csv, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch, harness_live as HL
import numpy as np
from harness_live import H, MC, S
COST = MC.COST; GX = np.array(S.GROSS_EXPOSURE); LEV = np.array([1.0, 3.0, 2.0, 0.0])
PD = H.PD; T = len(PD); Q0 = HL.Q0
sg = HL.signals(False, True)[0]            # proxy-axis signals (L1 off, as live)
cfg = dict(H.CUR, a_base=(0.40, 0.60), gross_cap=None, vol_target=S.VOL_TARGET_PA)
BUF = cfg['d_buffer']; CAP = S.GROSS_CAP
sma = {n: MC._sma(Q0[None], n)[0] for n in (20, 50, 100, 150, 200)}

# ---- recorded memories of the real (close-based) run
def hist(sn, ln, buf=0.01):
    s1 = np.zeros(T, bool); s2 = np.zeros(T, bool); a = b = False
    for t in range(ln - 1, T):
        v = Q0[t]
        a = True if v > sma[sn][t]*(1+buf) else (False if v < sma[sn][t]*(1-buf) else a)
        b = True if v > sma[ln][t]*(1+buf) else (False if v < sma[ln][t]*(1-buf) else b)
        s1[t] = a; s2[t] = b
    return s1, s2
s1m, s2m = hist(50, 200); s1f, s2f = hist(20, 100)
def letter(a, b, cross): return np.where(a & b & cross, 0, np.where(a & b, 1, np.where(a, 2, np.where(b, 3, np.where(cross, 4, 5)))))
assert (letter(s1m, s2m, sma[50] > sma[200])[199:] == sg['macro'][0][199:]).all()
gp = {n: Q0/sma[n]-1 for n in (100, 150, 200)}
ina_r = sg['eff'][0] == 0
hrec = np.zeros(T, np.int8); grec = np.zeros(T, int); h = 0; gn = 0
votes = sg['votes'][0]
for t in range(T):
    gn = 0 if ina_r[t] else gn+1
    if (not ina_r[t]) and gn > S.A_SPELL_GAP_CARRY: h = 0
    hi15 = Q0[t] >= Q0[max(0, t-14):t+1].max(); raw = votes[t]
    nh = raw if raw > h else (h-1 if (h > raw and hi15) else h)
    if ina_r[t]: h = nh
    hrec[t] = h; grec[t] = gn
assert (np.where(ina_r, hrec, 0) == sg['held'][0]).all()
zb = MC._zone(sg, cfg)[0]; effr = sg['eff'][0]
cur = 0; chist = np.zeros(T, int)
g1, g2 = gp[100], gp[150]
for t in range(T):
    ok = effr[t] == 3 and not np.isnan(g1[t]) and not np.isnan(g2[t]); a, c = g1[t], g2[t]
    if cur == 1: nxt = (3 if c < -BUF else 2) if a < -BUF else 1
    elif cur == 2: nxt = 1 if a > BUF else (3 if c < -BUF else 2)
    elif cur == 3: nxt = (1 if a > BUF else 2) if c > BUF else 3
    else: nxt = sg['zone'][0][t]
    cur = nxt if ok else 0; chist[t] = cur
assert (np.where(effr == 3, chist, sg['zone'][0])[250:] == zb[250:]).all()
sh1 = lambda x: np.concatenate([x[:1], x[:-1]])
P_s1m, P_s2m, P_s1f, P_s2f, P_h, P_gn, P_cur = map(sh1, (s1m, s2m, s1f, s2f, hrec, grec, chist))

def cap(w4):
    g = (w4*GX).sum(-1); return w4*np.where(g > CAP, CAP/np.maximum(g, 1e-12), 1.0)[..., None]
def hyp(p):
    """state chain + risky weights (T,4) if day t's price were p[t] (vol of the close-based run)."""
    d = lambda n: sma[n] + (p-Q0)/n
    def cls(s1p, s2p, sn, ln):
        a = np.where(p > d(sn)*1.01, True, np.where(p < d(sn)*0.99, False, s1p))
        b = np.where(p > d(ln)*1.01, True, np.where(p < d(ln)*0.99, False, s2p))
        return letter(a, b, d(sn) > d(ln))
    mac = cls(P_s1m, P_s2m, 50, 200); fas = cls(P_s1f, P_s2f, 20, 100)
    eff = mac.copy(); eff[(mac == 1) & (fas <= 1)] = 0; eff[(mac == 2) & (fas <= 1)] = 0; eff[(mac == 5) & (fas <= 2)] = 2
    G = {n: p/d(n)-1 for n in (100, 150, 200)}
    with np.errstate(invalid='ignore'):
        vts = sum((G[n] > th).astype(int) for n, th in S.EXTENSION_RULES)
    ina = eff == 0
    gn = np.where(ina, 0, P_gn+1); h0 = np.where((~ina) & (gn > S.A_SPELL_GAP_CARRY), 0, P_h)
    w14 = np.array([Q0[max(0, t-14):t].max() if t > 0 else -1 for t in range(T)]) if not hasattr(hyp, 'w14') else hyp.w14
    hyp.w14 = w14; hi15 = p >= w14
    nh = np.where(vts > h0, vts, np.where((h0 > vts) & hi15, h0-1, h0)); hh = np.where(ina, nh, h0)
    held = np.where(ina, hh, 0).astype(np.int8)
    with np.errstate(invalid='ignore'):
        gb = (mac == 3) & (sg['pct'][0] < S.D_GATE_BREADTH_PCT); gg = (mac == 3) & (G[200] < S.D_GATE_GAP200)
        raw = np.where(G[100] > 0, 1, np.where(G[150] > 0, 2, 3))
        a_, c_ = G[100], G[150]; ok = (eff == 3) & ~np.isnan(a_) & ~np.isnan(c_)
        nxt = np.where(P_cur == 1, np.where(a_ < -BUF, np.where(c_ < -BUF, 3, 2), 1),
              np.where(P_cur == 2, np.where(a_ > BUF, 1, np.where(c_ < -BUF, 3, 2)),
              np.where(P_cur == 3, np.where(c_ > BUF, np.where(a_ > BUF, 1, 2), 3), raw)))
    z = np.where(ok, nxt, raw)
    return eff, held, gb | gg, z, wts(eff, held, gb | gg, z)
def wts(eff, held, gate, z):
    s = dict(eff=eff[None], eff_slow=eff[None], held=held[None].astype(np.int8), gate=gate[None], gate_b=gate[None], gate_g=gate[None],
             vol=sg['vol'], vol10=sg['vol10'], zone=z[None], votes=sg['votes'])
    s[('_zone_b', BUF, cfg['fast'])] = z[None]
    return cap(MC.target_weights(s, cfg)[0][:, :4])
# validation: p = close reproduces the close-based chain
e0, h0_, g0, z0, W0 = hyp(Q0.copy()); v = slice(300, T)
assert (e0[v] == effr[v]).all() and (h0_[v] == sg['held'][0][v]).all() and (g0[v] == sg['gate'][0][v]).all()
assert (np.where(e0 == 3, z0, 0)[v] == np.where(effr == 3, zb, 0)[v]).all()
print('hyp(p=close) reproduces eff/held/gate/zone on all days >= 300')
Wref = wts(sh1(effr), sh1(sg['held'][0]), sh1(sg['gate'][0]), sh1(zb))     # previous state, today's vol
gate_p, held_p, eff_p, z_p = sh1(sg['gate'][0]), sh1(sg['held'][0]), sh1(effr), sh1(zb)
Wcl = W0

# ---- OHLC on the normalised axis
_m = {r['d']: r for r in csv.DictReader(open(MC.DATA + '/qqq_ohlc.csv'))}
Hh = HL.highs(True)[0]
Oo = np.array([float(_m[d]['o']) if d in _m else np.nan for d in PD])*HL._scale
Cprev = sh1(Q0)
valid = np.arange(T) >= 300
print('days with a high:', int((~np.isnan(Hh)).sum()), ' days without an open (fill at line):', int(np.isnan(Oo).sum()))
LET = 'ABCDEF'

def l1(x): return np.abs(x).sum(-1) + np.abs(x.sum(-1))        # incl. the cash leg

def scan(allowed, N=200):
    """staged take-profit scan; allowed subset of {'T2','T3','X'}. Returns dict of per-day arrays."""
    e_, h_, g_, z_, W_flat = hyp(np.where(np.isnan(Cprev), Q0, Cprev))
    drift = (W_flat*GX).sum(-1) < (Wref*GX).sum(-1) - 1e-9        # sell would happen at a flat price (SMA drift / breadth), not on a rise
    run = Wref.copy(); extra = np.zeros(T); cost = np.zeros(T); nst = np.zeros(T, int)
    cats = [[] for _ in range(T)]
    for k in range(1, N+1):
        p = Cprev + (Hh-Cprev)*k/N
        eff, held, gate, z, Wk = hyp(np.where(np.isnan(p), Q0, p))
        cat = np.full(T, '', dtype=object)
        t2 = (eff_p == 0) & (eff == 0) & (held > held_p)
        t3 = (eff_p == 3) & (eff == 3) & ~gate_p & ~gate & (z < z_p)
        cat = np.where(t2, 'T2', np.where(t3, 'T3', np.where(eff_p == 3, 'XD', np.where(eff_p == 2, 'XC', 'XO'))))
        red = ((Wk*GX).sum(-1) < (run*GX).sum(-1) - 1e-9) & valid & ~np.isnan(Hh) & ~np.isnan(Cprev) & (p <= Hh+1e-12) & ~drift
        ok = red & np.isin(cat, list(allowed))
        if not ok.any(): continue
        F = np.where(np.isnan(Oo), p, np.maximum(Oo, p)); F = np.minimum(F, Hh)
        D = np.where(ok[:, None], Wk-run, 0.0)
        extra += (D*LEV).sum(-1)*(Q0-F)/Cprev*ok
        cost += COST*l1(D); nst += ok
        for t in np.nonzero(ok)[0]:
            lab = cat[t] if cat[t][0] != 'X' else f'{LET[eff_p[t]]}>{LET[eff[t]]}'
            cats[t].append(lab)
        run = np.where(ok[:, None], Wk, run)
    hit = nst > 0
    fin = l1(Wcl-run); base = l1(Wcl-Wref)
    cost = np.where(hit, cost + COST*(fin-base), 0.0)
    trd = np.where(hit, nst + (fin > 1e-9) - (base > 1e-9), 0)
    false = hit & (base < 1e-9)
    return dict(extra=np.where(hit, extra, 0.0), cost=cost, trd=trd, hit=hit, false=false, cats=cats)

# ---- T1 deep-E exit (panel level: needs the panel's deep leg weight)
d200 = 200*sma[200]-Q0; L96 = 0.96*d200/200/(1-0.96/200)     # p = 0.96*SMA200(incl p)
def t1(b, off):
    di = b['names'].index('qqq'); W = b['W']; n = W.shape[0]
    wprev = np.concatenate([[0], W[:-1, di]]); wnow = W[:, di]
    sl = slice(off, off+n)
    Hs, Os, Cs, Cp, L = Hh[sl], Oo[sl], Q0[sl], Cprev[sl], L96[sl]
    hit = (wprev > 1e-9) & (Hs >= L) & ~np.isnan(Hs)
    F = np.where(np.isnan(Os), L, np.maximum(Os, L)); F = np.minimum(F, Hs)
    extra = np.where(hit, -wprev*(Cs-F)/Cp, 0.0)
    false = hit & (wnow > 1e-9)
    cost = np.where(false, COST*4*wprev, 0.0); trd = np.where(false, 2, 0)
    return dict(extra=extra, cost=cost, trd=trd, hit=hit, false=false, cats=[['T1']]*n)

# ---- run
scans = {k: scan(a) for k, a in (('T2', {'T2'}), ('T3', {'T3'}), ('XD', {'XD'}), ('XC', {'XC'}), ('XO', {'XO'}), ('ALLX', {'T2', 'T3', 'XD', 'XC', 'XO'}))}
out = []
def P(s=''): print(s); out.append(s)
def fwd5(hit_false, tix, off):   # avg forward 5d QQQ return after a TRUE trigger (day index in proxy axis)
    idx = [t+off for t in tix if t+off+5 < T]
    return np.mean([Q0[t+5]/Q0[t]-1 for t in idx])*100 if idx else float('nan')
for track, d0 in (('real', '2015-11-02'), ('proxy', '2001-01-02')):
    b = HL.build(track, vixy_source='old'); ds = b['ds']; off = H.OFF if track == 'real' else 0
    det = HL.run_live_detail(track, vixy_source='old'); r0 = det['r']; s0 = det['s0']; yrs = len(r0)/252
    n = len(ds); day = s0+1+np.arange(len(r0))
    sl = slice(off, off+n)
    V = {'T1': t1(b, off)}
    for k, s in scans.items():
        V[k] = {kk: (vv[sl] if kk != 'cats' else vv[sl]) for kk, vv in s.items()}
    def combine(parts):
        e = sum(V[p]['extra'] for p in parts); c = sum(V[p]['cost'] for p in parts); tr = sum(V[p]['trd'] for p in parts)
        return (1+r0)*(1+e[day])-1-c[day], det['tpy']+tr[day].sum()/yrs
    rows = [('V0 close (baseline)', []), ('T1 deep-E exit', ['T1']), ('T2 A trim', ['T2']), ('T3 D ladder', ['T3']),
            ('XD D->A/B/C on rise', ['XD']), ('XC C->B/A on rise', ['XC']), ('XO other', ['XO']), ('ALL (T1+T2+T3+X*)', ['T1', 'ALLX'])]
    P(f'=== {track.upper()} panel {ds[s0+1]}..{ds[-1]}  ({len(r0)} sessions), 2bp one-way, live design harness_live(vixy_source=old)')
    P(f"{'variant':28}{'CAGR':>7}{'Sharpe':>8}{'maxDD':>8}{'tr/yr':>7}")
    for nm, parts in rows:
        if parts: r, tpy = combine(parts)
        else: r, tpy = r0, det['tpy']
        st = HL.stats(r)
        P(f"{nm:28}{st['c']*100:6.1f}%{st['sh']:8.3f}{st['m']*100:7.1f}%{tpy:7.1f}")
    P('  triggers (sessions >= s0): count / false touches (close back, rebuy) / true / avg fwd-5d QQQ ret after true')
    for key in ('T1', 'T2', 'T3', 'XD', 'XC', 'XO'):
        v = V[key]; m = np.zeros(n, bool); m[s0+1:] = True
        hit = v['hit'] & m; fl = v['false'] & m; tr = hit & ~fl
        tix = np.nonzero(tr)[0]
        P(f"   {key:3} {int(hit.sum()):4d} / {int(fl.sum()):4d} / {int(tr.sum()):4d}   fwd5d {fwd5(None, tix, off):6.2f}%")
        if key[0] == 'X' and hit.sum():
            from collections import Counter
            c = Counter(l for t in np.nonzero(hit)[0] for l in V[key]['cats'][t])
            P('       X breakdown (stages):', ) ; P('       ' + str(dict(c)))
    P()
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tp_all.log'), 'w').write('\n'.join(out)+'\n')
