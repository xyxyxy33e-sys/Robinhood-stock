"""The 20/100 fast read as the SQQQ trigger inside D/E/F (owner 2026-12-18: "What about fast read as indicators").
The fast read is the same six-state classifier on 20/100-day averages. In macro D the book is mostly QLD/TQQQ, not BOXX,
so here SQQQ h is funded from BOXX first and then pro-rata from the other legs, and every arm has a MATCHED CONTROL with the
same funding into T-bills (so "SQQQ helped" is separated from "holding less helped"). Windows as run.py plus the untouched
2001-10 (synthetic SQQQ). Research only."""
import contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import deeper as D
R, HL, H, MC = D.R, D.HL, D.H, D.MC
def triggers(track):
    b, T, sg = D.trig_arrays(track); eff = b['eff']; fast = sg['fast'][0]; macro = sg['macro'][0]
    turned = np.zeros(len(fast), bool)
    for i in range(5, len(fast)): turned[i] = fast[i] == 5 and (fast[i - 5:i] != 5).any()
    return b, {
        'macro D, fast F': (eff == 3) & (fast == 5),
        'macro D, fast E or F': (eff == 3) & np.isin(fast, (4, 5)),
        'macro E, fast F': (eff == 4) & (fast == 5),
        'macro D/E/F, fast F': np.isin(eff, (3, 4, 5)) & (fast == 5),
        'D/E/F, fast turned F in last 5d': np.isin(eff, (3, 4, 5)) & turned,
        'breadth gate AND fast F': T['gb'] & (fast == 5),
        'breadth gate (reference)': T['gb'],
    }
def go(b, t, h, d0, d1, synth, cash_ctrl):
    W = b['W'].copy(); ci = b['names'].index('cash'); x = np.where(t, h, 0.0)
    fromcash = np.minimum(x, np.maximum(W[:, ci], 0)); W[:, ci] -= fromcash; rest = x - fromcash
    oth = [i for i, n in enumerate(b['names']) if n != 'cash']; tot = W[:, oth].sum(1)
    f = np.where(tot > 1e-12, np.maximum(0, 1 - rest / np.maximum(tot, 1e-12)), 1.0)
    W[:, oth] *= f[:, None]
    if cash_ctrl:
        W[:, ci] += x
    else:
        W = np.concatenate([W, x[:, None]], 1)
    sq = R.sq_rets(b['ds'])
    if synth:
        p = H.p; sq = np.where(np.array([d < '2010-02-12' for d in b['ds']]), -3 * p['qqq_tr'] + 4 * p['cash'] - 0.0095 / 252, sq)
    L = b['L'] if cash_ctrl else np.concatenate([b['L'], sq[:, None]], 1)
    key = b['key'] + t.astype(np.int64) * 10 ** 9
    ds = b['ds']; s0 = next(i for i, d in enumerate(ds) if d >= d0); e = max(i for i, d in enumerate(ds) if d <= d1)
    r, _ = MC.run_strategy(W[None, :e + 1], key[None, :e + 1], L[None, :e + 1], s0)
    return HL.stats(r[0]), t[s0:e].mean()
WIN = {'real 2015-26': ('real', '2015-11-02', '2099', False), 'proxy 2010-26': ('proxy', '2010-02-16', '2099', False),
       'untouched 2001-10': ('proxy', '2001-01-02', '2010-02-11', True)}
BT = {w: triggers(v[0]) for w, v in WIN.items()}
base = {}
for w, (tr, d0, d1, sy) in WIN.items():
    b = BT[w][0]; s, _ = go(b, np.zeros(len(b['ds']), bool), 0.0, d0, d1, sy, True); base[w] = s
print('live:', '  '.join(f"{w} {s['c']*100:.1f}% / {s['sh']:.3f} / {s['m']*100:.1f}%" for w, s in base.items()))
print("SQQQ 10%: dSharpe vs live [vs matched T-bill control] (max DD change pp), days on")
for name in BT['real 2015-26'][1]:
    cells = []
    for w, (tr, d0, d1, sy) in WIN.items():
        b, T = BT[w]; s, on = go(b, T[name], 0.10, d0, d1, sy, False); c, _ = go(b, T[name], 0.10, d0, d1, sy, True)
        cells.append(f"{s['sh']-base[w]['sh']:+.3f} [{s['sh']-c['sh']:+.3f}] ({(s['m']-base[w]['m'])*100:+.1f}) {on*100:.1f}%")
    print(f"  {name:34} " + ' | '.join(cells))
