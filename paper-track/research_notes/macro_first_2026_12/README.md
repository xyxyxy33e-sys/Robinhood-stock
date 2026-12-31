# Should the main state beat the fast read in a decline? (2026-12-31, owner question) - research only, nothing adopted
`PLAN.md` first, `cfirst.py`, `cfirst.log`. Macro turning F while the fast read is already up happened 7 times since 2001 (26 days): 4 rebounds, 3 falls. From C, as on 31 Dec 2026: 4 times (2001 twice, 2002, 2008), 2 and 2; none on the real 2015-26 path.
- Holding F until the fast read turns again: 54.8% / 2.187 / -16.7 against 53.9% / 2.161 / -16.7, all of it one case (3 Dec 2018, 4 days, +6.7); 2010-15 worse (-0.028). Same for 3 / 5 / 10 sessions. Half the core: 2.169. Only from C: no difference on 2015-26.
- No F -> C lift at all: 54.4% / 2.179 / -17.6, worse on 2001-10 and 2010-15.

## All scenarios (2026-12-31) - `scenarios.py`, `scenarios.log` (39 rules, none passes)
- Main read wins on any main downgrade: 54.8% / 2.190 / -16.7 (+0.029), 8 cases / 30 days since 2001, +0.000 on 2021-26, -0.028 on 2010-15; nearly all Dec 2018. Main always wins (no lifts): 50.9% / 2.147. Fast always wins: 22.3% / 1.184 / -25.8. Weaker always wins: 21.2% / 1.184. Stronger always wins: 52.8% / 2.114 / -22.7. Fast wins on any fast downgrade: 29.0% / 1.430.
- Costliest pairs if the fast downgrade is followed: main A / fast D 42.0% / 1.768 / -23.7 (103 spells); main D / fast E 41.5% / 1.857 / -21.3 (56 spells).
- Single pairs above live on 2015-26 all fail elsewhere: main C / fast D follow fast 54.7% / 2.193 (2001-10 -0.079); main C / fast A follow main 54.4% / 2.185 (2001-10 -0.089); main F / fast C follow main 54.4% / 2.179 / -17.6 (2010-15 -0.067).

## Rising (2026-12-31, owner "What about uprising") - `rising.py`, `rising.log` (21 rules, none passes)
- Fast rises first: follow it anywhere 53.4% / 2.144 / -22.7; while main is E 52.1% / 2.108 / -22.7; while main is D 54.7% / 2.178 / -16.7 (22 cases, but 2001-10 -0.117).
- Main rises first, wait up to 5 sessions for the fast read: any rise 50.1% / 2.070 / -19.1 (64 cases); D->A 51.6% / 2.096; B->A 52.2% / 2.117; C->A 52.8% / 2.140; E->D 54.6% / 2.187 (11 cases, Oct 2018 +5.7; 2010-15 -0.052).
- Taking out the live lifts: no B/C -> A lift 50.4% / 2.129 (467 days; better only on 2015-20); no F -> C lift 54.4% / 2.179 / -17.6 (worse on 2001-10 and 2010-15).

## The higher-Sharpe setups combined (2026-12-31, owner request) - `combine.py`, `combine_eras.py` and logs
Eight setups that beat live on 2015-26 (MD, CD, CA, CF, DU, EW, RD, QF; see PLAN.md), all 256 mixes. None passes; 255 beat live on 2015-26 because that is how the eight were picked.
- All eight: 56.7% / 2.325 / -16.3, but Sharpe -0.349 on 2001-10 and -0.150 on 2010-15. 33.6 of the points come from 2018 and 2022; 2020, 2023 and 2025 are worse.
- Cross-check: best mix on 2015-20 gives +0.080 on 2021-26 (better than only 30% of mixes), best on 2021-26 gives +0.058 on 2015-20 (48%). The setups were chosen on both halves, so even these are flattering.
- Best mix on 2001-10 is MD+RD (main wins on a main downgrade; half risk in D while RSP is weaker than SPY): +0.055 on 2015-26, -0.03 or so on 2010-15. The only mild candidate; MD rests on 8 cases, RD on 9.
