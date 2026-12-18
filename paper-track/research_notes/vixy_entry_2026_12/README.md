# VIXY entry level sensitivity, current design (2026-12-18)

Owner: "Check 18 rule sensitivity". Refresh of `vixy_sleeve_sweep_2026_11` part 2 on the current live design (deep-E hold
through F, VIX-panic, data to 2026-12-17). Only `state.VIXM_ENTRY_VIX` moves. `run.py`, `run.log`.

| entry VIX < | CAGR / Sharpe / max DD | 2015-20 | 2021-now | days on | 2022 | 2026 |
|---|---|---|---|---|---|---|
| 15 | 48.1% / 1.999 / -20.5% | 50.4 / 2.16 | 46.2 / 1.87 | 3.0% | -5.3% | +36.6% |
| 17 | 49.5% / 2.040 / -20.5% | 51.9 / 2.22 | 47.4 / 1.90 | 5.5% | +3.1% | +32.2% |
| 17.5 | 51.1% / 2.088 / -16.8% | 51.6 / 2.21 | 50.6 / 1.99 | 6.8% | +3.1% | +42.9% |
| **18 (live)** | **51.7% / 2.106 / -16.8%** | 51.9 / 2.22 | 51.5 / 2.02 | 8.5% | +3.1% | +42.8% |
| 18.5 | 52.3% / 2.119 / -16.8% | 52.1 / 2.23 | 52.4 / 2.04 | 9.8% | +3.1% | +52.7% |
| 19 | 51.4% / 2.087 / -16.8% | 51.3 / 2.20 | 51.5 / 2.00 | 10.5% | +1.4% | +52.7% |
| 20 | 50.9% / 2.057 / -19.3% | 50.1 / 2.17 | 51.5 / 1.98 | 11.4% | +12.6% | +47.3% |
| 22 | 47.3% / 1.929 / -21.1% | 46.6 / 2.03 | 47.9 / 1.86 | 14.1% | +8.0% | +41.4% |
| 25 | 46.1% / 1.866 / -21.1% | 47.4 / 2.01 | 45.1 / 1.76 | 14.6% | +1.1% | +34.9% |

**Reading.** 18 sits on a plateau from 17.5 to 19 (Sharpe 2.09-2.12, max DD -16.8% throughout). Outside it there are cliffs:
at 17 and below the max DD jumps to -20.5%, at 20 and above Sharpe falls and DD deepens. 18.5 is the best cell (+0.013 Sharpe),
but almost all of that is 2026 (+52.7% vs +42.8%): VIX closed 18.38 on 2 Dec 2026, which 18.5 would have caught and 18 missed
before the mid-December VIX rise. That is one live month chosen in hindsight, not evidence. The 17 Nov sweep (before that month)
had 18 as the local peak with 19 at -0.046. **Verdict: keep 18**; the rule is not fragile within about ±0.5-1 point.
