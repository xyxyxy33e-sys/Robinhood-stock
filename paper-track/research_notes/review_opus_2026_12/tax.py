"""After-tax comparison. Lot simulator: highest-cost lots first, NYC top bracket 55.576% short / 38.576% long (rates as in
research_notes/tax_2026_11, from memory of 2025-26 law), VIXY 60/40, losses net within the year and carry forward, tax paid on
the first session from 15 April. Not modelled: wash sales, dividend tax, $3k offset, T-bill state exemption. Not tax advice."""
import datetime as dt
from lib import *
from tests import ARMS
RS, RL = .55576, .38576
def tax_year(s, l, cs, cl):
    s += cs; l += cl
    if s < 0 < l: x = s + l; s, l = (0., x) if x >= 0 else (x, 0.)
    elif l < 0 < s: x = s + l; s, l = (x, 0.) if x >= 0 else (0., x)
    return max(s, 0) * RS + max(l, 0) * RL, min(s, 0.), min(l, 0.)
def merge(b):
    n = b['names']; u = list(dict.fromkeys(n)); W = np.stack([b['W'][:, [i for i, x in enumerate(n) if x == k]].sum(1) for k in u], 1)
    return u, W, np.stack([b['L'][:, n.index(k)] for k in u], 1)
def sim(b, win, taxed=True, band=.05, cost=None):
    cost = MC.COST if cost is None else cost
    names, W, L = merge(b); key = b['key']; ds = b['ds']; _, d0, d1 = WIN[win]
    s0 = next(i for i, d in enumerate(ds) if d >= d0); e = max(i for i, d in enumerate(ds) if d <= d1)
    od = [dt.date.fromisoformat(d).toordinal() for d in ds]; k = len(names); vi = names.index('vixy')
    lots = [[] for _ in range(k)]; G = {}; nav = []; cs = cl = 0.; paid = 0.; turn = 0.; drag = cost; stg = ltg = 0.
    def sell(j, usd, t):
        nonlocal stg, ltg
        y = G.setdefault(ds[t][:4], [0., 0.]); lots[j].sort(key=lambda q: q[1] / q[0])
        while usd > 1e-14 and lots[j]:
            q = lots[j][-1]; f_ = min(1., usd / q[0]); g = f_ * (q[0] - q[1]); usd -= f_ * q[0]
            if j == vi: y[0] += .4 * g; y[1] += .6 * g; stg += max(.4 * g, 0); ltg += max(.6 * g, 0)
            elif od[t] - q[2] > 365: y[1] += g; ltg += max(g, 0)
            else: y[0] += g; stg += max(g, 0)
            if f_ >= 1 - 1e-12: lots[j].pop()
            else: q[0] *= 1 - f_; q[1] *= 1 - f_
    for j in range(k):
        if W[s0, j] > 0: lots[j].append([W[s0, j], W[s0, j], od[s0]])
    for t in range(s0, e):
        v = np.array([sum(q[0] for q in x) for x in lots]); N = v.sum()
        if t > s0:
            h = v / N; tg = W[t]; dr = np.abs(tg - h).sum(); drag = 0.
            if key[t] != key[t - 1] or dr > band or ((tg == 0) & (h > S.ZERO_LEG_EPS)).any():
                turn += dr / 2; drag = cost * dr
                for j in range(k):
                    x = (tg[j] - h[j]) * N
                    if x < 0: sell(j, -x, t)
                for j in range(k):
                    x = (tg[j] - h[j]) * N
                    if x > 1e-14: lots[j].append([x, x, od[t]])
            y0 = str(int(ds[t][:4]) - 1)
            if taxed and ds[t][5:] >= '04-15' and y0 in G and not G[y0][2:]:
                due, cs, cl = tax_year(*G[y0][:2], cs, cl); G[y0].append('paid')
                if due > 0:
                    v = np.array([sum(q[0] for q in x) for x in lots])
                    for j in range(k): sell(j, due * v[j] / v.sum(), t)
                    paid += due
        for j in range(k):
            m = (1 + L[t + 1, j]) * (1 - drag)
            for q in lots[j]: q[0] *= m
        nav.append(sum(q[0] for x in lots for q in x))
    end = nav[-1]
    if taxed:
        s_, l_ = 0., 0.
        for y in sorted(G):
            if not G[y][2:]:
                a, c = G[y][:2]
                if y == ds[e][:4]:
                    s_, l_ = a, c
                else: due, cs, cl = tax_year(a, c, cs, cl); end -= due
        for j in range(k):
            for q in lots[j]:
                g = q[0] - q[1]
                if od[e] - q[2] > 365: l_ += g
                else: s_ += g
        end -= tax_year(s_, l_, cs, cl)[0]
    n = np.array(nav); pk = np.maximum.accumulate(np.r_[1, n])[1:]; r = n / np.r_[1, n[:-1]] - 1
    return dict(c=end ** (252 / len(n)) - 1, m=(n / pk - 1).min(), turn=turn / (len(n) / 252), lt=ltg / max(stg + ltg, 1e-9), r=r, sh=r.mean() / r.std() * 252 ** .5)
def floor(track, fl=.30):
    def hk(b, sg):
        W = b['W']; n = b['names']; add = np.maximum(0, fl - W[:, 0])
        for j in [n.index('cash'), n.index('vixy')] + [i for i, x in enumerate(n) if x == 'qqq'] + [1, 2]:
            x = np.minimum(add, W[:, j]); W[:, j] -= x; W[:, 0] += x; add = add - x
    return book(track, hook=hk)
def simple(track, row, vt=True, hold=False):
    def hk(b, sg):
        W = b['W']; n = b['names']; up = np.isin(sg['macro'][0], (0, 1, 3)) | hold
        v = np.fmax(sg['vol'][0], sg['vol10'][0]); m = np.minimum(1, .2 / v) if vt else np.ones(len(v))
        g = row[0] + 3 * row[1] + 2 * row[2]; m = np.minimum(m, 2 / g) if vt else m
        W[:] = 0
        for j in range(3): W[:, j] = np.where(up, row[j] * m, 0.)
        W[:, n.index('cash')] = 1 - W[:, :3].sum(1); b['key'] = np.repeat(0, len(W)) + up.astype(np.int64)
    return book(track, hook=hk, sq=0)
def qqq_hold(track):
    pn = H.pr if track == 'real' else H.p; return book(track, sq=0, core={t: (H.pr if t == 'real' else H.p)['qqq'] + .006 / 252 for t in ('real', 'proxy')},
                                                       hook=lambda b, sg: (b['W'].__setitem__(slice(None), np.eye(b['W'].shape[1])[0]), b['key'].fill(0)))
from tests import ALL
T2 = ('real', 'proxy')
X = {n: v for n, v in ARMS.items() if n[0] in 'l1236'}
X['1+2+3 together'] = ({t: book(t, **ALL) for t in T2}, {}); X['1+2+3 + band 15%'] = (X['1+2+3 together'][0], dict(band=.15))
X['no fast overlay'] = ({t: book(t, cur=dict(fast=False)) for t in T2}, {}); X['no extension trim'] = ({t: book(t, cur=dict(trim='none')) for t in T2}, {})
X['30% permanent SPY floor'] = ({t: floor(t) for t in T2}, {}); X['no vol target'] = ({t: book(t, vol_target=99.) for t in T2}, {})
X['200d in/out, 40/60 SPY/TQQQ + vol'] = ({t: simple(t, (.4, .6, 0)) for t in T2}, {})
X['200d in/out, 50/50 SPY/QLD, no vol'] = ({t: simple(t, (.5, 0, .5), vt=False) for t in T2}, dict(band=.15))
X['200d in/out, SPY only'] = ({t: simple(t, (1, 0, 0), vt=False) for t in T2}, {})
X['SPY held'] = ({t: simple(t, (1, 0, 0), vt=False, hold=True) for t in T2}, {}); X['QQQ held'] = ({t: qqq_hold(t) for t in T2}, {})
if __name__ == '__main__':
    b = X['live'][0]
    for w in ('real 15-26', 'proxy 01-10'): print('check, untaxed lot path vs engine, max daily diff', w, np.abs(sim(b[WIN[w][0]], w, taxed=False)['r'] - run(b[WIN[w][0]], w)[0]).max())
    print(f"{'arm':36} real 15-26: pre CAGR/Sh -> after-tax CAGR(liq)/maxDD | one-way turnover x/yr | LT share || proxy 01-10 same || proxy 10-15 after-tax")
    for n, (b, kw) in X.items():
        o = []
        for w in ('real 15-26', 'proxy 01-10', 'proxy 10-15'):
            a, p = sim(b[WIN[w][0]], w, **kw), sim(b[WIN[w][0]], w, taxed=False, **kw)
            o.append(f"{p['c']*100:5.1f}/{p['sh']:.2f} -> {a['c']*100:5.1f}/{a['m']*100:5.1f} | {p['turn']:4.1f} | {a['lt']*100:3.0f}%")
        print(f'{n:36}', ' || '.join(o), flush=True)
