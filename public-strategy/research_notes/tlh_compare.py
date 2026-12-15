"""2026-12-15, owner: "compare the strategy to spy with tax loss harvesting". Never tested before.
S&P fund held, with loss harvesting at the FUND level: any lot 5% or more under its cost is sold and replaced at once
by a similar S&P fund (no wash sale; same return assumed; 0.05% cost), the loss is booked, the lot's cost resets.
The tax saved is paid into the account at each year end and reinvested. Taxes as in better.py: 38.8% short-term,
18.8% long-term and dividends, everything liquidated at the end. $66,000 start (the size matters only for the
$3,000-a-year rule). What a harvested loss is worth depends on what it offsets, so three cases:
  vs ST gains     every loss offsets short-term gains elsewhere (worth 38.8%)        - the best case
  vs LT gains     every loss offsets long-term gains elsewhere (18.8%)
  alone           no other gains: $3,000 a year against income, the rest carried to the final sale
  50/50 netted    half the account in the strategy, half in the harvested S&P fund; harvested losses offset the
                  strategy's own short-term gains first, then its long-term gains, then $3,000 a year, rest carried
Stock-level harvesting (direct indexing) cannot be simulated here: no constituent price history.
Run: PUB_CACHE=<dir> PUB_END=<date> python3 tlh_compare.py"""
import inspect
import numpy as np, better as B
src = inspect.getsource(B.sim).replace("def sim(", "def simlog(").replace("for s in list(basis): basis[s] *= (1 - t / V) if V > 0 else 1", "LOG.append((yr, max(nst, 0), max(glt + min(nst, 0), 0), V)); \n                for s in list(basis): basis[s] *= (1 - t / V) if V > 0 else 1")
assert 'LOG.append' in src; LOG = []; ns = dict(vars(B)); ns['LOG'] = LOG; exec(src, ns); simlog = ns['simlog']
ST, LT, V0, THR = .388, .188, 66000.0, .05
live = lambda: B.Live(band=.025, panic=.5)
def tlh(start, mode, harvest=True, scale=1.0, sgain=None):
    """returns after-tax NAV path (final value after liquidation), losses harvested by year. sgain: {year: (st, lt)} dollars of strategy gains to net against"""
    s0 = next(i for i, d in enumerate(B.dates) if d >= start); r = B.R['SPY']; dy = B.DY['SPY']
    lots = [[V0 * scale, V0 * scale]]; nav = []; yr = B.dates[s0][:4]; L = 0.0; qd = 0.0; carry = 0.0; harv = {}; credit_tot = 0.0
    for i in range(s0 + 1, B.n):
        for l in lots: l[0] *= 1 + r[i]
        qd += sum(l[0] for l in lots) * dy[i]
        if B.dates[i][:4] != yr:
            V = sum(l[0] for l in lots); tax = qd * LT; credit = 0.0; harv[yr] = L
            if mode == 'st': credit = L * ST
            elif mode == 'lt': credit = L * LT
            else:
                P = L + carry
                if mode == 'net':
                    gs, gl = sgain.get(yr, (0, 0)); u = min(P, gs); credit += u * ST; P -= u; u = min(P, gl); credit += u * LT; P -= u
                u = min(P, 3000.0 * (scale if mode == 'net' else 1) / 1.0 if mode != 'net' else 3000.0); credit += u * ST; P -= u; carry = P
            net = credit - tax; credit_tot += credit
            if net >= 0: lots.append([net, net])
            else:
                f = 1 + net / V
                for l in lots: l[0] *= f; l[1] *= f
            L = 0.0; qd = 0.0; yr = B.dates[i][:4]
        if harvest:
            for l in lots:
                if l[0] < l[1] * (1 - THR): L += l[1] - l[0]; l[0] *= 1 - .0005 * 2; l[1] = l[0]
        nav.append(sum(l[0] for l in lots))
    V = nav[-1]; gain = sum(l[0] - l[1] for l in lots); P = L + carry if mode in ('alone', 'net') else 0.0
    extra = L * (ST if mode == 'st' else LT if mode == 'lt' else 0)
    nav[-1] = V - max(gain - P, 0) * LT - qd * LT + extra
    return np.array(nav), harv, credit_tot
def cagr(nav, v0): return ((nav[-1] / v0) ** (252 / len(nav)) - 1) * 100
def dd(nav, v0): x = np.r_[v0, nav]; return (x / np.maximum.accumulate(x) - 1).min() * 100
print("After-tax return per year to", B.dates[-1], "by start date (worst drop of the after-tax path in brackets)")
print("start      | strategy        | S&P held        | harvested, vs ST gains | vs LT gains | alone  | 50/50 netted    | 50/50 no harvest | losses harvested, % of the start: first 3 years / all years | years with a harvest")
for start in ('2007-07-02', '2009-01-02', '2010-01-04', '2012-01-03', '2014-01-02', '2016-01-04', '2018-01-02', '2020-01-02', '2022-01-03'):
    LOG.clear(); sv = simlog(live, start=start, tax=True); sg = {y: (a * V0 * .5, b * V0 * .5) for y, a, b, _ in LOG}
    s_nav = sv[0] * V0; held, _, _ = tlh(start, 'alone', harvest=False); a, h, _ = tlh(start, 'st'); b, _, _ = tlh(start, 'lt'); c, _, _ = tlh(start, 'alone')
    n_, _, _ = tlh(start, 'net', scale=.5, sgain=sg); h2, _, _ = tlh(start, 'alone', harvest=False, scale=.5)
    combo = .5 * s_nav + n_; combo0 = .5 * s_nav + h2; ys = sorted(h); f3 = sum(h[y] for y in ys[:3]) / V0 * 100; al = sum(h.values()) / V0 * 100
    print(f"{start} | {cagr(s_nav, V0):5.1f} ({dd(s_nav, V0):5.1f}) | {cagr(held, V0):5.1f} ({dd(held, V0):5.1f}) | {cagr(a, V0):5.1f}                  | {cagr(b, V0):5.1f}       | {cagr(c, V0):5.1f}  | {cagr(combo, V0):5.1f} ({dd(combo, V0):5.1f}) | {cagr(combo0, V0):5.1f}            | {f3:5.1f} / {al:5.1f}                                         | {sum(1 for y in ys if h[y] > 0)} of {len(ys)}")
LOG.clear(); simlog(live, start='2007-07-02', tax=True); _, h, _ = tlh('2007-07-02', 'st')
print("\nStart Jul 2007, per $66,000: strategy's taxable short-term / long-term gains, and S&P losses harvested, by year")
print(' '.join(f"{y}: {a*V0:+,.0f}/{b*V0:+,.0f} vs {h.get(y, 0):,.0f} |" for y, a, b, _ in LOG))
