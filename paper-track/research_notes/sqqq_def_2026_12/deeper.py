"""Deeper look at SQQQ on D-gated days (owner 2026-12-18: "Look deeper").
A. which half of the gate carries it (breadth pct < 0.20 vs 200-day gap < +2%), per window incl. the untouched 2001-10;
B. stricter gate thresholds as the SQQQ trigger (looser ones only add days with no cash to fund it);
C. what QQQ does after gate-day closes (next 1/5/10 sessions) by era, against ungated D days and all days;
D. per-spell P&L t-stat; E. an older untouched test on the NASDAQ-100 index 1987-2000 (gap half only: no breadth data then).
Research only."""
import contextlib, io, os, sys, csv, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import run as R
HL, H, MC, S = R.HL, R.H, R.MC, R.S
DATA = os.path.join(R.PT, '..', 'data')
def trig_arrays(track):
    b = HL.build(track, vixy_source='old'); sgp, sgr = HL.signals(HL.DEFAULTS['l1'], HL.DEFAULTS['use_live_highs'])
    sg = sgr if track == 'real' else sgp; effD = b['eff'] == 3
    pct = sg['pct'][0]; g200 = sg['gaps'][200][0]
    return b, dict(gate=effD & b['gate'], gb=effD & sg['gate_b'][0], gg=effD & sg['gate_g'][0],
                   b15=effD & b['gate'] & (pct < 0.15), g10=effD & b['gate'] & (g200 < 0.01), g00=effD & b['gate'] & (g200 < 0.0)), sg
def pnl(b, t, h, d0, d1='2099', synth=False):
    W = b['W'].copy(); ci = b['names'].index('cash'); x = np.where(t, np.minimum(h, np.maximum(W[:, ci], 0)), 0.0)
    W[:, ci] -= x; W = np.concatenate([W, x[:, None]], 1); sq = R.sq_rets(b['ds'])
    if synth:
        p = H.p; sq = np.where(np.array([d < '2010-02-12' for d in b['ds']]), -3 * p['qqq_tr'] + 4 * p['cash'] - 0.0095 / 252, sq)
    L = np.concatenate([b['L'], sq[:, None]], 1); key = b['key'] + t.astype(np.int64) * 10 ** 9
    ds = b['ds']; s0 = next(i for i, d in enumerate(ds) if d >= d0); e = max(i for i, d in enumerate(ds) if d <= d1)
    r, _ = MC.run_strategy(W[None, :e + 1], key[None, :e + 1], L[None, :e + 1], s0)
    r0, _ = MC.run_strategy(b['W'][None, :e + 1], b['key'][None, :e + 1], b['L'][None, :e + 1], s0)
    return HL.stats(r[0])['sh'] - HL.stats(r0[0])['sh'], r[0] - r0[0], ds[s0 + 1:e + 1], t[s0:e]
print('A/B. dSharpe vs live, SQQQ 10% (days on)')
br, Tr, sgr = trig_arrays('real'); bp, Tp, sgp = trig_arrays('proxy')
for k, lab in (('gate', 'gate (live: breadth OR gap)'), ('gb', 'breadth half only'), ('gg', '200-day gap half only'),
               ('b15', 'gate and breadth pct < 0.15'), ('g10', 'gate and gap < +1%'), ('g00', 'gate and gap < 0%')):
    a, _, _, ta = pnl(br, Tr[k], 0.10, '2015-11-02'); c, _, _, tc = pnl(bp, Tp[k], 0.10, '2010-02-16')
    u, _, _, tu = pnl(bp, Tp[k], 0.10, '2001-01-02', '2010-02-11', synth=True)
    print(f"  {lab:30} real15 {a:+.3f} ({ta.mean()*100:.1f}%)  proxy10 {c:+.3f} ({tc.mean()*100:.1f}%)  untouched01-10 {u:+.3f} ({tu.mean()*100:.1f}%)")
print('\nC. QQQ after gate-day closes (proxy axis: QQQ price; mean % / share down)')
p = H.p; ds = p['dates']; q = np.cumprod(1 + p['qqq']); macroD = sgp['macro'][0] == 3; gate = Tp['gate']
for era, a, z in (('2001-10', '2001-01-01', '2010-02-11'), ('2010-15', '2010-02-12', '2015-10-31'), ('2015-26', '2015-11-01', '2099')):
    m = np.array([a <= d <= z for d in ds])
    for n in (1, 5, 10):
        fw = np.r_[q[n:] / q[:-n] - 1, np.full(n, np.nan)]
        def st(mask):
            v = fw[mask & m & ~np.isnan(fw)]; return f"{v.mean()*100:+5.2f}% / {np.mean(v < 0)*100:3.0f}% down (n {len(v)})" if len(v) else 'n/a'
        print(f"  {era} next {n:2d}d: gate days {st(gate)} | D not gated {st(macroD & ~gate)} | all days {st(np.ones(len(ds), bool))}")
print('\nD. spells (real 2015-26 and untouched 2001-10, SQQQ 10%)')
for lab, (b, t, d0, d1, sy) in {'real15': (br, Tr['gate'], '2015-11-02', '2099', False), 'untouched01-10': (bp, Tp['gate'], '2001-01-02', '2010-02-11', True)}.items():
    _, dr, dd, tt = pnl(b, t, 0.10, d0, d1, synth=sy); sp = []; cur = None
    for i in range(len(tt)):
        if tt[i] and cur is None: cur = 0.0
        if cur is not None:
            cur += dr[i]
            if not tt[i]: sp.append(cur); cur = None
    v = np.array(sp); print(f"  {lab}: {len(v)} spells, mean {v.mean()*100:+.3f} pp, t {v.mean()/v.std(ddof=1)*np.sqrt(len(v)):+.2f}, positive {np.mean(v>0)*100:.0f}%")
print('\nE. NASDAQ-100 index 1987-2000, gap half of the gate (macro D and close < 2% over the 200-day); synthetic -3x, cash = 3m T-bill')
nd = {r['d']: float(r['c']) for r in csv.DictReader(open(os.path.join(DATA, 'NDX_index_daily.csv')))}
tb = {r[0]: float(r[1]) for r in list(csv.reader(open(os.path.join(DATA, 'dgs3mo_full.csv'))))[1:] if r[1] not in ('', '.')}
dsn = sorted(nd); px = {d: nd[d] for d in dsn}
st_ = S.compute_states(dsn, px); fa = S.compute_fast_states(dsn, px); gp = S.compute_extension_gaps(dsn, px)
v = np.array([px[d] for d in dsn]); r1 = np.r_[0, v[1:] / v[:-1] - 1]; tbd = sorted(tb); rf = []; j = 0; last = 0.0
for d in dsn:
    while j < len(tbd) and tbd[j] <= d: last = tb[tbd[j]]; j += 1
    rf.append(last / 100 / 252)
rf = np.array(rf)
eff = [S.effective_state(s, fa[d]) for s, d in zip(st_, dsn)]
g = np.array([e == 'D' and (gp[d].get(200) is not None and gp[d][200] < 0.02) for e, d in zip(eff, dsn)])
for a, z in (('1987-01-01', '2000-12-31'), ('1987-01-01', '1994-12-31'), ('1995-01-01', '2000-12-31')):
    m = np.array([a <= d <= z for d in dsn])
    hold = np.r_[False, g[:-1]] & m                  # signal at close t, held on t+1
    ex = -3 * (r1 - rf) - 0.0095 / 252               # SQQQ-like excess over cash
    sp = []; cur = None
    for i in range(len(dsn)):
        if hold[i] and cur is None: cur = 0.0
        if cur is not None:
            cur += 0.10 * ex[i]
            if not hold[i]: sp.append(cur); cur = None
    s = np.array(sp)
    print(f"  {a[:4]}-{z[:4]}: gap-gate days {hold.sum()} ({hold[m].mean()*100:.1f}%), 10% SQQQ excess {s.sum()*100:+.2f} pp total over {len(s)} spells, "
          f"t {s.mean()/s.std(ddof=1)*np.sqrt(len(s)) if len(s) > 2 else float('nan'):+.2f}; next-day NDX on those days {r1[hold].mean()*100:+.3f}%")
