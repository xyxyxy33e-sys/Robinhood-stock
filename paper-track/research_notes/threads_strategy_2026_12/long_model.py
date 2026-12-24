"""Part B: ~3 years of the last half hour (SPX 15:30 -> official close, Jan 2024 - Dec 2026) with MODELLED option prices.
Option price = normal-distribution value with expected move = C * VIX1D(15:30); C is fitted to the five sessions of real SPXW prices.
Real bid/ask, smile and fills are not in this part. Research only."""
import csv, os, sys, io, contextlib, math, json
import numpy as np
from real_options import O, SPX, FEE, HALF
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '../../../data')
rows = [r for r in csv.DictReader(open(f'{HERE}/spx_1530.csv')) if r['vix1d_1530'] and r['s1000']]
D = np.array([r['date'] for r in rows]); g = lambda k: np.array([float(r[k]) for r in rows])
PC, S10, S14, S, CL, V = map(g, ('prev_close', 's1000', 's1430', 's1530', 'close', 'vix1d_1530'))
Phi = np.vectorize(lambda x: .5 * (1 + math.erf(x / 2 ** .5))); phi = lambda x: np.exp(-x * x / 2) / (2 * np.pi) ** .5
def price(s, k, cp, sd):                      # cp +1 call, -1 put; sd in points
    m = cp * (s - k); return m * Phi(m / sd) + sd * phi(m / sd)
R2 = (2 / np.pi) ** .5
# --- fit C: straddle / (S * VIX1D) from real prices, corrected for the strike not being exactly at the money
fit = []
for d in O:
    i = list(D).index(d); s = SPX[d]['15:30']; k = round(s / 5) * 5; tgt = O[d][('C', k)]['15:30'][0] + O[d][('P', k)]['15:30'][0]
    lo, hi = .1, 60.
    for _ in range(60):
        m = (lo + hi) / 2; lo, hi = (m, hi) if price(s, k, 1, m) + price(s, k, -1, m) < tgt else (lo, m)
    fit.append(lo / (s * V[i]))
mv = np.abs(CL - S); C5 = float(np.mean(fit)); NAIVE = '--naive' in sys.argv
# naive: C5 everywhere (makes blind buying of BOTH sides profitable in 2024-25, i.e. too cheap: long_model_naive_pricing.log).
# default: fair price, no look-ahead: the average |move| / (S*VIX1D) of the previous 250 sessions (min 60).
q_ = mv / (S * V) / R2; W0 = 60
Cx = np.array([q_[max(0, i - 250):i].mean() if i >= W0 else np.nan for i in range(len(S))])
SM = {0: 1., 5: 1., 10: 1.} if NAIVE else {0: 1., 5: 1.035, 10: 1.18}      # real / model premium on the five sessions
SD = (C5 if NAIVE else Cx) * S * V
if not NAIVE: D, PC, S10, S14, S, CL, V, mv, SD = (x[W0:] for x in (D, PC, S10, S14, S, CL, V, mv, SD))
TR, HO = D < '2026-01-01', D >= '2026-01-01'
SIG = {'always call': np.ones(len(S)), 'always put': -np.ones(len(S)), 'follow the day': np.sign(S - PC), 'fade the day': -np.sign(S - PC),
       'follow last hour': np.sign(S - S14), 'fade last hour': -np.sign(S - S14), 'follow first half hour': np.sign(S10 - PC)}
def trade(sig, otm, cm=1., win=None):
    k = np.round((S + sig * otm) / 5) * 5; a = np.maximum(price(S, k, sig, SD * cm) * SM[otm], .05) + HALF + FEE
    return np.maximum(sig * (CL - k), 0) / a, a
def met(r):
    n = np.cumprod(1 + r); return (n[-1] ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, (n / np.maximum.accumulate(np.r_[1, n])[1:] - 1).min() * 100
def boot(x, B=4000):
    rng = np.random.default_rng(0); b = x[rng.integers(0, len(x), (B, len(x)))].mean(1); return np.percentile(b, [5, 95])
rf = {r['observation_date']: float(r['DGS3MO']) for r in csv.DictReader(open(f'{DATA}/dgs3mo.csv')) if r['DGS3MO'] not in ('', '.')}
CASH = np.array([rf[max(x for x in list(rf)[-900:] if x <= d)] for d in D]) / 25200
if __name__ == '__main__':
    print(len(D), 'sessions', D[0], D[-1], '| C fits', [f'{x * 1e4:.2f}e-4' for x in fit])
    print('model vs real 15:30 premiums, points:')
    for o in (5, 10):
        a = []; b = []
        for d in O:
            i = list(D).index(d); s = SPX[d]['15:30']
            for cp in (1, -1):
                k = round((s + cp * o) / 5) * 5; q = O[d].get(('C' if cp > 0 else 'P', k), {}).get('15:30')
                if q: a.append(q[0]); b.append(float(price(s, k, cp, C5 * s * V[i])))
        print(f'  ~{o} OTM real mean {np.mean(a):.2f} model mean {np.mean(b):.2f}')
    print('average move paid for vs delivered (pts):', {n: (round((SD * R2)[m].mean(), 2), round(mv[m].mean(), 2)) for n, m in (('2024-25', TR), ('2026', HO))}, ' ratio of sums', round(mv.sum() / (SD * R2).sum(), 2))
    print('\nmoney back per $1 of premium (average trade); tune = 2024-25, held back = 2026')
    print(f"{'signal':24}{'strike':>7}{'tune':>7}{'held':>7}{'all':>7}  90% range(all)   win%   options 20% dearer / cheaper")
    for n, sg in SIG.items():
        sg = np.where(sg == 0, 1, sg)
        for o in (0, 5, 10):
            x, a = trade(sg, o); lo, hi = boot(x)
            print(f'{n:24}{"ATM" if not o else f"+{o}":>7}{x[TR].mean():7.2f}{x[HO].mean():7.2f}{x.mean():7.2f}   {lo:.2f}..{hi:.2f}   {(x > 1).mean() * 100:5.0f}   {trade(sg, o, 1.2)[0].mean():.2f} / {trade(sg, o, .8)[0].mean():.2f}')
    print('\nhow often must the direction call be right? (coin-weighted oracle: picks the side SPX actually goes with probability p)')
    up = np.where(CL >= S, 1., -1.)
    for o in (0, 5, 10):
        w = trade(up, o)[0].mean(); l = trade(-up, o)[0].mean(); print(f'  +{o}: always right {w:.2f}, always wrong {l:.2f}, break-even accuracy {(1 - l) / (w - l) * 100:.0f}%')
    print('hit rate of simple signals:', {n: f'{(np.where(s == 0, 1, s) == up).mean() * 100:.0f}%' for n, s in SIG.items()})
