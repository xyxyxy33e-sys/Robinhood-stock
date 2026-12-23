"""VGT as the core in the current design (owner 2026-12-22 "Test vgt as core"). Only the core fund changes.
usage: vgt_core.py <Yahoo chart json for VGT, adjclose>. Engine: ../review_opus_2026_12/lib.py (SPY TR core on both tracks).
VGT starts 2004-01-30, so the early window is 2004-02..2010-02. 'x0.7' holds 70% of the core weight in VGT, rest BOXX
(about the same core risk as SPY), so a gain that is only more risk shows up as such."""
import contextlib, datetime as dt, io, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'review_opus_2026_12'))
with contextlib.redirect_stdout(io.StringIO()):
    import lib as X
q = json.load(open(sys.argv[1]))['chart']['result'][0]; a = q['indicators']['adjclose'][0]['adjclose']
PX = {dt.datetime.fromtimestamp(t - 18000, dt.timezone.utc).strftime('%Y-%m-%d'): v for t, v in zip(q['timestamp'], a) if v}
OLD = X.rd(os.path.join(X.DATA, 'vgt_yahoo_tr.csv'), v='adj'); k = min(PX)
PX.update({d: v * PX[k] / OLD[k] for d, v in OLD.items() if d < k})
X.WIN = {'real 15-26': X.WIN['real 15-26'], 'proxy 10-26': X.WIN['proxy 10-26'], 'proxy 04-10': ('proxy', '2004-02-02', '2010-02-11'),
         'real ex Nov-26': ('real', '2015-11-02', '2026-10-30')}
V = {t: X.rets(PX, (X.H.pr if t == 'real' else X.H.p)['dates']) for t in ('real', 'proxy')}
def scale(s):
    def h(b, sg):
        c, m = b['names'].index('core'), b['names'].index('cash'); W = b['W'].copy(); x = W[:, c] * (1 - s); W[:, c] -= x; W[:, m] += x; b['W'] = W
    return h
A = {'SPY (live)': X.pair(), 'VGT': X.pair(core=V), 'VGT x0.7': X.pair(core=V, hook=scale(.7)), 'SPY x0.7': X.pair(hook=scale(.7))}
R = {n: {w: X.run(b[X.WIN[w][0]], w) for w in X.WIN} for n, b in A.items()}
print('return% / Sharpe / worst drop%'); print(f"{'core':12}" + ' | '.join(f'{w:>19}' for w in X.WIN) + ' | one day late (15-26)')
for n in A: print(f'{n:12}' + ' | '.join(f'{X.f(R[n][w][0]):>19}' for w in X.WIN) + ' | ' + X.f(X.run(A[n]['real'], 'real 15-26', lag=1)[0]))
for w in ('real 15-26', 'proxy 10-26', 'proxy 04-10'):
    lo, hi, p = X.boot(R['VGT'][w][0], R['SPY (live)'][w][0]); print(f'VGT-SPY Sharpe {w}: 90% range {lo:+.3f}..{hi:+.3f}, share of draws not better {p*100:.0f}%')
ds = np.array(X.dates(A['VGT']['real'], 'real 15-26')); print('year   SPY    VGT')
for y in sorted({d[:4] for d in ds}):
    m = np.array([d[:4] == y for d in ds]); print(y, *[f"{(np.prod(1 + R[n]['real 15-26'][0][m]) - 1)*100:6.1f}" for n in ('SPY (live)', 'VGT')])
m = ds > '2026-08-31'; print('since 31 Aug', *[f"{n} {(np.prod(1 + R[n]['real 15-26'][0][m]) - 1)*100:+.1f}%" for n in A])
D = np.array(X.H.pr['dates']); z = D >= '2015-11-02'; S_, Q, T = X.CORE_FIX['real'][z], X.H.pr['qqq'][z], V['real'][z]
print(f'corr with QQQ: SPY {np.corrcoef(S_, Q)[0,1]:.3f}  VGT {np.corrcoef(T, Q)[0,1]:.3f};  yearly vol: SPY {S_.std()*252**.5*100:.1f}%  VGT {T.std()*252**.5*100:.1f}%')
