# SQQQ only at confirming triggers in D/E/F (2026-12-18)

Owner: "Look into sqqq only at certain triggers during d/e/f". Not a repeat of `sqqq_hedge_study` (SQQQ across E/F) or
`sqqq_vix_2026_11` (VIX levels; 0/39 pass). SQQQ (real Yahoo adjclose) funded only from the BOXX column, so the live design is
the control. Pass bar set before running: Sharpe >= live + 0.02 on real 2015-26 AND proxy 2010-26, max DD not deeper on either.
`run.py` / `run.log` (10 triggers x 10% / 20%), `robust.py` / `robust.log`.

**Screen:** 1 of 20 arms passes: **SQQQ 10% on D-gated days** (macro D, the breadth/200-day gate holding the book in cash).
Falling-momentum triggers (under the 20-day, 20-day return <= -5%, new 50-day lows) all LOSE (-0.02..-0.13 Sharpe): they buy
SQQQ after the drop, into the rebound. "F and fast F", "F and VIX<25", "VIX rising" are flat. "F with the 200-day gap -5..-12%"
is the near-miss (+0.048 real, +0.018 proxy).

**D-gated SQQQ 10%, robustness:**
| check | arm | live | dSharpe |
|---|---|---|---|
| real 2015-26 | 53.4% / 2.144 / -16.6% | 51.7% / 2.106 / -16.8% | +0.038 |
| size 5% / 15% | 52.5% / 2.127; 54.3% / 2.156 | | +0.021 / +0.050 |
| one session late | 53.2% / 2.143 / -16.9% | | +0.038 |
| 20 bp costs | 45.4% / 1.890 | 43.9% / 1.854 | +0.037 |
| proxy 2010-26 (+lag 1) | 46.2% / 1.798 / -20.1% | 44.8% / 1.764 / -20.1% | +0.034 (+0.038) |
| **untouched 2001-2010** (synthetic SQQQ, ~2%/yr generous) | 16.8% / 0.895 / -22.1% | 17.0% / 0.904 / -22.1% | **-0.009** |
Spread across 37 spells (20 positive; largest +1.9 pp, Nov 2026), so not one episode; about 3.5% of days.

**Caveats.** (1) It fails the only independent window (2001-10, dot-com and GFC). (2) The D gate itself was tuned on 2015-26
data to mark bad D days, so SQQQ on those days is partly in-sample by construction. (3) The 2010-26 proxy overlaps the real window.
The near-miss (F, gap -5..-12%) does well pre-2010 (+0.033) but collapses with a one-session lag on the proxy (+0.002): fragile.

**Verdict:** the first SQQQ rule in this repo with a consistent 2010-26 edge, but not proven: one independent window says no.
Candidate for a paper-only shadow track (log what 10% SQQQ on gate days would have earned, live) rather than real money.
