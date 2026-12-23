"""Permanent SPY floor inside the strategy (owner 2026-12-22 "Consider a long hold percentage of spy in my strategy").
The core is never below the floor; the shortfall comes from BOXX first, then VIXY, QQQ, TQQQ, QLD (../review_opus_2026_12/tax.py floor()).
SQQQ is never held with a long (owner rule), so any floor switches the SQQQ leg off; 'sq kept' ignores that rule, for information.
After-tax: highest-cost lots, two rate pairs short/long: 33.9/24.9% (24%/15% federal + 9.876% NY) and 55.6/38.6% (top NYC). CAGR after
paying tax on everything at the end. Not modelled: wash sales, Frec losses, dividends' tax, bracket changes."""
import contextlib, io, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'review_opus_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import tax as T
W = ['real 15-26', 'proxy 10-26', 'proxy 01-10']; RATES = {'own': (.33876, .24876), 'top': (.55576, .38576)}
def sqkeep(track, fl):
    live = T.book(track); b = T.floor(track, fl); t = live['sq']; ci = b['names'].index('cash'); x = np.where(t, np.minimum(.25, b['W'][:, ci]), 0.)
    b['W'][:, ci] -= x; b['W'][:, -1] += x; b['key'] = b['key'] + t.astype(np.int64) * 10 ** 9; return b
def mk(n, t): return T.book(t) if n == 'live' else sqkeep(t, .3) if n == '30% sq kept' else T.book(t, sq=0) if n == 'no SQQQ' else T.floor(t, float(n[:-1]) / 100)
ARMS = ['live', 'no SQQQ', '10%', '20%', '30%', '50%', '30% sq kept']
def job(a):
    n, w = a; b = mk(n, T.WIN[w][0]); r = T.run(b, w)[0]; o = {'pre': T.st(r), 'lag': T.st(T.run(b, w, lag=1)[0])['sh']}; yr = np.array([d[:4] for d in T.dates(b, w)])
    o['y'] = {y: (np.prod(1 + r[yr == y]) - 1) * 100 for y in ('2008', '2020', '2022', '2026') if (yr == y).any()}
    for k, (s, l) in RATES.items():
        T.RS, T.RL = s, l; o[k] = T.sim(b, w)
    o['turn'] = o['own']['turn']; return a, {k: ({q: v[q] for q in ('c', 'm', 'lt')} if k in RATES else v) for k, v in o.items()}
if __name__ == '__main__':
    with ProcessPoolExecutor(max_workers=min(os.cpu_count(), 6)) as ex: R = dict(ex.map(job, [(n, w) for n in ARMS for w in W]))
    for w in W:
        print(f'== {w}: pre-tax return/Sharpe/worst drop | Sharpe one day late | turnover x/yr | after-tax return own rates, top rates | long-term share of gains sold | years')
        for n in ARMS:
            o = R[n, w]; p = o['pre']
            print(f"  {n:12} {p['c']*100:5.1f}/{p['sh']:.3f}/{p['m']*100:6.1f} | {o['lag']:.3f} | {o['turn']:4.1f} | {o['own']['c']*100:5.1f} {o['top']['c']*100:5.1f} | {o['own']['lt']*100:3.0f}% | " + ' '.join(f'{y} {v:+.1f}' for y, v in o['y'].items()))
