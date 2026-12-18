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

## Stepped entry (2026-12-18) — `step.py`, `step.log`

Owner: "Look into stepping buy" (after moving the entry to 19). The 35% sleeve split into equal tranches, each with its own
entry level and the live exit/fade/vol floor; built by averaging single-level weight paths (other legs identical).

| arm | CAGR / Sharpe / max DD | 2021-now | days on | avg sleeve wt when on | trades/yr | 2022 | 2026 |
|---|---|---|---|---|---|---|---|
| 18 (one step) | 51.7% / 2.106 / -16.8% | 51.5 / 2.02 | 8.5% | 15.8% | 46.2 | +3.1% | +42.8% |
| 19 (one step, live since 18 Dec) | 51.4% / 2.087 / -16.8% | 51.5 / 2.00 | 10.5% | 16.1% | 46.9 | +1.4% | +52.7% |
| **1/2 at 19, 1/2 at 18** | **51.5% / 2.103 / -16.8%** | 51.4 / 2.02 | 11.2% | 13.6% | 47.3 | +2.1% | +47.6% |
| 1/2 at 20, 1/2 at 18 | 51.3% / 2.098 / -18.0% | 51.5 / 2.02 | 14.4% | 12.2% | 47.9 | +7.6% | +45.1% |
| 1/2 at 19, 1/2 at 17 | 50.4% / 2.074 / -18.7% | 49.4 / 1.97 | 11.2% | 11.4% | 47.0 | +2.1% | +42.1% |
| 1/3 at 19, 18, 17 | 50.8% / 2.087 / -18.0% | 50.1 / 1.99 | 11.2% | 11.6% | 47.5 | +2.5% | +42.3% |
| 1/3 at 20, 19, 18 | 51.3% / 2.098 / -17.6% | 51.5 / 2.02 | 15.1% | 11.5% | 48.7 | +5.5% | +47.5% |
| 1/4 at 20, 19, 18, 17 | 50.9% / 2.089 / -18.3% | 50.5 / 2.00 | 15.1% | 10.0% | 49.0 | +4.9% | +43.5% |

**Reading.** Nothing beats the single 18 step on Sharpe. Half at 19 / half at 18 gets almost all of it (2.103 vs 2.106, same
max DD -16.8%) while catching half of the 19-only episodes (Mar 2022, Dec 2026) and paying the higher 19 price on only half
the sleeve; cost about one more order a year. Any tranche at 17 adds the 17-and-below cliff (max DD -18..-19%). Wider ladders
just dilute the sleeve. Best compromises: 18 alone, or 19/18 halves.

### High first tranche, second at 18 (`step2.py`, `step2.log`; owner: "one at 20 or 23, then second one at 18")
| arm | CAGR / Sharpe / max DD | days on | trades/yr | 2022 |
|---|---|---|---|---|
| 18 | 51.7% / 2.106 / -16.8% | 8.5% | 46.2 | +3.1% |
| 1/2 at 19, 1/2 at 18 | 51.5% / 2.103 / -16.8% | 11.2% | 47.3 | +2.1% |
| 1/2 at 20, 1/2 at 18 | 51.3% / 2.098 / -18.0% | 14.4% | 47.9 | +7.6% |
| 1/2 at 21, 1/2 at 18 | 51.1% / 2.092 / -18.1% | 15.7% | 48.4 | +7.3% |
| 1/2 at 22, 1/2 at 18 | 49.5% / 2.036 / -19.0% | 17.9% | 49.3 | +5.4% |
| 1/2 at 23, 1/2 at 18 | 49.0% / 2.022 / -19.0% | 19.1% | 49.1 | +4.1% |
| 1/2 at 25, 1/2 at 18 | 48.8% / 2.012 / -19.0% | 19.2% | 49.0 | +1.7% |
| 1/3 at 20, 2/3 at 18 | 51.4% / 2.105 / -17.6% | 14.4% | 47.9 | +6.2% |
| 1/3 at 23, 2/3 at 18 | 49.9% / 2.055 / -18.2% | 19.1% | 49.2 | +3.9% |
A first tranche at 20-21 is near-neutral on Sharpe, helps 2022 (+7.6% vs +3.1%) but deepens max DD by about 1 pp; at 22 and
above it clearly hurts (Sharpe -0.07..-0.09, DD -19%, 2020 -8..-11 pp): VIXY bought with VIX already 22+ is bought into decay.
