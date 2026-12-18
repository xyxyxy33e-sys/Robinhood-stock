# Five-area review (2026-12-18, owner "Do all 5")

## 1. The current design end to end — `combined.py`, `combined.log`
SPY core (Yahoo TR) on the real panel; SQQQ 25% on breadth-gated D days, either-or with the long legs; XLU retired.
| window | before SQQQ | **current** | trades/yr | worst day |
|---|---|---|---|---|
| real 2015-26 | 50.9% / 2.093 / -16.7% | **53.0% / 2.137 / -16.7%** | 46 | -6.97% |
| proxy 2010-26 | 44.8% / 1.764 / -20.1% | **47.0% / 1.818 / -20.1%** | 43 | -6.98% |
| untouched 2001-10 | 17.0% / 0.904 / -22.1% | **18.1% / 0.945 / -22.1%** | 42 | -8.28% |
Real by year: 2016 +14.8, 2017 +77.3, 2018 +79.8, 2019 +64.0, 2020 +69.3, 2021 +79.6, 2022 +3.6, 2023 +91.6, 2024 +78.3,
2025 +29.9, 2026 YTD +50.4 (%). Last 5 years 45.7% / 1.829 / -16.7%; monthly stdev 5.9%. No interaction problems: the pieces add up.
These are the reference figures for the monthly tracking check (in-sample; live will trail them).

## 2. Tail risks
- **SQQQ rebound rule** (skip SQQQ when QQQ already rose >= X% on the signal day): X=1% +0.009 / +0.006 / +0.027 Sharpe,
  X=2% -0.002 / -0.002 / +0.017, X=3% 0.000 / 0.000 / -0.004. Not monotonic: not adopted. The worst next-day QQQ move while
  SQQQ was held was +2.5% (real) / +3.0% (proxy): -1.9..-2.3% of NAV at 25%. A +10% day (none on a gate day in 26 years)
  would cost about 7.5%. Pre-agreed answer: no intraday stop; the 3:50 run exits when the gate closes.
- **Reverse splits / bad prints** (SQQQ and TQQQ reverse-split repeatedly): `live_run.py record` compared raw closes, so a
  split day would book a fake +/-300% NAV day. FIXED: record now stops (exit 2, nothing written) when a held leg moves more than
  +/-40% close to close (`check_split_guard` in consistency_check.py).
- **Fund closure / ticker change:** an unknown holding trips the positions guard (no trade); a missing quote is a guard too.
  Safe by default; the owner decides the replacement.
- **Concentration:** not modelled; the breadth gate is the part of the design that reads narrow leadership.

## 3. Tax — `tax.py`, `tax.log`
Real 2015-26 path, per leg (spells; loss exits; loss exits re-bought within 30 days; share of gains from >1-year holds):
core 52 / 26 / 22 / 10% (covered by the SPY/VTI rotation from 2026-12-17); TQQQ 70 / 23 / 17 / 0%; QLD 49 / 15 / 9 / 0%;
VIXY 30 / 12 / 3 / 0%; QQQ legs 12+16 / 2 / 1 / 0%; SQQQ 19 / 6 / 3 / 0%. Almost everything is short-term; TQQQ and QLD losses
are usually washed (deferred, not lost). Possible follow-up: a TQQQ<->QLD or QLD<->SSO-type partner (different leverage or
index, so exposure changes; needs its own test).
BOXX vs T-bills, NYC top bracket (assumed federal 40.8% ST / 23.8% LT incl. NIIT, NY 6.85%, NYC 3.876%; T-bill interest is
state/city exempt; 3.70% yield, BOXX 0.19% fee): T-bills/SGOV 2.19% after tax; BOXX realized short-term 1.70%; BOXX deferred and
long-term 2.30%. With highest-cost lot selling, realized BOXX gains stay tiny (+$805 all-time) and the rest is deferred, so BOXX
is about even with or slightly ahead of T-bills; it falls behind only if its gains are realized short-term. Not tax advice.

## 4. Operations
- Split guard added (above). EARLY_CLOSES now has 2028-07-03 and 2028-11-24 (NYSE Group 2026-2028 calendar); 2027-11-26 was
  already there. Full-day holidays need no entry (QQQ's last-trade date stops the run). Each early close also needs its own
  12:50 scheduled task (only 2026-12-24 exists).
- Unchanged and checked: stale QQQ quote -> exit 3; missing leg quote -> guard; >20% leftover cash -> no blind sweep;
  3 identical guards in a row -> pause file; after-close fallback uses extended-hours whole-share limits (SQQQ allowed).

## 5. Core size recovery after a volatility spike — `volrec.py`, `volrec.log`
| estimator | real | proxy 2010-26 | 2001-10 |
|---|---|---|---|
| **max(10d, 30d) (live)** | **53.0% / 2.137 / -16.7%** | **47.0% / 1.818 / -20.1%** | **18.1% / 0.945 / -22.1%** |
| 30-day only | 53.8% / 2.118 / -16.7% | 47.5% / 1.804 / -19.8% | 18.2% / 0.937 / -22.2% |
| 20-day only | 54.0% / 2.114 / -17.1% | 47.7% / 1.802 / -20.5% | 18.2% / 0.932 / -22.7% |
| max(10d, 20d) | 53.3% / 2.126 / -17.4% | 47.2% / 1.810 / -20.7% | 17.9% / 0.930 / -22.6% |
| 10-day only | 53.4% / 2.092 / -19.7% | 47.0% / 1.780 / -23.1% | 18.0% / 0.908 / -22.4% |
Faster recovery buys +0.3..+1.0 pp a year but lower Sharpe in every window and a deeper drawdown in most: keep the live estimator.
