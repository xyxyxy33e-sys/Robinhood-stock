"""Part C: account-level results, taxes, comparison with SPY, QQQ and the repo's current design; entry-time check on the last 59 sessions."""
from long_model import *
sys.path.insert(0, os.path.join(HERE, '../review_opus_2026_12'))
from lib import book, run, dates, WIN
with contextlib.redirect_stdout(io.StringIO()): b = book('real')
r, _ = run(b, 'real 15-26'); X = dict(zip(dates(b, 'real 15-26'), r))
def yh(n):
    c = [(x['d'], float(x[n])) for x in csv.DictReader(open(f'{HERE}/spy_qqq_adj.csv'))]; return {c[i][0]: c[i][1] / c[i - 1][1] - 1 for i in range(1, len(c))}
SPY, QQQ = yh('SPY'), yh('QQQ')
end = min(max(X), max(SPY), max(QQQ)); full = [d for d in sorted(SPY) if D[0] <= d <= end]
def line(n, f, extra=''):
    a = np.array([f.get(d, 0.) for d in full]); ds = np.array(full); o = met(a); y = {k: (np.prod(1 + a[[d[:4] == k for d in ds]]) - 1) * 100 for k in ('2024', '2025', '2026')}
    print(f'{n:52}{o[0]:7.1f}%{o[1]:7.2f}{o[2]:7.1f}%   ' + ' '.join(f'{k}:{v:+6.1f}%' for k, v in y.items()), extra); return a
cash = dict(zip(D, CASH[-len(D):])); cf = {d: cash.get(d, .04 / 252) for d in full}
if __name__ == '__main__':
    print('window', full[0], full[-1], len(full), 'sessions; 2024 and 2026 are part years'); print(f"{'':52}{'yearly':>8}{'Sharpe':>7}{'worst':>8}")
    a0 = line('SPY', SPY); line('QQQ', QQQ); ax = line('current design (repo backtest, tuned on this period)', X); P = {}
    for n, sg, o in (('coin flip', None, 5), ('follow the day (closest stand-in)', 'follow the day', 5), ('always call', 'always call', 5), ('fade the day (best on 2024-25)', 'fade the day', 0)):
        for f in (.01, .03):
            if sg is None: x = (trade(np.ones(len(S)), o)[0] + trade(-np.ones(len(S)), o)[0]) / 2
            else: x = trade(np.where(SIG[sg] == 0, 1, SIG[sg]), o)[0]
            t = dict(zip(D, f * (x - 1))); P[n, f] = t
            line(f'{n} +{o}, {f:.0%} of account a day, rest T-bills', {d: cf[d] + t.get(d, 0.) for d in full})
    print('\nadding it on top of the current design')
    for n in ('follow the day (closest stand-in)', 'fade the day (best on 2024-25)'):
        t = P[n, .01]; line(f'design + {n} 1%/day', {d: X.get(d, 0.) + t.get(d, 0.) for d in full}); z = np.array([t.get(d, 0.) for d in full]); print('   correlation with the design', round(np.corrcoef(z, ax)[0, 1], 2))
    print('\none contract a day from $1,000 (the author\'s challenge size), 2,000 reshuffled years of 250 trades')
    rng = np.random.default_rng(1)
    for n, sg, o in (('follow the day', 'follow the day', 5), ('fade the day', 'fade the day', 0)):
        x, a = trade(np.where(SIG[sg] == 0, 1, SIG[sg]), o); pl = (x * a - a) * 100; e = np.empty(2000); bust = 0
        for j in range(2000):
            i = rng.integers(0, len(pl), 250); c = 1000.; dead = False
            for q in i:
                if c < a[q] * 100: dead = True; break
                c += pl[q]
            e[j] = c; bust += dead
        ls = np.r_[0, np.cumsum(x <= 1)]; run_ = mx = 0
        for w in x: run_ = 0 if w > 1 else run_ + 1; mx = max(mx, run_)
        print(f'  {n}: cannot afford the next trade within a year {bust / 20:.0f}% | median end ${np.median(e):.0f} | average ticket ${a.mean() * 100:.0f} | average P&L ${pl.mean():+.0f} | longest losing run {mx} | share of all winnings from best 10 days {np.sort(x * a)[-10:].sum() / (x * a).sum() * 100:.0f}%')
    print('\nafter tax (generic top federal rates, no state tax: SPX options 60/40 = 30.6%; short-term 40.8%; long-term 23.8%). Yearly tax, losses carried forward.')
    def at(f, rate, defer=False):
        n = 1.; cl = 0.; b0 = 1.
        for y in ('2024', '2025', '2026'):
            g_ = n * (np.prod([1 + f.get(d, 0.) for d in full if d[:4] == y]) - 1)
            n += g_
            if not defer: q = g_ + cl; cl = min(q, 0); n -= max(q, 0) * rate
        if defer: n -= (n - 1) * rate
        return (n ** (252 / len(full)) - 1) * 100
    print(f'  SPY held, sold at the end {at(SPY, .238, True):.1f}% | QQQ {at(QQQ, .238, True):.1f}% | design, all short-term {at(X, .408):.1f}% | ' + ' | '.join(f'{n} 1%/day {at({d: cf[d] + P[n, .01].get(d, 0.) for d in full}, .306):.1f}%' for n in ('follow the day (closest stand-in)', 'fade the day (best on 2024-25)')))
    print('\nwith zero trading costs, fade the day ATM: money back per $1', round(float((lambda k, sg: (np.maximum(sg * (CL - k), 0) / np.maximum(price(S, k, sg, SD), .05)).mean())(np.round(S / 5) * 5, np.where(SIG['fade the day'] == 0, 1, SIG['fade the day']))), 2))
    print('\nentry-time check, last 59 sessions, premiums = ratio of real straddle to VIX1D per entry time (5 real sessions), +5 strike, money back per $1')
    R5 = [r for r in csv.DictReader(open(f'{HERE}/spx_5m_last30.csv'))]; vx = {r['date']: float(r['vix1d_1530']) for r in rows}; R5 = [r for r in R5 if r['date'] in vx]
    for t in ('15:30', '15:40', '15:50', '15:55'):
        ff = []
        for d in O:
            s = SPX[d][t]; k = round(s / 5) * 5; ff.append((O[d][('C', k)][t][0] + O[d][('P', k)][t][0] - abs(s - k)*.5) / (R2 * s * vx[d]))
        c = np.mean(ff); s = np.array([float(r[t]) for r in R5]); e = np.array([float(r['close']) for r in R5]); p = np.array([float(r['prev_close']) for r in R5]); sd = c * s * np.array([vx[r['date']] for r in R5]); out = []
        for sg in (np.ones(len(s)), -np.ones(len(s)), np.sign(s - p), -np.sign(s - p)):
            k = np.round((s + sg * 5) / 5) * 5; a = np.maximum(price(s, k, sg, sd) * 1.035, .05) + HALF + FEE; out.append((np.maximum(sg * (e - k), 0) / a).mean())
        print(f'  {t} n={len(s)} call {out[0]:.2f} put {out[1]:.2f} follow day {out[2]:.2f} fade day {out[3]:.2f}')
