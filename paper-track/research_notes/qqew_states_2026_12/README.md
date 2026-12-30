# The six states read on QQEW, current design (2026-12-29, owner question) - research only, nothing adopted
`PLAN.md` (arms and pass bar, written first), `run.py`, `run.log`. 11 arms, none passes.
- Live 53.9% / 2.161 / -16.7. States from QQEW instead: 41.2% / 1.767 / -21.2; with trim, D zones and gate gap from QQEW too: 30.3% / 1.254 / -24.8. Worse in every window.
- Half on each, the more cautious or more aggressive of the two, and waiting for both to agree are all worse in every window (Sharpe -0.14 to -0.25 on 2015-26).
- Closest: D to cash when QQEW reads E/F (52.7% / 2.161 / -18.7; 2021-26 and 2007-15 worse) and F lifted to C when QQEW macro is A-C (53.8% / 2.158 / -17.1): no gain.
- The two series read the same state on 83% of days since 2007-03; QQEW switches a little more (14.0 against 12.2 a year). Same conclusion as `../qqew_dma_overlay.md` (September, 18 arms, older book).
- QQEW stays in the live rules through the D gate (60-day relative strength, breadth pct < 0.20).
- 29 Dec 2026 close: QQQ C/C, QQEW macro B, fast C, effective B since 18 Dec (+1.3% over its 50-day, -0.6% under its 200-day, inside the 1% buffer).

## States side by side (2026-12-29, owner "overlay the states see if there can be some indication") - `overlay.py <out.json>`, `overlay.log`
Since 2007-03, 4,989 days, forward QQQ price return (all days: 20d +1.3%, up 66%; 60d +3.8%, up 73%).
- QQEW weaker (578 days, 90 starts): 20d +0.9%, up 59%; 60d +4.0%, up 67%. Halves disagree: 20d -0.6% to 2016, +2.8% from 2017. QQEW stronger (229 days, 54 starts): 20d +2.2%, up 75%; 60d +6.1%, up 86%; shift percentile 84, not significant.
- QQQ A with QQEW not A (322 days): 20d +0.7%, up 62%; halves -1.7% / +3.2%. No stable warning.
- QQEW leaves A first 30 times: QQQ followed 19 times, QQEW came back 11 times, median 4 sessions; QQQ after 20 days: median 0.0%, up 50%. QQEW leaves E/F first 19 times: QQQ followed up 12 times; after 60 days up 83%.
- Today's pair (QQQ C, QQEW B) had 3 earlier starts since 2007 (2009-05, 2010-09, 2016-04), QQQ up after 20 and 60 days each time: too few to use.
- Matching rules in `run.py` (A needs QQEW A; D to cash on QQEW E/F; F to C on QQEW A-C) already failed.

## By state and by state shift (2026-12-29) - `shifts.py`, `shifts.log`, `cases.py`, `cases.log`
24 trade rules, none passes. Closest:
- D->E, wait for QQEW: 54.9% / 2.188 / -16.7, but it changed 2 of 21 shifts since 2007 and all of the gain is one (3 Jun 2019, +7.7%). E->D, wait: 54.6% / 2.187, 7 of 12 shifts, nearly all of it Oct 2018 (+5.2%). The time-shift comparison does not rescue them: the case count is the limit.
- F with QQEW in A-D, 50% core: 54.6% / 2.181, better in 2021-26 (+0.036) but not 2015-20 (-0.001) or 2007-15 (-0.017). QQQ after 20 days +4.1%, up 80%, against +1.3% / 62% for the rest of F (43 days, 18 starts). Most of this is already the live fast read.
- A with QQEW weaker, risk halved: 49.6% / 2.097, worse in every window. D with QQEW weaker: QQQ up 53% after 20 days against 76% when the same, but halving risk there is +0.009 and worse in 2007-15; the D gate already uses QQEW.
