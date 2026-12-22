"""Selection estimates. (a) deflated Sharpe on the real window for several trial counts; (b) CSCV / probability of backtest
overfitting over all 1,024 on/off combinations of ten live rules on the 2001-26 proxy; (c) which rules a chooser with only
2001-10 data would have kept; (d) the live record since 31 Aug 2026; (e) after-tax break-even."""
import csv, itertools, math
from lib import *
from tax import sim, X
WIN['all'] = ('proxy', '2001-01-02', D1)
N = lambda x: .5 * (1 + math.erf(x / 2 ** .5))
def Ninv(p):
    a, b = -9., 9.
    for _ in range(80): m = (a + b) / 2; a, b = (m, b) if N(m) < p else (a, m)
    return a
b0 = pair(); r = run(b0['real'], 'real 15-26')[0]; ex = r - HL.cash_for(dates(b0['real'], 'real 15-26'), True)
T = len(ex); s = ex.mean() / ex.std(); z = (ex - ex.mean()) / ex.std(); g3, g4 = (z ** 3).mean(), (z ** 4).mean()
q = H.pr['qqq']; qq = q[-T:] if False else np.array([H.pr['qqq'][H.pr['dates'].index(d)] for d in dates(b0['real'], 'real 15-26')]) - HL.cash_for(dates(b0['real'], 'real 15-26'), True)
print(f'(a) real window ex-cash Sharpe {s*252**.5:.2f} (skew {g3:.2f}, kurt {g4:.1f}); QQQ held {qq.mean()/qq.std()*252**.5:.2f}')
sq = qq.mean() / qq.std(); se = ((1 - g3 * s + (g4 - 1) / 4 * s * s) / (T - 1)) ** .5
print(f'    annualised standard error of the Sharpe {se*252**.5:.2f}')
for sd in (.15, .30):
    for n in (50, 500, 2000):
        e = sd * ((1 - .5772) * Ninv(1 - 1 / n) + .5772 * Ninv(1 - 1 / (n * math.e)))
        print(f'    spread across trials {sd:.2f}/yr, {n:4d} independent trials: luck adds up to ~{e:.2f}; Sharpe less luck {s*252**.5-e:.2f}; P(true Sharpe > QQQ) {N((s - e/252**.5 - sq)/se):.3f}')
SW = [('fast', dict(cur=dict(fast=False))), ('trim', dict(cur=dict(trim='none'))), ('gate-gap', 'gap'), ('gate-breadth', 'br'), ('ladder', dict(cur=dict(d_ladder=False))),
      ('vol10', dict(cur=dict(vol='30'))), ('cap', dict(gross_cap=None)), ('sleeve', dict(sleeve_share=0.)), ('deepE', dict(st=dict(DEEP_E_CASH_SHARE=0.))), ('panic', dict(st=dict(VIX_PANIC_CASH_SHARE=0.)))]
R = []; M = list(itertools.product((0, 1), repeat=len(SW)))      # 1 = rule removed; SQQQ goes with the breadth half
for m in M:
    kw = dict(cur={}, st={})
    for on, (n, k) in zip(m, SW):
        if on and isinstance(k, dict):
            for a, v in k.items():
                if isinstance(v, dict): kw[a].update(v)
                else: kw[a] = v
    if m[2] and m[3]: kw['cur']['d_gate'] = False
    elif m[2]: kw['cur']['d_gate_mode'] = 'breadth'
    elif m[3]: kw['cur']['d_gate_mode'] = 'gap200'
    if m[3]: kw['sq'] = 0
    R.append(run(book('proxy', **kw), 'all')[0])
R = np.array(R); sh = lambda A: A.mean(1) / A.std(1) * 252 ** .5
full = sh(R); print(f'(b) {len(M)} combinations, 2001-26 proxy: live ranks {int((full > full[0]).sum()) + 1}, Sharpe {full[0]:.2f}; median combination {np.median(full):.2f}; bare {full[-1]:.2f}')
S_ = 12; B = np.array_split(np.arange(R.shape[1]), S_); lam = []; IS = []; OS = []; md = []
for c in itertools.combinations(range(S_), S_ // 2):
    i = np.concatenate([B[k] for k in c]); o = np.concatenate([B[k] for k in range(S_) if k not in c]); a, z_ = sh(R[:, i]), sh(R[:, o]); k = a.argmax()
    w = (z_ < z_[k]).mean(); lam.append(w); IS.append(a[k]); OS.append(z_[k]); md.append(np.median(z_))
print(f'    PBO (best in-sample combination lands below the out-of-sample median) {np.mean(np.array(lam) < .5):.2f}; mean Sharpe of the pick in-sample {np.mean(IS):.2f} -> out-of-sample {np.mean(OS):.2f} (median combination {np.mean(md):.2f})')
ds = np.array(dates(b0['proxy'], 'all'))
for lab, m in (('2001-10', ds < '2010-02-12'), ('2010-15', (ds >= '2010-02-12') & (ds < '2015-11')), ('2015-26', ds >= '2015-11')):
    a = sh(R[:, m]); k = a.argmax(); o = sh(R[:, ~m])
    print(f'(c) best on {lab}: removes {[n for x, (n, _) in zip(M[k], SW) if x]}, {a[k]:.2f} there, {o[k]:.2f} elsewhere; live {a[0]:.2f} there (rank {int((a > a[0]).sum()) + 1}), {o[0]:.2f} elsewhere')
L = [x for x in csv.reader(open(os.path.join(DATA, 'live_nav_index.csv')))][1:]; L = [x for x in L if x[0] <= D1]; x = np.array([float(a[1]) for a in L]); qd = np.array([q[H.pr['dates'].index(a[0])] for a in L])
print(f"(d) live NAV record {L[0][0]}..{L[-1][0]} ({len(x)} sessions): strategy {np.prod(1+x)-1:+.1%}, Sharpe {x.mean()/x.std()*252**.5:.2f}; QQQ {np.prod(1+qd)-1:+.1%}, Sharpe {qd.mean()/qd.std()*252**.5:.2f}; Sharpe standard error about {(252/len(x))**.5:.1f}")
for w, tgt in (('real 15-26', 'QQQ held'),):
    t = sim(X[tgt][0]['real'], w)['c']; lo, hi = 0., .6
    for _ in range(18):
        m = (lo + hi) / 2; bb = dict(b0['real']); bb['L'] = bb['L'] - m / 252; lo, hi = (m, hi) if sim(bb, w)['c'] > t else (lo, m)
    bb = dict(b0['real']); bb['L'] = bb['L'] - lo / 252; u = sim(bb, w, taxed=False); print(f'(e) live matches QQQ held after tax ({t:.1%}) when its pre-tax CAGR falls to {u["c"]:.1%} (Sharpe {u["sh"]:.2f}); QQQ pre-tax {sim(X[tgt][0]["real"], w, taxed=False)["c"]:.1%}')
