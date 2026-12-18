# Other defensive measures, current design (2026-12-18)

Owner: "Investigate any other defensive measures". `run.py` (arms, `run.log`), `dial.py` (size dial, `dial.log`).
Real 2015-11..2026-12-17, the dashboard harness; one change per arm. Crisis columns are compounded returns over each episode.
Already negative and not re-run: NAV stops/brakes at -30..-50% (`stop_rules_2026_11`, `nav_brake_study`), SQQQ hedges,
credit/rate filters, calm VIXY hedge, take-profit exits, the 25-round `fall_protection_study`.

| arm | CAGR / Sharpe / max DD | 2018Q4 | Covid | 2022 | Feb-Apr 25 | Oct-Nov 26 |
|---|---|---|---|---|---|---|
| **live** | **51.7% / 2.106 / -16.8%** | -4.3 | +10.7 | +3.1 | -8.1 | +3.6 |
| gross cap 1.75x | 47.0% / 2.099 / -15.3% | -3.6 | +10.7 | +4.0 | -6.4 | +5.4 |
| gross cap 1.5x | 41.9% / 2.080 / -13.9% | -2.9 | +10.7 | +5.1 | -4.7 | +6.7 |
| vol target 17.5% | 49.6% / 2.114 / -16.7% | -3.1 | +10.7 | +5.2 | -8.0 | +4.7 |
| vol target 15% | 46.5% / 2.111 / -15.3% | -1.7 | +10.7 | +7.4 | -6.5 | +5.9 |
| A row in QLD, not TQQQ | 44.7% / 2.108 / -15.1% | -3.1 | +10.7 | +6.5 | -6.1 | +6.3 |
| E/F cash in SHY | 51.5% / 2.099 / -16.7% | | | +1.1 | | |
| E/F cash in IEF | 51.6% / 2.094 / -19.6% | | | -5.2 | | |
| E/F cash in TLT | 50.0% / 2.011 / -29.7% | | | -22.5 | | |
| E/F cash in GLD | 51.7% / 2.041 / -21.5% | | | +1.2 | | -7.5 |
| NAV brake half at -10% (off -5%) | 42.0% / 1.984 / -14.2% | -6.7 | | -0.8 | -9.6 | |
| NAV brake half at -15% (off -8%) | 48.1% / 2.047 / -16.5% | | | | -11.6 | -7.3 |
| NAV brake at -20% / -25% | never fires (worst -16.8%) | | | | | |

**Size dial (all risky legs x k; VIXY, QQQ cash legs, BOXX unchanged):**
x1.00 51.7 / 2.106 / -16.8; x0.90 47.4 / 2.132 / -15.3; x0.85 45.3 / 2.146 / -14.6; x0.80 43.2 / 2.158 / -13.8;
x0.75 41.2 / 2.170 / -13.1; x0.70 39.0 / 2.175 / -12.3. About 2.1 pp of CAGR per 0.7-0.8 pp of max DD.

**Reading.** No measure is a free defence. Every arm that cuts drawdown does so at or below the plain size dial's
rate (e.g. gross cap 1.5x: 41.9% / -13.9% vs x0.75: 41.2% / -13.1% with a higher Sharpe; QLD in A: 44.7% / -15.1% vs
x0.85: 45.3% / -14.6%). Vol target 15-17.5% is the only dial at par with the size dial. Bonds or gold as the E/F cash leg
add risk (2022 rate shock; gold fell in Oct-Nov 2026); SHY is a wash. Shallow NAV brakes sell after the fall and buy
back late (Apr 2025, Oct-Nov 2026 worse). If the owner wants a smaller worst case, the honest lever is size (risky_scale
or the vol target), priced above; nothing else buys protection more cheaply. All in-sample (2015-26). No live change.
