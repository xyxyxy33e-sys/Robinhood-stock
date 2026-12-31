# Live strategy spec — Robinhood Agentic account (576391551)

Single source of truth for the SPMO core + TQQQ/QLD satellite + XLU
defensive + BOXX cash-gate strategy. The live triggers (Mon–Thu daily, Friday
weekly) point here for the "what and why" and keep their own prompts to the
"when and how". **Part I is the live design — what the triggers trade today.
Part II is the research record — dated, kept so nothing is re-run.** Update
Part I when the strategy changes; append to Part II when something is tested.

# Part I — Live design

## Current design at a glance (2026-09-23; VIXM cash sleeve 2026-10-08; D ladder 2026-10-09; max(10d, 30d) vol estimator and A back to 40/60 2026-10-22; D zone buffer ±0.5% 2026-10-29; A 20/80 2026-10-30; A back to 40/60 2026-11-06; deep-E and VIX-panic QQQ legs and B 50% SPMO / 50% cash 2026-11-11; gross cap 2.0x and VIXY sleeve 2026-11-11)

**Standing figures — re-baseline of the live design, 2026-11-17** (`paper-track/harness_live.py`, defaults = exactly
what trades now: A 40/60 + trim v2, B 50/50, D ladder + gate on the 15:50 price (L1 off) + ±0.5% buffer, max(10d, 30d)
vol target 20%, 2.0x gross cap, VIXY 35% sleeve, deep-E and VIX-panic QQQ legs; complete data to 2026-11-16 after the
data audit, `research_notes/data_audit_2026_11/`): real ETFs 2015-11-03..2026-11-16 **51.1% / Sharpe 2.100 / max DD
−16.5%**; proxy 2001-01-03..2026-11-16 (VIXY sleeve from 2011) **34.0% / 1.480 / −22.1%**. One session of execution
delay: real 43.4% / 1.849 / −19.8%. Reading the 4pm close instead of the 15:50 price (measured noise) costs about
0.08 Sharpe on real. These supersede the 2026-10-22 figures below.

*Superseded:* **re-baseline of the live design, 2026-10-22** (`rebaseline_2026_10_22.py`,
`research_notes/rebaseline_2026_10_22.md`; one run of exactly what trades after the 10-22 changes):
real ETFs 2015-11..2026-08 with VIXM (off in D2 from 10-22) **47.9% / Sharpe 2.01 / max DD −18.4%** (avg DD −3.4%,
95th-pct −12.4%, worst 12m −11.0%; no VIXM 44.5% / 1.89 / −18.4%); 26-year proxy (no VIXM)
**30.4% / 1.32 / −24.6%**; 2001–2015 holdout **20.8% / 0.97 / −24.6%**. QQQ held: 18.6% / 0.88 /
−35.6% real, 11.4% / 0.56 / −70.1% proxy. These supersede the scattered per-study figures
below as the reference for judging live results.

**What the account holds, by effective state** — see the tables under
"Target weights"; effective state = macro 50/200 state, except that macro
B/C hold the A row when the 20/100 fast read is A/B, and macro F holds the
C row when the fast read is A/B/C.

| Effective state | Row | Exposure |
|---|---|---|
| A | 50% SPMO / 50% TQQQ | 2.0x |
| B | 50% SPMO / 50% BOXX | 0.50x |
| C | 100% SPMO | 1.0x |
| D1 (above the 100d) | 50% SPMO / 50% QLD | 1.5x |
| D2 (100d-150d) | 50% TQQQ / 50% QLD | 2.5x |
| D3 (below the 150d) | 100% TQQQ | 3.0x |
| E | 100% BOXX | 0.00x |
| F | 100% BOXX | 0.00x |

**A is held at 40% SPMO / 60% TQQQ (2.2x before the vol target, then capped at 2.0x gross) from 2026-11-06 (20/80 from 2026-10-30, 40/60 from 2026-10-22); the table's A row is the code's 50/50 reference row. Every row is capped at 2.0x gross from 2026-11-11 (D2 and D3 included).**
**A row base: 50/50 in the A spell in progress on 2026-09-23 (began
2026-08-04); 40/60 SPMO/TQQQ in every A spell that starts on or after
2026-09-23** (`A_BASE_ROWS`; owner: "leave that to the next time we enter A",
then "make it 40/60" the same day — it was set to 30/70 first); **25/75 in
every A spell that starts on or after 2026-10-09** (owner, with the D ladder:
"I will do pick"), **and in every A session from 2026-10-09 whatever its spell
start** (`A_BASE_FROM_SESSION`; owner, the evening of 10-08: "actually change to 75/25
tomorrow when market open" — the spell running since 2026-08-04 moves 50/50 →
25/75 by a one-time rebalance at the 2026-10-09 open; the 15:50 run then holds it).
**From the 2026-11-06 session every A session holds 40/60 SPMO/TQQQ again** (`A_BASE_FROM_SESSION`;
owner, the evening of 2026-11-05: "change to 40/60", after the re-run through the 5 Nov close: 2026
year-to-date 40/60 **+19.4%**, 2026 max drawdown **−16.8%**, against 20/80 **+19.5%** / **−19.1%**;
2022 −8.1% vs −11.1%. 20/80 stays on record in `A_BASE_FROM_SESSION_PRIOR`). The book was in E
that day, so it takes effect at the next A session.
**From the 2026-10-30 session every A session held 20/80 SPMO/TQQQ** (`A_BASE_FROM_SESSION`;
owner: "Change to 20/80", after comparing 0/100 … 50/50 and the drawdown profiles of 20/80 vs
40/60; the 40/60 override stays on record in `A_BASE_FROM_SESSION_PRIOR`). The book was in D2
that day, so it takes effect at the next A session. Engine (current design incl. the zone buffer;
real 2015-11..2026-10 with VIXM / proxy 2001–2026): 40/60 **47.2% / 1.959 / −18.4%** and
**30.7% / 1.321 / −22.2%** → 20/80 **53.5% / 1.911 / −20.3%** and **33.9% / 1.301 / −26.5%**;
average drawdown −3.4% → −4.4% real, −5.5% → −6.3% proxy; drawdowns past −15% 3 → 7 real,
14 → 17 proxy; time more than 15% under the high 0.9% → 6.9% of days real, 9.1% → 14.2% proxy;
holdout 2001–2015 Sharpe 0.988 → 0.961. **Cost, stated:** lower Sharpe on every panel and roughly
1.5× the time spent deep under water — an owner choice of return over risk, not a research pass.
**From the 2026-10-22 session every A session held 40/60 again** (`A_BASE_ROWS`
and `A_BASE_FROM_SESSION`; the 25/75 override stays on record in
`A_BASE_FROM_SESSION_PRIOR` so 2026-10-09..10-21 replay as traded; owner: "change to
40/60", after the drawdown profiles of 25/75 … 50/50). The book was in D that day, so it
takes effect at the next A session. **D3 followed to 40/60 the same day** (owner: "Change d3
also"; it had never been held live at 25/75), **then went to 100% TQQQ** (owner: "Change d3 to 100
tqqq"; see the D-ladder paragraph). Engine figures for the A 40/60 change
(`monte_carlo.py` engine, max(10d, 30d) vol, no VIXM; real 2015-11..2026-08 / proxy
2001–2026): 25/75 **48.8% / 1.864 / −19.0%** and **32.5% / 1.300 / −27.5%** → 40/60
**44.2% / 1.890 / −17.7%** and **30.1% / 1.313 / −24.4%**; average drawdown −4.4% → −3.7%
real, 95th-percentile drawdown −15.9% → −13.7%, −15% drawdowns 7 → 4 in 11 years; a −20%
QQQ day from calm in A ≈ −50% → ≈ −44%.
The tables below show the 50/50 row as the reference row.

**Extension trim v2 (APPLIED 2026-09-23, owner decision):** inside effective
A, votes = how many of {close > 10% above the 100d SMA, > 12% above the 150d,
> 15% above the 200d} are true. The **held** vote count rises at once to the
raw count, and comes down **one vote at a time, only on a session whose close
is a new 15-session closing high, never below the raw count**; it resets when
the book leaves A for **more than 3 sessions** (a 1–3 session dip carries the
held votes and the spell start through — `A_SPELL_GAP_CARRY`, 2026-09-23). At held ≥ 1 **all TQQQ is out**; SPMO is cut ⅙ of its base
per held vote; the rest is BOXX. At 50/50: 50/50/0 → 41.7/0/58.3 → 33.3/0/66.7
→ 25/0/75 (SPMO/TQQQ/BOXX); at 40/60: 40/60/0 → 33.3/0/66.7 → 26.7/0/73.3 → 20/0/80.
`a_trim_state(dates, px, as_of)` computes it from QQQ closes (no stored state);
`live_target_weights` now REQUIRES it. It replaced the v1 trim (×⅔ / ×⅓ / ×0 on
the raw votes), which re-levered into falls as the votes fell away. Then the four risky legs are scaled by
`min(1, 20% / max(10-day, 30-day) realized QQQ vol)` with the remainder in BOXX (the
max(10d, 30d) estimator was live 09-07..09-09, reverted to the plain 30-day, and
**re-enabled 2026-10-22** on the Monte Carlo — see "Monte Carlo of the live design"
in Part II; the VIXM sleeve's stress test stays on the plain 30-day). Rebalance on any change of effective
state, on a change in HELD trim votes (v2), on L1 drift > 5% (3% until 2026-09-09), on a
zero-target leg still held above 0.10%, on the state-D gate switching, or on the D ladder zone
changing inside D (2026-10-09; the zone moves only past a ±0.5% buffer from 2026-10-29).

**VIXM sleeve in the cash leg (APPLIED 2026-10-08, owner decision):** the
rows above are unchanged; this only decides what the cash (BOXX) leg holds.
A latch turns ON when VIX closes at or below 18.5 and OFF when VIX closes above VIX3M
(curve inverted). While it is ON **and** QQQ's 30-day realized vol is >= 20%,
**75% of the cash leg is held as VIXM** instead of BOXX; VIXM is sold early
when VIX falls 25% below its high since entry. `live_target_weights_with_vixm`
(6 legs: core, tqqq, qld, xlu, vixm, cash) is the live call; section "VIXM
sleeve in the cash leg" below. **From 2026-11-11 the sleeve trades VIXY at 35% of the cash leg**
(owner: "add the 2.0x cap and VIXY swap"; `VIXM_INSTRUMENT = 'VIXY'`, `VIXM_CASH_SHARE = 0.35`): same latch,
stress, fade and D2-off timing; VIXY moves ~2x VIXM, so 35% carries about the same hedge with half the
NAV share and ~100x the volume. Real 2015-11..2026-11: 53.6% / 2.068 / −18.3% → 53.1% / 2.055 / −18.3%.

**Gross exposure cap 2.0x (APPLIED 2026-11-11, owner decision):** after the vol target, any target
above 2.0x exposure (SPMO 1x, TQQQ 3x, QLD 2x per $) is scaled down to 2.0x and the rest goes to cash
(`GROSS_CAP`, `apply_gross_cap`; the engine's `cfg['gross_cap']`). It binds in A 40/60 (2.2x), D2 (2.5x)
and D3 (3.0x) when the vol target has not already cut them (~40% of real days). Real 2015-11..2026-11
53.6% / 2.068 / −18.3% → 49.5% / 2.070 / −16.5%; proxy 34.8% / 1.425 / −22.1% → 31.9% / 1.410 / −22.1%;
a −20% QQQ day costs at most −40% instead of up to −60%. Sharpe-neutral, ~3–4 pp CAGR a year: a risk
choice (it missed the review's pre-registered 3 pp bootstrap-drawdown bar). Both together: 49.1% / 2.058 /
−16.5% real (`review_2026_11/followup_risk_exec.py`, VIXY closes to 11-04); re-run on 11-11 with VIXY closes
extended to 11-10 (the 11-05 VIX spike, +30% VIXY, falls on a sleeve day): **50.4% / 2.080 / −16.5%**, vol 20.7%,
against 53.6% / 2.068 / −18.3% before; this run feeds the published pages (`review_2026_11/page_series.py`).

**State E → 100% BOXX (2026-09-19, owner decision):** the 50% XLU leg was
dropped after the E pair/union study showed every feasible E row (all cash,
all XLU, all SPMO, all QQQ and the mixes) sits within 0.013 Sharpe of every
other; cash has the shallowest tail on both harnesses and is one instrument
fewer. Not an edge — a simplification. Section "State E → 100% cash" below.

**State-D gate (APPLIED 2026-09-19 by OWNER OVERRIDE — not a research
result):** on a macro state-D day the whole row is 100% BOXX instead of 100%
QLD when EITHER the 60-session QQEW/QQQ relative-strength reading is in its
trailing-252 bottom quintile (breadth pct < 0.20, the pre-registered
forward-test rule) OR QQQ closes less than 2% above its 200-day SMA. Both
halves are strict `<`. `d_gate_active()` in `state.py`; `live_target_weights`
now REQUIRES the breadth pct. The gate fails the both-era bar (the gap200
half loses −0.045 Sharpe in the 2007–2015 holdout against breadth alone)
and the bootstrap against breadth; the owner applied it on SPMO-era
evidence. Section "State D gate" below has the full record.

**State-D ladder (APPLIED 2026-10-09, owner decision — "I will do pick"):** an
ungated D day no longer holds one row. **D1** — QQQ still above its 100-day
SMA — holds 50% SPMO / 50% QLD (1.5x); **D2** — between the 100- and 150-day —
50% TQQQ / 50% QLD (2.5x); **D3** — below the 150-day (above the 200-day, or it
would not be D) — the A row, untrimmed: 25% SPMO / 75% TQQQ (2.5x) from
2026-10-09; **100% TQQQ (3.0x) from 2026-10-22** (owner; briefly 40/60 the same
day). The shallow dip carries the least leverage and the deep dip the most
(owner's ordering). D3 vs 40/60 (engine, A 40/60): real 44.5% / 1.892 / −18.4%
vs 44.0% / 1.887 / −17.7%; proxy 30.4% / 1.320 / −24.6% vs 29.9% / 1.309 / −24.2%.
An ungated D3 day is rare — 9 days (8 episodes) in 2015–2026, 24 (17) since 2001 —
because the D gate usually has the book in cash below the 150-day. The gate above still sends the whole row to cash;
the vol target scales every row; a zone change is a rebalance trigger.
`d_zone(gaps)` / `d_ladder_row(gaps)` in `state.py`, read from the same gaps
dict as the trim. **Zone buffer (APPLIED 2026-10-29, owner — "add it then"):**
the zone moves one step deeper only when QQQ's gap to the line is below −0.5%,
and back up only when it is above +0.5%; in between it keeps the previous
session's zone. The first D session of a spell takes the plain zone; the memory
runs through gated D days and resets when the book leaves D, so `d_zone_series`
rebuilds it from price history (nothing stored between runs) and the live weight
function refuses an ungated D day without it. Why: 16–29 Oct 2026 QQQ sat on its
100-day and the book flipped A→D2→D1→D2→D1→D2, each flip swapping ~40% of the
account between SPMO and TQQQ. `d_zone_buffer_study.py` (pre-registered, VIXM out):
Sharpe 1.831 → 1.849 real, 1.306 → 1.321 proxy, 0.973 → 0.988 holdout; +0.030 /
+0.027 at 20 bp per side; max DD same real, 2.5 pp shallower proxy; zone changes
6.2 → 4.3 a year. Small — bootstrap P 0.23 / 0.12, best of six arms; 1% / 2%
buffers, a 3-close confirmation and SPMO-favouring stays (D1 kept to −1% / −2%)
all failed. It would have saved one of the five October flips (27 Oct, gap +0.31%). Why: inside D, next-session QQQ is weakest while QQQ is still
above its 100-day (+0.12% real / +0.08% proxy vs +0.51% / +0.32% in D2).
Research (Robinhood repo, `research/`): `d_substates_dma.py`,
`d_three_levels.py`, `leverage_ladder.py`, `d1_leverage.py`,
`d_zone_boundaries.py`, `avg_drawdown.py`. Released design (A 25/75 + ladder)
vs the 2026-09-23 design at 40/60, real 2015-11..2026-10 with VIXM / proxy
2001–2026: **54.7% / Sharpe 1.977 / −19.4%** vs 47.7% / 1.912 / −18.7%;
proxy **32.7% / 1.275 / −27.7%** vs 28.7% / 1.226 / −23.5%. Against the plain
25/75 split with D 100% QLD (same top leverage): Sharpe +0.08 real (bootstrap
P 0.06) / +0.05 proxy (P 0.03), and above the plain-split CAGR-vs-drawdown
frontier on both datasets. Cut lines 90/140 … 110/160 all beat the plain split;
a first line at 90 days is the weak case (real MaxDD −22.0%). **Cost, stated:**
the proxy max drawdown is 4 pp deeper than the 40/60 design and most years'
worst dip runs 1–3 pp deeper (2026 −18.6% vs −15.8%); that is the A leverage,
not the ladder. A crash from calm (a −20% QQQ day before the vol target
reacts) costs ~−50% at 25/75 vs ~−43% at 40/60. Average weekly drawdown −3.75% real / −6.0% proxy. No timing
rule tested (tighter vol target, 20-day exits, NAV brakes) beat simply holding
less; the A split stays the dial. An owner decision on research results.

**Standing figures, design of 2026-09-23 incl. the whipsaw carry** (extension
trim v2 + 3-session carry; E cash; D gate; plain 30d vol target; 5% band). With
the A base at **50/50** (held today): 26-year QQQ-core proxy **26.11% / Sharpe
1.194 / max drawdown −21.9%** (search 1.694, holdout 2000–2015 0.834); real
instruments daily Nov 2015–Sep 2026 **41.03% / 1.797 / −17.8%**; exposure 62.8%
real, ~32 rebalances/yr. With the A base at **40/60** (from the next A spell):
proxy **27.78% / 1.199 / −22.6%** (search 1.709, holdout 0.834); real **44.18% /
1.804 / −18.7%**; exposure 61.3%, ~32 rebalances/yr. Why 40/60 and not 30/70
(owner, 2026-09-23, follow-ups 19–22): Sharpe is flat across the splits (1.80
real at 50/50 through 25/75), so the split is a leverage dial; 50→40 costs 0.7 pp
of proxy drawdown for +3.2 pp real / +1.7 pp proxy CAGR, 40→30 costs another
2.1 pp for the same gain again, and a crash from calm (a 1987-style −20% QQQ day,
before the vol target reacts) costs ~−43% at 40/60 vs ~−47% at 30/70. (30/70 for
reference: proxy 29.42% / 1.200 / −24.7%, real 47.36% / 1.802 / −19.6%. v2 without
the carry, earlier the same day: 50/50 real 39.32% / 1.717 / −17.8%, proxy 25.41% /
1.161 / −21.9%.) Known cost: a partial profit cap in persistent melt-ups (real
2025 +21.8% and 2026 +24.5% at 40/60 vs +37.3% / +38.8% under the v1 trim), and the configuration was assembled post hoc from ~90 arms
(bootstrap vs v1: P(not better) 0.06 real / 0.14 proxy). Research:
`paper-track/research_notes/fall_protection_study.md`.

**Previous standing figures** (design of 2026-09-19: A 50/50, trim step ⅓, plain
30-day vol estimator, 5% drift band, state-D gate, E = 100% cash). 26-year
QQQ-core proxy 2000–2026: **25.46% CAGR / Sharpe 1.071 / max drawdown
−27.0%** (QQQ buy-and-hold 8.7% / 0.45 / −80%). Real instruments, DAILY
with the drift band, Nov 2015–Sep 2026: **37.30% / 1.475 / −18.6%** (with
50% XLU in E, earlier the same day: 25.74% / 1.077 / −28.5% and 37.75% /
1.484 / −19.4%; the 2026-09-09 design 22.18% / 0.913 / −33.6% and 29.66% /
1.145 / −32.9%; QQQ 18.4% / 0.94 / −35.5%, SPMO 17.4% / 0.94 / −28.3%).
Search-era Sharpe 1.399, holdout (2000–2015) 0.825 — **below the 0.872 the
breadth half of the D gate alone gives in the holdout**; ~48 rebalances/yr
at the 5% band. Pre-gate (2026-09-09 design):
22.18% / 0.913 / −33.6%, S 1.103, H 0.768, ~47 rebalances/yr. (Under the max(10,30)
estimator live 09-07..09-09 these read 22.12 / 0.938 / −32.8, real 30.67 /
1.260 / −25.3, S 1.150 H 0.780, ~68 rebalances/yr — every difference inside
bootstrap noise; see "Volatility estimator reverted".) A
2022-type year is about −19% real / −27% proxy; a COVID-shaped event about
−25% to −33%; a −5% QQQ day is about −10%. **Execution assumption: these
figures assume fills at the signal-session close. One session of lag costs
about 3.1pp of CAGR and 4.8pp of drawdown — see the reconciliation below,
and `fill_quality.py`, which now measures it.**

**Change log (newest first).**

| Date | Change | Evidence |
|---|---|---|
| 2026-12-18 | **XLU retired** (owner "Delete everything relate to xlu"): its target had been 0 in every state since 2026-09-19. Live book 7 legs (SPY/VTI, TQQQ, QLD, VIXY, QQQ, SQQQ, BOXX; `live_run.LEGS_NOW`, `state.drop_xlu` refuses a non-zero XLU weight); no XLU quote, close, live_closes column or data refresh; research `load_panel` carries XLU flat past its frozen file end (designs before 2026-09-19 that held XLU end there); historical data files, run files and research notes kept as the record. Yearly backtest unchanged (51.7% / 2.11 / -16.8%) | **owner decision** |
| 2026-12-18 | **SQQQ either-or with the long legs** (`state.to_live8` + validator): SQQQ is held only when no long equity leg (core, TQQQ, QLD, XLU, QQQ) is in the target; the longs win (e.g. the VIX-panic QQQ leg on a gate day). Backtest of the exclusive rule: real +0.044 / proxy +0.054 / 2001-10 +0.041 Sharpe vs live (all-gate-days version +0.057 / +0.069 / +0.024) | **owner decision** ("it's either or") |
| 2026-12-18 | **SQQQ 25% on breadth-gated D days** (`state.sqqq_gate_active` / `to_live8`, 8th leg, from the 2026-12-18 run): macro D, effective D and breadth pct < 0.20 move 25% of the account from BOXX into SQQQ. Real 2015-26 51.7 -> 54.4% / 2.106 -> 2.163 / max DD -16.8% unchanged; proxy 2010-26 1.764 -> 1.833; untouched 2001-10 0.904 -> 0.927; robust to one session late and 10x costs; the 200-day half of the gate failed out of sample and is not used (`research_notes/sqqq_def_2026_12/`). Single-day risk: about -3.6% of NAV on the worst historical SQQQ day | **owner decision** ("Live 25%") |
| 2026-12-18 | **VIXY entry level back to 18** (same day, before any run used 19): stepped entries (19/18, 20/18, 23/18, three- and four-step ladders) and single levels were tested on the current design; none beats 18 (Sharpe 2.106, max DD -16.8%); 19's edge was the 2 Dec 2026 miss seen in hindsight (`research_notes/vixy_entry_2026_12/`) | **owner decision** ("back to 18") |
| 2026-12-31 | **Half risk in D while RSP is weaker than SPY** (`rsp_rule.py`, `state.rsp_half`, owner "Put these two to live"): on an effective-D day with the D gate off, the core, TQQQ, QLD and QQQ legs are halved into BOXX when the equal-weight S&P 500 (RSP) reads a weaker six-state than SPY; VIXY keeps its size. RSP joins the quote list. A missing RSP or SPY price in state D stops the run (guard). Alone 53.8% / 2.187 / -16.7, together with the row below 54.8% / 2.216 / -16.7 against 53.9% / 2.161 / -16.7 on 2015-26; 2001-10 0.931 against 0.919, 2010-15 1.312 against 1.344. Nine cases on 2015-26 (`research_notes/rsp_states_2026_12`, `macro_first_2026_12`). Owner decision, not a proven gain. |
| 2026-12-31 | **Main state wins on a downgrade** (`state.MAIN_WINS_ENABLED`, owner "Put these two to live", live from the 31 Dec run): when the 50/200 state drops a rank (A, D, B/C, E, F), the 20/100 fast read may not lift it (F to C, B/C to A) until the fast read itself changes. So macro C -> F with the fast read still C now sells the core. Backtest 2015-26 54.8% / 2.190 / -16.7 against 53.9% / 2.161 / -16.7, nearly all of it Dec 2018; 8 cases since 2001; no change 2021-26, slightly worse 2010-15 (`research_notes/macro_first_2026_12`). Owner decision, not a proven gain. |
| 2026-12-24 | **No VIXY in full C** (`state.VIXM_OFF_FULL_C`, `vixm_blocked`; owner "I'd go for 2.162", from the 2026-12-28 run): the VIXY sleeve is off while the macro state itself is C (and effective C); its share stays in BOXX. Fast C (macro F lifted to C) keeps it, as do A, B, D1/D3, E and F. The latch and the session cap keep counting while it is off. Real 2015-26 53.7% / 2.158 -> 53.9% / 2.161, max DD -16.7% either way. **Owner decision, not a measured edge:** 28 sessions in 11 years, inside noise; no VIXY in any C is 2.154 (`research_notes/vix_ratio_2026_12`, `no_c.py`). First effect: macro turned C on 24 Dec, before this rule existed, so the 28 Dec run sells the 6,556 VIXY if macro is still C. |
| 2026-12-24 | **VIXY 15-session cap with buy-back** (`state.vixm_cap`, `VIXM_CAP_SESSIONS`, `VIXM_REBUY`; owner "Add it", from the next run). The sleeve is sold 15 sessions after it came on; while the signal is still on it comes back as soon as any one holds: VIX up 3% from its low since the sale, VIXY 3% cheaper, QQQ 1% below its high since. A buy-back restarts the count. Real 2015-26 53.7% / 2.152 -> 53.7% / 2.158, max DD -16.7% either way. **Owner decision, not a measured edge:** it differs on 6 sessions in 11 years, and caps of 13, 14, 16, 17 and 18 sessions all score below no cap (`research_notes/vixy_exit_2026_12`, `cap15.py`, `cap15n.py`). For the position opened 18 Dec, session 15 is 12 Jan 2027. A missing VIXY price now also stops the run (VIX DATA MISSING guard). |
| 2026-12-23 | **Missing VIX data = no trade** (owner "yes, make the VIX fix now", "the default rule should be no trade"; `live_run.vix_inputs`, guard `VIX DATA MISSING`). Before, any gap in the VIX / VIX3M data (even only the prior session's late CBOE close) set the VIXY sleeve to 0% and sold it. Now a late close is filled from the reading that day's own run saved; with neither, or no VIX today, the run stops (exit 2): nothing traded, every position kept, reported. That also holds back any other trade due that day. No backtest effect. |
| 2026-12-23 | **Weekly report: Frec tax-loss offset** (RUNBOOK 2.4, `paper-track/frec_offset.py`; reporting only, no trading rule changed). Compares Frec's harvested losses with this account's realized gains and flags BEHIND / FALLING BEHIND. The weekly tasks also run on the week's last trading day when Friday is a holiday. |
| 2026-12-22 | **Signal price guard** (`live_run.price_jumps`, owner "Yes"): the trade run stops (exit 2, nothing traded, suspect prices not saved) when QQQ or QQEW moves more than 20% between consecutive closes in the last 260 sessions, today's price included. Found by the design review (research_notes/review_opus_2026_12): an unadjusted 2:1 QQQ split read as -51% against the 200-day and would have sold the core. The largest real move since 2022 is 12.0%. No change to any trading rule. |
| 2026-12-18 | **VIXY entry level 18 -> 18.5** (`state.VIXM_ENTRY_VIX`, owner "change to 18.5", from the 2026-12-18 run): the latch turns on at a VIX close at or below 18.5 (owner "VIX<=18.5"; VIX <= VIX3M and QQQ vol >= 20% unchanged). Backtest 2015-26: 52.3% / 2.12 / -16.8% vs 18 at 51.7% / 2.11 / -16.8%; most of the gap is the 2 Dec 2026 close (18.38), so it is partly hindsight (research_notes/vixy_entry_2026_12). |
| 2026-12-18 | **Core rotation: ranked backups** (`state.CORE_BACKUPS`, owner "rank these as backup and when vti is active, bring it to quote list"): after SPY and VTI the core opens in the first of IWB, SCHX, VV, VONE, ITOT, SCHB with no loss sale inside 30 days. The runs quote SPY and VTI always and one backup only once the rotation is active (VTI or a backup held, SPY in a wash window, or the last open not SPY); `live_run.py quotes` / preflight print the list. All ~51% / 2.09 / -16.8% as the core, 2015-26. No effect while the core lives in SPY. |
| 2026-12-18 | **VIXY entry level 18 -> 19** (`state.VIXM_ENTRY_VIX`, from the 2026-12-18 run): the latch turns on at a VIX close below 19 (with VIX <= VIX3M, QQQ vol >= 20% unchanged). Current design, real 2015-11..2026-12: 18 51.7% / 2.106 / -16.8%, 19 51.4% / 2.087 / -16.8%; both on the 17.5-19 plateau, same max DD; 19 holds the sleeve more often (10.5% of days vs 8.5%) (`research_notes/vixy_entry_2026_12/`) | **owner decision** ("Do 19") |
| 2026-12-18 | **Tracking-breach rule reworded** (RUNBOOK 3; docs only): "the model" is `data/live_nav_index.csv` (the targets each run computed, on the closes; never re-run), "live" the account's time-weighted return net of transfers; monthly gaps summed from December 2026; pause at -3 pp cumulative, unchanged | **owner decision** ("reword", over building an as-of-date backtest model) |
| 2026-12-17 | **15:54 reprice** (operations; `live_run.py reprice`, RUNBOOK 1.4): fresh quotes at 15:54 reset each limit to the touch, capped 0.3% from the 15:50 price; the decision, quantities and the cap stay the signal's. Prompted by the 17 Dec run (SPY limit 4 minutes stale, one chase, $197.84 left over) | **owner decision** ("add the 3:54 reprice step") |
| 2026-12-17 | **Final sweep after every trade** (operations; `live_run.py final-sweep`, RUNBOOK 1.4): once a trade run's orders have filled, whatever cash is left (fills away from the 15:50 prices, chase re-prices) buys BOXX as the last order; nothing under $1; refused above 20% of the account (an unfilled order: report it) | **owner decision** ("Last step should always be filled boxx with whatever cash is left") |
| 2026-12-17 | **Idle-cash sweep: all cash to BOXX** (operations; `cash_sweep.py`, from the 2026-12-18 run): on a no-trade day every idle dollar from $1 up buys BOXX (was: $100 minimum, split across under-target legs by shortfall); drift is left to the 5% band; the deposit-plan and 20%-of-account rules still come first | **owner decision** ("make sure to buy into boxx with all cash") |
| 2026-12-16 | **Core rotation SPY/VTI for wash sales** (from the 2026-12-17 run; `core_rotation.py`, RUNBOOK 2.3b-core): the core opens in SPY unless SPY had a loss sale in the last 30 days, then in VTI; a held core ticker is kept; never both. Backtest: 24 of 50 full core exits 2015-26 were losses and 21 were re-bought inside 30 days; VTI as the core 50.6% / 2.078 / -16.8% vs SPY 50.6% / 2.085 / -16.7% (`research_notes/core_2026_12/`). VTI chosen over VOO/SPYM because it tracks a different index. Weights, signals and every other leg unchanged | **owner decision** ("build the SPY/VTI rotation"; "keep spy" as the core) |
| 2026-12-04 | **Margin-funded deposits section removed** (operations/docs only): the loan closed 2026-10-19 and draws have been off since 2026-10-16; the section's text stays in git history, the change-log rows below and `data/margin_loan.json` (status `closed`) keep the record; `margin_funding.py` stays inert with draws off | **owner decision** ("remove the margin section" — "won't happen") |
| 2026-11-30 | **Operations: `live_run.py preflight` and `fit-buys`** (RUNBOOK 1.0 and 1.4); no design change | owner request ("do all of them") after two near-misses: on 2026-11-27 the regular 15:50 run, firing after the 13:00 early close, would have overwritten the 12:50 run's input file (preflight now exits 3 before anything is written; next early close 2026-12-24); on 2026-11-30 a QQQ sale re-placed 0.15% under its limit left $472 less cash than the printed BOXX buy needed (fit-buys resizes the buys to the buying power after the sells); `consistency_check.check_preflight_and_fit_buys` |
| 2026-11-21 | **Deep-E entry/exit band −6% / −4%** (live from the 2026-11-23 session): the deep-E leg enters on an effective-E day with QQQ's 200-day gap at or below −6% and, once on, stays on (any state, with the hold through F) while the gap is at or below −4%; before that session both lines are −5% (`DEEP_E_ENTRY_GAP200`, `DEEP_E_EXIT_GAP200`, `DEEP_E_BAND_FROM_SESSION`, `deep_e_lines`) | **owner decision** ("Switch to -6/-4"); `harness_live`, hold-through-F design, data to 2026-11-20: real 51.3% / 2.093 / −16.5% → 51.0% / 2.088 / −16.8%, proxy 34.3% / 1.484 / −22.1% → 34.2% / 1.481 / −22.1%; round trips real 19 → 10, proxy 34 → 18 (≤3-session spells 12 → 5 / 22 → 7) with the same days held. Adopted to halve ~half-book round trips and wash-sale chances in a taxable account, which the 2bp cost model does not capture — not for return; exits above −4% lose and −1%/0% double the proxy drawdown (`research_notes/deep_e_hold_2026_11/`) |
| 2026-11-21 | **Deep-E held through F** (live from the 2026-11-23 session): the deep-E QQQ leg still enters only on an effective-E day with QQQ ≥5% under its 200-day, but once on it stays on in any state while the 200-day gap stays at or below −5%; it leaves only when the gap recovers above −5% (the turn from E to F no longer sells it) (`DEEP_E_HOLD_THROUGH_F`, `DEEP_E_HOLD_FROM_SESSION`, `deep_e_series`; `live_run.reading()['deep_e']`; `harness_live` follows it) | **owner decision** ("Go with option 1"); `harness_live`, live design, data to 2026-11-20: real 50.9% / 2.09 / −16.5% → 51.3% / 2.09 / −16.5%, proxy 34.1% / 1.48 / −22.1% → 34.3% / 1.48 / −22.1%; years that differ 2003 +2.0, 2006 +1.7, 2008 −0.1, 2016 +0.7, 2022 +0.7, 2025 +1.4; binds on a handful of spells only. Rejected: entering in F too (proxy max DD −38.5%; 2001 −24.5, 2002 −16.3, 2008 −11.3 pts) and holding until the state leaves E/F (real 49.8% / 2.02 / −18.3%, 2020 −14.7 pts) (`research_notes/deep_e_hold_2026_11/`) |
| 2026-11-20 | **Core leg SPMO → SPY** (`state.CORE_INSTRUMENT = 'SPY'`; `live_run`/`cash_sweep`/`deposit_plan`/`l1_tracker` use it; `live_closes.csv` keeps an SPMO column for the shadow tracks, which still model SPMO); no trade on the day (no core held, state E) | **owner decision** ("Switch to SPY"): frees the owner's IRA to hold SPMO with no wash-sale overlap; inside the live design the core moves results little — real total return 2015-11..2026 SPMO 45.7% / 1.95 / −19.3% vs SPY 44.5% / 1.92 / −19.3%, 2018-03..2026 45.2% / 1.87 vs 44.8% / 1.90 (JMOM 45.0% / 1.89); research panels keep SPMO as 'core' (`research_notes/ira_2026_11/`) |
| 2026-11-19 | **Pre-committed rules**: (1) **risk brake** — every non-BOXX leg at half size once the strategy NAV is 40% below its peak, full size again once the full-size strategy is within 20% of the peak (`live_run.RISK_BRAKE_*`, `brake_step`, `data/risk_brake.json`); (2) **pause** — `data/trading_paused.json` stops all trading until the owner deletes it; written on the same guard 3 runs in a row or a ≥3 pp cumulative live-vs-model tracking gap (monthly check); (3) **review flag** — rolling 3-year live return below cash (from 2029-09) | **owner decision** ("Do all 3"); 500×10y Monte Carlo of the overlay: −0.0..−0.8 pp median CAGR, 5th-pct max DD −56→−49% (holdout L60), −55→−49% (proxy L60), fires on 21–51% of 10-year paths, never in history; −30% / to-cash / permanent-stop / vs-QQQ variants worse (`research_notes/stop_rules_2026_11/`) |
| 2026-11-17 | **D gate on the day's high ("L1") switched OFF** (`DGATE_HIGH_ENABLED = False`); the gate reads the 15:50 price only, as before 2026-11-11. `qqq_high` is still fetched and logged; `l1_tracker.py` follows L1 on paper | **owner decision** ("turn L1 off") after the adoption backtest was found to read the close after 2026-09-04 (`data/qqq_ohlc.csv` ends there). With complete highs (`harness_live.py`): real without L1 51.1% / 2.100 / -16.5%, with L1 50.6% / 2.064 / -25.4% (it opens the gate on 2026-11-04 on a 10:15 ET high, +3.07% over the 200-day, and is 2.0x long into the -6.4% day of 11-05); proxy 2001 34.0% / 1.480 / -22.1% vs 35.1% / 1.505 / -24.9%. L1's effect is one spell: real total -2.75 pp, +16.8 pp without the 10-30..11-04 spell. 21 variants (higher bar, close confirmation, reversal filter, typical price, two days, half size, VIX filters) all fail the pre-registered rule (`research_notes/l1_variants_2026_11/`) |
| 2026-11-11 | **D gate on the day's high ("L1")**: the gap200 half of the D gate reads max(15:50 price, QQQ intraday high up to the run) against the 200-day SMA; the trade still fills at 15:50 (`DGATE_HIGH_ENABLED`, `DGATE_HIGH_FROM_SESSION`, `gate_gap200`; `live_run` input `qqq_high`, `data/qqq_highs.csv`; RUNBOOK 1.1 fourth call) | **owner decision** ("Embed L1", live from the 11 Nov 15:50 run); research on daily H/L, fill at the close: real 53.1% / 2.053 / −18.3% → 56.0% / 2.109 / −18.3%, proxy 34.4% / 1.411 / −22.1% → 37.1% / 1.485 / −22.9% (pre-cap, pre-VIXY design); 12 extra entries real, 33 proxy; **not verified on 15:50 intraday highs** (daily high includes 15:50–16:00; a crude cut kept ~80% with maxDD −20.4% / −24.5%); exit on the low hurts and was not adopted (`research_notes/dgate_high_2026_11/`) |
| 2026-11-11 | **Gross cap 2.0x** (`GROSS_CAP`, `apply_gross_cap`, passed by `live_target_weights`; engine `cfg['gross_cap']`) and **volatility sleeve VIXM 75% → VIXY 35% of the cash leg** (`VIXM_INSTRUMENT`, `VIXM_CASH_SHARE`; the leg keeps its internal name `vixm`; `live_run`/`cash_sweep`/`deposit_plan` use the ticker; `live_closes.csv` keeps the VIXM column and adds VIXY); book 100% BOXX on the day, no trade | **owner decision** ("add the 2.0x cap and VIXY swap") after the independent review; real 53.6% / 2.068 / −18.3% → cap 49.5% / 2.070 / −16.5%, VIXY 53.1% / 2.055 / −18.3%, both 49.1% / 2.058 / −16.5%; proxy cap 31.9% / 1.410 / −22.1%; `review_2026_11/` |
| 2026-11-11 | **B row 75% SPMO / 25% TQQQ → 50% SPMO / 50% BOXX** (`TARGET_WEIGHTS['B']`, `monte_carlo.LIVE`) | **owner decision** ("change b", 2026-11-10); on the design with deep-E and VIX-panic: real 52.7% / 2.039 / −18.3% → 53.2% / 2.054 / −18.3%, proxy 33.8% / 1.384 / −23.6% → 34.4% / 1.412 / −22.1%; monotone toward cash on both panels, holds ex-2020 and one session late; thin — the B row binds on 0.7% of real sessions (3 spells), 1.2% proxy (15) (`research_notes/deep_e_2026_11/bx_test.log`) |
| 2026-11-11 | **VIX-panic QQQ leg**: a latch ON at a VIX close >= 30, OFF below 25; while ON 25% of the cash leg is QQQ, in any state, after VIXM and deep-E (shared QQQ slot, 75% cap); a flip is a regime trigger (`VIX_PANIC_*`, `vix_panic_series`, `vixm_state()['panic']`) | **owner decision** ("QQQ with 25% of the cash leg when VIX >= 30", 2026-11-10); on top of deep-E: real 50.35% / 2.021 / −18.3% → 52.03% / 2.022 / −18.3%, proxy 32.38% / 1.372 / −22.1% → 33.76% / 1.384 / −23.6%; ex-2020 +1.14 / +1.19; lag +1.72 / +1.37; bootstrap not significant (risk scales with return); buys spikes down a bear (`research_notes/deep_e_2026_11/bp_test.log`) |
| 2026-11-11 | **Deep-E QQQ leg**: on an effective-E day with QQQ at least 5% under its 200-day, 50% of the cash leg (BOXX + VIXM) is held in QQQ, after the VIXM sleeve takes its share; off when either condition ends; a flip is a regime trigger (`DEEP_E_*`, `deep_e_active`, `apply_deep_e`, `live_target_weights7`, 7-leg `live_run.LEGS7`) | **owner decision** ("50%", instrument QQQ, 2026-11-10); real 2015-11..2026-11 46.6% / 1.928 / −18.3% → 50.4% / 2.021 / −18.3%, proxy 2001–2026 30.5% / 1.314 / −24.3% → 32.4% / 1.372 / −22.1%; ex-2020 +1.75 real / +1.13 proxy; random-E placebos P 0.000; ~54% of the real gain is 2020; E days 2–5% under the 200-day lose; one session of lag → +1.5 real (`research_notes/deep_e_2026_11/`) |
| 2026-11-06 | **A base 20/80 → 40/60 for every A session from 2026-11-06** (`A_BASE_ROWS`, `A_BASE_FROM_SESSION`; 20/80 kept in `A_BASE_FROM_SESSION_PRIOR`); book in E on the day, so no trade until the book enters A | **owner decision** ("change to 40/60"); re-run through 2026-11-05, real ETFs with VIXM, 2bp: 2026 YTD 40/60 +19.4% / max DD −16.8% vs 20/80 +19.5% / −19.1%; years 2022 −8.1% vs −11.1%, 2023 +82.5% vs +108.4%, 2024 +79.4% vs +88.1%, 2025 +28.8% vs +27.0% |
| 2026-10-30 | **A base 40/60 → 20/80 for every A session from 2026-10-30** (`A_BASE_ROWS`, `A_BASE_FROM_SESSION`; 40/60 kept in `A_BASE_FROM_SESSION_PRIOR`); book in D2 on the day, so no trade until the book enters A | **owner decision** ("Change to 20/80"); engine real 47.2% / 1.959 / −18.4% → 53.5% / 1.911 / −20.3%, proxy 30.7% / 1.321 / −22.2% → 33.9% / 1.301 / −26.5%, holdout Sharpe 0.988 → 0.961; −15% drawdowns 3 → 7 real; time >15% down 0.9% → 6.9% real, 9.1% → 14.2% proxy |
| 2026-10-29 | **D zone buffer ±0.5%** on both ladder lines (`D_ZONE_BUFFER`, `d_zone_step`, `d_zone_series`; `live_target_weights(..., zone=)` required on an ungated D day; VIXM-off-D2 and the shadow tracks follow the buffered zone; engine `cfg['d_buffer']`); no trade on the day (book in D2 both ways) | **owner decision** ("add it then"); `d_zone_buffer_study.py`, pre-registered, passes all four rules: real 43.5% / 1.831 / −18.4% → 44.0% / 1.849 / −18.4%, proxy 30.2% / 1.306 / −24.6% → 30.7% / 1.321 / −22.2%, holdout 0.973 → 0.988, 20 bp +0.030 / +0.027; bootstrap P 0.23 / 0.12 — small, inside noise; engine == `state.py` on 934 proxy D sessions |
| 2026-10-22 | **VIXM off in ungated D2** (`VIXM_OFF_D_ZONES = ('D2',)`, `vixm_blocked`, applied inside `live_target_weights_with_vixm`); gated D, D1, D3 and every other state keep the sleeve; entering/leaving D2 is already a regime trigger | **owner decision** ("turn off vixm in d2 only"); `vixm_by_state.py`: D2 the only losing state (−1.4%, 2 spells / 19 days); live 47.7% / 2.005 / −18.4% → 47.9% / 2.006 / −18.4%, bootstrap P(not better) 0.40 — inside noise |
| 2026-10-22 | **re-baseline** (no design change): one run of the live design after the day's changes — real with VIXM 47.7% / 2.01 / −18.4%, proxy 30.4% / 1.32 / −24.6%, holdout 20.8% / 0.97 | `rebaseline_2026_10_22.py`; engine = `monte_carlo.py` (verified vs `state.py`) |
| 2026-10-22 | **D3 → 100% TQQQ (3.0x)** (`D_LADDER_ROWS['D3'] = (0, 1, 0)`); D3 no longer follows the A row; never held live at the earlier rows | **owner decision** ("Change d3 to 100 tqqq"); engine vs D3 40/60: real 44.5% / 1.892 / −18.4% vs 44.0% / 1.887 / −17.7%, proxy 30.4% / 1.320 / −24.6% vs 29.9% / 1.309 / −24.2%, holdout 20.8% / 0.973 vs 20.2% / 0.959; rests on 8 (real) / 17 (proxy) one-to-two-day episodes |
| 2026-10-22 | **A base 25/75 → 40/60 for every A session from 2026-10-22** (`A_BASE_ROWS`, `A_BASE_FROM_SESSION`; the 25/75 session override kept in `A_BASE_FROM_SESSION_PRIOR`); **D3 25/75 → 40/60 the same day** (`D_LADDER_ROWS`; owner: "Change d3 also"; never held live at 25/75; D3 now 2.2x < D2 2.5x); book in D1 on the day, so no trade unless the book enters D3 or A | **owner decision** ("change to 40/60"); engine real 48.8% / 1.864 / −19.0% → 44.2% / 1.890 / −17.7%, proxy 32.5% / 1.300 / −27.5% → 30.1% / 1.313 / −24.4%; avg drawdown −4.4% → −3.7% real; −15% drawdowns 7 → 4 (2015–2026); D3 also at 40/60: real 44.0% / 1.887 / −17.7%, proxy 29.9% / 1.309 / −24.2% |
| 2026-10-22 | **vol estimator plain 30d → max(10d, 30d)** (`VOL_ESTIMATOR_MAX_ENABLED = True`); the VIXM sleeve's "QQQ vol ≥ 20%" test pinned to the plain 30d (`vixm_state`); no holdings change on the day (both readings under 20%) | **owner decision** ("Embed the change"); Monte Carlo, 12 cells: higher Sharpe on 55–73% of paths and shallower MaxDD on 79–93% in every cell, CAGR −1.3..+0.6pp, ~+7 rebalances/yr; still wins all 12 cells against plain 30d at the exposure-matched target; holds on the no-COVID holdout and under one session of lag; "Monte Carlo of the live design" |
| 2026-10-19 | **funding triggers removed** (`live_run.FUNDING_TRIGGERS = False`): no drawdown-tier or turn pushes and no margin draws; the drawdown log still records tiers. The 6826 margin loan was repaid by the VTI/VXUS sale and the long-term watch retired | **owner decision** ("remove the funding trigger"; Robinhood consolidated into the strategy account) |
| 2026-10-16 | **margin draws OFF** (`margin_funding.DRAWS_ENABLED = False`): no new draws, no netting re-borrows; the existing $19,700 loan still repays into 6826 via netting and recovery / 252 sessions; the −15% catch-up draw cancelled untransferred | **owner decision** ("No more margin transfer then"): a transfer out of 6826 in its bonus hold period moves part of the bonus with it; "Margin-funded deposits", Draws OFF |
| 2026-10-16 | **margin cap min(4% account, 25% collateral) → min(10% account, 25% collateral)** (5% and 10% / 20% were set briefly the same day; `margin_funding.CAP_ACCOUNT_PCT`): ≈ $34.8k today, collateral-bound, ~7.4% of the account | **owner decision** ("raise the cap to 5%", "use 10% account and 20% collateral", then "Do 10% and 25%"); netting backtest by account cap (no collateral limit in the harness): 4% +0.200 / +0.138, 5% +0.257 / +0.169, 6% +0.294 / +0.209, 10% +0.573 / +0.434 pp/yr real / proxy; worst loan scales with the cap; margin call at $34.8k needs the collateral −64%; "Margin-funded deposits", Cap |
| 2026-10-16 | **margin netting**: while a margin loan is drawn the strategy holds no BOXX — targets on the imaginary account (account + netted principal), the BOXX leg pays the loan down (kept as cash, `MARGIN REPAY` push after 2 sessions, owner transfers), the netted amount re-borrowed in full (`MARGIN DRAW (re-borrow)`) when the BOXX leg shrinks; moves under max($1k, 1%) ignored unless whole; VIXM does not net (`margin_funding.net_step`) | **owner decision** ("when there is a margin, we shouldn't be holding any portion in boxx"; "leave it as buying power, give me a notification, I will transfer it"); vs the 2026-10-13 rule: +0.134 → +0.200 pp/yr real, +0.067 → +0.138 proxy, interest −58%, transfers 9.4 → 13.0/yr; "Margin-funded deposits", Netting |
| 2026-10-13 | **margin-funded drawdown deposits**: each funding-policy event is funded with a margin loan in the individual account ending 6826 (transferred to Agentic, swept in); loan capped at min(4% of the Agentic account, 25% of the 6826 collateral); the whole loan is repaid at the first of RECOVERY (NAV index back to the 252-day high before the first draw) or 252 sessions; on a repay day the trade run frees the amount as cash for the owner's transfer (`margin_funding.py`, `data/margin_loan.json`); the VTI/VXUS margin dip-buy plan is dropped | **owner decision** ("I want the rule to be based on a margin … and has an exit/repay plan"; repay rule and cap: "pick your own"); 5.25% margin vs no borrowing, cap 4%: recovery/12m +0.14 pp/yr real, +0.07 proxy; recovery/6m/E-F +0.01 / −0.08; recovery only +0.38 / +0.25 but open ~3y in 2000-03; "Margin-funded deposits (2026-10-13)" |
| 2026-10-09 | **running A spell → 25/75 from the 2026-10-09 session (one-time rebalance at the open)** (`A_BASE_FROM_SESSION`; an A-base change is reported as a regime change) | owner: "actually change to 75/25 tomorrow when market open" (supersedes "next A spell" for the running spell) |
| 2026-10-09 | **state-D ladder**: ungated D holds D1 (above the 100d) 50% SPMO / 50% QLD, D2 (100d–150d) 50% TQQQ / 50% QLD, D3 (below the 150d) 25% SPMO / 75% TQQQ; zone change = rebalance trigger (`d_zone`, `d_ladder_row`, `D_LADDER_ROWS`); **A base 25/75 for A spells starting on/after 2026-10-09** (`A_BASE_ROWS`; the spell running since 2026-08-04 keeps 50/50); shadow tracks v2/fastcut carry the ladder, sep19 does not | **owner decision** ("I will do pick", "next A spell"); real 54.7% / 1.977 / −19.4%, proxy 32.7% / 1.275 / −27.7%; ladder vs plain split at the same leverage Sharpe +0.08 / +0.05 (P 0.06 / 0.03); "State-D ladder" |
| 2026-09-30 | **idle-cash sweep**: on a no-trade day, idle cash of $100 or more (dividends, interest, leftovers) buys the legs below their dollar target in proportion to the shortfall; zero-target legs get nothing; skipped while a deposit plan is active or above 20% of the account (ask the owner). DRIP stays OFF in this account (`cash_sweep.py`, `data/cash_sweeps.csv`) | owner, after TQQQ paid $224: "you should have a plan for it"; a housekeeping rule, not a design change — the band never fires on dividend-sized cash |
| 2026-09-25 | **deposit plan closed early**: the remaining $200,007 is deployed in one go at the Mon 28 Sep run instead of tranches on 1 and 8 Oct | owner decision; a lump beat staging in about two of three historical windows (`deposit_staging_backtest.py`) |
| 2026-09-24 | **deposit cut to $300k, 3 × $100k tranches** (24 Sep, 1 Oct, 8 Oct), same rules | owner: ~$170k stays in the individual account for a transfer bonus |
| 2026-09-24 | **daily account push**: the 16:30 ET dashboard Routine, last in the day's chain, sends one summary notification every trading day after checking the day's records are committed (value, day's move, state/split, drift, trades, deposit progress, drawdown, recording status; action items first) | owner request; reporting only — the 15:50 runs keep their three event pushes |
| 2026-09-24 | **staged $400k deposit**: 4 × $100k tranches, one every 5 sessions from the first arrival (24 Sep, "stage from today"), capped by what has arrived; the unreleased reserve is parked in BOXX outside the strategy (`deposit_plan.py`, `data/deposit_plan.json`); weights unchanged, 40/60 kept | owner decision; lump beats 4 × weekly 68% (real) / 62% (proxy) of 6-month windows for a $3.6k / $1.4k median cost; the staged worst case is $6k / $13k better — less regret, not more return. "Staged deposit (2026-09-24)" |
| 2026-09-23 | **A base for the next spell 30/70 → 40/60** (`A_BASE_ROWS`) | owner decision; Sharpe flat across splits, 40/60 the cheapest step in long-run drawdown (`fall_protection_study.md` follow-ups 19–22) |
| 2026-09-23 | **trim v2 on probation**: paper shadow tracks (v2 / fast-cut / 19 Sep) in `shadow_tracker.py`, pre-registered revert rule ("Trim v2 on probation"); **live-path guard**: `live_target_weights` refuses to run if `TARGET_WEIGHTS` was modified in-process (research modules re-pin state E to 50% XLU on import) | critique fix 1; tracker reproduces the backtest within 0.05% over 2015–2026 on all three tracks |
| 2026-09-23 | **whipsaw carry**: held trim votes and the A spell start survive a non-A gap of ≤ 3 sessions (`A_SPELL_GAP_CARRY`); a 1-day dip no longer puts TQQQ back in, nor starts a new (40/60) spell | pre-registered no-harm test passed (`fall_protection_r16.py`, follow-up 14); real Sharpe 1.717 → 1.797, proxy MaxDD unchanged; 3 real events |
| 2026-09-23 | **extension trim v2**: TQQQ out at the first held vote, core ⅙ per vote; held votes step down one per new 15-day closing high, never below raw, reset outside A; **A base 30/70 for A spells starting on/after 2026-09-23** (50/50 kept in the spell in progress); **change freeze removed** | **owner decision**; post hoc, bootstrap P 0.06 / 0.14; "Extension trim v2" and `fall_protection_study.md` |
| 2026-09-19 | **state E → 100% BOXX** (was 50% XLU / 50% BOXX) | **owner decision**; all E rows within 0.013 Sharpe, cash has the shallowest tail; "State E → 100% cash" |
| 2026-09-19 | **state-D gate**: D row → 100% BOXX when breadth pct < 0.20 OR QQQ < 2% above its 200d SMA | **owner override**; fails holdout and bootstrap vs breadth alone; "State D gate" |
| 2026-09-09 | drift band 3% → 5%; Routines 15:55 → 15:50 ET; 16:10 watchdog + missed-run fallback; `session_lag` in fill log | "Execution improvements" |
| 2026-09-09 | vol estimator max(10,30) → plain 30d | nine studies 09-08/09; "Volatility estimator reverted" |
| 2026-09-06 | trim step 0.25 → ⅓ (A ×⅔/⅓/0); A 50/50 → 40/60 | step: both eras, controls, p=0.00; 40/60: owner decision; "Leverage under the trim" |
| 2026-09-06 | graded extension trim: A ×0.75/0.5/0.25 as QQQ clears 10/12/15% above its 100/150/200d | both eras, controls, p=0.00, real +2.7pp; "Extension trim" |
| 2026-09-06 | 20/100 fast re-entry overlay on B/C/F | both eras, controls, p=0.01; "Fast re-entry overlay" |
| 2026-09-06 | A 70/30 → 50/50, D 85% QLD → 100% QLD | owner decision on the frontier; "Return frontier, step 2" |
| 2026-09-04 | zero-target-leg sweep in `needs_rebalance()` | free; "Zero-target-leg sweep" |
| 2026-09-02 | B 25/75 → 75/25, A 80/20 → 70/30, D 70% → 85% QLD, F → 100% cash, micro overlay off | "State F -> 100% cash", "Improvement search", "The return frontier" |
| 2026-09-01 | volatility targeting, 3% drift band, gold removed | "Volatility targeting", "26-year stress test" |
| 2026-08-31 | SPMO core, QLD satellite, XLU in state E | "The XLU update to state E" |

**The two weight tables and the overlay chain above are GENERATED from
`state.py`** by `paper-track/gen_live_tables.py`, and
`consistency_check.py` asserts this file matches the code. They were
hand-maintained until 2026-09-07, when an outside review found the detailed
table still reading A = 50/50 and the overlay chain still reading 0.25 per
vote, two days after the code moved to 40/60 and ⅓. Do not hand-edit them;
regenerate.

## Trim v2 on probation — shadow tracks and the revert rule (2026-09-23)

Trim v2 was an owner decision on post hoc evidence (~93 arms, bootstrap short
of significance), and its trade-off is structural: the hold buys the drawdown
protection and costs the melt-ups (`fall_protection_study.md` follow-ups
12–13). It is therefore judged FORWARD, on market paths nobody has seen, by a
rule written before any forward data exists. `paper-track/shadow_tracker.py`,
log `data/shadow_tracks.csv`, updated once per completed session by the daily
run from the inputs it already computes:

- **v2** — a paper copy of the live rule (engine-for-engine, no fills or deposits);
- **fast-cut** — v2 without the hold (TQQQ out at the raw vote count, back as
  soon as the votes clear); same base row, same whipsaw carry;
- **19 Sep** — the v1 trim design, A 50/50 (information only).

**The rule (pre-registered 2026-09-23; do not edit once forward data exists).**
A *vote spell* is an A spell in which the raw vote count reached ≥ 1. The
window runs from the first session of the first vote spell after 2026-09-23 to
the last session of the **second completed** vote spell.

- **REVERT** (recommend switching to fast-cut-only): v2's return over the window
  trails fast-cut's by **more than 10 points**, AND v2's max drawdown in the
  window is **not at least 1 point shallower**.
- **AFFIRM** (keep v2, stop comparing): QQQ fell **more than 10%** from a
  running high inside the window, AND v2's max drawdown is **at least 5 points
  shallower** than fast-cut's.
- Otherwise **INCONCLUSIVE**: keep v2; extend the window by the next two
  completed vote spells, cumulatively.

`revert_check()` reports the verdict; it never changes the design. The owner
decides. The weekly report carries `summary_line()`.

## Change freeze — REMOVED 2026-09-23 (owner decision)

The freeze of 2026-09-07 (no design changes until 2026-12-07) was removed by the
owner on 2026-09-23 ("delete the whole December freeze thing"). No freeze is
in force. The research record in Part II keeps the dated mentions of it as they
were written.

## Execution improvements (2026-09-09, owner: "apply all 5")

The nine studies of 09-08/09 ranked execution discipline above any
indicator: the design's timing value is 10.6 / 8.0 / 6.6 pp/yr at 0 / 1 / 2
sessions of delay (style attribution), a next-open fill costs −0.77 pp/yr
(P 0.79, inside noise) while a full-session SIGNAL lag costs −2.6 pp/yr
proxy / −1.8 real (overnight/intraday). The owner asked how to improve
execution; five items were proposed and applied together. None changes a
weight or an overlay; one (the band) changes a parameter and was tested to
the freeze's standard first.

1. **Missed-run watchdog + fallback.** New Routine
   `trig_01Mm7fLoSeTacPcgrNAvVbmm` ("Execution Watchdog"), Mon–Fri 16:10 ET
   (`10 20 * * 1-5`), self-bound to this session. It verifies the 15:50 run
   completed (NAV row, orders if the band fired, commit); if not, it
   recomputes the reading on the OFFICIAL close and executes that signal
   at the next opportunity — extended-hours WHOLE-SHARE limit orders if the
   reading is available, otherwise the next open — recording the fills with
   `session_lag=1`, and sends one push notification. Rule of thumb written
   into both prompts (section 0b): *lose the overnight, never the signal.*
   The fallback is the measured −0.8 pp/yr path; a skipped session is the
   −2.6 pp/yr path.
2. **Pre-staging.** Both trading Routines moved from 15:55 to **15:50 ET**
   (daily `50 19 * * 1-4`, weekly `50 19 * * 5`) and the prompts now fix
   the order of work: compute 15:50–15:54, place orders 15:54–15:57 and
   never after 15:59, everything else (fill record, NAV row, notifications,
   artifact, commit) after the close. Item 5 below measures what the
   earlier read costs.
3. **Drift band 3% → 5%** (`REBALANCE_DRIFT_BAND = 0.05`). The standing
   candidate since 09-01, re-tested on the full live design through the
   harness (band is the only difference; same rows, 4bp one-way):

   | band | 26y proxy | S / H | rebalances/yr | L1 turnover/yr |
   |---|---|---|---|---|
   | 3% (was) | 22.15 / 0.912 / −33.3 | 1.100 / 0.769 | 54.8 | 31.8x |
   | **5% (live)** | **22.18 / 0.913 / −33.6** | **1.103 / 0.768** | **47.1** | 31.6x |

   `drift_band_test` on the base design (no overlays): 18.02 / 0.740 / −36.3
   and 33 rebalances/yr at 5% vs 17.98 / 0.739 / −36.4 and 42 at 3%.
   Performance-neutral; 14% fewer rebalances on the full design (22% on the
   base — the overlays fire on regime changes the band cannot gate), so
   fewer fills to get wrong. Turnover is essentially unchanged: the band
   removes small trades, not exposure. Real weekly rows are rebalanced
   weekly and do not use the band, so the real figure (31.40 / 1.248 /
   −25.0) is unchanged. `improvement_search` now imports the band from
   `state.py` so the harness and the live gate cannot drift apart;
   `consistency_check` is parametric in the band (14/14 at 5%). A 5% L1
   drift is about 2.5 percentage points of the portfolio in the wrong leg.
4. **Fill-quality tracker: `session_lag`.** `record_fill()` takes
   `session_lag` (0 = same session as the signal, 1 = the session after);
   `summarize()` counts only lag-0 fills toward the 25bp per-leg alarm and
   the 4bp cost comparison, and reports lagged fills separately
   (`n_lagged`, `lagged_weighted_bps`). On a lagged fill the number is
   mostly the overnight gap, not execution, and the 2026-09-08 deposit
   deployment (three legs, −34.6bp, i.e. price improvement) was exactly
   that: recorded now as lag 1. The CSV gained the column; legacy rows
   are lag 1.
5. **The last five minutes, measured.** 47 sessions of 5-minute QQQ bars,
   2026-07-01 to 2026-09-08:

   | | mean abs | sd | max |
   |---|---|---|---|
   | 15:50 → official close | 13.8 bp | 19.0 | 63.8 bp |
   | 15:55 → official close | 8.2 bp | 12.6 | — |
   | last 5-min bar vs official close | 1.1 bp | | |

   Reading the strategy at the 15:50 price instead of the official close
   changed the macro state on 0/47 sessions, the effective state 0/47, the
   trim vote count 1/47, and the vol multiplier by 0.0014 on average
   (max 0.0103). Moving the fire time earlier therefore changes the
   DECISION essentially never; the price gap is sign-agnostic (mean +3bp)
   and is not a cost. Worth re-running once a quarter as the fill log fills.

**What did not change.** Weights, overlays, estimator, cost model, the
15:5x same-session convention. The standing figures move from
22.15 / 0.912 / −33.3 (S 1.100, H 0.769) to 22.18 / 0.913 / −33.6
(S 1.103, H 0.768) purely from the band; treat them as the same design.

## Execution quality — measured, not assumed (2026-09-07)

`paper-track/fill_quality.py`. The drawdown reconciliation showed one extra
session between signal and fill costs 3.1pp of CAGR and 4.8pp of drawdown,
which is larger than any design change argued over this week — and nothing
measured it. Every rebalance now records, per leg, the realised fill price
against the official close of the signal session, with `slippage_bps`
COST-POSITIVE for both sides (a buy above the reference and a sell below it
are both positive = money lost). `summarize()` reports notional-weighted
slippage, because a bad fill on a $30k leg is not the same event as a bad
fill on a $500 stub. It gates nothing and never blocks a trade.

The number to watch is the notional-weighted figure against the **2bp
one-way cost model the backtests assume** (`fill_quality.COST_MODEL_BPS`;
4bp until 2026-11-02, when the owner lowered it: regulatory fees are about
0.1bp a side, half the bid-ask spread is 0.5-1bp on SPMO/TQQQ/QLD and more
on VIXM, and 2bp keeps a margin for the move between the 15:50 fill and the
close; the first 84 live fills averaged -10bp, too few to set the model by). Persistently worse than that means
the live design is not the backtested one, and it is worth more attention
than any parameter.

Everything below the line "Research record" is history and evidence — what
was tried, what was kept, what was rejected and why. It is there so nothing
gets re-run; it is not what the triggers trade.

## Instruments

| Role | Instrument | Notes |
|---|---|---|
| Core | 100% SPMO ETF (pure, no blend) | SPMO-as-core changed 2026-08-31 from a 15-stock proportionally-weighted mirror (beats the mirror on every axis: Sharpe 1.065 vs 1.043, -30.4% vs -33.0% max drawdown; removes the weekly Invesco scrape, 15 positions, and core-side wash-sale tracking). Gold was blended INTO the core (75/25 SPMO/gold) the same day, then moved OUT to a standalone leg on 2026-09-01 — see "Gold: from core-blend to standalone top-slice" below. Core is pure SPMO again as of that date. |
| Satellite (3x) | TQQQ | Higher return, higher decay — volatility drag scales with leverage k as k(k-1), so TQQQ's decay coefficient (6) is 3x QLD's (2) |
| Satellite (2x) | QLD | Added 2026-08-31. Lower decay, better Sharpe/drawdown than TQQQ in every combination backtested, at the cost of lower raw CAGR. Confirmed tradable/fractional in the live account. |
| Defensive (state E only) | XLU (Utilities Select Sector SPDR) | Added 2026-08-31. Not a satellite, not blended into core — a standalone leg used only in state E, replacing what used to be E's 50% core allocation. The one candidate from an extensive defensive-instrument search (SPY, SCHD, VYM, USMV, BRK.B all tested and rejected) to survive three independent validation passes, including fully isolated single-state testing. ~0.08% expense ratio, cheaper than SPMO itself. Confirmed tradable/fractional (regular hours) in the live account. |
| Gold — REMOVED | ~~IAU~~ | Standalone top-slice, live 2026-09-01, removed the same day by explicit user decision (not a backtest finding — see "Gold: removed 2026-09-01" below). `STANDALONE_GOLD_FRAC` is set to 0.0; the code path still exists (`target_weights_with_gold()`) but contributes nothing to live weights. |
| Cash gate | BOXX (Alpha Architect 1-3 Month Box ETF) | Deliberate allocation, not idle buying power — tax deferral vs. a cash sweep/T-bill, which pay taxable interest every period. Its Section 1256 long-term blended rate does NOT apply here — every gated state runs weeks to months, so a BOXX sale is still short-term. |

Core is NEVER margined. All leverage is expressed through the TQQQ/QLD
satellite positions. XLU carries no leverage.

## Regime engine

Six-state classifier on QQQ (a market signal, not an asset-specific one —
tested and confirmed this beats classifying off SPMO's own moving averages):
50-day and 200-day SMA, price-vs-MA with a 1% hysteresis buffer (flags only
flip when price clears the MA by >1%, otherwise hold their previous value).
State = f(price>50dma, price>200dma, 50dma>200dma). Implementation:
`paper-track/state.py`, `compute_states()`.

| State | Definition | Label | Time in history (2010–2026 QQQ) |
|---|---|---|---|
| A | P>50, P>200, 50>200 | established uptrend | 60.4% |
| B | P>50, P>200, 50<200 | reclaim | 3.5% |
| C | P>50, P<200, 50<200 | bounce in downtrend | 4.2% |
| D | P<50, P>200, 50>200 | pullback in uptrend | 13.5% |
| E | P<50, P<200, 50>200 | breakdown | 4.2% |
| F | P<50, P<200, 50<200 | established downtrend | 14.3% |

## Target weights (core, TQQQ, QLD, XLU, cash) — `TARGET_WEIGHTS` in state.py

| State | Core | TQQQ (3x) | QLD (2x) | XLU | Cash (BOXX) | Effective exposure |
|---|---|---|---|---|---|---|
| A | 50% | 50% | 0% | 0% | 0% | 2.0x |
| B | 50% | 0% | 0% | 0% | 50% | 0.50x |
| C | 100% | 0% | 0% | 0% | 0% | 1.0x |
| D1 (above the 100d) | 50% | 0% | 50% | 0% | 0% | 1.5x |
| D2 (100d-150d) | 0% | 50% | 50% | 0% | 0% | 2.5x |
| D3 (below the 150d) | 0% | 100% | 0% | 0% | 0% | 3.0x |
| E | 0% | 0% | 0% | 0% | 100% | 0.00x |
| F | 0% | 0% | 0% | 0% | 100% | 0.00x |

`target_weights(state)` returns this row — the base table, the right
reference for each state's RELATIVE risk posture. A live trigger never calls
it directly: two overlays apply on top, and the function that applies both is

    live_target_weights(state, micro_agrees, vol, fast_state, gaps, breadth_pct, a_trim)

which wraps `target_weights_with_voltarget(state, micro_agrees, vol,
fast_state=, gaps=, d_gate=, a_trim=)` and refuses a missing input.
`a_trim = a_trim_state(dates, px, as_of=<date>)` (2026-09-23).

0. **State-D gate** (2026-09-19, owner override): if the macro state is D and
   `d_gate_active('D', breadth_pct, gaps[200])` — breadth pct < 0.20 OR
   200d gap < 2% — the row is 100% cash and nothing below runs. Section
   "State D gate" below.
1. **Fast re-entry overlay** (2026-09-06): `effective_state(state, fast_state)`
   may swap the row — macro B/C with a 20/100 read of A/B holds the **A**
   row; macro F with a 20/100 read of A/B/C holds the **C** row. Nothing
   else changes. Section "Fast re-entry overlay" below.
2. **Extension trim v2** (2026-09-23): if the effective state is A, the whole
   A row is `a_trim_row(a_trim['base'], a_trim['held'])` — TQQQ out at held
   ≥ 1, core × (1 − held/6), rest cash; `held` steps down one vote per new
   15-session closing high, never below the raw vote count. (The v1 path,
   max(0, 1 − ⅓ × votes) on the raw votes, is kept for research when a_trim
   is None.) Section "Extension trim" below.
3. **Volatility targeting** (2026-09-01; estimator changed 2026-09-07): the
   four risky legs of that row are scaled by
   `min(1, 0.20 / realized_vol_live)` where `realized_vol_live` is
   **max(10-day, 30-day)** annualized realized QQQ vol (live 2026-09-07..09,
   plain 30-day 09-09..10-21, max again from 2026-10-22), and the freed weight goes to cash. Section "Volatility targeting" below.

`micro_agrees` is still passed (the signature needs it) but the 30/150 micro
overlay is DISABLED (2026-09-02) and it moves no weight. `validate_weights(state,
core, tqqq, qld, xlu, cash)` must run on the result before any dollar target
or order; `WeightSanityError` = abort, do not trade, report.

## State D gate — breadth OR gap200 → cash (APPLIED 2026-09-19, owner override)

**The rule.** On a macro state-D day (QQQ above its 50d, 50d below its 200d,
1% hysteresis — macro D never remaps under the fast overlay and nothing
remaps to D), hold 100% BOXX instead of 100% QLD when EITHER
- **breadth**: the 60-session log-change of QQEW/QQQ is in its trailing-252
  bottom quintile (`breadth_tracker.breadth_reading(...)['pct'] < 0.20`,
  the rule pre-registered 2026-09-11), OR
- **gap200**: QQQ's close is less than 2% above its 200-day SMA
  (`gaps[200] < 0.02`, the same gap the extension trim computes).

Any flip of the gate is a regime change for `needs_rebalance()`. Constants
`D_GATE_ENABLED / D_GATE_BREADTH_PCT / D_GATE_GAP200` in `state.py`;
`d_gate_flags()` and `d_gate_active()`; `live_target_weights()` takes
`breadth_pct` as a sixth REQUIRED argument and refuses None; the real
harness `monthly_returns.simulate()` applies it by default (`d_gate=False`
runs the pre-gate design; `d_substate_fresh.py`'s baseline is pinned that
way). `consistency_check.py` `check_d_gate()` asserts all of it.

**How it was chosen.** The owner asked (2026-09-19) whether two of the five
D-day rules from the outside study could be combined, then to explore a
tree of special cases. `paper-track/d_pair_test.py` pre-registered 41
candidates (section "State D pairs and a tree of special cases" in Part II).
Row #10, breadth OR gap200<2%, was the best pair by full-period and real
daily Sharpe:

| | live D (100% QLD) | breadth alone | **breadth OR gap200** |
|---|---|---|---|
| 26y proxy CAGR / Sharpe / MaxDD | 22.18% / 0.913 / −33.6% | 26.13% / 1.070 / −28.5% | 25.74% / 1.077 / −28.5% |
| search-era Sharpe (2015-11+) | 1.103 | 1.332 | 1.410 |
| holdout Sharpe (2007–2015) | 0.768 | **0.872** | 0.828 |
| real daily CAGR / Sharpe / MaxDD | 29.66% / 1.145 / −32.9% | 36.09% / 1.395 / −24.7% | 37.75% / 1.484 / −19.4% |
| flagged D days / episodes (proxy) | — | 124 / 40 | 240 / 82 |
| SPY analogue S / H | — | +0.075 / +0.102 | +0.070 / −0.003 |

Versus breadth alone: bootstrap P(≤0) 0.43 proxy / 0.11 real; drop the
SPMO era −0.045; 20 bp cost −0.016 full-period; whole-grid permutation of
"combination beats its best member in both eras" p = 0.186. The pair's
extra over breadth is the 200d rule's three episodes (2025-03-03..07
+10.1 pp, 2018-10-18..23 +8.9, 2016-01-04..06 +8.7 real); its unique days
lose −40 bp/day for QLD in 2015+ and MAKE +21 bp/day in 2007–2015.

**Why it was applied anyway.** The owner weighed the SPMO-era evidence
above the holdout: every one of the pair's five worst real drawdowns is
under 20% (−19.4% Nov 2021–Jan 2023, −19.2% Feb–Apr 2025, −17.0% Sep–Oct
2023, −16.5% Jan–Feb 2018, −16.3% Mar–Apr 2018, vs live −32.9 / −24.7 /
−24.6 / −22.8 / −20.2), the improvement survives a one-session lag (39.0% /
1.516 / −21.2%) and 20 bp, and against live it is unambiguous (bootstrap
P 0.002). Year by year on real ETFs the gate wins 2016 (+17.3 pp), 2018,
2019, 2025 (+9.2) and 2026 and gives back in 2015, 2023 (−5.2) and 2024
(−14.2 vs breadth alone). **The research verdict was and remains "no pair
adds to the breadth rule on its own terms"; the application is an owner
decision recorded as such.** The breadth forward log (`data/dgate_forward_log.csv`)
keeps running with the 200d gap in the note field, so the gate is judged on
live D episodes that did not exist when it was found. What would argue for
removing the gap200 half: gated-by-gap200-only D days whose next-session
QLD return is positive on average over 8 or more live episodes; what would
argue for removing the gate entirely: the same for all gated days.

**Live effect today.** 2026-09-18 close: macro A, effective A, breadth pct
0.784, 200d gap +8.9% — both flags off and the gate is inert outside D. In
the past two years it would have fired on 21 D days: 2024-09-06 (gap200),
2025-02-27..03-07 (gap200, the week that takes the 2025 drawdown from
−24.7% to −19.2%), 2026-02-11..24 (breadth), 2026-03-06..19 (both) and
2026-04-08 (both).

## State E → 100% cash (2026-09-19, owner decision)

**What changed.** `TARGET_WEIGHTS['E']` went from (0, 0, 0, 0.50, 0.50) —
50% XLU / 50% BOXX — to (0, 0, 0, 0, 1.00). XLU is no longer a target leg
in any state. The column stays in the weight tuple at 0 so every harness,
log and guard keeps its shape; `DEFENSIVE_INSTRUMENT` is retained for the
same reason. Live triggers sell any residual XLU when the band fires (its
target is 0% and the zero-leg sweep fires above 0.10%).

**Why.** The E pair/union study (`e_pair_test.md`, same day) ran the whole
constant-E ladder as its control: every E day held f × XLU + (1−f) cash and
g × SPMO + (1−g) cash, 10% steps; a follow-up added QQQ as a sixth leg on
the real ETFs. On the real daily harness with the D gate:

| E row | CAGR | Sharpe | MaxDD | Sharpe vs 50% XLU |
|---|---|---|---|---|
| 50% XLU / 50% cash (old live) | 37.75% | 1.484 | −19.4% | — |
| **100% cash (new live)** | **37.30%** | **1.475** | **−18.6%** | −0.009 |
| 50% SPMO / 50% cash | 37.96% | 1.485 | −20.6% | +0.002 |
| 100% SPMO | 38.50% | 1.474 | −23.9% | −0.010 |
| 50% QQQ / 50% cash | 38.14% | 1.490 | −21.1% | +0.006 |
| 100% QQQ | 38.89% | 1.482 | −24.7% | −0.001 |

26-year proxy (core = QQQ): 50% XLU 25.74% / 1.077 / −28.5% (S 1.410, H
0.828); **100% cash 25.46% / 1.071 / −27.0% (S 1.399, H 0.825)**; 50% core
25.73% / 1.074 / −29.7% (H 0.818); 100% core 25.93% / 1.064 / −33.4% (H
0.802). The whole ladder spans 0.013 of full-period Sharpe — the choice of
E row is inside noise on every harness. Within that noise, cash is the only
row that shallows the max drawdown on BOTH harnesses, the holdout Sharpe
falls monotonically as equity is added to E, and E is the state that
precedes F in ~30% of episodes. The owner was offered cash and half-SPMO and
chose cash. **This is a simplification with a neutral-to-slightly-better
tail, not an edge, and is recorded as such.** It reverses "The XLU update to
state E" (2026-08-31), which rested on 32 E weeks and was flagged then as
the most speculative live choice; nothing since strengthened it.

**Cost.** About 0.45 pp/yr of real CAGR and 0.009 Sharpe against the old
row, within the bootstrap's resolution (±0.02). One instrument fewer, no
XLU fractional-hours constraint, no XLU wash-sale pairs.

## Fast re-entry overlay, 20/100 (added 2026-09-06)

`FAST_REENTRY_ENABLED`, `FAST_SHORT_N = 20`, `FAST_LONG_N = 100`,
`FAST_REENTRY_MAP`, `compute_fast_states()`, `effective_state()` in
`state.py`; `target_weights_with_voltarget(..., fast_state=)`. Tests:
`paper-track/fast_ma_overlay_test.py`, `fast_ma_overlay_r2.py`.

**Why.** Comparing the live design to a published "100% TQQQ above the
50-day, cash below" switch showed the two use the same line (six 2025 switch
dates all within 0–2 days of our A/B/C ↔ D/E/F transitions) and that the
whole 2025 gap (switch +59%, live +16%) was our re-entry ladder: C (1.0x)
→ B (1.25x) → A (2.0x) took from 1 May to 24 June while the switch was 3x
from day one. Raising B/C weights outright fails on the 26y record (B is a
failed bounce in 17/27 episodes; C at A weights makes 2022 −18%). The
overlay instead reads the SAME six-state machine on a 20/100 pair and uses
it only to skip ladder rungs when the fast reading already confirms:

| macro | fast | weights held |
|---|---|---|
| B or C | A or B | **A** (40/60) |
| F | A, B or C | **C** (100% core) |
| anything else | — | unchanged |

A, D, E are untouched; the overlay never de-risks; it is not a state.
`effective_state()` is what `needs_rebalance()`'s `regime_changed` compares.

**Evidence.** 26y proxy 17.98% / 0.739 / −36.4% → **19.77% / 0.779 /
−34.8%**; Sharpe up in both eras (search 0.922 → 0.937, holdout 0.594 →
**0.655**, the largest out-of-sample gain of anything tested this session);
exposure- and beta-matched controls PASS at k = 1.000 (same average
exposure — the gain is timing, not risk); max-statistic permutation over a
9-window grid p = 0.01; plateau 20/80 – 30/100 all both-era positive; per
year better 15/27, flat 8, worse 4 (2000 −8pp, 2022 −5pp, 2018 −4pp, 2003
−3pp — bear-market rallies). Real SPMO-era weekly 26.60% / 1.004 / −31.4%
→ 27.99% / 1.030 / −31.4%; 2019 +38 → +50, 2023 +52 → +60, 2025 +13 → +18,
2022 −13 → −17. Rebalances/yr 38 → 42. In 2025 it would have held 100%
core from 24 Apr (macro still F) and A weights from 2 May (macro C)
instead of 24 Jun.

**Rejected variants (do not re-run):** fast windows with a 10- or 15-day
short leg (MaxDD −41 to −47%, holdout gain gone — 15/60 holdout 0.586 <
live); 20/60 (+1pp real return, −38% MaxDD — the non-Pareto sibling);
combining 20/60 and 20/100 by AND (= 20/100), OR (= 20/60), or a strict
P>20>60>100 stack (no effect) or a loose one (−43% MaxDD, 2022 −27%);
using the fast reading to EXIT early (A + fast down → D weights: worse both
eras); E + fast up → D weights (no effect); requiring fast confirmation
before any macro transition (worse). The 30/150 micro overlay disabled
09-02 was a different design (changed A/D, fit on 2015+, nothing on
holdout) and stays disabled.

New standing figures: worst case about **−35%** (proxy), 2022-type year
about **−17%** real / −27% proxy.

## Extension trim (added 2026-09-06; v2 APPLIED 2026-09-23)

### v2 — the live rule since 2026-09-23 (owner decision)

`EXTENSION_TRIM_V2_ENABLED`, `EXTENSION_REENTRY_HIGH_N = 15`,
`EXTENSION_CORE_CUT_PER_VOTE = 1/6`, `A_BASE_ROWS`, `a_trim_series()`,
`a_trim_state()`, `a_trim_row()` in `state.py`; asserted by
`check_extension_trim_v2` in `consistency_check.py`, and reproduced exactly by
the research harness (held votes identical on all 1,854 real and 3,909 proxy
A days).

- **Votes** are the v1 votes (100d > 10%, 150d > 12%, 200d > 15%), counted only
  in effective A.
- **Held votes** rise at once to the raw count; they come down **one vote per
  session whose close is a new 15-session closing high**, never below the raw
  count; they reset to 0 when the effective state has been out of A for more
  than 3 sessions (`A_SPELL_GAP_CARRY`; a 1–3 session gap carries the held votes
  AND the spell start, so a whipsaw can neither re-lever TQQQ nor start a new
  40/60 spell; the non-A days trade their own row). The step-down fired
  27 times on the 1999–2026 history — in most spells the trim is held until
  the book leaves A.
- **Row** at held votes h: core × (1 − h/6), **TQQQ 0 at h ≥ 1**, rest BOXX.
- **Base row** by spell start: 50/50 before 2026-09-23 (the spell that began
  2026-08-04 keeps it), **40/60 for A spells starting on/after 2026-09-23**
  (set to 30/70 first; moved to 40/60 the same day, owner decision).
- A change in held votes is a regime change for `needs_rebalance()`.
- **History length** (review, 2026-09-23): the regime classifier is path-dependent
  (1% hysteresis) and needs up to 323 sessions to converge on a short series, so
  `a_trim_state()` backfills older QQQ closes from `data/qqq_long_history.csv`
  (the caller's closes win where both exist) and REFUSES (`MissingOverlayInputs`)
  when as-of or the spell start sits fewer than 400 sessions into the series.
  Verified: a 24-month pull + backfill equals the full history on every session.

**Why.** The v1 trim read distance above the averages, so when an extended
market broke, the gaps shrank, the votes fell away and the book re-levered
into the fall (Feb 2018: cash on 29 Jan, full 50/50 on 1 Feb, then −8.1% and
−8.2% days); 19 of the 20 worst A days carried zero votes. **Costs, stated:**
it is a partial profit cap in persistent melt-ups — every stretch where QQQ
kept rising after a vote is sat out (real 2024 cap recovered by the step-down,
2025 and 2026 not); up-day capture 0.97× QQQ at 30/70. The whole
configuration was assembled post hoc from ~90 arms on 2026-09-22/23; bootstrap
vs v1 P(not better) 0.06 real / 0.14 proxy. Recorded as an owner decision.
Full record: `paper-track/research_notes/fall_protection_study.md`.

### v1 — 2026-09-06 to 2026-09-22 (kept for the record and for research)

`EXTENSION_TRIM_ENABLED`, `EXTENSION_GAP = 0.15`, `EXTENSION_SCALE = 0.5`,
`compute_gap200()`, `is_extended()` in `state.py`; applied inside
`target_weights_with_voltarget(..., gap200=)` after the fast overlay and
before vol targeting. Tests: `paper-track/research_plan_gaps.py`,
`research_plan_gaps_r2.py`.

**Rule (graded, applied the same evening).** `EXTENSION_RULES = ((100,
0.10), (150, 0.12), (200, 0.15))`, `EXTENSION_STEP = 1/3` (was 0.25 until
later on 2026-09-06 — see "Leverage under the trim" in the research
record), `compute_extension_gaps()`, `extension_votes()`,
`extension_scale()`. When the effective state is A, each window whose gap
exceeds its threshold is one vote; the four risky legs are scaled by
max(0, 1 − ⅓ × votes) (×⅔ / ×⅓ / ×0 — at three votes the A row is 100% BOXX;
the max() floor was added 2026-09-20 and is a no-op at the live step, which
lands on exactly 0.0 at three votes — see "extension_scale floored at zero"). Each
threshold sits near the 90th–95th percentile of A-day gaps
for its window, so this is one rule measured three ways. No other state is
touched; the trim only ever reduces exposure. A change in the vote count is
a regime change for `needs_rebalance()`.

| | 26y proxy | holdout Sharpe | real weekly 2015–26 |
|---|---|---|---|
| single trim, 200d > 15% → ×0.5 (first version) | 20.75% / 0.844 / −33.3% | 0.680 | 29.49% / 1.149 / −26.4% |
| graded three-window, step 0.25, A 50/50 | 21.73% / 0.890 / −33.3% | 0.748 | 30.72% / 1.211 / −25.3% |
| graded, step ⅓, A 50/50 | 22.15% / 0.912 / −33.3% | 0.769 | 31.40% / 1.248 / −25.0% |
| **graded, step ⅓, A 40/60 (live)** | **23.60% / 0.918 / −35.2%** | **0.771** | **33.34% / 1.233 / −27.0%** |

Step ⅓ vs 0.25 (A 50/50): exposure-matched control 0.747 PASS, max-stat
permutation over 8 schedules (vote labels shuffled among A days) p = 0.00,
real daily with the band 29.27% / 1.122 → 29.62% / 1.146; deeper schedules
test better still (1/.5/0/0: 0.931, holdout 0.788) and ⅓ is the
deliberate non-corner pick. Window count does not matter (4/5-window sets
at step 0.2 land on the 0.25 figures) — depth does. A 40/60 on top is the
owner spending that Sharpe on leverage (beta-matched control equals live
Sharpe at every rung, so leverage itself is a risk dial, not an edge).

Graded vs single: exposure-matched (k = 0.929) 0.744 and beta-matched
0.846 controls PASS; per-year gains spread (2002 +2.8, 2003 +6.4, 2009
+4.9, 2024 +2.6; 2023 −5.9, 2011 −3.0). Other stepped variants (two-step
on 200d, linear ramps, both-windows ×0.25, 2-of-3 vote) all land between
the two. The window check that motivated it: the single trim works at every
window 50–250d (`scratchpad gap_windows`), so the extension, not the 200d,
is the signal. **The reversed rule** (step exposure UP in C/E/F when far
BELOW the averages) was rejected: proxy MaxDD −51% to −68%, holdout Sharpe
0.48–0.61 (2001/2002 falling knives); QQQ's forward 120-day return from
deep-oversold downtrend days is −1.5% with a 45% hit rate over 26 years.

The original single-window evidence follows for the record.

**Evidence.** 26y proxy (live design with the overlay, 19.77% / 0.779 /
−34.8%) → **20.75% / 0.844 / −33.3%**; Sharpe up in both eras (search
0.937 → 1.058, holdout 0.655 → 0.680); exposure-matched control (k = 0.963)
0.742 and beta-matched 0.783 — PASS; max-statistic permutation over a
9-threshold grid **p = 0.00**; threshold plateau 12–20% all both-era, most
Pareto. Real SPMO-era weekly 27.99% / 1.030 / −31.4% → **29.49% / 1.149 /
−26.4%**; real daily with the drift band 27.35% / 0.986 / −33.4% → 29.40% /
1.105 / −32.6% (+2 rebalances/yr). It improves the 80/20, 70/30 and 50/50
A rows alike, so it is not an artifact of the 6 Sep leverage step. It does
not conflict with the 2026-09-01 "state-A confidence" rejection: those
signals (micro agreement, price vs 20d, vol/VIX percentiles) asked whether
to de-lever CONFIRMED trend; this trims OVERHEATED trend.

**Costs and sample.** Sits half-out through post-crash melt-ups: proxy 2009
−18pp, 2020 −4.5pp; real 2023 −3pp, 2024 −4pp; gets it back in 2007,
2010–11, 2018, 2020 (real +10), 2024–26. 65 episodes / 669 days in about
eight extension regimes (2003, 2009–10, 2011, 2020–21, 2023, 2024, 2025,
2026). Trim size is monotone — ×0.75 through ×0.0 all improve — so 0.5 was
a deliberately non-corner pick and step ⅓ is the graded equivalent; do not
push it toward full cash at one vote on the strength of that monotonicity.

## VIX-panic QQQ leg in the cash leg (APPLIED 2026-11-11, owner decision)

**Rule.** A latch on VIX closes (the same median-of-four VIX the VIXM sleeve reads): **ON** when VIX
closes at or above **30**, **OFF** when it closes below **25**. While ON, **25% of the cash leg**
(BOXX + VIXM) is held in **QQQ**, in any state, after the VIXM sleeve and the deep-E leg take their
shares (deep-E and VIX-panic share the QQQ slot: at most 75% of the cash leg). A flip is a regime
trigger. Live from the 2026-11-11 session; `VIX_PANIC_ENABLED = False` removes it alone.

**Evidence** (`paper-track/research_notes/deep_e_2026_11/bp_test.log`, measured ON TOP of the design
with deep-E, 2bp): real 2015-11..2026-11 **50.35% / 2.021 / −18.3% → 52.03% / 2.022 / −18.3%**;
proxy 2001–2026 **32.38% / 1.372 / −22.1% → 33.76% / 1.384 / −23.6%**; with 2020 removed +1.14 real /
+1.19 proxy; one session of lag +1.72 / +1.37; random-day placebos below it. Larger sizes earn more
but cost Sharpe and drawdown (100%: real 1.867 / −22.4%, proxy 1.251 / −45.9%), which is why 25%.

**Costs, stated.** The bootstrap does not call it better on Sharpe (P not better 0.82 real / 0.91
proxy at 100%): the extra return comes with matching risk. It buys VIX spikes all the way down a
bear: in 2008 on the proxy the 100% version lost 22 points of the book (about 5.5 at 25%), and it is
on for long stretches then (905 proxy sessions, ~14% of days, mostly 2008–09 and 2020).

## Deep-E QQQ leg in the cash leg (APPLIED 2026-11-11, owner decision)

**Rule.** On an effective-E session (QQQ below its 50- and 200-day, the 50-day still above the 200-day)
with QQQ's 200-day gap at or below **−5%**, **50% of the cash leg** (BOXX + VIXM) is held in **QQQ**,
after the VIXM sleeve takes its share: `qqq = min(0.5 × cash leg, what VIXM left in BOXX)`, so with
VIXM allowed the split is 75% VIXM / 25% QQQ. Until 2026-11-20 it left when the gap recovered above −5% or the state was no longer E. **From the
2026-11-23 session** (owner, 2026-11-21) it **enters at −6%** (still only on an effective-E day) and, once on,
is **held in any state, F included, while the gap stays at or below −4%**; it leaves when the gap rises above −4%
(`DEEP_E_ENTRY_GAP200`, `DEEP_E_EXIT_GAP200`, `DEEP_E_HOLD_THROUGH_F`).
Turning on or off is a regime trigger. Live from the 2026-11-11
session (`DEEP_E_FROM_SESSION`); `DEEP_E_ENABLED = False` removes it alone.

**Evidence** (`paper-track/research_notes/deep_e_2026_11/`; live design, 2bp):
real ETFs 2015-11..2026-11 **46.6% / 1.928 / −18.3% → 50.4% / 2.021 / −18.3%**; proxy 2001–2026
**30.5% / 1.314 / −24.3% → 32.4% / 1.372 / −22.1%**. 16 of 18 real and 27 of 33 proxy spells won;
entry depths 4–7% all positive; 300 random-E placebos never matched it (P 0.000); with 2020 removed
+1.75 real (Sharpe 1.907 → 1.948) and +1.13 proxy. NDX-only check 1987–2026: 42 spells, 36 won, worst
−3.3 points of the book (Aug 1990); it bought bounces in 2000 but stayed out of 2001–02 and autumn 2008,
because the classifier was already in F. About +3 trades a year; 10bp costs → +3.3 real.

**Costs, stated.** About 54% of the real gain (41% proxy) is 2020; the top three spells are all 2020.
The depth profile is a cliff: E days 2–5% under the 200-day *lose* (−2.7 points real), so the edge is
only in the deepest layer, and the −5% was chosen after a first look — treat +3.8 as the upper bound.
One session of lag cuts the real gain to +1.5, so it must trade in the same 15:5x window. Holding
longer (exit at −2%, or only when E ends) roughly halves the gain; leverage (TQQQ/QLD) only scales the
risk. QQQ was chosen over QLD 25% (same exposure, same backtest) to keep clear of the October QLD loss
wash-sale window (through 2026-11-29).

## VIXM sleeve in the cash leg (APPLIED 2026-10-08, owner decision)

**What it does.** Nothing above changes: states, rows, the trim, the D gate
and the vol target still set how much of the book is risky and how much is
cash. This layer decides what the cash leg holds:

| | rule | constant |
|---|---|---|
| latch ON | VIX closes at or below 18.5 and VIX <= VIX3M | `VIXM_ENTRY_VIX` |
| latch OFF | VIX closes above VIX3M (the spike has arrived) | `VIXM_EXIT_RATIO` |
| stress | QQQ `realized_vol_live` >= 20% (== the vol target) | `VIXM_MIN_VOL` |
| fade | VIX 25% below its high since entry -> sell, no re-buy until stress dips and returns | `VIXM_FADE` |
| full C | macro C and effective C -> no VIXY, BOXX instead; fast C keeps it (2026-12-24) | `VIXM_OFF_FULL_C` |
| cap | 15 sessions after it came on -> sell; buy back while the signal is still on once VIX is up 3% from its low since, VIXY is 3% below its price then, or QQQ is 1% below its high since (2026-12-24) | `VIXM_CAP_SESSIONS`, `VIXM_REBUY`, `vixm_cap` |
| size | VIXM = 75% of the cash leg while ON and stressed; the rest BOXX | `VIXM_CASH_SHARE` |
| off in D2 | no VIXM on an ungated D day in ladder zone D2 (2026-10-22, owner); gated D, D1, D3 keep it | `VIXM_OFF_D_ZONES`, `vixm_blocked` |

`vixm_state(dates, px, vix, vix3m, as_of)` replays the whole VIX/VIX3M history
every run (no stored state). Today's VIX (from 2026-11-05, owner) is the MEDIAN
of Robinhood's real-time value and the fresh live quotes from CBOE, Google
Finance and Yahoo; Robinhood alone if none of the others is fresh. On 5 Nov
Robinhood read ~1.5 points under the other three, which alone would have decided
the VIX > VIX3M latch. VIX3M (Robinhood has none) via `vol_curve.load_vix_inputs`: the MEDIAN of the fresh
live quotes from CBOE, Google Finance and Yahoo (all republish CBOE's index;
fresh = stamped within 30 min), histories from CBOE then FRED; if no live quote
is fresh, the PROXY 1.32 x SMA63(VIX) (agrees with the real inversion flag on
96% of days 2011-2026, Sharpe 1.95 vs 1.90 in the rule, but its 1.32 was fitted
on that window — fallback only; its LEVEL differs from VIX3M, only the
VIX > VIX3M flag is calibrated). The returned note names every source and is
reported verbatim. If even VIX history cannot be had the run stops with
the `VIX DATA MISSING` guard: no trade, positions kept, reported (owner 2026-12-23; before that it set VIXM to 0%). A change in `allowed` is a regime change (always trade).

**Why.** VIXM (VIX futures months 4-7) gains in fast volatility spikes that
start from calm, and decays otherwise. Bought cheap and held until the curve
inverts, it pays in exactly the episodes where the book is already in BOXX
because the vol target has cut: Feb/Nov 2018, Jan 2022, Feb 2023, Aug 2024,
Mar 2025. The stress filter stops it from sitting in the large BOXX slot the
extension trim creates in calm, extended markets (June 2023: -7.4pp in a
month without the filter).

**Evidence** (`research_notes/vixm_cash_sleeve.md`; 2016-08..2026-08 on the
Regime Tape weights, real instruments, same-session signal as run live):
44.8% / -17.7% / Sharpe 1.79 -> **47.9% / -17.7% / 1.90**, worst 12 months
-11.7% -> -9.7%, both halves up (2.20 -> 2.26, 1.40 -> 1.56). 86 of 108
neighbouring parameter sets beat live on both halves; robust to 30bp VIXM cost.

**Limitations (carry them).** One ~10-year window — VIXM starts 2011, so the
26y proxy cannot test it; this is an owner decision on SPMO-era evidence, like
the D gate. About a third of the gain is August 2024. **One extra session of
lag erases most of it** (Sharpe 1.80, recent half == live), and VIXM has no
extended-hours tradability: its leg must fill in the 15:5x window. VIXM decays
~15-19%/yr while held. Kill switch: `VIXM_OVERLAY_ENABLED = False` returns the
cash leg to 100% BOXX with no other change.

## Volatility targeting (added 2026-09-01) — the outermost overlay

**`target_weights_with_voltarget(state, micro_agrees, vol)` in `state.py` is
what live triggers must call.** It applies `target_weights_with_micro()` and
then scales the four risky legs (core/TQQQ/QLD/XLU) by

    multiplier = min(1.0, VOL_TARGET_PA / realized_vol)

putting whatever is freed into cash (BOXX). `vol` comes from
`realized_vol_live(dates, px, as_of=date)` on the **same QQQ series** used for the
state, as of the **same date**: from 2026-10-22 the larger of the 10- and 30-trading-day
annualized readings (`VOL_ESTIMATOR_MAX_ENABLED`), so the fast window can only
de-lever, never lever up. Pass `None` when history is short: the multiplier degrades to 1.0
and the weights are returned unscaled. Then run `validate_weights()` (5-leg)
before computing any dollar target. Live constants: `VOL_TARGET_PA = 0.20`,
`VOL_LOOKBACK_DAYS = 30`, `VOL_FAST_LOOKBACK_DAYS = 10`, `VOL_TARGET_CAP = 1.0`.

**`VOL_TARGET_CAP` must stay at 1.0** — de-lever only. `cap=1.5` was tested
and is worse where it matters: it levers up into the calm before a crash,
taking COVID from -16.2% to -22.3%. `consistency_check.check_voltarget_overlay()`
asserts the cap invariant, that cash never goes negative, and that a `None`/0
vol is a no-op rather than a portfolio wipeout.

**Why this and nothing else.** A 2026-09-01 search for a second defensive
layer went **0-for-6** — VIX level/change, credit spreads, breadth,
cross-asset ETFs, QQQ's own DMA slope/acceleration, and substate splits all
failed out-of-sample. The DMA-slope rule looked strongest until an
exposure-matched control showed ~2/3 of its edge was just holding more, and a
3.2x larger sample moved its p-value the wrong way (0.083 → 0.189). Vol
targeting is the one idea that survived, *because* it keys off realized
volatility rather than price-vs-MA, so it reacts in days rather than in
50/200-crossover time.

Validated on 2000-2026 (`voltarget_and_sp500_test.py`, QQQ-core proxy with
validated synthetic 2x/3x legs, net of 4bps):

| period | live | vol-target 20% |
|---|---|---|
| 2000-07..2015-10 (**OOS**) | 4.51% / 0.311 / -65.1% | **8.03% / 0.512 / -37.9%** |
| 2015-11..2026-08 (fitted) | 23.11% / 1.051 / -26.7% | 20.60% / 1.060 / -20.1% |
| **FULL 2000..2026** | 11.84% / 0.617 / -65.1% | **13.06% / 0.746 / -37.9%** |

Pareto-better on all three metrics over the full window, and it improves the
out-of-sample slice far more than the fitted one — the opposite of an overfit
signature. It passes the exposure-confound control: flat de-levering to the
same average beta returns only 4.45% with -60.4% MaxDD in the OOS slice.
Turnover is slightly *lower* than live. All 18 (lookback × target)
combinations tested beat live on Sharpe and MaxDD, so the decision is robust
to the parameter; 6-8wk is a flat plateau, and shorter is worse on every axis
at once.

On the **real** instruments (`voltarget_live_backtest.py`, SPMO era only —
the bull-dominated window where this overlay is expected to cost return):

| | CAGR | Sharpe | MaxDD |
|---|---|---|---|
| Live | 23.01% | 1.113 | -25.96% |
| **Live + vol target** | 20.46% | **1.133** | **-19.33%** |

Even here it improves Sharpe and cuts max drawdown by 6.6pp for 2.55pp of
CAGR. Nearly all of that cost is **2020 alone** (42.9% → 25.2%): it de-levered
into the COVID crash and was slow to re-lever for the V-shaped recovery.

**What it does NOT fix: COVID-style crashes.** A 5-week crash and 20-week
recovery is faster than any 6-week vol estimate. Its value is in *sustained*
declines — the dot-com goes from -54.7% to -28.6%. Do not expect crash
protection, and do not "fix" 2020 by shortening the lookback: that was tested
across 2-12 weeks and trades away more than it gains.

`VOL_TARGET_PA = 0.15` is the also-defensible drawdown-floor alternative
(full-period 11.71% / 0.757 / -28.3%) — a one-line change.

#### Rebalance drift band (replaces the per-leg trade threshold)

Vol targeting makes the target move a little **every day**, so the old "act
only on a regime change" daily rule no longer covers it, and trading on any
daily difference would rebalance ~250x/year. Live rule
(`needs_rebalance(target, held, regime_changed)` in `state.py`):

- **regime change → always rebalance**, whatever the drift. Never gated.
- **otherwise rebalance only when L1 drift > `REBALANCE_DRIFT_BAND` (0.05;
  0.03 until 2026-09-09 — see "Execution improvements")**,
  where drift = Σ|target − held| over the 5 legs. Because the legs sum to 1.0,
  a 5% L1 drift ≈ *2.5 percentage points of the portfolio in the wrong leg*.

**The old per-leg "$100 or 0.3%" trade threshold is REMOVED** (2026-09-01,
user decision). When the band fires, every leg goes to target regardless of
trade size. Gating on how wrong the *whole portfolio* is, is the better
control; a per-leg minimum stacked on top would leave small legs permanently
adrift. Do not reintroduce one.

Band chosen in `paper-track/drift_band_test.py`, which runs a **daily**
simulation where held weights drift with realised returns between rebalances
— more honest than this repo's weekly backtests, which silently reset to
target every week and so assume free rebalancing. Performance is **flat across
the whole 2%–20% band range** (full-period CAGR 11.35–11.43%, Sharpe
0.665–0.669, MaxDD −41.4% to −42.5%), so the band is essentially free in
return terms and was picked on operational grounds:

| rule | rebal/yr | turnover/yr | CAGR | Sharpe | median gap | max gap |
|---|---|---|---|---|---|---|
| every day | 250 | 16.64x | 11.35% | 0.666 | 0 d | 0 d |
| band 2% | 52.4 | 15.92x | 11.35% | 0.665 | 1 d | 51 d |
| **band 3% (live)** | **42.5** | **15.77x** | **11.36%** | **0.665** | **2 d** | **74 d** |
| band 5% | 32.7 | 15.49x | 11.35% | 0.665 | 3 d | 93 d |
| band 8% | 26.9 | 15.28x | 11.42% | 0.667 | 3 d | 118 d |
| band 10% | 24.5 | 15.09x | 11.40% | 0.666 | 4 d | 128 d |
| weekly only | 66.1 | 15.48x | 11.35% | 0.668 | 3 d | 4 d |
| Friday uncond. + band intra-week | 75.9 | 15.87x | 11.37% | 0.667 | 3 d | 4 d |

**3% chosen (user decision, after briefly running 5%)** for tighter tracking:
max gap 74 days vs 5%'s 93, median 2 days vs 3, and it is the only band in the
range that *also* improves MaxDD (−42.1% vs −42.5%), at ~10 more
rebalances/year. **2% was considered and declined** — it adds ~20
rebalances/year over 3% for literally identical CAGR and Sharpe and a slightly
worse drawdown, and at a 1-day median gap it would trade most days.

The whole 2-10% range is one flat plateau on return (CAGR 11.35-11.42%,
Sharpe 0.665-0.667), so this constant is an **operational** choice about trade
frequency, not a return one. Costs the 4bps model does *not* capture — wash
sales, tax-lot fragmentation, and execution risk on every live order — are
what argue against going tighter, and are the real reason 2% was declined.
The eras disagree on the "best" band by margins inside noise (OOS prefers 10%,
the fitted window 5%) — a reason not to fine-tune further.

Long no-trade stretches are not a risk, because they happen where nothing is
happening: seven of the eight longest runs are state A at single-digit-to-low-
teens volatility with the market grinding up (e.g. 128 days Dec 2016-Jun 2017,
vol 8.7%, QQQ +17.9%). The median run is 3 days.

**Responsiveness check**, since a band could in principle make the strategy
sleepy exactly when it matters: traced through the COVID crash, the band
rebalances repeatedly and fast, walking the risky sleeve down
100% → 66% → 47% → 33% → 23% → 13% as realised vol went 14% → 79%. Every band
in the range catches the move — 10% fires 9 times in that window, 5% fires 12,
2% fires 17 — the tighter ones only add refinements, which is further evidence
the choice is operational rather than protective. Regime changes bypass the
band entirely, so state transitions are never delayed by it.

In this drift-aware daily model, vol targeting still beats no vol targeting
clearly — full period 11.43% / 0.669 / −41.6% vs **9.56% / 0.517 / −69.9%** —
though both CAGRs land below the weekly backtests, which is the free-rebalancing
assumption showing up. Treat the daily-model numbers as the more honest ones.

## Zero-target-leg sweep (added 2026-09-04)

`needs_rebalance()` now fires when any leg's target is **exactly 0%** but it is
still held above **`ZERO_LEG_EPS` = 0.10%**, regardless of total L1 drift.

**Why.** On 2026-09-04 realised vol fell to 19.78%, below the 20% target, so
the multiplier hit 1.0 and the cash target became exactly 0.00% — while the
account still held 0.50% BOXX. Total drift was 0.99%, inside the 3% band, so
nothing traded and nothing would have until an unrelated move pushed drift
past 3%. The return drag is trivial (~5bp/yr while it lasts); the real cost is
that the stub contributed 0.5pp of the 0.99% reading and never decays, so a
permanent floor on the drift metric makes a 3% band behave like a ~2.5% band
for genuine drift.

**This is not the per-leg threshold removed on 2026-09-01.** That one decided
which legs to SKIP once a rebalance had fired, and left small legs adrift.
This only ever ADDS a reason to fire; when it fires, every leg still goes to
target. The two rules are not in tension.

**The evidence says free, not profitable** (`paper-track/zero_leg_sweep_test.py`,
daily 2000-2026 proxy). CAGR, Sharpe and MaxDD are identical to three decimal
places in all three eras — full 15.69% / 0.752 / −32.4%, OOS 11.25% / 0.603,
fitted 22.29% / 0.941 — for +0.2 rebalances/yr and +0.01x turnover. It is
adopted for coherence ("target 0% means hold 0%"), not for return. Anyone
re-deriving this should know the numbers neither argue for it nor against
removing it.

The stub is rarer than it looks: a zero leg set to exactly 0 stays at 0 under
drift, so it only reappears when the target *changes* to zero while something
is still held. Stub days are 0.7% of history without the rule and 0.0% with
it. It cannot oscillate. 0.25% and 0.50% epsilons test identically but leave
~0.16% stubs standing; 0.10% (~$100 on this account, above fractional-fill
dust) was taken because it clears the case completely.

**Standing lesson: before trusting any state-level statistic, check whether
the sample window contains the market conditions that state is meant to
handle.** Use `data/qqq_long_history.csv` for anything that only needs QQQ
prices (state classification, regime statistics, signal research); the
2015-11 floor is only binding where SPMO/QLD/XLU/BOXX leg returns are needed.

## Safety guards

1. **`validate_weights(state, core, tqqq, qld, xlu, cash)`** — every trigger,
   every run, right after `target_weights()`. Weights must sum to 1.0
   (±0.5%) and the state must be a valid letter. `WeightSanityError` →
   abort, report, do not trade.
2. **`circuit_breaker_check(actual_total_value, implied_total_value)`** —
   every trigger, before placing any order. `implied_total_value` = sum of
   each held position's quantity × live quote, reconstructed independently
   from `get_equity_positions` + `get_equity_quotes`. `actual_total_value` =
   `get_portfolio`'s own `total_value`. These are two views of the same
   number, not two predictions — a gap beyond 2% tolerance means a data
   error, bad fill, unaccounted position, or bug, not market volatility.
   `CircuitBreakerTripped` → abort, report, do not trade. This is
   deliberately NOT a "the market moved a lot" breaker — large moves are
   expected at up to 2.5x effective exposure and are the design working as
   intended, not a fault condition.
3. **Wash-sale flagging** — `paper-track/wash_sale.py`,
   `flag_wash_sales()` + `summarize()`, run on the strategy-era trade list
   whenever there's a loss-sale. Splits realized losses into usable vs.
   wash-sale-deferred; never report a deferred loss as reducing this year's
   tax liability. TQQQ resizes and BOXX buy/sell cycles are now frequent
   enough that wash sales are closer to the normal case than the exception.
4. **Compute in code, never hand-add** (added 2026-08-31, after a real
   incident) — any live financial figure derived by combining two or more
   other numbers (a "today's total," a "new cumulative," a period subtotal)
   must be computed programmatically from the raw records
   (`get_pnl_trade_history`, `get_realized_pnl`, etc.), never composed by
   hand in prose. On 2026-08-31 a weekly report's headline realized-P&L
   figures were hand-added and ended up double-counting a pre-existing
   loss, reporting both "today's total" and "new cumulative" wrong until an
   independent code-based recomputation caught it (see the weekly report
   artifact's correction note for that date). `paper-track/consistency_check.py`
   has a `check_pnl_sum(trade_pnls, expected_total)` helper for exactly this:
   sum the raw per-trade records and assert the result matches the account's
   own independently-reported aggregate before reporting either figure. The
   same file's `check_target_weights()` asserts every row of `TARGET_WEIGHTS`
   sums to 1.0, independent of `validate_weights()`'s per-run check — run it
   after any edit to `TARGET_WEIGHTS`. `check_core_blend_fracs()` does the
   same for `CORE_SPMO_FRAC`/`CORE_GLD_FRAC` (now 1.0/0.0 — core is pure
   SPMO since gold moved to a standalone leg 2026-09-01) — run it after any
   edit to the core blend. `check_gold_overlay()` asserts every
   (state, micro_agrees) combination from `target_weights_with_gold()` sums
   to 1.0 — run it after any edit to `STANDALONE_GOLD_FRAC` or the micro
   overlay weights. See `paper-track/README.md` for which scripts in that
   directory are load-bearing vs. historical record.

   **BOXX data bug, found and fixed 2026-09-01**: BOXX's price feed
   (`/home/user/robinhood/data/kairos/etf/BOXX.csv`, pulled via
   `get_equity_historicals`) was a flat placeholder (100.0301) for every
   date from 2022-01-03 through 2022-12-28 -- not real price data; BOXX's
   actual listing predates the reliable part of that feed and the vendor
   backfilled a constant stub before it. `build_cash_index()` only falls
   back to the T-bill rate when a date is genuinely MISSING from BOXX's
   history, so this stub silently made every cash leg read a fake 0%
   return for all of 2022 instead of the real ~1.6-2%+ T-bill yield that
   year (rates were rising fast). Backtest-only -- live trading pulls
   real-time quotes, not this historical file, so no live trade was ever
   affected. Fixed in `paper-track/backtest_overlay_etf.py`'s
   `load_daily_csv()` via `_strip_boxx_flat_stub()`, which every script in
   this directory that loads BOXX.csv picks up automatically (all of them
   import `load_daily_csv` from that one module). Effect on results: small
   and mostly confined to 2022 and to cash-heavy states (F's isolated
   annualized return moved from 8.2% to 9.2%, Sharpe 1.081 to 1.211;
   full-strategy net Sharpe moved from 1.098 to 1.113) -- it did NOT
   reverse any design conclusion in this file (the state D revert, the
   micro overlay's edge over the old design, gold's removal) when
   re-checked against the fix.

## Drawdown-from-high watch (added 2026-09-01)

Informational only — never gates or triggers a trade. The user funds this
account with occasional manual deposits (transferred by hand, not
automated) and wanted an objective signal for "is this a real dip worth
adding extra money to," rather than reacting to any single red day. A
single day's move is too frequent to be useful: QQQ alone has closed down
≥2% ~14x/year historically (1.3% daily stdev, so a -2% day is only ~1.5σ).
Cumulative drawdown from a rolling high is far rarer and a more meaningful
signal — the strategy's own 2015-2026 backtested daily series (state-
weighted, not raw QQQ) crossed -5% off its 52-week high ~2.5x/year, -10%
~1.4x/year, -15% only 3 times in 10.9 years (Dec 2018, Mar 2020, Mar
2023), -20% exactly once (the Mar 2020 COVID crash).

Mechanism (`paper-track/drawdown_tracker.py`): the daily trigger computes
the STRATEGY's own daily return every day it runs (yesterday's confirmed
state's weights, from `target_weights_with_voltarget` (CHANGED 2026-09-01
from `target_weights_with_micro` — the tracker must describe the portfolio
actually held, or it alerts on drawdowns the account never had; vol targeting
cuts full-period MaxDD from -69.9% to -41.6%, so an un-vol-targeted series
fires the -5%/-10% tiers earlier and more often than reality), dotted with
that day's official-close-to-close leg returns — SPMO/TQQQ/QLD/XLU/BOXX; gold/IAU
removed 2026-09-01, no longer part of this), and
appends it to a small local log (`data/live_nav_index.csv`) via
`record_return(date, daily_return)`. This builds an independent,
cash-flow-blind return index — deliberately NOT the account's raw
`total_value`, so that a manual deposit never itself looks like a new high
or distorts the reading. `current_drawdown()` compares the latest index
value to its rolling 252-trading-day high (or all-time high, until the log
has a year of history — it started empty 2026-09-01, so this runs as an
all-time-high tracker through roughly September 2027). Thresholds checked:
**-5%** (low-conviction "worth a look," included at the user's request
despite being the noisiest tier — ~2.5x/year in backtest), **-10%** (worth
a modest add), **-15%** and **-20%** (rare, genuinely major dislocations).
`newly_crossed()` fires only the FIRST day a threshold is breached, not
every day the account stays below it, so this alerts once per episode, not
daily during a drawdown.

Separately, at the user's explicit request, a single-day move of **-2% or
worse** in the strategy's own daily return (the same number computed for
the log above) is ALSO flagged every time it happens — this one is NOT
deduplicated like the cumulative-drawdown tiers, since each such day is its
own event, not a sustained episode. Per this session's own check, this is
a genuinely frequent occurrence (~10x/year for the strategy's own
state-weighted series, ~14x/year for raw QQQ) — the user was told this
explicitly and asked for it anyway, so treat every occurrence as
low-conviction "FYI" framing, not an escalation.

**Push notifications** (added 2026-09-01, at the user's explicit request):
both live triggers call the `PushNotification` tool — a real interrupt to
the user's phone/desktop, not just text in the session transcript — for
three specific events, and only these three: (1) any regime shift (macro
state change, or a micro-agreement flip within states A/D), (2) a newly
crossed drawdown-from-high tier (-5/-10/-15/-20%), (3) any single day at
-2% or worse. Every other routine event (no-change days, ordinary weekly
reports) stays as in-session/artifact reporting only — pushing for those
would defeat the purpose by making the signal-to-noise ratio worse.

## Cadence and reports (2026-10-08: RUNBOOK.md + live_run.py)

Procedure: **RUNBOOK.md**. Every calculation: **`paper-track/live_run.py`**
(the same `state.py` functions and guards the prompts used to recite).
- **15:50 ET Mon–Fri — trade run.** Three data calls, `live_run.py signal`,
  place the printed orders. Rebalance on a change of effective state, held
  trim votes, the D gate or VIXM in/out, on L1 drift > 5%, or on a zero-target
  leg above 0.10%; otherwise nothing.
- **16:10 ET Mon–Fri — post-close run.** Verify (fallback if the trade run
  missed: lose the overnight, never the signal), `live_run.py record` (fills,
  NAV/drawdown, shadow tracks, breadth log), dashboard, ONE push. Fridays add
  the weekly report entry and the Top-N paper mark.
- **1st of the month, 10:00 ET — reconciliation** (diagnostic only).
- Schedules are `CRON_TZ=America/New_York` (DST-proof).

Reports: dashboard https://claude.ai/artifact/HoxQpURsWcALzFG7hGr5ck (daily);
weekly report https://claude.ai/artifact/65u1kZeRoYha2Amps9mESw (Fridays);
evaluation https://claude.ai/code/artifact/e6cb7682-974a-442e-8efc-8de75a41a2d2.
Run records: `data/runs/<date>.json` (inputs, readings, decision, orders, fills).

## Staged deposit (2026-09-24) — COMPLETE (data/deposit_plan.json status 'complete'); kept for the next staged deposit

Owner: "keep 40/60, do 4 weekly tranches", cut the same day to $300k in 3 × $100k tranches every 5 sessions (the plan FILE is authoritative). `live_run.py` honours an active plan's reserve; an arrival of idle cash while a plan is active is a guard (handled by hand).

The owner is adding **$300k** to a ~$218k account (→ ~$518k); it was $400k until later the same day, when the owner kept ~$170k in a separate individual account. The weights do
not change; `paper-track/deposit_plan.py` only decides how much of the account
the weights apply to while the money is fed in, and `data/deposit_plan.json`
holds the plan and its progress.

- **Arrival.** The routine recognises deposit money as idle cash above
  $1,000 while the plan is active; it lands in pieces (the first $100,007 on
  2026-09-24, before the plan was wired). Money beyond 1.10 × planned is not
  covered and goes through the usual "ask the owner above 20%" rule.
- **Clock** (owner: "stage from today"). The session of the first arrival is
  session 0 and releases tranche 1 at once; later tranches release on sessions
  5 and 10 (counted on QQQ bar dates, so holidays count). Each tranche is
  $100k, capped by what has arrived: money that lands early waits in the
  reserve for its date, money that lands late is released at once. The plan
  closes once the last date has passed and 95% of the $300k is in. With the
  first $100k on 24 Sep, the dates are 24 Sep, 1 Oct and 8 Oct.
- **Arithmetic.** investable = total − reserve; held weights and dollar
  targets are of the investable account, with the reserve on top of BOXX. The
  reserve is therefore never drift; a release shows up as cash-heavy drift and
  the band fires by itself. No market timing: a tranche that lands while the
  strategy is in cash stays in cash, like the rest of the book.
- **Records.** The NAV index is flow-blind and needs no adjustment; the
  monthly reconciliation takes the reserve out of the live series.

**Why stage.** `paper-track/deposit_staging_backtest.py` (every start day, $400k, valued 126
sessions later, live design):

| plan | real 2015–2026 median / worst | lump wins | proxy 2000–2026 median / worst | lump wins |
|---|---|---|---|---|
| lump, day 0 | $478k / $350k | — | $445k / $300k | — |
| **4 × weekly** | **$473k / $356k** | 68% | **$443k / $313k** | 62% |
| 4 × every 2 weeks | $471k / $365k | 69% | $441k / $313k | 62% |
| 6 × every 2 weeks | $464k / $364k | 74% | $439k / $315k | 63% |

A lump wins about two times in three; staging over four weeks costs a few
thousand dollars at the median and buys a better worst case. It is a regret
choice, which is the owner's to make. Worst single days on record, for the
same account at 50/50: 16 Mar 2020 (QQQ −12.0%, TQQQ −34.5%, SPMO −15.4%)
≈ −25%, about −$154k on $618k; 3–4 Apr 2025 ≈ −22% over two days. QQQ has
never fallen 20% in a day (Nasdaq-100 worst: −15.1%, 19 Oct 1987).

## Idle-cash sweep and dividends (2026-09-30)

SPMO and TQQQ pay small cash dividends (TQQQ paid $224.06 on 2026-09-29,
0.04% of the account). **DRIP is off in this account on purpose**: it would
reinvest into the leg that paid, even when the strategy has that leg at 0%
(a TQQQ dividend while trim v2 holds TQQQ out), leaving a stub below the
0.10% zero-leg sweep. Instead `paper-track/cash_sweep.py`:

- runs in the 15:50 routines on a **no-trade day only** (a band or regime
  trade already takes every leg, cash included, to target);
- leaves idle cash under **$100** alone;
- otherwise buys the legs **below their dollar target**, in proportion to
  each leg's shortfall (the positive shortfalls always add up to at least
  the idle cash, so the sweep only ever moves the book toward target); legs
  with a 0% target get nothing; in E/F the cash goes to BOXX;
- stands aside while a staged deposit plan is active, and above 20% of the
  account (the "ask the owner" rule for unexpected cash);
- logs each sweep to `data/cash_sweeps.csv` and each fill to
  `fill_quality.csv` (note "cash sweep").

The NAV index stays **price-return**: it never counted dividends, and neither
do the split-adjusted backtests it is compared with, so it understates total
return by roughly the two legs' yield (under 1%/yr). DRIP stays on in the
owner's buy-and-hold accounts (the Roth IRA's VGT; VTI/VXUS in the
individual account), which the agent does not trade.

## Funding policy (owner, 2026-09-07; amount formula ADOPTED 2026-09-16) — reporting duty only

The owner funds the account EPISODICALLY, not monthly, on exactly two
triggers (unchanged since 2026-09-07). The AMOUNT changed 2026-09-16: a flat
$5,000/event was replaced with **2% of current account value, escalated by
drawdown-tier depth** (`paper-track/funding_policy.py`), because a fixed
dollar figure quietly shrinks as a share of a compounding account (it was
~5% of the ~$100k account when set on 09-07; ~2.5% of the ~$198k account by
09-16) and did not scale with how severe a drawdown actually was.

  1. **Each newly crossed 5% drawdown tier** (−5 / −10 / −15 / −20 / −25%
     from the rolling 252-day high). ~5.2x/yr; historically 28 / 15 / 8 / 4 /
     1 crossings by tier, worst quarter 5 (2018Q4).
  2. **Each shift of the EFFECTIVE state from D/E/F into A/B/C** — the turn.
     ~4.1x/yr, worst quarter 2.

Together ~9 events/yr, ~$45k/yr, worst historical quarter $30k. Both are now
push events in the triggers, and the single-day "−2% or worse" alert was
REMOVED to make room (it fired ~10x/yr and was explicitly low-conviction).
The triggers only REPORT these; they never move money.

**2026-09-16 amount formula.** `tier_funding_amount(account_value, tier)` /
`turn_funding_amount(account_value)`: 2% of account value at the moment of
the event, times a mild escalation multiplier by tier (1x / 1.5x / 2x / 2.5x
at -5/-10/-15/-20%; the turn is always 1x, since it is a confirmation
signal, not a severity one). At today's ~$198k that is $3,960 / $5,940 /
$7,920 / $9,900 by tier, $3,960 for the turn — replacing the single flat
$5,000 the daily/weekly prompts used to quote for every one of these.

Backtested in `funding_pct_backtest.py` /
`research_notes/funding_pct_backtest.md` on both the real 11-year window and
the 26-year proxy: the IRR-vs-per-dollar-multiple tradeoff is smooth and
monotonic on both histories — there is **no interior optimum**, so escalating
shape (mild beat steep/linear: ≤1pp more IRR for 2-3x the dollar ask at the
deepest tier) was the one choice the data supported; the base rate (2% vs.
the shortlisted 1.5%) was a genuine owner preference the backtest could not
resolve further, the same "idle cash beats a lump sum, loses to a fully-
invested lump" tradeoff the original 09-07 analysis found. Caveats carried
over: single 11-year real-instrument history with one real bear (2022); the
26-year proxy is QQQ-core, structurally blind to SPMO specifics, used only
to confirm the monotonic shape holds outside the SPMO-fitted window; very
long-horizon dollar totals at high percentages are compounding artifacts,
not projections.

**Why these two and not the alternatives** (all measured 2026-09-07,
`scratchpad dipfund.py` / `statefund.py`, $5k/event, 2015-11 → 2026-08):

| trigger set | /yr | total | final | IRR | per $ |
|---|---|---|---|---|---|
| shift into A/B/C only | 4.1 | $220k | $3.21M | 31.3% | 10.05x |
| drawdown tiers only | 5.2 | $280k | $3.05M | 30.6% | 8.03x |
| **both (adopted)** | **9.0** | **$485k** | **$4.58M** | **31.5%** | 7.84x |
| every strategy day < −3% | 9.3 | $500k | $4.52M | 31.3% | 7.53x |
| annual lump each January | 1.1 | $60k | $2.17M | 30.2% | 13.56x |

REJECTED and not to be reinvented: **entering F** (1.1x/yr) — the deployed
sleeve on that day is **0.0%**, because F is 100% BOXX, so new money lands in
cash; with a $2k/mo budget it left $235k of $260k uninvested and returned
26.1%. **Any state change** (11.5x/yr) — no edge, up to $50k a quarter.
**A −3% day** — most frequent, worst per-dollar efficiency, worst clustering
($35k in a quarter).

**Two honest caveats.** (a) Per-dollar efficiency FALLS as triggers are added
— the annual lump is 13.56x — but that reflects less money working for
longer, not better timing; the adopted pair ends at $4.58M against $2.17M.
(b) Against a monthly schedule with the SAME budget, every trigger tested lost
(deploy-immediately 31.2% vs 31.1% for the shift, 30.4% for tiers), because
cash waiting out of a ~30% strategy is expensive. The owner does not want
monthly contributions, so the schedule is not the live alternative — but if
that ever changes, the schedule wins on the arithmetic.

## Known limitations (carry these into every report, don't re-litigate them)

- **VIXM liquidity watch (owner, 2026-11-05).** VIXM trades ~$3.3M/day (6 Oct-4 Nov average);
  a full sleeve trade (~$440k at the 2026-11 account size) is 4-13% of a day. Fills so far are fine
  (4 Nov buy +3.9bp, one-cent spreads at 15:5x); the 30 Oct buy needed one re-placement. The risk
  is a partial fill on an EXIT day: VIXM is regular-hours only, so a remainder waits for the next
  session, and one session of lag erases most of the sleeve's edge. Switch the sleeve to **VIXY at
  35% of the cash leg** (same hedge, ~20x the volume; backtest 2015-11..2026-10 54.5% / Sharpe 1.932
  vs VIXM 75% 54.3% / 1.931) if a VIXM exit-day fill slips more than ~15bp vs the model or leaves
  shares unfilled, or once the account passes ~$1M. Research record (2026-11-04/05): blends, scaled
  shares, stress-floor buffers, exit variants and a 2008-2015 out-of-sample check (sleeve on 2.3% of
  sessions, effect -0.05 pts/yr: the latch kept it out of 2008/2010/2011) all left the sleeve unchanged.
- Every parameter here is fit on the same ~11-year SPMO window (16+ years
  for the QQQ-only regime signal). One real bear market (2022) in the
  strategy's own live-comparable history — n≈1 for the thing the whole
  design is supposed to protect against. **This is not a footnote — it
  actively distorts state-level statistics.** Demonstrated 2026-09-01: on
  the 2015+ window QQQ *gains* +17.5% across state-F weeks, but on the full
  1999-2026 history (`data/qqq_long_history.csv`) it *loses* -39.4%, because
  the short window excludes the 2000-02 and 2008-09 bears. Anything that only
  needs QQQ prices should be re-checked on the long series before it is
  believed — see "What was tried and rejected" for the full write-up.
- **The real max drawdown is about -27.0% (proxy, 2000-2026) under the
  2026-09-19 design (A=50/50, D=100% QLD gated to cash by breadth OR
  gap200, E=100% cash, 20/100 fast re-entry overlay, graded extension trim
  at step ⅓); it was -28.5% with 50% XLU in E and -33.6% before the D
  gate.** The gate's holdout-era Sharpe is
  below the breadth-only rule's, so treat the drawdown improvement as
  SPMO-era evidence applied by owner override, not as a stress-tested
  floor.
  History of the figure, same proxy (`paper-track/long_history_backtest.py`,
  `drift_band_test.py`, `improvement_search.py`): live weights WITHOUT the
  vol overlay -69.6% (dot-com alone -67.2%); vol target 20% + 3% band
  (2026-09-01) -42.1%; the 2026-09-02 design (B=75/25, A=70/30, D=85% QLD,
  micro off) -32.4%; A=50/50 + D=100% QLD -36.5%; with the overlay -34.8%;
  with the extension trim -33.3% (single and graded alike); step ⅓ and
  A=40/60 (third revision the same day) -35.2%.
  QQQ buy-and-hold over the same
  span is -80.2%. Quote the SPMO-era figure only as "max drawdown in the
  SPMO-era window", never as the worst case. Cutting the tail from ~-70% to
  ~-42% is the main reason the vol overlay earned its place; the B fix took
  it the rest of the way. The same run also shows two whipsaw failures
  the recent window hides -- 2011 (strategy -22.2% while QQQ was +4.1%) and
  COVID-2020 (-15.9% vs QQQ's -7.1%) -- which are the standing cost of
  trend-following through sharp round trips, not fixable by reweighting.
- B's weights were 25/75 until 2026-09-02, resting on 4 episodes; the full-history
  re-sweep (27 episodes) reversed the direction to 75/25. The old note, for the record:
  B's weights (25/75/0) rest on 4 independent episodes. Trust the direction,
  not the magnitude.
- Complexity has grown faster than the account: six states × three legs ×
  wash-sale tracking × a tax-deferral instrument × three independently
  firing triggers × a monthly reconciliation check. Every added piece is
  something that can silently break. When extending this further, prefer
  editing this file and `state.py` over adding new standalone mechanisms.
- **Dollar-based/fractional market orders placed outside regular hours get
  CANCELLED by the broker, not queued** (discovered 2026-08-31, the hard
  way — a real ~$15.2k after-hours SPMO sell sat as `state='cancelled'`,
  not `'queued'`, silently stalling the GLD migration until caught and
  fixed manually that evening). The earlier assumption in this file and
  the trigger prompts ("market closed → orders queue") was simply wrong for
  this order type. Both live triggers now handle this: use dollar-based
  market orders in regular hours as normal; outside regular hours, use
  whole-share LIMIT orders with `market_hours` set to `extended_hours` or
  `all_day_hours` at a marketable price, and always re-check order state
  after placing rather than assuming it filled or queued.
- **The 50/200-day SMA windows themselves have never been validated** --
  every other parameter here (per-state weights, QLD, XLU, GLD, the
  substate ideas) went through this project's search/holdout discipline;
  the classifier's own windows were just inherited from
  `research/leverage_ma.md`. A sweep (`paper-track/ma_window_sweep.py`,
  2026-08-31) found shorter pairs (10/100, 20/100) beat 50/200 on both
  search and holdout Sharpe simultaneously -- a real effect -- but at
  2-2.5x the state-transition rate, with no transaction-cost or
  wash-sale-drag modeling to check whether that edge survives real
  friction. Not adopted; would require re-optimizing every per-state
  weight against the new classifier's states, not just swapping the
  windows. See also `paper-track/three_ma_split_check.py` -- a third
  (20-day) MA usefully splits state A in one direction (de-lever once
  price is already confirmed above it) but not the other; partial,
  unconfirmed on its own. A genuine three-MA classifier (STACK x POSITION
  regime, `paper-track/three_ma_classifier.py`) was tried for 10/50/100
  and 50/100/200 and REJECTED for both -- search-period Sharpe looks much
  better (1.09 -> 1.8-2.1) but holdout Sharpe gets WORSE than the plain
  50/200 baseline (1.17 -> 0.95-1.00), the textbook overfitting signature
  from fitting many small independently-weighted cells. CAGR also drops
  hard (25.5% -> ~18%) and 10/50/100 more than triples the transition
  rate. Cleaner rejection than the two-MA sweep above -- this one fails
  the search/holdout check outright, not just a turnover-cost caveat.
  A gentler variant -- running a fast "micro" classifier (10/100) alongside
  the live "macro" one (50/200) in parallel, splitting each macro state by
  whether the two agree, rather than merging into one bigger state machine
  (`paper-track/micro_macro_agreement.py`) -- avoids the overfitting blowup
  (only 2 cells per state, not a cross-product) but nets out to a wash: two
  individually-real, holdout-confirmed signals (A when micro confirms;
  D when micro diverges) don't compose into a net full-timeline
  improvement once blended at micro=10/100 (Sharpe 1.124 vs live 1.138,
  CAGR down ~4pp, MaxDD better by ~6pp).

  A broader sweep of the micro pair itself (`paper-track/micro_macro_sweep.py`,
  2026-09-01) found the SAME two cells (A/agree, D/diverge) validate across
  every micro pair tried (9 windows) -- consistent, not fragile to exact
  parameterization -- and several pairs (30/100, 30/150) beat live 50/200 on
  full-timeline, search, AND holdout Sharpe SIMULTANEOUSLY, not the
  search-up/holdout-down pattern that sank the merged 3-MA classifier. Best
  (30/150): Sharpe 1.171 vs 1.138, search 1.140 vs 1.090, holdout 1.203 vs
  1.174, MaxDD -21.9% vs -29.7%, CAGR 21.6% vs 25.5% (real cost). Turnover
  ~50% higher than macro-only (16.7/yr vs 11.2/yr), much milder than
  10/100's ~25/yr. This is the strongest, best-behaved finding from the
  whole MA-window research line -- flagged as a serious candidate, not
  filed away, but NOT YET IMPLEMENTED: no transaction-cost/wash-sale-drag
  modeling at the higher turnover, only A and D are touched (B/C/E/F stay
  at live weights), and it would add a second classifier plus a doubled
  per-state weight table to state.py -- a real complexity increase.
  Revisit before adopting.

  Turnover-cost modeling done (`paper-track/turnover_cost_model.py`,
  2026-09-01): the objection does NOT hold up. At a calibrated 4bps
  one-way spread/slippage rate, the micro-30/150 design's annualized cost
  drag is LOWER than live 50/200-only (0.49pp/yr vs 0.74pp/yr) despite
  more total transitions, because most of the extra ones are small
  agree/diverge weight tweaks (~0.2 turnover fraction) rather than the
  old design's fewer-but-all-expensive full state changes (up to ~2.0
  turnover fraction). Net Sharpe: old 1.111, new 1.149 -- edge holds
  across a 2-15bps cost sensitivity range. The remaining open items before
  implementation: wash-sale drag isn't NAV-modeled (it's a tax-timing
  effect, reported only directionally), and it still needs the second
  classifier + doubled per-state weight table built into `state.py` and
  the live triggers.

  A follow-up (`paper-track/confident_a_leverage.py`, 2026-09-01) tested
  whether GATING extra leverage to only the confident (agree) weeks could
  push CAGR higher without the Sharpe cost -- the naive "lever up when
  confident" hypothesis. The data says the opposite: Sharpe improves
  monotonically as the agree-side TQQQ weight falls TOWARD ZERO (5 of 7
  micro pairs tested peak at 0% TQQQ / 100% core during agree weeks), not
  as it rises. Likely mechanism: leverage's edge comes from catching
  acceleration/inflection early in a trend, before both a fast and slow
  signal confirm it -- once both already agree the trend is mature, and
  TQQQ's decay increasingly outweighs its beta. Same trade-off shape as
  everything else here (CAGR falls right alongside Sharpe's improvement,
  21.15% -> 19.99% at the Sharpe optimum) -- does not unlock higher
  return without cost. Confirms this whole micro/macro family is a
  smoothing trade, not a return-boosting one.

  Three more independently-constructed signals converged on the SAME
  de-lever-when-confirmed direction for state A: price vs its own 20-day
  SMA (`paper-track/three_ma_split_check.py`), QQQ's own realized-vol
  percentile (a corrected re-read of `paper-track/a1a2_deepdive.py`'s
  actual blind-search result, not its originally-proposed weights), and
  VIX percentile. All four signals overlap substantially with each other
  (~75-80% pairwise agreement) and each validated a near-zero-TQQQ weight
  on ISOLATED holdout for its own "confident" majority. A 4-signal
  majority-vote composite (`paper-track/combined_confidence_signal.py`)
  made this even cleaner in isolation -- large samples (250-332 weeks),
  strong isolated-holdout confirmation at every vote threshold.

  **But the full-timeline, cost-adjusted test reverses all of it**
  (`paper-track/composite_turnover_cost.py`, 2026-09-01): live's unchanged
  80/20 core/TQQQ is the actual full-portfolio OPTIMUM. Sharpe declines
  MONOTONICALLY as the confident-weeks weight is de-levered away from
  80/20 (1.111 at 80/20 -> 1.054 at the fully de-levered 100/0), across
  every cost assumption tested. Mechanism: isolated-holdout validation
  checks a candidate weight against ONLY that cell's own return variance,
  which is blind to how those weeks interact with the rest of the
  multi-state portfolio. State A is the majority state and already
  contributes the strategy's steadiest return stream (mostly free of the
  worse drawdowns concentrated in D/E/F); trimming its return specifically
  in its most-confirmed weeks removes some of the portfolio's best Sharpe
  contribution -- a real full-timeline cost invisible to the isolated test.
  **Net verdict on the entire state-A confidence line of research
  (four converging signals, all corroborating in isolation): REJECTED.**
  This was the most thoroughly-investigated idea of the whole research
  effort and it is a clean rejection at the level that actually matters,
  not an ambiguous one. No live weights changed. The broader lesson,
  carried forward: isolated-cell validation is necessary (it catches
  corner solutions) but not sufficient -- always re-check any candidate
  change at the full-timeline, cost-adjusted level before trusting it.

# Part II — Research record

Dated evidence for every row and overlay, and every idea that was tried and
rejected. Read the relevant section before proposing a change; if it is
listed under a rejection, do not re-run it without a genuinely new reason.

| Date | Section | Outcome |
|---|---|---|
| — | Why each row is what it is | rationale per state |
| — | What was tried and rejected | standing rejections |
| — | Transition structure | context only |
| 2026-08-31 | The XLU update to state E | applied |
| 2026-08-31 | The GLD core-blend addition | superseded, then removed |
| 2026-09-01 | Gold: standalone top-slice / removed | removed (owner) |
| 2026-09-01 | Micro overlay for states A and D | disabled 09-02 |
| 2026-09-01 | State D: QLD/XLU reweight, reverted | reverted (owner) |
| 2026-09-01 | 26-year stress test | led to vol targeting |
| 2026-09-02 | State F -> 100% cash; F episode census | applied |
| 2026-09-02 | D and E substates on full history | negative |
| 2026-09-02 | Improvement search on full history | B edge applied; rest rejected |
| 2026-09-02 | The return frontier | A/D step applied |
| 2026-09-06 | Downturn review D/E/F | negative |
| 2026-09-06 | Whole-strategy review | collapses/after-tax: no change |
| 2026-09-06 | Return frontier, step 2 | applied |
| 2026-09-06 | Fast re-entry overlay (Part I) | applied |
| 2026-09-06 | Extension trim (Part I); research-plan gap tests | applied |
| 2026-09-06 | Gap-to-200d rules in other states | negative |
| 2026-09-06 | Pair study | negative |
| 2026-09-06 | Post-change re-checks | confirmed |
| 2026-09-06 | Leverage under the trim; trim step sweep | step ⅓ + A 40/60 APPLIED (owner) |
| 2026-09-07 | Outside report review; max(vol10, vol30) estimator | candidate, not applied |
| 2026-09-07 | Outside review round 2: spec/control/churn audit | 3 defects FIXED; hysteresis negative |
| 2026-09-07 | vol estimator vol30 → max(vol10, vol30) | owner decision; real daily +0.05 Sharpe / +3pp MaxDD, both proxy eras up, real WEEKLY CAGR −0.85pp; block bootstrap NOT significant |
| 2026-09-07 | Block bootstrap + leave-one-regime-out; drawdown reconciliation | trim survives, overlay/estimator do not; −39/−40% gap = execution lag |
| 2026-10-21/22 | Monte Carlo of the live design, past releases and improvement candidates | max(10d, 30d) estimator RE-ENABLED (owner) |
| 2026-09-07 | A 40/60 → **50/50** (reverted); CHANGE FREEZE; fill-quality tracking | owner decision after the bootstrap; see "Change freeze" |

### Why each row is what it is (short version — full backtests in the
evaluation artifact: https://claude.ai/code/artifact/e6cb7682-974a-442e-8efc-8de75a41a2d2,
plus `paper-track/four_leg_overlay.py` for the 2026-08-31 QLD update)

QLD joined TQQQ as a second satellite instrument 2026-08-31, after
`four_leg_overlay.py` searched each state's (core, TQQQ, QLD) split
independently against the prior TQQQ-only baseline, one state at a time,
full-timeline Sharpe as the objective, search period pre-2020-01-01 checked
against a 2020+ holdout. Only changes that held up on holdout were adopted:

- **A** (62% of weeks — largest state by far): satellite trimmed 35%→20%
  (still 100% TQQQ, QLD not used here), +0.030 full-timeline Sharpe,
  confirmed on holdout (1.116). Best-evidenced change in this update.
- **D** (13.5% of history, second-most after A): the single biggest
  structural change in the table — drops core AND TQQQ entirely for
  leverage + cash, +0.025 full-timeline Sharpe, confirmed on holdout (1.088)
  at the original 70% QLD / 30% cash split. Moderate (not thin, not large)
  sample; flagged as the row most worth re-checking if D's live behavior
  ever looks off, given the size of the jump relative to the evidence base.
  **Re-examined 2026-09-01** (an XLU tilt was tried and reverted the same
  day) — see "State D: QLD/XLU reweight, tried and reverted" below.
- **B, C, F**: four-leg search found "better" search-period weights for all
  three, but each made FULL-timeline Sharpe *worse* (-0.036, -0.069, -0.106
  respectively) — search-only overfitting, not adopted. Confirms rather than
  displaces their existing rationale (below).
- **E**: four-leg search's "best" was 100% cash — a corner solution (cash's
  near-zero variance trivially wins a Sharpe objective regardless of real
  foregone return, a recurring artifact in this project's search work) —
  rejected regardless of its Sharpe number. Superseded by the XLU update
  below, which changes E a different way (not more cash — a defensive
  equity leg instead of half of core).

Original (pre-QLD, TQQQ-only) per-state rationale, still operative for B, C,
F (E's is superseded, see above and below):

- **B**: every axis tested (satellite weight, core/cash split) points toward
  MORE leverage, monotonically, with no plateau found even at 80%
  satellite. Only 4 independent episodes in 16 years (22/16/30/29 trading
  days) — direction trusted, magnitude not. 25/75 is a deliberately
  conservative pick below the raw ~80% peak.
- **C**: monotonic — full deployment, no satellite, no cash, confirmed best
  on every axis tested.
- **F**: satellite strictly hurts, faster than E. Core/cash sweep found F's
  own max drawdown is COMPLETELY UNAFFECTED by F's weight across the full
  0-100% range — reducing exposure here is close to free efficiency, not a
  risk trade-off. 14.3% of history, third-most.

### What was tried and rejected

A full joint grid search across all six states simultaneously (12 free
dimensions) found a config with better full-window Sharpe (0.988 vs 0.978)
but WORSE holdout Sharpe (0.949 vs 0.961) than what's live. Re-fitting the
same search using ONLY 2015-2019 data and checking 2020+ collapsed from
search Sharpe 1.446 to holdout Sharpe 0.579 — the worst result anywhere in
this evaluation. Free-form joint optimization overfits fast; every live
parameter here was set by single-state analysis with an economic story, not
blind search. Don't re-introduce unconstrained joint tuning.

Substate research (VIX/credit-spread/breadth/utilities-relative-strength,
both level and rate-of-change versions — `paper-track/substate_research.py`,
`substate_research_deltas.py`) tested whether any of the six states should be
split further by external market data. Nothing survived a corner-solution
check, a holdout check, AND a placebo check (random meaningless splits
cleared the same "looks like a finding" bar ~10% of the time by chance).
Below-state partitioning isn't supported by the available history — six
states is treated as the right granularity, not a stepping stone to a finer
one.

State F substate on 50dma SLOPE (2026-09-01) — rejected, and the
investigation produced a MORE IMPORTANT correction, below. A search for
factors predicting the direction of individual state-F weeks (bucketed as
big-up >=+3%, big-down <=-3%, mild) tested, in order: 14 cross-asset ETFs,
VIX, credit spreads, breadth, rates, and finally ~20 moving-average
relationships (distances, MA-vs-MA spreads, slopes, acceleration,
vol-normalised distances, death-cross age). Only the 50dma's SLOPE (its
20-day rate of change) looked promising: steeper decline preceding bigger
bounces, a capitulation/mean-reversion story. It appeared to survive
search/holdout, episode breadth (11 of 14), exclusion of 2022, and
parameter-insensitivity. **It was still wrong**, for two reasons worth
remembering:
  1. EXPOSURE CONFOUND. Ranking the 50dma slope against its own trailing
     2-year distribution splits state-F weeks 55/7, not ~50/50 -- inside an
     established downtrend the 50dma is almost always falling relative to a
     window dominated by uptrend weeks. So the "rule" was really "hold 60%
     core in 89% of F weeks", averaging 54% exposure vs the live 30%. Most
     of its apparent edge was simply holding more, not signal. ALWAYS
     exposure-match before crediting a conditional weight rule -- and note
     that an "inverted rule performs badly" sanity check proves NOTHING
     under this confound (inverting also halves average exposure).
  2. IT DIED ON MORE DATA. See below.

**The 2015+ backtest window was hiding both bear markets (found 2026-09-01).**
Every state-F number in this file and in the evaluation artifact was computed
on data starting 2015-11 (SPMO's inception, which caps the *strategy*
backtest). But a factor/state study needs only QQQ daily closes, so it can run
much further back. `data/qqq_long_history.csv` now holds a merged QQQ daily
series from **1999-09-15** (fetched via get_equity_historicals, splice
verified against the existing 2009+ kairos series across 102 overlapping days
at a price ratio of exactly 1.000000). Re-running state F on it:

| | 2009-2026 (what everything above used) | Full 1999-2026 |
|---|---|---|
| F weeks / episodes | 62 / 14 | **197 / 28** |
| QQQ compounded over F weeks | **+17.5%** | **-39.4%** |
| big_up / big_down / mild | 20 / 14 / 28 | 50 / 58 / 89 |

The post-2015 window contains no sustained bear market except 2022 -- it
excludes the 2000-02 dot-com crash and the 2008-09 GFC, i.e. exactly the
episodes state F exists for. On the real history QQQ *loses* ~39% cumulatively
across F weeks and big-down weeks outnumber big-up ones. Any framing of
"state F underperforms QQQ, why so defensive" is an artifact of the truncated
sample; F's defensive posture is validated much more strongly than the
2015+ numbers suggest (and this finding is what drove F to 100% cash on
2026-09-02 — see below), and the risk/return frontier computed for F on the
short sample understates the case for staying defensive. The slope signal
itself also died here: permutation p went the WRONG way with 3.2x the data
(0.083 -> 0.189) and episode breadth flipped from 11-helped/2-hurt to
11-helped/15-hurt. A real effect strengthens with more data.

### Transition structure (context, not a trading rule)

States move through a loop, not randomly: A→D is 96% of A's transitions; D
forks to A (73%) or E (27%); E forks to D (55%) or F (45%); F→C is 79% of
F's transitions; C forks to B (56%) or F (44%); B→A is 69% of B's
transitions. No state jumps directly to its opposite (A never → F, F never →
A) — always transits through the middle. C is the highest-stakes junction:
near coin-flip odds (56/44) deciding between the two most opposite postures
in the whole table (B's 75% satellite vs F's 70% cash), a bigger weight swing
than any other transition. Tested whether a leading indicator (distance to
200dma at C's entry, or the state prior to C) could predict C's outcome in
advance — real-looking signal, but only 18 total C-episodes with overlapping
distributions; not enough to build a rule on. React to the confirmed
destination state, nothing more.

### The XLU update to state E (2026-08-31)

E's 50% core allocation was fully replaced with 50% XLU (utilities sector) —
cash unchanged at 50%. This is the single most-validated speculative change
in this file, having survived three independent passes where every other
candidate tested failed at least one:

1. **Five-leg search** (`paper-track/five_leg_xlu_search.py`): XLU added as a
   standalone leg (not blended into core), one state varied at a time
   against the live baseline, full-timeline Sharpe, search/holdout split.
   E: +0.043 Sharpe, holdout-confirmed (1.092). D also looked promising here
   (+0.020) but did NOT survive step 3 below — see the rejection note.
2. **Finer-grid robustness check**: E's peak is a narrow, single-asset
   corner (100% of the state-E-search grid's top results cluster near 100%
   XLU) — inherently narrow by construction, not necessarily fake, but
   flagged for extra scrutiny given this project's history with corner
   solutions.
3. **Isolated single-state validation**
   (`paper-track/isolated_state_validation.py`): the decisive test. Search
   and holdout computed using ONLY state E's own discontiguous weeks (13
   search weeks, 19 holdout weeks pre/post 2020-01-01), cash fixed at 50% to
   avoid the degenerate-cash-corner trap, NO anchoring to the rest of the
   portfolio's variance. Candidate (0 core / 0 TQQQ / 0 QLD / 50% XLU / 50%
   cash) beat the live weights (50% core / 50% cash) on isolated holdout:
   +7.5% return, Sharpe 0.873 vs live's +4.5%, Sharpe 0.635.

**What was tested alongside XLU and rejected**: SPY blended into core
(monotonically worse on every metric, including the weak years it was meant
to help — diversifying the core dilutes the momentum tilt the strategy
leans into). SCHD, VYM, USMV (all low-fee, 0.06-0.15%, dividend-quality/
low-vol factor tilts) blended into core AND as standalone state-specific
legs — all flat-to-worse, none matched XLU's magnitude even at a loose bar
(`paper-track/defensive_core_blend.py`,
`paper-track/five_leg_search_all_candidates.py`). BRK.B as a standalone leg
showed a real signal in E under method (1) but did NOT survive isolated
validation (3) — live weights beat it in isolation
(`paper-track/isolated_state_validation.py`). **D/XLU is the clearest
cautionary result**: it passed methods (1) and looked non-corner and
holdout-confirmed, but FAILED isolated validation — D's apparent gain was
an artifact of blending with the rest of the portfolio's variance, not a
real property of D's own weeks. D's weights are UNCHANGED from the QLD
update above.

**GLD (gold, tested 2026-08-31, after XLU was already live)**: the loose
full-timeline search (`paper-track/five_leg_search_all_candidates.py`) found
a state-E signal even larger than XLU's original one (+0.142 vs +0.043,
100% GLD corner) — big enough, given this project's history of oversized
loose-search signals turning out fake (D/XLU, E/BRK.B), to demand the
decisive test before touching anything live. Two isolated checks
(`paper-track/gld_validation.py`, `paper-track/isolated_state_validation.py`
extended to GLD): (a) against the pre-XLU baseline (50% core/50% cash), GLD
alone "holds up" (+17.3% holdout return, Sharpe 3.70, vs live's +4.5%/0.635)
— but that's the wrong comparison now that XLU is actually live; (b) run
head-to-head against XLU directly, with XLU included as a free option in the
same isolated search grid, the search step itself — using only state E's 13
pre-2020 search weeks, blind to the holdout — picked 100% XLU over GLD every
time. GLD only "wins" if you look at the 19 holdout weeks in hindsight and
pick the asset that did better there (+18.9% GLD vs +12.4% XLU, driven
mostly by one COVID week, 2020-03-20: XLU -17.1% vs GLD -2.2%) — exactly the
holdout-cherry-pick this project's search→holdout discipline exists to
reject. States A, B, D were also checked and GLD did not hold up in any of
them (live weights beat it on isolated holdout in each). **Verdict: GLD
rejected as a state-specific replacement/standalone leg** (it does not
belong in state E in place of or alongside XLU). It was tested again the
same day in a completely different role — blended into the core across
every state, not competing with XLU at all — and adopted there; see "The
GLD core-blend addition (2026-08-31)" below. Data cached at
`data/defensive_candidates/GLD.csv` for the record.

**Full calendar-year effect** (`paper-track/calendar_year_report.py`-style
check, run 2026-08-31): flips 2016 from -4.0% to +4.5%, improves 2022 from
-16.6% to -14.3%, every other year unchanged (states outside E don't
reference this leg). Cumulative return over the full 10.9yr window improves
from +1130.8% to +1305.4%.

**Caveat, carried forward, don't re-litigate**: this rests on state E's own
thin sample (32 weeks total, 19 in the isolated holdout) — the most-validated
speculative change in this file is still built on less independent history
than A or D. Revisit if E's live behavior ever looks off.

### The GLD core-blend addition (2026-08-31) — SUPERSEDED 2026-09-01

**Superseded the next day** by moving gold out of the core into a standalone
top-slice — see "Gold: from core-blend to standalone top-slice" further
below for why and the comparison data. Kept below as history: the
core-blend numbers are still real backtest results and the reasoning for
holding *some* gold at all still applies: only the *mechanism* (in-core
blend vs. standalone leg) changed, not the underlying case for gold
exposure. Core is pure SPMO again as of 2026-09-01.

The core changed from 100% SPMO to a fixed 75% SPMO / 25% GLD blend, applied
identically in every state that has a nonzero core weight (`CORE_SPMO_FRAC`,
`CORE_GLD_FRAC` in `paper-track/state.py`). This is unrelated to GLD's
rejection as a state-E leg above — that test asked "can GLD replace or
compete with XLU as a state-specific defensive position" (no); this one
asks "does a small permanent gold sleeve inside the core improve the whole
portfolio's risk profile" (yes, modestly).

Unlike every other core-blend candidate tested before it (SPY, SCHD, VYM,
USMV — see "What was tried and rejected" below, all monotonically worse or
flat-to-worse on every metric including the two weak years), GLD improves
max drawdown **consistently in both halves of the data**, not just in
hindsight on holdout:

| Metric | 100% SPMO (prior) | 75/25 SPMO/GLD (live) |
|---|---|---|
| CAGR | 24.91% | 24.46% (-0.45pp) |
| Sharpe, full timeline | 1.065 | 1.110 (+0.045) |
| Sharpe, pre-2020 (search) | 0.967 | 0.966 (-0.001, noise-level) |
| Sharpe, post-2020 (holdout) | 1.123 | 1.191 (+0.068) |
| Max drawdown | -30.36% | -27.35% (+3.0pp better) |
| 2016 (weak year) | -4.0% | -3.8% |
| 2022 (weak year) | -16.6% | -15.4% |

The pre-2020 search-period Sharpe cost is negligible — the same
both-sides-hold-up pattern that validated E/XLU, not the holdout-only
pattern behind every rejected candidate (D/XLU, E/BRK.B, GLD-as-E-leg
above, the A1/D1 substate ideas below). Two honest caveats, not
disqualifying but worth carrying forward: (1) a meaningful share of the
full/holdout-period benefit comes from GLD's own large 2020 and 2025
rallies landing in years the core was already strong (added beta from a
second bull run, not pure downside cushioning) rather than repeatable
diversification value — don't expect the full effect to recur if gold goes
flat for a few years; (2) 90/10 and 50/50 blends were also tested (see the
weekly-report conversation record) — 90/10 costs almost nothing but buys
less protection, 50/50 buys more protection but the pre-2020 Sharpe cost
turns clearly negative (-0.023); 75/25 was chosen as the middle of that
dial, not because it's a local optimum the data singled out.

Rejected in the same core-blend role: SPY, SCHD, VYM, USMV (see below) —
none matched XLU's original core-blend result, let alone GLD's. Confirmed
tradable, fractional, in the live account (576391551).

### Gold: from core-blend to standalone top-slice (2026-09-01, historical)

The in-core 75/25 SPMO/gold blend above had a structural flaw not visible
until checked directly: because `core_weight` is **0% in states D and E**
(`TARGET_WEIGHTS`), blending gold into the core meant gold exposure
silently dropped to **zero exactly in pullback and breakdown** — the states
where a safe-haven asset would matter most. Prompted by the user asking to
double-check the 25% weight (gold had just had a historically strong
decade, including +62.3% in 2025 alone — worth checking the case wasn't an
artifact of one outlier year), then to explicitly move gold outside the
core and re-evaluate.

**Standalone gold beat the in-core design on every metric, in every period
tested**, including the honest checks (excl-2025, pre-2020 search, 2020-24
holdout — not just the full-timeline number 2025 can inflate):

| Period | Best in-core Sharpe (25-30% of core) | Standalone Sharpe (20%, every state) |
|---|---|---|
| Full timeline | 1.183 | 1.244 |
| Excl. 2025 | 1.117 | 1.164 |
| Pre-2020 search | 1.151 | 1.247 |
| 2020-24 holdout | 1.128 | 1.154 |

**Isolation check** (is this gold-specific, or just generic de-risking?): a
standalone slice of plain **cash** at the same weight underperforms the
gold slice on both Sharpe and CAGR in every period — cash's MaxDD is
marginally better in isolation (zero volatility, expected), but gold's
extra return more than compensates on a risk-adjusted basis. Confirms real
diversification value, not a dilution artifact.

**Per-state weight optimization was tried and rejected** — classic
overfitting on thin per-state samples. States C and E "optimized" to a
nonsensical 0% with search-period Sharpe above 4.8 (corner-solution
artifacts from 10-13-week samples); states B, D, F all pushed to the grid
edge (40-50%); state F's holdout Sharpe **collapsed from 3.81 (search) to
0.058 (holdout)** — the same search-only-overfit pattern documented
elsewhere in this file. The full-timeline composite built from each state's
"optimal" weight looked best of everything tested (Sharpe 1.276) but
**lost to the simple uniform 20% weight on the one honest test** (2020-24
holdout: per-state 1.073 vs. uniform 20%'s 1.154) — reject per-state
weighting for the same reason every other search-only-overfit result in
this file was rejected.

**A defensive tilt (more gold in D/E/F than A/B/C) was also tried and
rejected** — the user's own hypothesis, tested directly and refuted by the
data. A 2D grid over (offense weight, defense weight) found the Sharpe
surface ridges along **offense ≈ defense**, not toward extra defense
weight — at every offense level tested, the best-performing defense weight
was statistically indistinguishable from just using the same weight as
offense. Every deliberately defense-tilted combination underperformed the
flat/uniform version at the same total gold budget on the honest 2020-24
holdout (0% offense / 35% defense, the most extreme tilt tested, scored
worst of everything: holdout Sharpe 1.099 vs. uniform 20/20's 1.154).
Reason: offense states (A/B/C) are 407 of 564 weeks — most of the
timeline — so starving them of gold to concentrate it in the 157
defense-state weeks removes diversification value during the majority of
history to fund a bigger position during the minority.

**Weight chosen: 20%** (`STANDALONE_GOLD_FRAC` in `paper-track/state.py`).
15% was also defensible (same flat-plateau shape held up in every check),
but 20% strictly dominated it — better Sharpe, CAGR, AND MaxDD in every
single period tested, no tradeoff either way.

**Mechanism**: `target_weights_with_gold(state, micro_agrees)` composes the
micro overlay with this — every leg from `target_weights_with_micro()` is
scaled by 0.80, and gold added at a flat 0.20, in every state, every time.
This is the function live triggers call now; `validate_weights_6leg()` is
its matching guard (6 legs: core, tqqq, qld, xlu, gold, cash).

**One caution carried forward, same as the in-core version's**: this
backtest window is an unusually strong decade for gold. Even the honest
2020-24 holdout keeps showing "more gold is better" as weight rises past
40% — treat that climb skeptically rather than chasing it; it likely
reflects gold's trailing tailwind more than a structural edge that will
persist at arbitrarily high weights. 20% was chosen from the flat,
well-evidenced part of the curve, not the extrapolated tail.

### Gold: removed 2026-09-01 (user decision)

Gold is out of the live design entirely, by explicit user instruction —
not because the backtest evidence turned against it. `STANDALONE_GOLD_FRAC`
is set to `0.0` in `paper-track/state.py`; the code path
(`target_weights_with_gold()`, `validate_weights_6leg()`,
`TARGET_WEIGHT_LEGS_WITH_GOLD`) is kept intact, not deleted, in case gold
is reconsidered later — flip the constant back to reactivate it.

For the record, the same-day research trail below (kept as history, not
current design) never found a reason in the numbers to drop it: candidate
replacements were tested (BTAL, TLT, DBC, PDBC, KMLM — see
`paper-track/tlt_standalone_test.py`, `multi_candidate_test.py`,
`btal_downturn_test.py`), downturn-only variants of both gold and BTAL
were tested and rejected (concentrating a diversifier only in D/E/F
underperforms holding it flat everywhere, for every candidate tried),
alternate uses of the freed-up 20% were tested (extra cash, extra
leverage, extra core, both uniform and bucketed by offense/defense
regime — see `gold_removed_realloc.py`, `gold_removed_bucketed.py`,
`sensitivity_full.py`), and a full continuous-fraction sensitivity sweep
confirmed gold's chosen 20% sits on a genuine, non-overfit part of the
Sharpe surface. None of that changes the outcome here: this section
documents the design that was in place from 2026-09-01 (the standalone
top-slice) through its removal the same day, kept for continuity in case
the decision is revisited.

### Micro overlay for states A and D (added 2026-09-01, DISABLED 2026-09-02)

**Status: OFF** (`MICRO_OVERLAY_ENABLED = False` in `state.py`). The
full-history improvement search showed the overlay's A-half is a de-lever of
state A — a risk dial, not an edge (see "Improvement search on full history"
and "The return frontier" below) — and it was switched off as part of the
2026-09-02 move up the return frontier. `micro_agrees` is still computed and
still passed to `target_weights_with_voltarget()`, but it no longer changes
any weight and a micro flip is no longer a regime change. The section below
is the original rationale, kept for the record and for re-enabling.


A second, faster classifier — `compute_micro_agreement()` in `state.py`,
the SAME six-state machine as the macro classifier but computed on 30/150-day
SMAs instead of 50/200 — refines two of the six states. `micro_agrees` = the
micro classifier currently reads A or B (a bool, computed the same way and at
the same cadence as the macro state, no lookahead):

| State | micro_agrees | Core | TQQQ | QLD | XLU | Cash | vs. base row |
|---|---|---|---|---|---|---|---|
| A | **True** | 88% | 12% | — | — | — | de-levered from 80/20 |
| A | False | 80% | 20% | — | — | — | unchanged |
| D | True | — | — | 70% | — | 30% | unchanged |
| D | **False** | 56% | — | 14% | — | 30% | shifted from QLD toward core |

B, C, E, F are never touched by the micro overlay — those splits were tested
and never had enough sample to validate (see below).

**Why this is live and nothing else from an extensive research pass is**:
of the whole session's exploration — MA-window sweeps (10/100, 20/100, other
pairs beat 50/200 alone but at 2-2.5x turnover, no cost model, not adopted on
its own), a from-scratch three-MA classifier (STACK×POSITION, rejected —
search-period Sharpe looked great, holdout got worse than plain 50/200, the
textbook overfitting signature), and an extensive "state-A confidence" line
(four independently-constructed signals — this same micro/macro agreement,
price vs 20-day SMA, QQQ's own realized-vol percentile, VIX percentile — all
mutually corroborating, ~75-80% pairwise overlap, each individually validated
on isolated holdout, then combined into a 4-signal majority-vote composite
that looked cleanest of all) — **only this one survived full-timeline,
cost-adjusted testing.**

The state-A confidence line is the cautionary tale worth remembering: every
piece of it validated on ISOLATED holdout (checking a candidate weight
against only that cell's own return variance), but a full-timeline,
cost-adjusted composite test (`paper-track/composite_turnover_cost.py`)
reversed all of it — live's unchanged 80/20 turned out to be the actual
full-portfolio optimum, because trimming state A's return in its most
confirmed weeks removes some of the portfolio's best Sharpe contribution,
invisible to an isolated-cell check. This micro overlay is the one exception
that was different in degree, not method — a much MILDER de-lever (88/12,
not the composite line's full 100/0) — and it was walked back to specifically
where a `paper-track/micro_macro_sweep.py`+lambda-interpolation frontier
found it still net-beneficial: `paper-track/turnover_cost_model.py` showed
net Sharpe 1.107 vs. live's 1.094 at the FULL micro-adjusted endpoint
(lambda=1.0: 90/10 core/TQQQ for A-agree, 70% core/30% cash for D-diverge
— more extreme than the table above; D's base row is unchanged at 70%
QLD/30% cash, see "State D: QLD/XLU reweight, tried and reverted" below).
Re-run 2026-09-01 after fixing a BOXX data bug (`_strip_boxx_flat_stub()`
in `paper-track/backtest_overlay_etf.py` — BOXX's price feed was a flat
placeholder for all of 2022 before 2022-12-29, so every cash leg read a
fake 0% return that whole year instead of the real T-bill rate); the fix
raised both designs' CAGR (cash-heavy weeks now earn real 2022 yield) but
did not change which design wins or by roughly how much — new still beats
old on net Sharpe both before and after the fix. Cost drag at the
lambda=1.0 endpoint is LOWER than live's despite more transitions
(0.49pp/yr vs 0.74pp/yr), because most of the extra transitions are small
agree/diverge weight tweaks (~0.2 turnover fraction), not full expensive
state changes. Confirmed robust across a 2-15bps transaction-cost
sensitivity range. The lambda=0.8 blend actually used live (the table
above) was the genuine Pareto-sweet-spot at the time this overlay was
validated (better Sharpe AND CAGR than the lambda=1.0 endpoint, for only
slightly worse MaxDD) — that specific comparison predates the BOXX fix and
has not been re-run; the lambda=1.0-vs-old comparison above has been,
and the qualitative conclusion (0.8 is a genuine interior optimum, not an
endpoint) is not expected to flip from a cash-leg data fix that raises
every design's returns roughly in proportion. **Always re-verify any
future refinement
of this kind at the full-timeline, cost-adjusted level before trusting an
isolated-cell result — that discipline is what separated this one live
change from the rejected composite that looked, in isolation, even better.**

### State D: QLD/XLU reweight, tried and reverted (2026-09-01, user decision)

**Net outcome: state D stays at 70% QLD / 30% cash (unchanged from the
original table above).** The XLU tilt below was implemented, backtested at
the full-portfolio level, and reverted the same day once that backtest came
back — kept here as documented research, not as the live design.

State D's original 70% QLD / 30% cash split (above) was re-examined at the
user's request after the gold-removal research closed out, using a new
shared harness (`paper-track/state_isolated_test.py`) and a dedicated
deep-dive script covering a full 2D grid over QLD% x XLU% (cash as the
remainder).

The grid-wide "optimum" — QLD=0%, XLU=0%, cash=100% — is a **corner-solution
artifact**, not a real finding: search-period Sharpe 15.695, but holdout
CAGR only 2.98% and MaxDD -0.17%. Cash's near-zero variance trivially wins
a Sharpe objective regardless of real foregone return — the same failure
mode caught repeatedly elsewhere in this file (state E's four-leg search,
several rejected gold-search corners). Rejected outright.

Excluding that corner, the legitimate interior region is **QLD 10-30% / XLU
20-50% / cash ~30%**, consistent with the original per-state XLU-for-D
subagent finding from the broader parallel research pass.

An episode-by-episode check (28 distinct state-D episodes, 2015-2026,
grouped by >14-day gaps) comparing live (70/30 QLD/cash) against a
representative interior point (40% QLD/30% XLU/30% cash) found XLU only
helps in **9 of 28 episodes** — concentrated in the sharp drawdowns (Dec
2015, Oct 2018, Mar 2020 COVID, Jan 2022, Mar 2025, Feb-Mar 2026) — and
**hurts in the other 19**, mostly rally/recovery episodes where QLD's
leverage would have captured more upside. This is a genuine trade
(upside participation in the common case, for tail protection in the
uncommon one), not a free improvement — flagged to the user as such rather
than presented as a strict win.

User initially took the XLU-tilted side of that trade — 30% QLD / 40% XLU /
30% cash, the midpoint of the interior region — and it was briefly live in
`TARGET_WEIGHTS['D']` and the micro overlay's `_LIVE_D`/`_NEW_D`. A
full-portfolio backtest comparison (net of a 4bps turnover cost model,
2015-11 to 2026-08, 564 weeks) then showed the tilt costs CAGR and Sharpe
at the WHOLE-PORTFOLIO level, even though it improves state D's own
isolated performance:

| | Full-portfolio net Sharpe | Full-portfolio net CAGR | State D-only Sharpe | State D-only MaxDD |
|---|---|---|---|---|
| 70% QLD / 30% cash (original) | 1.113 | 23.01% | 1.611 | -12.04% |
| 30% QLD / 40% XLU / 30% cash (tilt) | 1.102 | 22.23% | **1.730** | **-8.59%** |

State D is only 13.5% of history (79 of 564 weeks), so an isolated
improvement there doesn't outweigh giving up upside capture in the 19-of-28
episodes (mostly rallies) where the tilt hurts, at the full-portfolio level.
**User reverted to 70% QLD / 30% cash** given this comparison. The interior
region and the isolated-state numbers above remain documented as a real,
evidenced option — not adopted, but not rejected as an artifact either;
revisit if state D's live behavior (or its share of history) changes enough
to shift this full-portfolio tradeoff. No live rebalancing trades were
placed for either the tilt or the revert — the account has been on 70%
QLD/30% cash for D throughout; per the user's standing instruction, trading
is deferred until the full portfolio design is finalized.

### 26-year stress test: the design had a -65% drawdown in it (2026-09-01)

**Read this together with "Volatility targeting" above: everything in this
section describes the design BEFORE the vol overlay went live the same day.
The overlay cut the worst case from ~-65/-70% to about -42%; the 2026-09-02
reweight (B fix + return-frontier step) then moved it to about -32%. The section is
kept as-is because it is what motivated adding the overlay.**

`paper-track/long_history_backtest.py` runs the LIVE weights (same
`target_weights_with_micro`, same 4bps cost model, weekly rebalance) from
2000-07 to 2026-08 by substituting instruments that have long history:
QQQ total return as the core, SYNTHETIC 2x/3x for QLD/TQQQ, real XLU, and
3-month T-bill as cash. The synthetic leverage is validated against the real
funds over their full overlap -- TQQQ real CAGR 42.22% vs synthetic 42.14%
(gap -0.08pp/yr), QLD 35.01% vs 34.63% (-0.39pp/yr) -- using a single
0.6%/yr underlying-income term that is approximately QQQ's real dividend
yield and fits BOTH the 2x and 3x fund, which a fitted fudge factor would
not. Run with `--validate` to re-check. **Caveat: core is QQQ, not SPMO, so
read this as a test of the REGIME MACHINERY, not of the live design's
absolute returns.**

| period | strat CAGR | QQQ CAGR | strat Sharpe | strat MaxDD |
|---|---|---|---|---|
| 2000-07..2015-10 (**100% out-of-sample**) | 4.51% | 1.79% | 0.311 | **-65.11%** |
| 2015-11..2026-08 (the fitted window) | 23.11% | 19.24% | 1.051 | -26.75% |
| Full 2000..2026 | 11.84% | 8.67% | 0.617 | **-65.11%** |

Two findings, pulling in opposite directions.

**The good one: the regime machinery survives genuine out-of-sample data.**
Every per-state weight in `state.py` was fit inside the 2015-11+ window, so
2000-2015 is data no parameter has ever seen. Over it the strategy still beat
QQQ on CAGR (4.51% vs 1.79%) and Sharpe (0.311 vs 0.196), and it cushioned
every real bear: dot-com -54.7% vs QQQ's -72.8%, GFC -28.1% vs -38.3%, 2022
-17.6% vs -28.8%. That is meaningful validation -- the design is not merely
an artifact of the window it was fit in.

**The bad one: max drawdown is -65%, not -26%** (pre-vol-targeting; ~-42%
with the overlay, ~-32% after the 2026-09-02 reweight). Every drawdown figure
elsewhere in this file comes from the 2015-11+ window and is roughly
2.5x too optimistic about the worst case. The dot-com decline alone takes
this design down -61.9% peak-to-trough. Anyone reading "-25.96% MaxDD" as
the risk of this strategy is reading a number produced by a sample with both
century-defining bear markets removed.

Two specific failure modes the recent window also hides, both WHIPSAW rather
than trend:
  - **2011: strategy -22.2% while QQQ was +4.1%** -- a 26pp underperformance
    in an UP year. The classifier churned all six states (A:20 B:5 C:2 D:9
    E:7 F:9 weeks) through the Aug-2011 crash/recovery, repeatedly
    de-risking into lows and re-levering into highs.
  - **COVID 2020: strategy -15.9% vs QQQ -7.1%** -- same mechanism, a crash
    too fast for a 50/200 classifier to help, then a recovery it was too
    slow to rejoin.
Both are the known cost of trend-following: it pays for protection against
sustained declines with losses in sharp round trips. The 2015-11+ window
contains one clean trend-bear (2022) and so shows mostly the benefit.

The state mix also differs materially, which is why the recent window
flatters the design: state F was 8.2% of the fitted window but 15.2% of the
full history, and state A 62.2% vs 52.2%. The recent era simply had more
established uptrend and less established downtrend than the long run.

### State F -> 100% cash (changed 2026-09-02)

State F's weights moved from **30% core / 70% cash to 100% cash**. This is the
direct consequence of the finding immediately above: on the full 1999-2026
history QQQ compounds **-39.4%** across F weeks, so the 30% core leg was
holding equity through the only regime the classifier explicitly labels
"established downtrend, going down."

Measured on the 2000-2026 QQQ-core stress test with volatility targeting and
the 3% drift band live (`paper-track/long_history_backtest.py`,
`paper-track/drift_band_test.py`):

| Design | CAGR | Sharpe | MaxDD | Rebalances/yr |
|---|---|---|---|---|
| LIVE (F = 30% core / 70% cash) | 11.36% | 0.665 | -42.1% | 42.5 |
| **F -> 100% cash (adopted)** | **11.61%** | **0.682** | **-38.8%** | **38.6** |
| E+F -> cash (not adopted) | 11.33% | 0.671 | -36.2% | 36.5 |
| D+E+F -> cash (not adopted) | 8.64% | 0.566 | -34.8% | 33.5 |

Better on all three axes, and it trades less.

**Why this isn't the usual cash-corner artifact.** This project has repeatedly
rejected "100% cash" search results as corner solutions — cash's near-zero
variance trivially wins a Sharpe objective regardless of foregone return, and
state E's own search hit exactly that trap. The distinguishing test is the
**exposure-matched control**: flatly de-levering the live design until its
average equity exposure matches the F-cash version gives 11.12% / 0.667 /
-41.4%, i.e. *worse* than routing that same reduction specifically into state
F. The gain comes from *when* the cash is held, not from holding less risk.

**Caveats, all of which are real:**

- The benefit is concentrated in **2000-2015** (7.37% / 0.479 vs 6.88% /
  0.451); **2015-2026 is a dead heat**. That the win lands in the era that was
  never searched is the good direction, but the recent era does not confirm it.
- It helps in **only 8 of 27 F episodes**; the old design wins the other 19.
  The aggregate gain is a positively-skewed insurance payoff — a few large
  avoided losses paying for many small foregone gains. *Expect it to feel
  wrong most of the time it fires.*
- It protects against sustained declines, not chop: dot-com improves
  **-32.1% -> -21.7%**, but the 2011 whipsaw **worsens -14.0% -> -16.0%**.

### State F episode census (2000-2026)

`paper-track/f_episodes.py` lists every F episode on daily data. **39
episodes, 993 trading days, 15.1% of history.** Duration: min 1 day, median
15 days (~3 weeks), mean 25.5, max 110.

| Duration bucket | Episodes | Days | Share of all F time |
|---|---:|---:|---:|
| <=1 week | 7 | 20 | 2.0% |
| 1-4 weeks | 17 | 202 | 20.3% |
| 1-3 months | 10 | 350 | 35.2% |
| >3 months | 5 | 421 | 42.4% |

The distribution is the whole argument for holding cash in F: **25 of 39
episodes end with QQQ flat or higher, but 42% of all F *time* sits in just
five episodes longer than three months.** The six worst run 52-110 days and
lose 15-35% each, with intra-episode drawdowns of 22-45%:

| Episode | Days | QQQ | Worst DD inside |
|---|---:|---:|---:|
| 2008-09-03 -> 2008-12-15 | 73 | -35.4% | -43.4% |
| 2002-03-13 -> 2002-08-16 | 110 | -33.4% | -42.7% |
| 2000-09-22 -> 2001-01-19 | 82 | -28.6% | -42.5% |
| 2001-02-02 -> 2001-04-18 | 52 | -26.0% | -44.7% |
| 2001-06-13 -> 2001-10-23 | 89 | -22.3% | -38.3% |
| 2022-04-11 -> 2022-07-18 | 67 | -15.1% | -21.6% |

This is the same positively-skewed payoff recorded in the F weights change
above, seen episode by episode. The live era (2015-11+) is episodes 29-39 --
eleven episodes, only three negative, worst -15.1% -- which is exactly why the
truncated window made F look excessively defensive.

**Two measurement notes, so the numbers in this file reconcile:**

- QQQ compounded across all F episodes is **-83.1% daily-sampled** here vs
  **-39.4% weekly-sampled** in the section above. The weekly figure uses the
  last trading day of each ISO week (197 weeks / 28 episodes), the cadence the
  weekly backtests run on; daily sampling resolves entries and exits the
  weekly grid blurs and does not merge episodes a few days apart. Both are
  correct for what they measure. Neither is the strategy's return -- F holds
  100% cash, so these are losses AVOIDED, not taken.
- `compute_states()` emits `'F'` as a placeholder while the 200-day SMA is
  still warming up (`if m200 is None: out.append('F')`). On data starting
  1999-09-15 that fabricates a 199-day "episode" ending 2000-06-27 in which
  QQQ rose 51% -- the longest and most positive entry, entirely artifact. The
  backtests never saw it (`long_history_backtest.START = '2000-07-01'` exists
  to skip it), but **any ad-hoc state tally on this data must drop the warm-up
  explicitly.**

### D and E substates: searched again on full history, still nothing (2026-09-02)

The user asked whether states D and E have a substate justifying a bigger cash
position, the way state F turned out to. `paper-track/de_substate_search.py`
answers no, and this is the second independent time the substate question has
come back negative.

The earlier study (`substate_research.py`, `substate_research_deltas.py`) ran
on the 2015-11+ window where D is ~370 trading days and E ~115 -- too thin to
split. The full QQQ history roughly triples both and adds the dot-com crash
and the GFC, which is precisely what flipped the F conclusion, so the retry
was justified.

**Flat cash increases first, as the baseline** (2000-2026 QQQ core, vol
targeting + 3% band, F already at 100% cash):

| Design | CAGR | Sharpe | MaxDD | avg risky |
|---|---:|---:|---:|---:|
| **Live** | **11.61%** | **0.682** | **-38.8%** | 71.5% |
| D risky x0.70 | 10.86% | 0.662 | -38.3% | 68.7% |
| D risky x0.00 | 8.86% | 0.575 | -37.4% | 62.2% |
| E risky x0.70 | 11.53% | 0.680 | -38.0% | 70.8% |
| E risky x0.00 | 11.33% | 0.671 | -36.2% | 69.2% |

D is strictly worse with more cash -- 2.75pp of CAGR for 1.4pp of drawdown.
E's whole cash axis is nearly flat. Neither resembles F, where the move was
Pareto-improving.

**Then the conditional search.** Nine point-in-time signals computable from
QQQ closes alone (drawdown from the 252d high, 200-SMA slope, 50-SMA gap,
50/200 gap, 20d and 12-1 momentum, 63d trend R^2, 30d/252d vol ratio, episode
age) x 3 split points x 2 cash depths, per state = 108 candidates, thresholds
fit on the search era and applied unchanged to the holdout.

- **6 of 108** improved Sharpe in both eras. Best gain **+0.007** Sharpe
  (state E, 252-day drawdown, worst third to cash), against **+0.017** for the
  F change.
- All six survived the exposure-matched control -- but by 0.001-0.007 Sharpe,
  well inside noise, and all six sit in state E whose cash axis the flat sweep
  had already shown to be featureless.
- **All six fail the max-statistic permutation test**, decisively: best
  p = **0.580**. The null distribution of the best-of-108 gain has median
  **+0.009** and 95th percentile **+0.022** -- i.e. *a random split of E's days
  typically beats the best real signal we found.* That is the textbook
  signature of nothing being there.

**Conclusion: no substate adopted for D or E.** The six states remain the
right granularity. Two negative results on independent data sets is enough --
do not re-run this search a third time without a genuinely new signal source
(the nine tested here exhaust what QQQ closes can say), and note that F's
success came from a *sample-window* fix, not from finer conditioning.

**The lever that does raise cash in D and E is the vol target itself**, which
needs no new signal (full period, band 3%):

| Vol target | CAGR | Sharpe | MaxDD | avg risky |
|---:|---:|---:|---:|---:|
| 22% | 11.62% | 0.665 | -40.6% | 73.0% |
| **20% (live)** | **11.61%** | **0.682** | **-38.8%** | 71.5% |
| 18% | 11.40% | 0.694 | -35.9% | 69.5% |
| 16% | 10.90% | 0.698 | -32.2% | 66.5% |
| 14% | 10.18% | 0.702 | -28.5% | 62.3% |
| 12% | 9.22% | 0.703 | -24.6% | 56.4% |

Sharpe sits on a flat plateau from 18% down to 12% while CAGR falls steadily:
a clean risk dial, not an edge. 20% is at the CAGR peak and is kept, since
this account's stated objective is to outperform SPY and QQQ. Lowering it is
the honest way to buy drawdown protection if that objective ever changes --
a deliberate return-for-risk trade, not a free improvement.

### Improvement search on full history (2026-09-02) — B edge APPLIED 09-02, rest rejected

Prompted by the by-year tables: the strategy's losses to QQQ cluster in sharp
recovery years and one whipsaw year, and every per-state weight was fit on the
2015+ window that had just proved misleading for F. `paper-track/
improvement_search.py` (round 1: per-state re-sweeps, hysteresis, micro
overlay on/off, five vol-measure variants, vol-target exemptions) and
`improvement_search_r2.py` (round 2: fine sweeps, episode census, beta-matched
control, combinations) test each change against the current design on
2000-2026, requiring improvement in BOTH eras, then re-check survivors on the
real SPMO-era instruments.

**One change is recommended: state B, 25% core / 75% TQQQ -> 75% core / 25%
TQQQ.** Everything else tested is either a risk dial or fails a check.

| Design (26y proxy) | CAGR | Sharpe | MaxDD | Sharpe 2015+ | Sharpe 2000-15 |
|---|---:|---:|---:|---:|---:|
| Live (B=25/75) | 11.61% | 0.682 | -38.8% | 0.959 | 0.479 |
| B=50/50 | 11.97% | 0.724 | -33.3% | 0.977 | 0.535 |
| **B=75/25** | **12.30%** | **0.765** | **-29.8%** | **0.989** | **0.593** |
| B=100/0 | 12.58% | 0.799 | -26.4% | 0.995 | 0.646 |

Monotonic: less leverage in B is better at every step, in both eras, on all
three metrics. Beta-matched control (live design flatly de-levered to the same
average beta 0.887): Sharpe 0.686 vs candidate 0.765 — **PASS**, decisively.

*Why.* B ("reclaim": price above both SMAs while the 50 is still below the
200) is structurally a state that ends either by FAILING (price drops back:
14 of 27 episodes exit to C or F) or by GRADUATING to A (13 of 27), and the
gains from graduation accrue in A, not B. Inside B itself QQQ finished
negative in 17 of 27 episodes (median 13 days). Leverage in a state that
mostly ends in failure is a bad bet; 2008 alone cost 12.8pp vs QQQ via three
bear-market rallies classified as B. The live 25/75 came from four episodes on
2015-11+, all of which happened to be real reclaims (QQQ +19.9% compounded
over that window's 28 B-weeks). Same failure mode as F: the recent window
didn't contain the case the state exists to handle.

*The cost, stated plainly.* On the real SPMO-era instruments B=75/25 gives
18.28% / 1.138 / -19.3% vs live 20.02% / 1.116 / -19.3%: **-1.74pp CAGR,
+0.022 Sharpe.** In that window it slips just below QQQ's 18.39% CAGR. Over 26
years it is +0.69pp CAGR and -9pp MaxDD. This is a bet that B episodes keep
behaving as they did in 27 episodes rather than as they did in the last 6.
B=60/40 (real: 18.83% / 1.142 — the live-era Sharpe peak; proxy: 12.11% /
0.741 / -31.9%, both-era Pareto) is the hedge if the live-era return matters
more.

**Tested and NOT recommended:**

- **C=80/20 TQQQ.** Proxy full-period Pareto (+0.6pp CAGR) but 2015+ Sharpe
  worse, and on real instruments it costs **4.9pp in 2022** (C is bear-market
  bounces; 14 of 2022's weeks were C). It also contradicts the B mechanism —
  both are counter-trend states with 50 < 200, and the evidence says no
  leverage there. C exits to F 19 of 43 times.
- **max(10d,30d) realised vol** (faster de-lever). Proxy +0.016 Sharpe /
  -1.8pp MaxDD in both eras, but real instruments -0.73pp CAGR and Sharpe
  1.116 -> 1.105. Mixed; not enough to justify a change.
- **Micro overlay OFF.** +1.85pp CAGR on the proxy, better 2000-15, worse
  2015+; real instruments 22.66% / 1.095 / -23.8% vs 20.02% / 1.116 / -19.3%.
  Splitting it: the A-half (88/12 instead of 80/20 when the fast classifier
  agrees) is simply a de-lever of state A — the A sweep shows Sharpe flat at
  0.693-0.699 from 10% to 40% TQQQ while CAGR and MaxDD climb together. **A
  risk dial, not an edge**, same family as the vol target. Left on.
- **Hysteresis.** 1% is the best of 0.5/1/2/3/5%; 2-3% are much worse (2011
  is not fixable this way). **Re-run 2026-09-14 on the FULL live design
  (overlays, plain 30d, 5% band), including NO band:** macro/fast buffer
  0%/0% 20.88 / 0.871 / −37.2 (S 1.159 H 0.651, 58 reb/yr, 22.5 state
  changes/yr); 0%/1% 21.68 / 0.897 / −33.8 (H 0.697); 0.5%/1% 21.32 / 0.886
  (H 0.712); **1%/1% (live) 22.18 / 0.913 / −33.6 (S 1.103 H 0.768, 47
  reb/yr, 11.7 state changes/yr)**; 2%/1% 20.92 / 0.869 / −36.1 (H 0.702);
  1%/0% 21.45 / 0.888 / −35.9 (H 0.726). No band doubles the state changes,
  lifts search-era Sharpe by +0.06 and costs the holdout −0.12: the classic
  overfit shape. 1% stands; a wider band is worse in both directions.
- **Downside semi-vol, EWMA vol, mean(10d,30d), min(30d,60d):** all worse.
- **Exempting B or C from vol targeting:** MaxDD -52% to -54%. Very bad.
- **A: more TQQQ** raises CAGR (14.3% at 70/30) with flat Sharpe and worse
  MaxDD — a dial. **D, E:** nothing (see the substate section above).

### The return frontier (2026-09-02) — how to raise CAGR, and what it costs

**APPLIED 2026-09-02 (user decision): the bolded row — B=75/25, A=70/30,
D=85% QLD / 15% cash, micro overlay off.** Confirmed from `state.py` itself
after the edit: real instruments 23.35% / 1.063 / −26.7%
(`voltarget_live_backtest.py`); 26-year proxy **15.69% / 0.752 / −32.4%** at
the 3% band, 41 rebalances/yr (`drift_band_test.py`). Every "−42%" worst-case
figure elsewhere in this file describes the design before this change; the
current worst case on the proxy is about **−32%**, and the live-era stress
events are larger than before (COVID −27% vs −19%). To reduce drawdown
later, walk the path in reverse: A first, then D, then re-enable micro.

The user asked how to bring the return up. The improvement search found one
edge (B) and otherwise only DIALS — leverage in the trend states A and D, and
the micro overlay (an A de-lever). `paper-track/return_frontier.py` draws the
dial, starting from B=75/25. Vol target is NOT on it: 20% is already the CAGR
peak (22% -> 11.62%, 25% -> 11.45%), so raising it buys drawdown for nothing.

| Design | Proxy CAGR | Sharpe | MaxDD | Real CAGR | Sharpe | MaxDD |
|---|---:|---:|---:|---:|---:|---:|
| LIVE (B=25/75, micro on) | 11.61% | 0.682 | -38.8% | 20.02% | 1.116 | -19.3% |
| B=75/25, micro on | 12.30% | 0.765 | -29.8% | 18.28% | 1.138 | -19.3% |
| B=75/25, micro off | 14.16% | 0.763 | -30.2% | 20.88% | 1.094 | -23.8% |
| + A=70/30 | 15.04% | 0.755 | -32.1% | 22.15% | 1.062 | -25.7% |
| + D=85% QLD | 14.81% | 0.756 | -30.6% | 21.98% | 1.085 | -24.8% |
| **+ A=70/30, D=85% QLD (APPLIED)** | **15.69%** | **0.752** | **-32.4%** | **23.25%** | **1.061** | **-26.7%** |
| + A=60/40, D=100% QLD | 17.19% | 0.744 | -34.7% | 25.50% | 1.030 | -29.6% |
| + A=50/50, D=100% QLD | 17.98% | 0.739 | -36.4% | 26.60% | 1.004 | -31.4% |

Real-era stress events per point (COVID 2020-02..04 / 2022 / Apr 2025 max
drawdown): live -19.3 / -6.6 / -11.4; micro off -23.8 / -10.0 / -15.3;
A=70/30+D=85% -26.7 / -11.8 / -18.1; A=60/40+D=100% -29.6 / -13.7 / -20.8;
QQQ -27.3 / -31.4 / -21.5.

Reading it:

- **Sharpe declines slowly and without a knee** (proxy 0.765 -> 0.739 across
  the whole span). No point on the frontier is "wrong"; it is a preference.
- **On 26 years, every point up to A=60/40 + D=100% still has a SMALLER max
  drawdown than today's live design** (-34.7% vs -38.8%), because the B fix
  buys ~9pp of drawdown that leverage then spends back. On the real 2015+
  era the B fix bought nothing (MaxDD unchanged at -19.3%), so there every
  step up costs drawdown directly — COVID goes -19% -> -30% at the top.
- **D leverage is nearly free in the live era** (D=85% QLD: real Sharpe
  1.062 -> 1.061 on top of A=70/30) while **A leverage and micro-off are what
  cost Sharpe** there. Order of preference if climbing: micro off, then D,
  then A.
- Proxy leverage in 2000-02 runs through SYNTHETIC TQQQ/QLD; real funds did
  not exist. The regime behaviour is the finding, not the decimals.

### Downturn review: states D/E/F (2026-09-06) — NEGATIVE, no change

Prompted by the Jan-2024..Sep-2026 monthly table (down-capture vs QQQ 1.44x,
worst relative months all D/E/F months). `paper-track/downturn_review.py`
and `downturn_review_r2.py`; outputs in the session scratchpad.

**Attribution first.** Decomposing strategy-minus-QQQ by the state in force
on the signal day (26y proxy, live design): A +62.5pp, B +6.8pp, C -1.0pp,
**D +29.9pp**, **E -18.6pp**, **F +98.3pp**. D is a net *positive*
contributor over 26 years (33.6%/yr vs QQQ 23.2%/yr on D days) and F is the
largest single source of edge. E is the only downturn state that loses, and
it loses almost entirely in the search era (-16.6pp of the -18.6pp): E days
there are V-bottom rebound days (Dec 2018, Mar 2020, Mar 2025) where QQQ
compounded +43.7%/yr while E held 39% exposure. On the holdout, E is a wash
(-2.0pp). On the real-instrument 2024-2026 daily window: A +20.0pp,
D +1.4pp, E +1.4pp, **F -5.0pp** (the 12-day April 2025 F whipsaw),
C -2.7pp. So the 1.44x down-capture in the monthly table is **not** a
D/E/F problem: it is 1.3-1.4x leverage in A/B on down days, which is the
price of the 2026-09-02 return-frontier step.

**Seven new tests, one survivor, and that survivor was rejected on
robustness:**

- P2 D composition beyond the T1 grid (core/QLD blends, XLU inside D,
  TQQQ-half). Four rows improve Sharpe in both eras and pass both controls,
  best `D=(0,0,0.70,0.15,0.15)`: 15.49% / 0.768 / -31.8% vs live 15.69% /
  0.752 / -32.4%. That is -0.2pp CAGR for +0.016 Sharpe — a Sharpe-for-
  return trade, the wrong direction for this account's objective. Not
  applied; on file as the option if the objective ever shifts.
- P3 D substate on price proximity to the 200d SMA (the one QQQ signal the
  2026-09-02 substate search did not include). `D & gap200<2% -> cash`
  looked like a clean Pareto win (16.58% / 0.803 / -32.0%, both eras,
  both controls, max-stat permutation p=0.03). **Rejected anyway:** (i)
  cliff — at X=2.5% it collapses to 14.97/0.744/-37.3 and holdout Sharpe
  0.61 -> 0.49; (ii) the next-day return profile by gap bin is
  non-monotonic (negative below 1.5%, then +45bp and +74bp t=3.7 in the
  2-3% bins — the rule's edge is an accident of where a rebound bin sits);
  (iii) SPY as an independent series shows no such profile at all (every
  bin flat to slightly positive); (iv) the real-instrument weekly check is
  mixed (X=2% slightly worse). Consistent with the earlier 108-candidate
  negative: there is no D/E substate.
- P4 lower vol target (10%/15%) inside D, E, DE, DEF, CDE: worse on every
  metric, both eras.
- P5 synthetic inverse exposure (-1x, ER 0.95%, short proceeds at T-bill)
  in F and/or E: 0.25 short in F is a hair better full-period
  (15.86/0.756/-31.9) but worse in the search era; every larger size
  raises MaxDD. Fails both-era. (No PSQ/SQQQ data on disk; not worth
  acquiring.)
- P6 asymmetric hysteresis (fast exit / slow re-entry and the reverse, 8
  pairs): nothing beats symmetric 1%/1% on both eras.
- P7 strategy-NAV drawdown kill switch (cut risk after -10/-15/-20% from
  the 252d high, restore when recovered): all far worse (CAGR 4.6-13.5%),
  because every deep drawdown in the record was followed by a recovery
  the switch sat out.

**Verdict:** no change to D/E/F. The honest levers on downturn pain are the
ones already on the frontier table — A/B leverage and the vol target — and
those are return-for-drawdown trades the owner has already priced.

### Whole-strategy review (2026-09-06) — no change (after-tax proposal declined)

`paper-track/strategy_review.py` and `strategy_review_r2.py`. Four questions
the project had not asked before; results:

- **Portfolio-level (leverage-aware) vol target** — scale by
  `min(1, T / (beta_eff * vol_qqq))` so a 1.6x state A and a 1.0x state C
  carry the same risk. At matched CAGR it is no better than the live
  QQQ-vol target (T=0.30: 15.50% / 0.746 / -34.7% vs live 15.69% / 0.752 /
  -32.4%) and the search-era Sharpe is worse at every T. Rejected.
- **Classifier ensemble** (average the weights of 2-3 MA pairs): worse on
  every metric for every combination. Rejected.
- **Simplification / state collapses on the 26y proxy.** Every collapse
  that keeps the CORE through C and D beats the 6-state machine on the
  proxy (2-state ABCD->70/30, EF->cash: 16.54% / 0.779 / -30.2%, both eras,
  Pareto, beta-control PASS; 4-state C->A, D->A: 16.90% / 0.793). **But on
  real instruments they lose** (2-state 22.13% vs live 23.25%, worst years
  2016 -8.9pp and 2022 -6.7pp — the two momentum-crash years). The proxy's
  core is QQQ; the live core is SPMO, and rotating OUT of a momentum core
  in a pullback (state D) is worth about +0.7pp/yr pre-tax that the proxy
  cannot see. **Standing lesson: any test that changes which states hold
  the core leg must be confirmed on real SPMO rows — the proxy is blind to
  the SPMO/QQQ difference.** Each piece separately on real SPMO-era rows:
  E->cash only 22.32% / 1.029 (-0.9pp; loses 2016/2026, E is the V-bottom
  state); C->A + D->A 22.86% / 1.062 (-0.4pp; 2022 -17.4% vs -11.3%);
  C->A alone 23.56% / 1.063 (+0.3pp, but 2022 -18.1% -- leverage in a
  bear-market rally, same reason C leverage was rejected 09-02); the
  2-state 22.13% / 1.034 (-1.1pp). The six states earn their keep on the
  instruments actually held. Do not re-run.
- **After-tax (the one that matters if the account is taxable).** Lot-level
  FIFO/HIFO simulation, annual settlement, top bracket (ST 40.8% / LT
  23.8%), on real weekly SPMO-era rows 2015-11..2026-08:

  | design | pre-tax | after annual tax | full liquidations/yr |
  |---|---|---|---|
  | QQQ buy-and-hold (liquidated at LT) | 18.39% | 15.98% | — |
  | SPMO buy-and-hold (liquidated at LT) | 17.39% | 15.05% | — |
  | **LIVE** (D = 85% QLD) | 23.25% | **15.10%** | 6.8 |
  | D = 70/30 core/TQQQ | 22.55% | 18.43% | 2.1 |
  | **D = 60/40 core/TQQQ** | **23.28%** | **18.70%** | 2.1 |

  The live design gives back 8pp/yr to tax and, after tax, roughly TIES
  buy-and-hold QQQ in a top-bracket taxable account. The cause is
  structural: state D (about four episodes a year) sells 100% of the core
  into QLD and buys it back weeks later, so core lots never reach one year
  and every gain is realised short-term. Keeping the core through D and
  expressing D's leverage with TQQQ instead — `D = (0.60, 0.40, 0, 0, 0)`,
  1.8x vs the live 1.7x — matches live pre-tax on real instruments
  (23.28% vs 23.25%), is a both-era Sharpe improvement on the 26y proxy
  (16.39% / 0.768 / -32.5% vs 15.69% / 0.752 / -32.4%, beta-control PASS),
  cuts full liquidations from 6.8 to 2.1 a year, and is worth about
  **+3.6pp/yr after tax**. At a 24% bracket the after-tax gap is about
  +2.5pp/yr. HIFO vs FIFO lot selection, a wider drift band and turning
  the vol target off each move after-tax return by <1.5pp and are not
  worth their costs. Caveats: wash-sale disallowance is ignored (it makes
  live look BETTER than it is), dividend tax is ignored, and the bracket
  is assumed. If the account is tax-advantaged none of this applies and
  the live D row stays.

  **Proposed `D = (0.60, 0.40, 0.00, 0.00, 0.00)` on after-tax grounds — DECLINED
  by the owner 2026-09-06 (gains are offset by a separate tax-loss-harvesting
  account, so after-tax is not the objective). On pre-tax merits alone it is a
  tie on real instruments and was not applied. D later moved to 100% QLD
  ("Return frontier, step 2").**

### Return frontier, step 2 (2026-09-06) — APPLIED

Owner decision after the whole-strategy review ("what if I want more"). The
frontier ladder (ad-hoc run, figures reproduced by `improvement_search.py`'s
harness and `return_frontier.py`'s real-instrument rows):

| rung | 26y CAGR | Sharpe | MaxDD | 2022 | real CAGR | real Sharpe | real MaxDD |
|---|---|---|---|---|---|---|---|
| 2026-09-02 design (A70/30, D85% QLD) | 15.69% | 0.752 | -32.4% | -21.0% | 23.25% | 1.061 | -26.7% |
| A60/40 | 16.55% | 0.747 | -34.2% | -21.6% | 24.44% | 1.031 | -28.6% |
| A60/40 + D100% QLD | 17.19% | 0.744 | -34.7% | -22.9% | 25.50% | 1.030 | -29.6% |
| **A50/50 + D100% QLD (APPLIED)** | **17.98%** | **0.740** | **-36.5%** | **-23.5%** | **26.60%** | **1.004** | **-31.4%** |
| A50/50 + VT 25% | 17.57% | 0.721 | -37.8% | -26.5% | 26.63% | 0.992 | -32.3% |
| A40/60 + VT 25% | 18.34% | 0.716 | -39.5% | -27.2% | 27.60% | 0.964 | -34.1% |
| A50/50, vol target OFF | 16.84% | 0.674 | -54.6% | -27.4% | 27.47% | 0.989 | -38.3% |

What was learned mapping it: **A leverage is the cheap rung** (~+0.85pp CAGR
per 10pp of TQQQ for ~-1.8pp MaxDD, Sharpe nearly flat); **D leverage is
nearly free**; **raising the vol target is the expensive rung** (+0.2pp CAGR
for a 2022-type year going from -22% to -26%); **B leverage has negative
expected return on the 26y record** (QQQ negative in 17/27 B episodes, 4
exits straight to F) and only looks good on the 2015+ window where every
bounce succeeded — B stays 75/25; **vol target off is a trap** (less return
than A50/50 with it on, -55% MaxDD, 6 years underwater). Beyond A50/50 the
real-window Sharpe drops below 1.0.

New standing figures: worst case about **-36%** (proxy), COVID-shaped event
about **-34%**, 2022-type year about **-24%**, 2025 tariff-shaped event about
**-25%**. Search/holdout Sharpe 0.922 / 0.594 (was 0.941 / 0.603). This is a
return-for-drawdown trade the owner priced, not an edge. Effective exposure
in A is now 2.0x; a -5% QQQ day is about a -10% strategy day. Real-instrument
2020 under this design: +43.8% vs QQQ +47.6% (Feb-Mar -21%, April lag -10pp);
2024: +48.1% vs +24.8%; 2026 YTD to Aug: +24.8% vs +17.4%.

### Pair study: macro × fast state pairs (2026-09-06) — NEGATIVE, no change

`paper-track/pair_study.py`, `pair_study_r2.py`, `pair_mix_search.py`.
Every day is one of 36 (macro 50/200, fast 20/100) pairs. Census, then
one-change tests (hold a different row on a pair's days), pair-specific
weight mixes, and cash-in-pair, on both fast windows (20/100 and 20/60):

- The three cells the overlay acts on (CA, CB, FC) are the cleanest positive
  reads. EC (45 d) is the only small cell consistent in both halves (−44
  bp/day) and already holds the defensive row. Cells under ~100 days have
  halves that disagree in sign — anecdotes, not signals.
- **DD → E/F/C** and **EF → C/D/A** pass the both-era filter on the proxy
  (DD→E: 21.24% / 0.856, controls pass, max-stat p = 0.03) but **fail on
  real instruments** (DD→E 23.85% / 0.940 vs live 27.99% / 1.030, with
  ±15–20pp year swings; EF→C flat-to-worse). DD's "zero return" has no
  internal structure (returns by depth below the 50d are +5/+3/+7 bp in the
  middle bins).
- 20/60 pairs: best gain +0.047 Sharpe, permutation p = 0.20. Nothing.
- Pair-specific mixes (38 vectors × 9 big cells, chosen on search-era
  Sharpe): proxy 24.4% / 0.933 both eras, **real 22.47% / 0.873** — the
  clearest overfit signature in the project.
- Fitting on the SPMO era alone, split-half both ways: each half picks a
  different set of pairs, looks superb on its own years (Sharpe 1.3) and
  loses 10–15pp/yr on the other half.
- Cash in any further pair: no single pair improves real instruments;
  combinations cost 0.6–5.4pp/yr real.

**Standing lesson:** a pair cell is a signal only above ~200 days AND only if
it survives on real instruments; the proxy alone has enough freedom to fit
any cell.

### Gap-to-200d rules in the other states (2026-09-06) — NEGATIVE, no change

`paper-track/gap_rules_other_states.py`. Asked after the A extension trim:
does distance from the 200d help anywhere else? Three families on the 26y
proxy (baseline = live incl. the A trim, 20.75% / 0.844 / −33.3%):

- **Trim when far above** (D at +5/+10%): no both-era gain. D's median gap
  is only +4.8%; the deep-extension days that make the A trim work do not
  exist in D.
- **Cut to cash when far below** (B/C/E/F): F is already cash. `C & gap <
  −10% → cash` passes both eras on the proxy (21.11% / 0.859) but is worse
  on real instruments (29.12% / 1.139 / −27.9% vs 29.49% / 1.149 / −26.4%).
- **Add when far below** (oversold bounce, hold the next-more-aggressive
  row): `E & gap < −5% → D row` (100% QLD) is the best-looking proxy result
  of the day — 24.50% / 0.940 / −31.0%, both eras, Pareto, positive in 12 of
  13 affected years — **but rests on 105 proxy days / 12 real weeks, and on
  real instruments it is flat on Sharpe with MaxDD −26.4% → −32.8%** (2022
  −17 → −22, 2025 +20 → +8). Buying a breakdown at 2x fails the
  real-instrument hurdle on drawdown. Rejected; the one gap rule worth
  revisiting when the real window contains more E episodes.

**Standing conclusion:** the 200d gap is informative in A (overheating) and
nowhere else that survives on real instruments.

### Post-change re-checks (2026-09-06) — all confirmed

Under the 2.0x design, re-swept: vol target 15–25% × 10/30/60-day lookback
(20% / 30d still the point — 17.5% is +0.001 Sharpe for −0.8pp proxy /
−1.3pp real; 10-day lookbacks push MaxDD to −40..−48%); drift band 2–8%
(flat, 19.8% / 0.78 / −34.7% throughout; only trades/yr change: 53 / 42 /
31 / 24 — 5% is a free option if fewer trades are wanted); A row at 2.0x
with less TQQQ (25/25/50 or 100% QLD: identical proxy, −0.2 to −0.5pp real —
SPMO's momentum is worth more than the decay saved).

### Leverage under the trim; trim step sweep (2026-09-06) — leverage NO EDGE; step ⅓ + A 40/60 APPLIED (owner decision)

Question: does the graded extension trim make more A/B leverage
sensible? Scripts: `paper-track/leverage_under_trim.py` (ladders) and
`leverage_under_trim_r2.py` (schedule variants, permutation, real daily).
Everything below runs the FULL live design (fast 20/100 + graded trim +
VT 20%).

A ladder (core/TQQQ), proxy 26y CAGR / Sharpe / MaxDD, search S, holdout H,
real weekly:

| A row | proxy | S / H | real weekly |
|---|---|---|---|
| 50/50 (live) | 21.7 / 0.890 / −33.3 | 1.075 / 0.748 | 30.7 / 1.211 / −25.3 |
| 40/60 | 23.1 / 0.894 / −35.2 | 1.084 / 0.748 | 32.5 / 1.193 / −27.4 |
| 30/70 | 24.4 / 0.895 / −37.2 | 1.090 / 0.746 | 34.2 / 1.173 / −29.5 |
| 0/100 | 28.1 / 0.894 / −42.5 | 1.095 / 0.740 | 39.0 / 1.115 / −37.6 |

Sharpe is flat on the proxy, flat-to-down on the holdout, and DOWN on
real instruments at every step; MaxDD grows ~2pp per 10pp of TQQQ. The
beta-matched control Sharpe equals the live Sharpe at every rung, i.e.
leverage remains a pure risk dial — the trim does not turn it into an
edge. B ladder (60/40, 50/50) is negative on the proxy and holdout and
only +0.5–0.8pp real. VT 22/25/30% with the trim on: proxy Sharpe
0.879/0.867/0.843, holdout 0.732/0.717/0.687 — still expensive. Verdict:
same as the 09-06 frontier note — more leverage is a preference, not an
improvement; the trim does not change that.

What the sweep DID find: the trim STEP (0.25, chosen without a sweep) is
too shallow. Multiplier at 0/1/2/3 votes, A 50/50:

| schedule | proxy | S / H | expo-ctl | real weekly | real daily (band) |
|---|---|---|---|---|---|
| 1/.75/.5/.25 (live) | 21.7 / 0.890 / −33.3 | 1.075 / 0.748 | 0.744 | 30.7 / 1.211 / −25.3 | 29.3 / 1.122 / −32.6 |
| 1/.67/.33/0 (step ⅓) | 22.2 / 0.912 / −33.3 | 1.100 / 0.769 | 0.747 | 31.4 / 1.248 / −25.0 | 29.6 / 1.146 / −32.6 |
| 1/.5/.25/0 | 22.3 / 0.922 / −33.3 | 1.105 / 0.782 | 0.748 | 31.3 / 1.254 / −24.4 | 29.6 / 1.153 / −32.6 |
| 1/.5/0/0 | 22.5 / 0.931 / −33.3 | 1.118 / 0.788 | 0.750 | 31.8 / 1.274 / −24.4 | — |
| 1/0/0/0 | 22.4 / 0.937 / −33.3 | 1.108 / 0.805 | 0.752 | 30.7 / 1.249 / −24.4 | — |

Response is monotone in trim depth (a surface, not a spike), improves
both eras, beats the exposure-matched control, and the max-statistic
permutation over the 8 schedules (vote labels shuffled among effective-A
days, counts kept, 200 shuffles) gives p = 0.00. Real daily with band
mechanics: +0.02–0.03 Sharpe, CAGR +0.3pp, trades/yr unchanged. Cost is
behavioural: at 3 votes the A row goes to 100% cash (9.2% of A days on
the proxy; 17.7% at ≥2 votes for the 1/.5/0/0 form). Per-year real
daily: 2020 gives back 5–8pp (+39 → +31..34), 2021/2024/2025/2026 gain
2–4pp each. NOT applied — owner's call; the minimal change is
`EXTENSION_STEP = 1/3`. If more return is wanted, spending the Sharpe on
A 40/60 under step ⅓ gives proxy 23.6 / 0.918 / −35.2 (H 0.771), real
daily 31.9 / 1.154 / −33.2 — i.e. higher CAGR than live at a better
Sharpe than live, for ~2pp more proxy MaxDD.

Follow-up (same day, `leverage_under_trim_r3.py`): 4 and 5 windows. Adding
a 50d (>6% or >8%) or 250d (>15% or >17%) window at step 0.2
(1/.8/.6/.4/.2) lands on the live figures (proxy Sharpe 0.884–0.890,
real 1.17–1.25) — the multiplier never reaches zero, so it is the live
trim with the same depth spread thinner. The same window sets at step
0.25 or ⅓ (bottom at 0) recover the gain (proxy 0.904–0.919, H
0.75–0.80, real 1.20–1.31). Depth, not window count, is what matters;
4w +50d>6% step ⅓ has the best holdout (0.801) and real MaxDD (−22.8%)
but a weaker search-era Sharpe (1.069 vs 1.100 for 3w step ⅓), so the
3-window step-⅓ form remains the cleaner candidate.

**Applied (same day, owner: "apply step 1/3 and 40/60").** `EXTENSION_STEP
= 1/3`, `TARGET_WEIGHTS['A'] = (0.40, 0.60, 0, 0, 0)`. Standing figures
move to proxy 23.60% / 0.918 / −35.2% (search 1.112, holdout 0.771,
holdout CAGR 18.1%, worst holdout year −19.1%), real weekly 33.34% /
1.233 / −27.0%, real daily 31.86% / 1.154 / −33.2%. Proxy by year: 2000
−18.9, 2008 −13.2, 2011 −19.1, 2020 +37.5, 2022 −28.0; COVID drawdown
−25.2%, 2022 drawdown −30.6%. Real daily by year: 2020 +40.3, 2022 −20.3,
2023 +73.4, 2024 +64.5, 2025 +28.9, 2026 YTD +35.9. Worst-case figure to
carry: **about −35%**.

**Floor on the bottom rung (same day, `leverage_under_trim_r4.py`) —
NEGATIVE.** Owner asked for 1/.67/.33/.15 after seeing Jul–Aug 2020 sit at
0% under step ⅓. A 40/60 throughout: proxy 23.60 / 0.918 / −35.2 (S 1.112,
H 0.771) → 23.42 / 0.912 / −35.2 (S 1.104, H 0.766); real weekly 33.34 /
1.233 → 33.03 / 1.222; real daily 31.86 / 1.154 → 31.70 / 1.147. Floors of
.10 and .25 sit on the same line. 2020 real daily: +40.3% → +41.0% (Jul
+2.4, Aug +3.3 instead of 0/0) with max drawdown −25.2% → −26.8%. The
floor pays in melt-ups (2009 +1.6, 2023 +2.1 proxy) and gives it back at
tops (2003 −2.1, 2007 −1.3, 2024 −1.9, 2026 −1.8). Not applied.

### Outside report review; faster volatility estimator (2026-09-07) — CANDIDATE, not applied

The owner shared an outside research report (data cutoff 31 Aug 2026)
benchmarked against a PINNED OLD COMMIT of this repo (3b7f5a08), i.e. before
the 6 Sep design. Its "original six-state" line is 24.70% / 0.975 / −27.7%
on 2016+; our current design is 33.3% / 1.23 / −27.0% real weekly, so its
baseline is not what we run and its head-to-head numbers cannot be read
across. Three of its conclusions were checked against our own record:

- **Its headline recommendation is a full TQQQ/cash sleeve** (200 DMA
  regime, no SPMO), 38.45%/yr since 2016. This is the raincheckfund-shaped
  strategy already reviewed and rejected on 2026-09-06. Its OWN 2000–2015
  stress table agrees with that rejection: 8.34% CAGR / −61.4% MaxDD /
  −24.0% worst rolling 3y for the TQQQ/cash family, against 9.52% /
  −35.7% / −12.1% for our six-state design. Its own bootstrap puts the
  return advantage at −2.03 to +2.67pp, spanning zero. No change.
- **Its negative finding on "extension trimming" does not test our rule.**
  It caps exposure at 2x above 110%/115% of the 50 DMA on the TQQQ/cash
  sleeve; ours is a graded three-window vote (100/150/200d) on the A row of
  the six-state design, validated both-era with p=0.00. Its 115% variant
  never bound in-sample. Not evidence against ours.
- **Its "D uses A allocation" suggestion** is against the old D row. Our D
  became 100% QLD on 2026-09-06 on the frontier analysis. Not revisited.

**The one genuinely new idea is the volatility ESTIMATOR: use
max(vol10, vol30) instead of vol30.** We have swept the vol TARGET and the
LOOKBACK but never a two-window max. Tested on the live design
(`vol_estimator_family.py`, `vol_estimator_daily.py`):

| estimator | 26y proxy | search / holdout | expo-ctl | real weekly | real daily (band) |
|---|---|---|---|---|---|
| **vol30 (live)** | 23.60 / 0.918 / −35.2 | 1.112 / 0.771 | 0.741 | 33.34 / 1.233 / −27.0 | 31.86 / 1.154 / −33.2 |
| max(10,30) | 23.55 / 0.942 / −34.7 | 1.158 / 0.781 | 0.744 | 32.49 / 1.240 / −27.4 | 31.94 / 1.206 / −30.1 |
| max(5,30) | 23.32 / 0.945 / −34.0 | 1.163 / 0.783 | 0.744 | 31.65 / 1.240 / −27.9 | — |
| vol10 alone | 23.71 / 0.922 / −37.7 | 1.160 / 0.745 | 0.741 | 33.29 / 1.224 / −29.2 | — |
| max(10,60) | 23.00 / 0.932 / −35.8 | 1.099 / 0.807 | 0.744 | 29.85 / 1.162 / −27.5 | — |

It is a surface, not a spike: every max(fast, slow) pair beats its own
single-window counterpart on Sharpe, and the good region is max(5–15, 30).
Exposure- and beta-matched controls pass (0.744 and 0.920 vs 0.942). Real
daily with the band is the strongest result — Sharpe 1.154 → 1.206, MaxDD
−33.2% → −30.1%, CAGR flat — and it survives 10bp and 20bp costs
(0.951 → 0.991 at 20bp). Turnover is essentially unchanged (17.1 → 17.2x
of portfolio value per year) even though rebalances rise 55 → 69/yr: more
frequent, smaller trims.

**Why it is NOT applied.** It fails our standing bar, which requires
improvement on the proxy AND on real instruments on every metric: real
WEEKLY CAGR drops 33.34% → 32.49% and MaxDD widens −27.0% → −27.4%. The
weekly harness only re-decides weekly, so a 10-day reading is largely
stale in it, which is a principled reason to weight the daily test higher
— but that is an argument, not evidence, and the two real harnesses
disagree. Proxy per-year diffs are two-sided (2020 +5.8, 2018 +4.0, 2010
+3.7 against 2003 −4.2, 2026 −3.3, 2023 −2.5). Owner's call.

### Outside review round 2 (2026-09-07) — three real defects FIXED, one correction to the record

A second outside critique. Four of its six points were verified true against
the code; all are now fixed or measured.

**(a) FIXED — the live spec contradicted the code.** Part I's DETAILED
weight table still read A = 50/50 and the overlay chain still read 0.25 per
vote, two days after the code moved to 40/60 and ⅓. My 09-06 edit had caught
the at-a-glance table and missed these. Both weight tables and the overlay
chain are now GENERATED from `state.py` by `paper-track/gen_live_tables.py`,
and `consistency_check.py::check_strategy_md_matches_code()` fails the build
if this file disagrees with the code. (The same pass corrected state E's
effective exposure from 0.5x to 0.25x — 50% XLU at the documented 0.5x
weighting is 0.25x, and the table had been wrong since it was written.)

**(b) FIXED — the live weight function permitted silent fallback.**
`target_weights_with_voltarget()` accepts `fast_state=None`/`gaps=None` so
pre-overlay backtests still run; a live caller that omitted either silently
traded the PRE-OVERLAY design. New `live_target_weights(state, micro_agrees,
vol, fast_state, gaps)` takes both as REQUIRED positional arguments and
raises `MissingOverlayInputs`; both trigger prompts now call it.

**(c) FIXED — the exposure/beta-matched controls could not match upward, and
one of them measures the wrong thing.** Both helpers bisected on [0, 1], so
they could only scale the baseline DOWN. A candidate with HIGHER beta —
every rung of a leverage ladder — saturated at k = 1.0 and the "control"
was the UNSCALED baseline, reported as PASS. Both now expand the bracket and
return `beta_achieved`/`exp_achieved` and a `matched` flag; `controls()`
reports UNMATCHED instead of PASS. Separately, `exposure_control()` measures
DEPLOYED CAPITAL (the sum of the four risky weights), not leverage: A 50/50
and A 40/60 both deploy 100% and score identically, so that control is
uninformative for any change that shifts weight between a 1x and a 3x
instrument. Both limitations are now documented in the docstrings.

**CORRECTION to the 09-06 leverage note.** It said the beta-matched control
Sharpe "equals live at every rung, so leverage is a pure risk dial". That
equality was the saturation artifact, not a result. Corrected (baseline =
live A 40/60, beta 1.363):

| A row | candidate beta | matched control k | control Sharpe | candidate Sharpe |
|---|---|---|---|---|
| 50/50 | 1.270 | 0.932 | 0.924 | 0.912 |
| 40/60 (live) | 1.363 | 1.000 | 0.918 | 0.918 |
| 30/70 | 1.456 | 1.068 | 0.914 | 0.922 |
| 0/100 | 1.735 | 1.273 | 0.903 | 0.894 |

The control DOES move, and the comparison is mixed (the scaled baseline wins
at 50/50, the candidate wins slightly at 30/70), all within ±0.01 Sharpe.
The CONCLUSION — extra leverage buys no Sharpe — still stands, and rests on
the direct figures (proxy Sharpe flat, real Sharpe falling as leverage
rises), not on the control. The stated evidence was wrong; the decision was
not.

**(d) MEASURED — extension-threshold churn is real and large; hysteresis
FAILS the both-era bar.** The vote count changes 18.0x/yr, and **44% of
those changes reverse to the prior count within 3 sessions** (49% within 5,
51% within 10); 12.1% of effective-A days sit within 0.5pp of a threshold.
Per-window hysteresis (a window turns on above t+band, off below t−band):

| band | real daily CAGR / Sharpe / MaxDD | reb/yr | vote changes/yr | proxy Sharpe | holdout |
|---|---|---|---|---|---|
| 0 (live) | 31.86 / 1.154 / −33.2 | 55 | 18.0 | 0.918 | 0.771 |
| 1.0pp | 32.57 / 1.167 / −33.2 | 47 | 8.2 | 0.903 | 0.733 |
| 2.0pp | 28.95 / 1.072 / −33.2 | 44 | 4.1 | 0.847 | 0.709 |

A 1pp band more than halves the churn and improves the SPMO era, but costs
proxy Sharpe (0.918 → 0.903) and holdout Sharpe (0.771 → 0.733). Not
applied. Caveat: the proxy run carries hysteresis state across `evaluate()`'s
internal passes, which contaminates the first rows of a pass; the holdout gap
is far larger than that effect but the figure is indicative, not exact.
The reviewer's related point stands and is now recorded: the 100/150/200-day
gaps are ~0.9 correlated, so three votes are ONE signal read three ways, not
three independent confirmations — as the original note said, but the
"p = 0.00" phrasing oversold it. That p is "0 of 200 shuffles", i.e. p < 0.005,
and day-level shuffling breaks episode persistence, so it overstates
significance for a persistent signal. Block-bootstrap versions are the right
test and have not been run.

**(e) NOT FIXED, documented — execution alignment.** The trigger fires at
15:55 ET and uses that snapshot as a proxy for the session close, then trades
immediately; the backtest decides on d0's close and earns d0→d1. So live is
the backtest convention approximated five minutes early, NOT a day of
misalignment. Measured: one extra full session of lag costs 1.4pp CAGR
(31.9% → 30.5%) and 0.04 Sharpe, and costs the max(10,30) candidate more
(31.9% → 29.8%), so a faster estimator would raise our execution sensitivity.
Both prompts now state the convention explicitly and require readings to be
reported as a "15:55 snapshot", never as "the close".

**(f) OPEN — drawdown reconciliation.** The reviewer's longer synthetic
replay reaches −39% to −40% depending on the core proxy, against our −35.2%.
Different proxy construction (their SPMO substitute, financing model and
leveraged-ETF synthesis differ from ours) is the likely cause and has NOT
been reconciled. Until it is, treat −35% as OUR proxy's figure and roughly
−40% as a plausible alternative construction; neither is a loss ceiling.

**Answering "why not max(5–15, 30)"** (real daily, the decisive harness):
max(5,30) 31.45 / 1.208 / −32.5 at 81 rebalances/yr; **max(10,30) 31.94 /
1.206 / −30.1 at 69**; max(15,30) 31.78 / 1.185 / −30.9 at 66; max(20,30)
31.64 / 1.168 / −31.9 at 61. 10 is an interior optimum on drawdown and
CAGR, not a corner; 5 buys 12 more rebalances a year for a worse drawdown.
Still unapplied.

### Volatility estimator max(10d, 30d) — APPLIED 2026-09-07 (owner decision) — REVERTED 2026-09-09, see "Volatility estimator reverted"

`VOL_FAST_LOOKBACK_DAYS = 10`, `VOL_ESTIMATOR_MAX_ENABLED = True`,
`realized_vol_live()` in `state.py`; live triggers call it instead of
`realized_vol()`. Taking the MAX means the fast window can only ever RAISE
the estimate, so it can only de-lever faster and never lever up faster.

| | proxy 26y | search / holdout | real weekly | real daily (band) |
|---|---|---|---|---|
| vol30 (was) | 23.60 / 0.918 / −35.2 | 1.112 / 0.771 | 33.34 / 1.233 / −27.0 | 31.86 / 1.154 / −33.2 |
| **max(10,30) (live)** | **23.55 / 0.942 / −34.7** | **1.158 / 0.781** | **32.49 / 1.240 / −27.4** | **31.94 / 1.206 / −30.1** |

Holds at 10bp and 20bp costs; turnover essentially unchanged (17.1 →
17.2x/yr) though rebalances rise 55 → 69/yr. A surface, not a spike: every
max(fast, slow) pair beats its own single-window counterpart, and 10 is an
INTERIOR optimum on the real daily harness — max(5,30) 1.208 Sharpe but 81
rebalances/yr and −32.5% MaxDD; max(15,30) 1.185; max(20,30) 1.168.

**Accepted costs, stated plainly.** This did NOT clear the usual bar
("better on the proxy AND on real instruments on every metric"): real
WEEKLY CAGR falls 33.34% → 32.49% and weekly MaxDD widens −27.0% → −27.4%.
The weekly harness re-decides only weekly, which largely wastes a 10-day
reading, so the daily harness is the more faithful test — but that is an
argument, not evidence, and the two real harnesses disagree. It also raises
execution sensitivity: an extra session of lag costs this estimator 2.2pp
of CAGR against 1.4pp for vol30.

**CORRECTION — this was NOT a new idea.** I told the owner we had never
tested a two-window max. Wrong: `improvement_search.py` T4 tested
`max(10d,30d)` on 2026-09-02 and the record REJECTED it ("proxy +0.016
Sharpe / −1.8pp MaxDD in both eras, but real instruments −0.73pp CAGR and
Sharpe 1.116 → 1.105. Mixed; not enough to justify a change"). The real
weekly CAGR cost is the SAME objection then and now. What is genuinely new
is the real DAILY result, which was not run in September, and the current
design (A 40/60, fast overlay, trim step ⅓) it now sits on top of.

**Harness consistency (bugs fixed the same day).** Changing the live
estimator silently makes any harness still on 30-day vol report a
DIFFERENT strategy than the one being traded. Fixed:
`monthly_returns.simulate()` and `voltarget_live_backtest.build()` now call
`realized_vol_live()`, which also flows to `return_frontier.real_rows()`
and `strategy_summary_data.py`. `improvement_search.build()` rows keep
`vol` as the plain 30-day reading so every figure recorded here before
2026-09-07 stays reproducible, and add `vol_live` for anything meant to
represent the live design. One bug was introduced and caught in the same
pass: `strategy_summary_data.py`'s OLD (2026-09-02 design) comparison
series began reading the new estimator too, flattering-then-misstating it
at 22.76% instead of 23.25%; the weekly row now carries both `vol` (live)
and `vol30`, and any pre-09-07 design is compared on its own spec.

**Unrelated pre-existing bug fixed.** `voltarget_and_sp500_test.py` crashed
with `KeyError: '2026-08-28'`: it derived its weekly calendar from the CORE
series alone and guarded only the core and signal series, so any other leg
(here XLU) ending earlier raised on `d1`. It now derives the calendar from
the intersection of every series a leg reads from and skips rows missing an
endpoint.

### Block bootstrap and leave-one-regime-out (2026-09-07) — the trim survives, the overlay and the estimator do NOT

`paper-track/block_bootstrap.py`. The outside review was right that day-level
shuffling destroys episode persistence and that "p = 0.00" (0 of 200 shuffles)
means p < 0.005, not zero. Replacing that null with a CIRCULAR BLOCK bootstrap
(2000 resamples, blocks of 20 and 60 sessions, paired on the same blocks, proxy
2000–2026 daily, 6575 sessions) materially weakens two of the three claims.

| change | point estimate | Sharpe 95% CI (60d blocks) | P(Sharpe diff ≤ 0) | verdict |
|---|---|---|---|---|
| fast re-entry overlay | +1.70pp/yr, +0.041 Sharpe | [−0.015, +0.096] | 0.080 | **NOT significant** |
| graded extension trim (step ⅓) | +2.30pp/yr, +0.143 Sharpe | [+0.025, +0.266] | 0.007 | **survives** |
| max(10,30) vol estimator | −0.04pp/yr, +0.024 Sharpe | [−0.012, +0.065] | 0.097 | **NOT significant** |
| all three together | +3.96pp/yr, +0.208 Sharpe | [+0.070, +0.348] | 0.002 | survives |

Log-return intervals are wider still: only the fast overlay and the composite
exclude zero (P ≈ 0.03), and the TRIM's return advantage does not
(P ≈ 0.10) even though its Sharpe advantage does. Block length barely matters
(20d and 60d agree), which is reassuring about the resampling itself.

**What this changes.** The earlier "p = 0.01" for the overlay and "p = 0.00"
for the trim were against an i.i.d. day-shuffled null and overstated both. The
honest position now: the extension trim has a Sharpe edge that survives a
persistence-respecting test; the fast overlay and the volatility estimator do
NOT clear 5% on their own, and are held on the strength of the point estimate,
the both-era behaviour and the controls, not on significance. The composite
design is significant, but that is partly the trim carrying it. Nothing is
being un-applied on this basis — it is a downgrade of confidence, not of the
design — but no future note should quote "p = 0.00" for these.

**Leave-one-major-regime-out** (drop the window, recompute the Sharpe
difference): every comparison keeps its sign in every drop, so none of it is
one episode. Fast overlay +0.033 to +0.062 (weakest without the GFC); trim
+0.121 to +0.153 (weakest without the SPMO era); estimator +0.010 to +0.028;
composite +0.193 to +0.229. Dropping the whole SPMO era — the window every
parameter was fit in — leaves the trim at +0.121 and the composite at +0.193,
which is the single most reassuring number here.

### Drawdown reconciliation (2026-09-07) — RESOLVED: it is execution lag

`paper-track/drawdown_reconciliation.py`. The outside replay reported ~−39% to
−40% against our −34.7%. Varying one construction choice at a time through the
repo's OWN engine (3% band, 4bp one-way cost, drift-and-hold):

| construction | CAGR | Sharpe | MaxDD |
|---|---|---|---|
| ours: QQQ core, 2000–2026 (standing) | 23.55% | 0.942 | −34.7% |
| restricted to 2000–2015 | 16.89% | 0.740 | −32.8% |
| SPY core instead of QQQ | 22.48% | 0.940 | −33.9% |
| financing +100bp | 22.70% | 0.916 | −35.1% |
| financing +100bp + SPY core | 21.65% | 0.913 | −34.1% |
| heavier fees (ER 1.5/1.2) + financing +100bp | 22.44% | 0.907 | −35.2% |
| **+ 1 extra session of execution lag** | **20.46%** | **0.846** | **−39.5%** |
| **+ 2 extra sessions of lag** | **18.53%** | **0.782** | **−40.3%** |

Core proxy, financing spread and expense ratios move the drawdown by at most
0.5pp and CANNOT account for the gap. **Execution lag accounts for all of
it**: one extra session gives −39.5%, two give −40.3%, bracketing the reported
−39% to −40% exactly. That is consistent with the reviewer's own stated
method — "completed-close signals and next-session-close fills" — which is
precisely one session later than our convention (decide on d0's close, hold
the d0 → d1 return). So the two figures are not in conflict: they measure the
same strategy under different execution assumptions, and the reviewer's own
point (1) about execution alignment is the explanation for their point (6).

**Operational consequence, and it is a real one.** Our −35% assumes we trade
at (or within five minutes of) the close on the signal date. A single session
of slippage costs 3.1pp of CAGR AND 4.8pp of drawdown. Execution discipline is
therefore not a bookkeeping detail — it is worth more than most of the design
changes argued over this week. The triggers now say so.

A note found while doing this: a first attempt reimplemented the simulation
loop standalone and produced 26.04% / −33.7% against the standing 23.55% /
−34.7%. The difference was entirely the engine — costless daily rebalancing
versus the band, the cost model and drift-and-hold. Always reconcile through
`improvement_search.run()`, never a fresh loop.

### A 40/60 → 50/50, reverted (2026-09-07, owner decision)

The 09-06 step to A 40/60 spent the step-⅓ trim's Sharpe gain on leverage.
After the block bootstrap the owner stepped back. The revert improves BOTH
Sharpe and drawdown on every harness and costs CAGR, which is exactly what
the leverage ladder predicted (real-instrument Sharpe falls monotonically as
A leverage rises):

| | 26y proxy | search / holdout | real weekly | real daily (band) |
|---|---|---|---|---|
| A 40/60 | 23.55 / 0.942 / −34.7 | 1.158 / 0.781 | 32.49 / 1.240 / −27.4 | 31.94 / 1.206 / −30.1 |
| **A 50/50 (live)** | **22.12 / 0.938 / −32.8** | **1.150 / 0.780** | **30.67 / 1.260 / −25.3** | **29.69 / 1.202 / −29.5** |

Real weekly Sharpe 1.260 is the highest recorded for any design in this file,
and −25.3% is the smallest real drawdown since the overlays went in. Cost:
1.8pp of real weekly CAGR. Proxy holdout is unchanged within noise
(0.781 → 0.780).

### VIX as the volatility-target input (2026-09-08) — NEGATIVE, not applied

> **Superseded on the instrument question by the VXN section below (2026-09-08).**
> VXN is the matched (Nasdaq-100) index and starts 2001, not 2008. Every
> conclusion here was re-run on it. The conclusions held; the reasoning did
> not need the wrong index to reach them.
>
> **CORRECTION, same day:** the "VIX starts 2008 / 51% holdout coverage"
> constraint stated in this section is WRONG. It was a property of the local
> file `/home/user/robinhood/data/kairos/VIXCLS.csv`, which is a truncated
> download, not of the series: FRED's VIXCLS runs from **1990-01-02**. The
> full series is now at `data/vixcls_full.csv`. The conclusions here are
> unaffected — they were re-derived on VXN, which is the right index
> regardless — but the coverage figure should not be quoted.

Asked by the owner: "have we tested VIX correlation?" VIX had been tested four
times before, always as a FILTER or SUBSTATE SPLITTER, and rejected every
time: level/change in the 0-for-6 defensive-layer search (09-01), median and
VIX>25 substate splits (`substate_research.py`, zero surviving combinations),
VIX rate-of-change for state F (`substate_research_deltas.py`, the headline
finding evaporated once the split was taken at the median — the "top quartile"
of VIX jumps had a *negative* median, i.e. it meant "VIX fell less"), and VIX
percentile as one of four signals in the state-A confidence composite
(validated on isolated holdout, then fully reversed by
`composite_turnover_cost.py`).

None of those asked the obvious remaining question. The vol overlay — the part
that actually sizes the book daily — runs entirely on REALIZED vol, and all
eleven candidates in `vol_estimator_family.py` are realized-vol windows.
Implied vol had never been in that family. Tested now in
`paper-track/vix_estimator_test.py`.

**Two constraints decided the design of the test.**

1. *Coverage.* VIXCLS starts 2008-01-02. The standing holdout is 2000–2015,
   so only 51% of holdout days (1,972 of 3,856) have VIX at all, and the
   2000–02 bear — the regime the holdout exists to test — is invisible to any
   VIX variant. Letting a VIX variant fall back to realized vol pre-2008 would
   silently blend two designs, so EVERY variant (realized included) is
   evaluated on the same 2008+ rows. These figures are therefore NOT
   comparable to the full-window numbers elsewhere in this file.
2. *Level vs timing.* Raw implied vol fed into min(1, 0.20/vol) changes how
   much risk is held, so any Sharpe difference would confound forecasting
   skill with de-levering — the trap the DMA-slope rule fell into. VIX is
   therefore tested both raw and rescaled by a single constant fitted on the
   SEARCH era only (k = mean(v30)/mean(VIX)), which removes the level
   difference and leaves only timing.

**Result: every VIX variant loses, in both eras, on proxy AND real
instruments, and with deeper drawdowns.** All rows 2008+, S = 2015-11+,
H = 2008–2015:

| estimator | proxy CAGR/Sharpe/MDD | S / H | real weekly |
|---|---|---|---|
| vol30 (ref) | 25.57 / 1.000 / −33.3 | 1.100 / 0.855 | 31.40 / 1.248 / −25.0 |
| **max(10,30) — LIVE** | **25.57 / 1.034 / −32.8** | **1.150 / 0.869** | **30.67 / 1.260 / −25.3** |
| VIX raw | 24.11 / 0.953 / −37.6 | 1.049 / 0.809 | 30.60 / 1.190 / −31.2 |
| VIX scaled | 23.31 / 0.946 / −37.0 | 1.036 / 0.809 | 29.42 / 1.173 / −30.9 |
| max(v30, VIX raw) | 23.41 / 0.960 / −33.1 | 1.061 / 0.811 | 29.72 / 1.224 / −25.8 |
| max(v30, VIX sc) | 22.88 / 0.956 / −33.1 | 1.054 / 0.811 | 28.98 / 1.212 / −26.2 |
| max(v10, v30, VIX sc) | 23.09 / 0.982 / −32.3 | 1.097 / 0.814 | 28.84 / 1.232 / −25.8 |
| 50/50 blend v30+VIX sc | 24.57 / 0.976 / −35.3 | 1.073 / 0.832 | 30.56 / 1.211 / −27.7 |

Not one variant beats the live estimator on either era. Scaling makes VIX
WORSE, not better, which kills the "it only looked bad because it de-levers"
defence — the level was not the problem, the timing was. ADDING VIX to the
live max(10,30) degrades it (1.034 → 0.982). Every VIX-driven variant carries
a deeper real drawdown than live (−25.8 to −31.2 vs −25.3).

**Why, mechanically.** VIX is a 30-day forward-looking estimate that
correlates +0.808 with trailing realized vol30 — it is mostly the same signal
with a lead. The overlay does not need a lead: it re-reads every session and
the drift band re-trades within days. What the overlay needs is a fast local
reading of how violent *this week* is, which max(10,30) supplies and a
30-day-horizon implied number smooths away. That is the same reason vol60
loses to vol30 and vol30 loses to max(10,30).

**Correlation, measured separately** (`paper-track/vix_corr.py`, 4,690
sessions 2008+, live design). Contemporaneous and predictive are reported
apart because conflating them is easy — an alignment bug in the first pass of
this very analysis did exactly that. `build()` sets `row['d'] = d0` and
`row['legs']` = the d0→d1 return, so pairing a return with VIX at `row['d']`
is a PREDICTIVE pairing, not a contemporaneous one:

| | |
|---|---|
| corr(strategy return, same-session VIX change) | **−0.535** |
| corr(QQQ return, same-session VIX change) | −0.753 *(sanity check)* |
| corr(strategy return, VIX level) | +0.003 |
| corr(VIX level at d0, next-session return) | +0.003 |
| corr(VIX change to d0, next-session return) | +0.032 |

Two things worth keeping. The strategy's sensitivity to VIX moves is about
**30% lower than QQQ's** (−0.535 vs −0.753) — that is the vol overlay and the
cash gate doing their job. And VIX has **no predictive content** for this
strategy's next-session return (+0.003 / +0.032), which is consistent with
four prior failures and with this one. High-VIX days are not bad days for the
book: top-decile VIX sessions average **+15.9 bp/day against +10.4 bp
overall**, because the strategy is already de-levered into BOXX by then.

**One caveat, stated rather than buried: VIX is S&P 500 implied vol, and this
design is entirely on QQQ.** The evidence is in the test's own output — the
variance risk premium came out NEGATIVE (mean VIX − mean QQQ vol30 = −1.34 vol
points, k = 1.0726), the opposite of the textbook, precisely because QQQ
realizes more vol than the S&P implies. The matched instrument is VXN
(Nasdaq-100). VXN was fetched and is real, but the available data plan caps it
at ONE YEAR (2025-09-08 → 2026-09-04), which cannot support the search/holdout
discipline. So the honest scope of this result is: *S&P 500 implied vol is not
a better input than QQQ realized vol for a QQQ vol target, clearly and in
every variant.* A VXN test remains open and would need a longer history than
this session can obtain.

Not applied, and nothing here argues for applying anything — the change freeze
is not the binding constraint, the result is.

### VIX % change, VIX cutoff, and DMA-on-VIX as overlays (2026-09-08) — NEGATIVE, not applied

> **Superseded on the instrument question by the VXN section below (2026-09-08).**
> VXN is the matched (Nasdaq-100) index and starts 2001, not 2008. Every
> conclusion here was re-run on it. The conclusions held; the reasoning did
> not need the wrong index to reach them.
>
> **CORRECTION, same day:** the "VIX starts 2008 / 51% holdout coverage"
> constraint stated in this section is WRONG. It was a property of the local
> file `/home/user/robinhood/data/kairos/VIXCLS.csv`, which is a truncated
> download, not of the series: FRED's VIXCLS runs from **1990-01-02**. The
> full series is now at `data/vixcls_full.csv`. The conclusions here are
> unaffected — they were re-derived on VXN, which is the right index
> regardless — but the coverage figure should not be quoted.

Owner follow-up to the estimator test: "also consider vix daily percentage
change and vix cutoff line — and what about the dma idea on vix". All three
were genuinely open. `substate_research_deltas.py` had tested VIX POINT deltas
and `substate_research.py` a VIX>25 cutoff, but both as SUBSTATE SPLITTERS on
weekly rows under sample floors that left several cells untestable — never as
global overlays. And the 0-for-6 search's DMA slope rule was on QQQ's own
moving average, never on VIX's. Tested in `paper-track/vix_overlay_test.py`
(40 candidates) and `paper-track/vix_dma_validate.py`.

Each overlay multiplies the four risky legs by g ≤ 1 AFTER the live trim and
vol target, so every one is a cash gate and `exposure_control()` is the right
control. All variants including the baseline run on the same 2008+ rows.

**Families A and B fail outright.** Daily-%-change triggers and level cutoffs
were swept across 5 thresholds × 2 de-lever depths and 7 × 2 respectively.
NOT ONE beat live in both eras. The best % -change variant (>25% → ×0.5,
Sharpe 1.100 vs live 1.095) is a near-no-op — daily VIX jumps above 25% are
rare enough that it barely fires. Cutoffs are worse the tighter they get:
VIX>18 → cash gives Sharpe 0.663 against live's 1.095, because a static line
sits the strategy out of most of the sample. Both ideas are answered.

**Family C — DMA on VIX — is the one that survives the screen, and by a lot.**
5 of 40 candidates beat live in both eras, all at a HALF de-lever (×0.5), all
with drawdowns 3–9pp shallower, all beating their exposure-matched control:

| rule | CAGR/Sharpe/MDD | S / H | expo | ctl Sharpe | reb/yr | real weekly Sharpe |
|---|---|---|---|---|---|---|
| **LIVE** | 26.55 / 1.064 / −32.8 | 1.150 / 0.938 | 70.7% | 0.890 | 68 | **1.260** |
| VIX>SMA20 ×0.5 | 21.32 / 1.119 / −23.2 | 1.238 / 0.951 | 56.4% | 0.907 | 86 | 1.261 |
| VIX>SMA50 ×0.5 | 22.60 / 1.154 / −25.6 | 1.261 / 1.006 | 57.9% | 0.905 | 79 | 1.195 |
| VIXsma20 rising ×0.5 | 22.29 / 1.158 / −26.2 | 1.306 / 0.949 | 55.7% | 0.907 | 83 | 1.287 |
| VIXsma50 rising ×0.5 | 21.00 / 1.091 / −25.8 | 1.173 / 0.975 | 56.1% | 0.907 | 77 | **1.361** |

**THE DISCRIMINATOR, and the one genuinely new finding here.** "VIX above its
own moving average" is a vol-is-accelerating detector, and QQQ's own REALIZED
vol has a moving average too. If realized-vol-DMA did the same job, VIX would
add nothing we cannot compute from price alone — no external feed, no
S&P-vs-Nasdaq mismatch, history back to 2000 instead of 2008. So the identical
four rules were run on realized vol30:

| rule | Sharpe | S / H | real weekly |
|---|---|---|---|
| RV>SMA20 ×0.5 | 0.996 | 1.016 / 0.967 | 1.249 |
| RV>SMA50 ×0.5 | 1.031 | 1.144 / 0.865 | 1.308 |
| RVsma20 rising ×0.5 | 1.019 | 1.110 / 0.884 | 1.270 |
| RVsma50 rising ×0.5 | 1.075 | 1.192 / 0.909 | 1.341 |

Every realized-vol version is WORSE than live (1.064) on full-period Sharpe,
and their bootstrap Sharpe differences are NEGATIVE (P(≤0) = 0.67–0.72).
So the VIX result is **not** just "vol accelerating" — implied vol carries
something trailing realized vol does not. That is the first time VIX has
added anything in this repo, and it is worth remembering.

**But it does not clear the bar, for two independent reasons.**

*The Sharpe gain is not distinguishable from noise.* Circular block bootstrap,
2000 resamples, paired, vs live: Sharpe P(≤0) = **0.124–0.266** across all VIX
variants at both block lengths; every 95% CI spans zero (e.g. VIX>SMA50
[−0.062, +0.243]). Nothing reaches 10%, let alone 5%.

*The return cost IS close to significant, in the wrong direction.* Point
estimates are **−3.2 to −4.2pp/yr** of log return with P(≤0) = 0.94–0.98, and
VIX>SMA20's 60-day-block CI is [−8.45, −0.03]pp — excluding zero on the losing
side. So this buys an unprovable Sharpe gain with a well-evidenced 3–4pp/yr
CAGR loss. That is the same trade the leverage ladder offered in the other
direction, which the owner declined on 09-07.

Three more marks against, none fatal alone: turnover rises 68 → 77–86
rebalances/yr; **no variant is best on both harnesses** (VIX>SMA50 has the top
proxy Sharpe and a WORSE real weekly figure, 1.195 vs 1.260; VIXsma50-rising
has the top real figure and a middling proxy) which is the signature of noise
being fitted across 40 candidates; and VIXsma20-rising's edge collapses to
+0.011 Sharpe when the SPMO era is dropped, i.e. nearly all of it is 2015+.
Leave-one-regime-out is otherwise favourable in sign for the VIX rules
(+0.067 to +0.127 across GFC / COVID / 2022 drops).

**Verdict: not applied.** The screen is real, the discriminator is real, the
significance is not. Recorded because the discriminator result is the one
thread worth pulling if VXN with a pre-2008 history ever becomes available —
the same open item left by the estimator test. 40 candidates were swept to
find 5 survivors; that is stated here rather than buried.

### Everything re-run on VXN, the matched index (2026-09-08) — NEGATIVE, not applied

Owner: "try everything with vxn instead — VXN has been available since January
2001." Correct on both counts, and it fixed the two defects the VIX work had
flagged against itself. Source: FRED `VXNCLS`, saved to `data/vxncls.csv`,
2001-02-02 .. 2026-09-04, cross-checked against an independent EODHD
`VXN.INDX` pull on the overlap (21.07 / 20.16 / 20.04, exact match).
Scripts: `paper-track/vxn_full_test.py`, `paper-track/vxn_validate.py`.

**The instrument mismatch is confirmed and repaired.** The VIX test measured a
NEGATIVE variance risk premium (mean VIX − mean QQQ realized vol30 = −1.34 vol
points), which is backwards and was itself the evidence of using S&P implied
vol against a Nasdaq strategy. On VXN it is **+2.66 vol points (k = 0.8815)** —
the textbook positive sign. And holdout coverage goes from **51% to 96%**: the
dot-com bust, invisible to every VIX variant, is now in the window.

**PART 1 — VXN as the vol-target input: still loses.** All on VXN-covered rows:

| estimator | CAGR/Sharpe/MDD | S / H | real weekly |
|---|---|---|---|
| **max(10,30) — LIVE** | 23.55 / **0.983** / −32.8 | 1.150 / 0.853 | 30.67 / **1.260** / −25.3 |
| VXN raw | 21.32 / 0.925 / −34.4 | 1.075 / 0.806 | 29.26 / 1.217 / −25.3 |
| VXN scaled | 22.34 / 0.917 / −37.1 | 1.059 / 0.804 | 31.14 / 1.220 / −28.3 |
| max(v30, VXN) | 21.22 / 0.931 / −32.4 | 1.077 / 0.817 | 29.12 / 1.243 / −24.6 |
| max(v10, v30, VXNsc) | 22.56 / 0.963 / −32.7 | 1.124 / 0.838 | 29.84 / 1.254 / −25.9 |

Nothing beats live in either era. The estimator conclusion therefore survives
the instrument correction and is no longer confounded by it.

**PART 2 — the overlay families collapse from 5 survivors to 1.** Same 40
candidates (% change × 5 thresholds, cutoff × 7, DMA × 8, all × 2 depths),
now on 6,237 rows from 2001-11. Exactly **one** beats live in both eras:

| | CAGR/Sharpe/MDD | S / H | expo | ctl | reb/yr | real wkly |
|---|---|---|---|---|---|---|
| **LIVE** | 23.66 / 0.984 / −32.8 | 1.150 / 0.854 | 67.8% | 0.780 | 68 | **1.260** |
| VXN SMA20 rising ×0.5 | 19.58 / 1.039 / −27.5 | 1.240 / 0.889 | 53.2% | 0.801 | 81 | 1.271 |

**That collapse is the headline.** On the WRONG index over a SHORTER window,
five of forty survived. Moving to the RIGHT index with 25 years instead of 18
should strengthen a real signal; instead it eliminated four of the five,
including both of the VIX front-runners. One survivor in forty is roughly what
chance delivers at a nominal 5% threshold. The VIX "survivors" were noise.

**The discriminator REPLICATES, and it is the one durable finding.** The same
rules on QQQ's own realized vol30: RVsma20-rising 0.924, RV>SMA50 0.929 —
both below live's 0.984, with bootstrap Sharpe differences NEGATIVE
(P(≤0) = 0.80, 0.81). So implied vol really does carry something trailing
realized vol does not, and that now holds on both indices independently. It is
a genuine asymmetry. It is simply not big enough to matter.

**The survivor still fails significance, and fails it the same way.** Block
bootstrap vs live, 2000 resamples, paired, 6,379 sessions:

- Sharpe: point +0.055, **P(≤0) = 0.181–0.208**, 95% CI [−0.074, +0.183] —
  spans zero, nowhere near 5%. (VIX's best was 0.124; VXN's is *worse*.)
- Log return: point **−3.35pp/yr**, P(≤0) = 0.973–0.977, 20-day-block CI
  [−6.67, −0.06]pp — **excludes zero on the losing side.**

Leave-one-regime-out is genuinely favourable this time and now includes the
dot-com bust: +0.066 (dot-com), +0.087 (GFC), +0.048 (COVID), +0.068 (2022),
+0.035 (SPMO era) — all positive, which the VIX version could not demonstrate.
Turnover rises 68 → 81 rebalances/yr. Real weekly is a wash: 1.271 vs 1.260.

**What this family actually is.** Every variant that "works" cuts deployed
capital from ~68% to ~53%, buys 5–7pp of drawdown (−32.8% → −26 to −29%), and
costs 3–5pp/yr of CAGR, with a Sharpe change inside noise. That is a RISK
PREFERENCE DIAL, structurally identical to the leverage ladder — the same
trade the owner declined on 09-07, pointing the other way. It is not an edge.
Against the standing objective (outperform SPY and QQQ) a 3–4pp/yr CAGR give-up
is the wrong direction, so this would need to be wanted for its drawdown, not
adopted for its Sharpe.

**Verdict: not applied.** Three VIX/VXN research lines are now closed —
implied vol as the estimator input, as a % -change trigger, as a level cutoff,
and as a DMA overlay. The volatility-index question is answered on the correct
instrument with 25 years of history; it does not need revisiting.

### The VXN−VIX vol gap as a core/satellite tilt (2026-09-08) — STRONGEST CANDIDATE, still not applied

Owner's idea: "SPMO is based on S&P 500 / VIX; TQQQ and QLD are based on QQQ /
VXN. So if we look at both volatilities and track the gap in between, should
help with our weights?" This is the best-posed question put to the design so
far, and it exposes a real inconsistency worth stating on its own: **the vol
overlay scales the WHOLE book — the SPMO leg included — by min(1, 0.20 / QQQ's
realized vol). The S&P sleeve is being sized by the Nasdaq's volatility.**

It is also structurally different from every VIX/VXN candidate before it.
Those were all CASH GATES, which "work" by holding less risk and died to
`exposure_control`. This is a TILT BETWEEN TWO RISKY LEGS at constant deployed
capital: when the gap is wide (Nasdaq priced to be relatively more violent),
shift weight from TQQQ to SPMO; when narrow, the reverse. So the de-levering
confound does not apply and `beta_matched_control` / a constant-tilt control
are the right tests.

**Two harness problems had to be fixed first, both caught in this session's
own output.**

1. *The 26-year proxy is structurally blind to this.* `improvement_search.data()`
   models `core` as QQQ total return, so in the proxy BOTH legs are QQQ and
   there is no S&P/Nasdaq divergence to exploit. STRATEGY.md already said the
   proxy is blind to core-leg questions. Fixed by building an **SPY-core
   proxy** — the same machinery with `core` swapped to SPY total return.
   Validated: with core left as QQQ it reproduces the standing figures exactly
   (22.12 / 0.938 / −32.8, S 1.150 H 0.780).
2. *The first threshold was contaminated.* Using the SEARCH-era median of the
   gap put only 31% of all rows and **5% of holdout rows** above it — the rule
   spent 2001–2015 permanently tilted to the satellite, i.e. adding leverage
   with a threshold fitted on later data. That is why all 8 first-pass
   variants "won" and won monotonically in delta. Replaced with a **causal
   trailing median** (500 sessions), built once from the DAILY series and
   attached by date — an earlier attempt built it per-row-list and burned 500
   *weeks* on the weekly rows, cutting real confirmation from 564 rows to 64.

**Result on the corrected harness** (SPY-core proxy 2003–2026, 5,927 rows;
real SPMO weekly 564 rows; tilt δ = 0.20 between core and TQQQ in states A/B):

| | CAGR/Sharpe/MDD | S / H | beta | real weekly |
|---|---|---|---|---|
| **LIVE** | 23.98 / 1.016 / −32.0 | 1.151 / **0.901** | 1.352 | 1.260 |
| const tilt δ=0.05 (no signal) | 24.94 / 1.019 / −33.1 | 1.157 / 0.903 | 1.403 | 1.254 |
| **gap tilt δ=0.20** | 26.57 / **1.063** / −36.5 | 1.271 / 0.890 | 1.384 | **1.372** |
| gap tilt δ=0.20, SIGN-FLIPPED | 20.27 / 0.896 / −33.9 | 0.953 / 0.847 | 1.320 | 1.075 |

**The signal is real.** Both controls pass decisively. Against a constant tilt
carrying the same beta it adds **+0.044 proxy / +0.118 real** Sharpe — so it is
not disguised leverage. Sign-flipped it collapses (1.063 → 0.896 proxy,
1.372 → 1.075 real), which a noise signal cannot do. Real-instrument
confirmation is large and consistent across both gap definitions (1.372 with
the implied gap, 1.377 with the realized one, vs live's 1.260).

**But it fails this project's own bar, and it fails it on the evidence that
matters most.** Extending the window to include the GFC — possible only after
the data correction below — flipped the holdout: **H 0.890 vs live's 0.901**,
so it no longer improves in both eras. Block bootstrap Sharpe P(≤0) =
**0.115 / 0.120**, well short of 5%. On the shorter 2010+ window it had looked
like P = 0.029; the entire Sharpe result was concentrated in a stretch with no
bear market in it. Max drawdown worsens 32.0% → 36.5%.

What *is* significant is the RETURN: **+2.07pp/yr, P(≤0) = 0.019**, 95% CI
[+0.12, +4.09]pp at both block lengths. So this is a genuine
return-frontier step with a real timing signal inside it — more CAGR, deeper
drawdown, Sharpe up but not provably so. That is a risk-preference decision,
not an edge, and it belongs to the owner rather than to a backtest.

**Verdict: not applied, and the change freeze is not the only reason.** It is
recorded as the strongest candidate this line of research has produced and the
one worth re-examining when the freeze lifts on 2026-12-07 — with fresh
attention to the holdout, since that is where it breaks.

**DATA CORRECTION, and it invalidates a constraint asserted earlier today.**
`/home/user/robinhood/data/kairos/VIXCLS.csv` starts 2008-01-02, and both VIX
sections above cite that as the limit of the data. It is not — it is a
truncated download. FRED's VIXCLS runs from **1990-01-02**, now saved as
`data/vixcls_full.csv`. With it, the implied gap runs from 2003 instead of
2010, which is what made the holdout test above possible and what changed the
answer. The earlier VIX conclusions stand (they were re-derived on VXN, the
correct index), but any "VIX only starts 2008" claim in this file is wrong.
Correlation between the implied and realized gaps also rises from +0.739 to
**+0.914** on the full series — they are very nearly the same signal.

Scripts: `paper-track/volgap_test.py` (SPY-core proxy, first pass and its
controls), `paper-track/volgap_causal2.py` (causal threshold, final result).

### Per-leg and blended vol targeting (2026-09-08) — NEGATIVE, and it RESOLVES the "inconsistency"

Owner: "test blended vol, or SP vol for SPMO, QQQ vol for TQQQ/QLD." This is
the direct fix to the thing the vol-gap work flagged — the overlay sizes the
whole book, SPMO included, by min(1, 0.20 / QQQ's realized vol), so an S&P
sleeve is sized by Nasdaq vol. Tested in `paper-track/perleg_vol_test.py`.

**Test design is the whole ballgame here.** Mean QQQ vol over the window is
**24.14%** against SPY's **17.94%**, a ratio of 1.346. So ANY variant feeding
SPY vol into min(1, T/v) yields a higher multiplier, de-levers less, and holds
more risk — and would score better for that reason alone. Comparing at a fixed
T = 0.20 would have been meaningless and would have "confirmed" the idea. Every
variant therefore has its target constant **T re-calibrated by bisection until
its average deployed exposure matches live's exactly (66.21% for all)**. Risk
is constant by construction; only the SHAPE of the signal differs.

| variant | T* | expo | CAGR/Sharpe/MDD | S / H | real weekly |
|---|---|---|---|---|---|
| **LIVE — QQQ vol for everything** | 0.200 | 66.21% | 20.82 / **0.934** / −32.0 | **1.151 / 0.770** | **1.260** |
| per-leg SPY for SPMO, QQQ for TQQQ/QLD | 0.175 | 66.21% | 19.31 / 0.910 / −30.3 | 1.122 / 0.751 | 1.253 |
| blended vol (weight-weighted) | 0.174 | 66.21% | 19.33 / 0.899 / −30.5 | 1.120 / 0.733 | 1.243 |
| blend, leverage-aware (3× / 2×) | 0.320 | 66.21% | 18.48 / 0.891 / −31.0 | 1.112 / 0.726 | 1.279 |
| SPY vol only (control) | 0.152 | 66.21% | 19.40 / 0.880 / −35.9 | 1.107 / 0.709 | 1.225 |

**Every variant is worse than live, in both eras, and the ordering is
monotone in how much the design leans on S&P vol:** 0.934 (QQQ only) → 0.910
(per-leg) → 0.899 (blend) → 0.891 (leverage-aware) → 0.880 (SPY only). Block
bootstrap on the per-leg variant: Sharpe **−0.024, P(≤0) = 0.944–0.955**, and
return **−1.26pp/yr with P(≤0) = 0.999–1.000**, CI [−2.01, −0.54]pp excluding
zero on the losing side. It is not a wash — it is reliably worse.

**Why, and this is the useful part: the "inconsistency" is not a defect, it is
the correct choice.** The book's risk is Nasdaq-dominated. Even in state A at
50/50, TQQQ is 3× QQQ, so roughly three quarters of portfolio variance comes
off the QQQ side. QQQ vol is therefore a BETTER proxy for the portfolio's own
risk than any leg-weighted blend of the two indices. Sizing the SPMO leg by
the calmer S&P reading keeps that leg fully deployed exactly when the Nasdaq
side is blowing up — which is when the whole book should be smaller. The
single-index rule is not sloppiness carried over from an earlier design; it
happens to be the right risk proxy for this specific mix.

One honest point in the idea's favour, not enough to change the verdict:
per-leg and blended both give a SHALLOWER max drawdown (−30.3%, −30.5% vs
−32.0%). If drawdown were the only objective they would be worth another look.
They cost Sharpe, return and both eras to get it.

Note this does NOT contradict the vol-gap tilt section above. That asks whether
the RELATIVE WEIGHTS between legs should respond to the vol gap, and finds a
real signal. This asks whether each leg should be SIZED by its own index's vol,
and finds that it should not. Different questions; the answers are independent.

Caveat: SPY vol proxies SPMO's vol on both harnesses — SPMO is an S&P momentum
sleeve and daily SPMO history is not in the repo. A true SPMO vol series would
sit between SPY's and QQQ's, which if anything weakens the tested variants
further, since the ordering above is monotone toward QQQ vol.

### Five volatility research lines (2026-09-08, owner-directed, run independently)

After a day in which every vol-based TIMING overlay failed and vol as a
SCALING input kept working, the owner asked for five remaining ideas to be
tested independently and deeply. Each ran under the shared contract in
`paper-track/research_notes/BRIEFING.md` (reuse the harness, causal
thresholds, same rows for every variant, exposure/beta match, placebo,
block bootstrap, leave-one-regime-out, report the candidate count). Full
writeups in `paper-track/research_notes/<line>.md`. Verdicts on one scale:
*no signal / signal too small / risk-preference dial / candidate*.

#### Line 5 — vol-modulated hysteresis buffer — NO SIGNAL

The 50/200 classifier uses a fixed 1% hysteresis. Hypothesis: scale the
buffer with realized vol so noise does not flip the state in turbulent tapes.
`paper-track/vol_hysteresis.py`, 21 variants (clamp range × estimator ×
macro/fast/both), buffer path pinned so its SEARCH-era mean equals 1%
(shape changes, mean does not). Sanity: a constant-1% variant reproduces
`compute_states()` element-for-element and the rebuilt rows reproduce live
exactly.

| variant | Sharpe | S / H | real | whipsaws (10d) |
|---|---|---|---|---|
| **LIVE** | **0.938** | **1.150 / 0.780** | **1.260** | 91 |
| macro, live-vol, clamp 0.2–4% | 0.915 | 1.123 / 0.760 | 1.250 | 97 |
| fast only, live-vol, 0.5–2% (best) | 0.936 | 1.141 / 0.783 | 1.260 | — |
| both, vol30 | 0.899 | 1.113 / 0.739 | 1.246 | 103 |
| **sign-flipped placebo** (narrower in turbulence) | 0.947 | 1.162 / 0.787 | 1.268 | 123 |

0 of 21 beat live in both eras. The placebo — the *opposite* of the
hypothesis — beats it in all six pairings, and is itself inside noise
(bootstrap P(≤0) = 0.31). Year-block-shuffled vol: P(placebo ≥ real) = 0.73.

*Why, measured:* the premise is true — whipsaws per 1,000 days run 5.9 / 14.1
/ 21.4 across vol terciles. But the vol-scaled buffer cuts high-vol whipsaws
47 → 29 while raising low-vol 13 → 31 and mid 31 → 37: net **91 → 97**. It
relocates whipsaws from turbulent to calm tapes and adds more than it
removes, while delaying genuine breaks where delay costs most (2009: −2.2 to
−4.2pp). Whipsaw count is not the objective; T2's rejection of a wider fixed
buffer stands.

#### Line 2 — vol-normalized (z-scored) extension trim — NO SIGNAL

The trim is the one overlay that survived the block bootstrap, so this tried
to refine it: express each gap as a z-score (gap ÷ vol·√(n/252)) so a 10%
stretch means the same thing at 12% vol and 35% vol. `paper-track/zscore_trim.py`,
41 variants + 20 placebo draws; k calibrated so the A-day vote frequency
matches live's, so it changes WHEN the trim fires, not how often.

| variant | fire rate S/H | expo | Sharpe | S / H | real |
|---|---|---|---|---|---|
| **LIVE price rule** | 25.8 / 26.0% | 66.2% | **0.938** | **1.150 / 0.780** | **1.260** |
| z-live, per-window k | 24.2 / 16.6% | 66.9% | 0.898 | 1.140 / 0.719 | 1.178 |
| z-live, k re-calibrated to live exposure | 26.3 / 18.3% | 66.2% | 0.890 | 1.118 / 0.722 | 1.201 |
| z-live, expanding causal quantile | 26.2 / 40.8% | 60.6% | 0.960 | 1.101 / 0.850 | 1.068 |

0 of 41 beat live in both eras; the one headline above live (0.960) holds
6pp less capital and live scaled to that exposure gives 0.946 — a dial that
also loses search and real. Bootstrap z vs live: −0.072 Sharpe, P(≤0) = 0.895.
Leave-one-regime-out negative in every drop.

*Why, and this is the finding worth keeping.* Where the two rules disagree,
QQQ's forward 21-session return tells the story:

| A-days | n | mean vol | 21d fwd return | harness P&L, z − live |
|---|---|---|---|---|
| both trim | 470 | 14.0% | **−0.31%** | +2.2pp |
| live trims, z holds | 542 | 23.0% | +1.38% | +7.7pp |
| z trims, live holds | 318 | **8.9%** | +0.96% | **−28.1pp** |

A z-score fires when vol is *low* by construction — it trims the 9%-vol
calm grind-ups (2013/2014/2017) where trimming forgoes drift and removes
almost no variance, and holds through the 23%-vol post-crash melt-ups where
the vol target has already sized the book at ~0.87 anyway. The only bucket
with negative forward returns is where both rules agree. The price-gap trim
works precisely because it is NOT vol-normalized: "extended" in price terms
is the overheated signal; "extended in sigma terms" is a low-vol signal in
disguise. Same lesson as the rest of the day — vol scales, vol does not time.

#### Line 4 — volatility term structure (VIX vs 3-month VXV) — SIGNAL TOO SMALL

Front-month against 3-month implied vol; backwardation (near > far) is stress
that is here rather than forecast. `paper-track/vol_term_structure.py`, data
`data/vxvcls.csv` (FRED, 2007-12+). FRED has no short-end, no 6-month and no
Nasdaq term-structure series — all probed — so this is an S&P slope applied
to a QQQ book; checked directly, it forecasts QQQ forward vol (36.2%) as well
as SPY's (35.6%) in the stress cell, so the instrument mismatch that killed
VIX-level signals did not bite here. Baseline on the 4,710 VXV rows: 25.29% /
1.024 / −32.8%, S 1.150 H 0.848. Dot-com is outside the window.

*Mechanism first.* Backwardation covers 10.1% of days in 131 episodes with a
**median run of one day**; 80% overlaps high realized vol; it fires on 2% of
state-A days vs 38–44% of E/F days. Forward 21-day QQQ return in
backwardation is **+2.32%** vs +1.24% in contango (t = 0.5) — no return
penalty, because the stress has already happened. What it does forecast is
*vol*: forward/current vol 0.81 vs 0.77 after conditioning on level. That ~5%
relative difference is the entire incremental content.

| use | ΔSharpe vs exposure-matched live |
|---|---|
| cash gate on top of the vol target (g = 0 / 0.5) | −0.000 / +0.016, fails search era |
| gate INSTEAD of the vol target, matched | −0.011 to −0.041, MDD 2–5pt worse |
| **modulator** of the vol target, h = 1.25 / 1.5 / 2.0, T re-calibrated | **+0.011 / +0.016 / +0.017, both eras**; sign-flip loses; MDD flat |
| rebalance trigger on entry into backwardation | +0.0003, inside a random-rebalance placebo band |
| realized 10d/60d ratio (discriminator) | −0.021 — the implied slope knows something realized does not |

24 candidates, 5 both-era (4 are the same modulator family). Every bootstrap
Sharpe CI straddles zero (h = 1.5: [−0.027, +0.064], P(≤0) = 0.25); dropping
COVID cuts the modulator to +0.002–0.006; real rows agree in sign and size;
2022 is a −2.4pp loss year. Directionally right in every control and too
small to matter: the vol target already captures most of what the slope
knows. It cannot replace the vol target, and as a cash gate or a trigger it
is a null.

#### Line 3 — range-based volatility estimators — NO SIGNAL (and a useful reason)

Parkinson / Garman–Klass / Rogers–Satchell / Yang–Zhang estimators as
drop-in replacements for the live max(cc10, cc30). `paper-track/range_vol.py`.
First job was data: a full-history QQQ OHLC series now exists at
`data/qqq_ohlc.csv` (1999–2026, opens and closes matching the long history
**to the cent on 6,784 of 6,784 days**, independently cross-checked). The
estimators were verified on synthetic GBM: 5.7–9.2× the efficiency of
close-to-close at n = 10, exactly as the literature says.

41 candidates, exposure-matched by re-calibrating T to live's 66.21%:

| variant | T* | Sharpe | S / H | reb/yr | real weekly |
|---|---|---|---|---|---|
| **LIVE max(cc10, cc30)** | 0.200 | **0.938** | **1.150 / 0.780** | 68 | **1.260** |
| GK10 | 0.147 | 0.926 | 1.123 / 0.773 | 77 | 1.226 |
| YZ10 | 0.179 | 0.910 | 1.117 / 0.753 | 77 | 1.206 |
| max(GK10, cc30) | 0.189 | 0.920 | 1.102 / 0.780 | 59 | 1.243 |
| max(GK5, GK30) (best) | 0.166 | 0.940 | 1.134 / 0.790 | 68 | 1.238 |

0 of 41 both-era at matched exposure; the top three sit at bootstrap P(≤0)
≈ 0.5 and lose on both real harnesses (real daily 1.185 vs 1.202). At a
fixed T = 0.20 the naive swap is a leverage dial: range estimators read low on
QQQ, so the book holds 70–71% instead of 66% and drawdown goes to −36…−41%.

*Why — the finding worth keeping.* The extra precision is real (placebo:
0.940 vs 0.891 block-permuted) but it lands in the wrong place. Range
estimators are sharper in the **calm** region (forecast RMSE 0.34 vs 0.41),
where a cap-1.0 overlay does nothing anyway. In the **bite** region
(forward vol > 20%) live's max(cc10, cc30) is the *best* forecaster tested
(RMSE 0.394 vs GK10's 0.477), because **~30% of QQQ's crash variance is
overnight gaps** — which intraday ranges never see. Yang–Zhang, which models
the overnight component, is unbiased on synthetic data but still loses live,
because its gap term is just close-to-close by another name. The live
estimator is close-to-close precisely where it matters.

#### Line 1 — variance risk premium as a time-varying signal — SIGNAL TOO SMALL

VXN minus QQQ realized vol, used as a causal daily series rather than the
single constant it had been. `paper-track/vrp_signal.py`, full output in
`research_notes/vrp_signal_run.log`. 63 variants (28 tilts, 35 vol-target
modulators), every one with sign-flip, QQQ-core and real-row runs, plus 18
decomposition controls. Same rows for all: 6,176 proxy rows from 2002-02
(live on those rows 22.76 / 0.986 / −32.0, S 1.151 H 0.852) and all 564 real
rows. The research agent finished the science and was cut off by a session
limit before writing the note; the note was written from its final run.

*The effect exists at a fraction of the textbook size.* Causal trailing
quintiles: top-VRP days see QQQ +1.98% over the next 21 sessions vs +0.70% for
bottom-VRP, but the spread is t = 1.2 with overlap respected, the middle
quintiles are not monotone, and next-day predictive correlation is +0.027
(t 2.2) and gone by 21 days.

*As a modulator of the vol target, exposure-matched* (m = min(1, T/(vol·e^(−k·vrp))),
T re-bisected to live's 69.28%): 17 of 35 both-era, every sign-flip loses,
drawdown flat-to-better.

| variant | Sharpe | S / H | vs live | real | bootstrap Sharpe P(≤0) |
|---|---|---|---|---|---|
| **live** | 0.986 | 1.151 / 0.852 | — | 1.260 | — |
| q10 exp k=4 (best) | 1.014 | 1.213 / 0.857 | +0.028 | 1.276 | — |
| q21 exp k=2 | 0.999 | 1.170 / 0.861 | +0.013 | 1.271 | **0.10** |
| q30 exp k=2 | 0.995 | 1.160 / 0.862 | +0.009 | 1.274 | 0.18 |

The RETURN gain clears 5% for several (q21 k=2: +0.6pp/yr, CI [+0.08, +1.12],
P = 0.01); the SHARPE gain never does (P 0.10–0.34). Decomposition is the
useful result: implied-level-only gives −0.001…−0.042, realized-only gives
−0.021…+0.003, the premium gives +0.009…+0.028 — **it needs both halves, so
it is the premium, not a convex vol response**. Leave-one-regime-out positive
in every drop for every survivor; survives 10bp costs, dies at 20bp; survives
5-session smoothing (which also cuts churn). As a core/satellite tilt it is
weaker (2 of 28 both-era, P ≈ 0.21).

Best-of-63, +0.01–0.03 Sharpe, +0.5–0.9pp/yr — inside the execution-lag cost
the project already measured (3.1pp/yr per session). Real, consistent, and too
small to act on.

### Recovery participation, event by event (2026-09-09) — protection pays, and the vol target is the rule that delays re-entry

Owner's reframing after two days of indicator research: "whether protection
pays for its subsequent recovery cost across many episodes, rather than just
improving maximum drawdown." `paper-track/recovery_study.py`; full writeup and
session-by-session 2008–09 / 2020 paths in `research_notes/recovery_study.*`.
Episodes defined systematically: every QQQ close ≥15% off its trailing-252
high, 11 primary (2000–02 −83%, 2004, 2006, 2007–08 −54%, 2010, 2011, 2015–16,
2018 −23%, 2020 −29%, 2021–22 −36%, 2025 −23%), 18 secondary at 8–15%. Each
scored peak→trough, trough→QQQ's regain, and compounded end to end on a $200k
book, at 4/10/20bp. Standing figures reproduced first.

**Did protection pay?** LIVE over the 11 episodes, compounded:

| cost | vs QQQ buy-and-hold | episodes paid | vs base allocations (no overlays) | paid |
|---|---|---|---|---|
| 4bp | +$243k | 4/11 | +$214k | 8/11 |
| 10bp | +$182k | 4/11 | +$191k | 8/11 |
| 20bp | +$86k | 3/11 | +$157k | 7/11 |

The split by depth is the finding. In the seven **15–25% corrections** the
design loses to buy-and-hold in 6 of 7 (−$132k summed, ~−10pp each) while
still beating base allocations in 6 of 7. In the four **>25% bears** it earns
+$376k vs QQQ and +$128k vs base. Real SPMO/TQQQ rows (5 episodes, 2015+)
show the same shape: +20.9pp vs base (3/5), −19.3pp vs QQQ (1/5). Block
bootstrap on episode windows only: LIVE vs base +8.2pp/yr, P(≤0) = 0.03 at
4bp and 0.06 at 20bp. **The recovery miss is real** — recovery halves alone,
LIVE vs QQQ −9.9pp/yr, P = 0.94, and at 20bp the CI [−29, −4] excludes zero —
**and the decline halves pay for it.** So the design is what the leverage
ladder already implied: a risk-preference dial that gives up ~10pp per
ordinary correction to earn $60–220k per real bear, not a free lunch.

**Which rule delays re-participation** (leave-one-out, 4bp, variant minus LIVE):

| rule removed | Σ peak→trough | Σ trough→recovery | median re-entry delay | Σ $ vs QQQ | recovery-half bootstrap |
|---|---|---|---|---|---|
| fast re-entry | +9.6pp | **−74.8pp, worse in 11/11** | 0 | −$89k | LIVE better **+8.7pp/yr [+4.7, +13.1], P = 0.000** |
| extension trim | −26.4 | +15.7 (2009 +22, 2023 +10, 2003 −16) | 0 | −$56k | −1.3pp/yr, P = 0.58 |
| max(10,30) → vol30 | −18.5 | +21.6 | 0 | −$16k | −2.1pp/yr [−3.3, −1.1] |
| **vol target** | **−72.5** | **+130.9** | **+19 sessions (108 in 2008–09)** | −$53k | **−12.4pp/yr [−20.1, −5.1], P = 1.000** |

*The vol target is the rule costing recovery.* It delays re-entry by a median
19 sessions — 108 in 2008–09, where it held the multiplier at 0.47–0.58
through March–April 2009 — and costs 12.4pp/yr of recovery-window return with
a CI excluding zero at every cost level. In 2020 it alone did all the work
and all the damage: multiplier 0.19 at the trough, still 0.25 on 04-14 when
the state returned to A, 0.78 by 05-29. The max(10,30) estimator adds a small,
certain second-order drag (−2.1pp/yr) in the same phase.

*The fast re-entry overlay is the one rule that unambiguously buys recovery*:
+8.7pp/yr, better in 11 of 11 proxy and 4 of 5 real episodes — the strongest
single-rule result in this file, and stronger than its whole-sample bootstrap
(P = 0.080) suggested, because its entire contribution is concentrated in the
turns. *The trim* is a wash on recovery: its 2009/2023 cost is repaid by 2003
and by the 18 shallow pullbacks.

**Why this does not argue for simplifying.** The VT's decline-phase
protection (−72.5pp summed) exceeds its recovery cost in compounded dollars at
4, 10 and 20bp (+$53k / +$66k / +$83k over the 11 episodes); the whole-window
bootstrap is a wash (+2.1pp/yr, P = 0.29); and dropping it on the full sample
takes the book to 22.64% / 0.831 / −49.4% with both era Sharpes lower. Any
attempt to release the VT faster after a trough is a vol-*timing* change —
the class that failed every test this week. Candidate count 0; nothing added.

At both the 2007-10-31 and 2020-02-19 peaks the trim had 3 votes and LIVE held
zero risky weight — transient, gone within two weeks, and the right call both
times. Worth knowing when it happens live.

### Full overlay interaction test, 2³ + vol-target extension (2026-09-09) — overlays are additive; one simpler cell is inside LIVE's noise

Owner-directed: all eight on/off combinations of fast re-entry (F), extension
trim (T) and the max(10,30) estimator (E), base allocations and execution
fixed, plus vol target on/off as a 16-cell extension. `paper-track/overlay_interactions.py`;
writeup in `research_notes/overlay_interactions.md`. 16 pre-specified cells,
no search. LIVE cell reproduced exactly. (Harness note it surfaced and the
briefing now carries: on real rows `r['vol']` is already max(10,30) and
`r['vol30']` is the plain 30d — the first run lost E's real effect to that.)

| cell | CAGR / Sharpe / MDD | S / H | expo | reb/yr | real CAGR / Sharpe / MDD |
|---|---|---|---|---|---|
| — — — (base + VT only) | 17.98 / 0.739 / −36.4 | 0.922 / 0.594 | 75.5% | 42 | 26.60 / 1.004 / −31.4 |
| — T — | 19.84 / 0.856 / −36.0 | 1.077 / 0.684 | 66.0% | 50 | 29.98 / 1.227 / −24.7 |
| F — — | 19.77 / 0.779 / −34.8 | 0.937 / 0.655 | 77.4% | 47 | 27.99 / 1.030 / −31.4 |
| **F T —** (plain 30d vol) | **22.15 / 0.912 / −33.3** | **1.100 / 0.769** | 67.7% | **55** | **31.40 / 1.248 / −25.0** |
| **F T E = LIVE** | **22.12 / 0.938 / −32.8** | **1.150 / 0.780** | 66.2% | **68** | **30.67 / 1.260 / −25.3** |
| no vol target (F T, V off) | 22.64 / 0.831 / −49.4 | — / 0.657 | | | |

Ordering is unchanged at 10bp and 20bp. Main effects on Sharpe: **T +0.129,
F +0.046, E +0.024**; every two- and three-way interaction is ≤ 0.008 — an
order of magnitude below the smallest main effect. **The overlays are
additive**, each worth slightly *more* in the live context than alone (mild
complementarity, no duplication): return-difference correlations ≤ 0.05, T
and E overlap on 133 of 6,575 sessions.

**Marginal removals from LIVE**, paired block bootstrap:

| remove | Δ log-return | Δ Sharpe | Sharpe CI (20d / 60d blocks) | verdict |
|---|---|---|---|---|
| **trim (T)** | +1.99pp | **+0.141** | [+0.018, +0.259] / [+0.030, +0.250], P ≤ 0.015 | earns its place, unambiguously; +0.222 real |
| **fast re-entry (F)** | **+1.82pp** | +0.053 | [−0.006, +0.113] / [−0.008, +0.122], P ≈ 0.045; log-return CI [+0.30, +3.38] P = 0.008 | earns its place as a *return* overlay; largest holdout contributor |
| **estimator (E)** | −0.02pp | +0.026 | [−0.011, +0.068] / [−0.009, +0.071], P ≈ 0.09 | **does not earn a measurable place** |
| vol target (V) | −0.42pp | +0.108 | [−0.004, +0.226] / [+0.003, +0.223], P ≈ 0.03 | earns its place; without it MDD −49.4% |

Exposure-matched controls: every overlay's Sharpe gain is timing, not
de-levering (rescaling the baseline moves Sharpe ≤ +0.011).
Leave-one-regime-out: F and T positive with every regime dropped and inside
every regime. **E's entire edge is COVID 2020** (+0.471 inside it, +0.013
with it dropped) and it is *negative* inside dot-com and 2022. E also adds
**+13 rebalances/yr** (68 vs 55) — the largest single turnover item — for
zero CAGR.

**Exactly one cell is statistically indistinguishable from LIVE on the full
proxy, both eras and real rows: `F T —`, LIVE with the plain 30-day vol
estimator.** 22.15% / 0.912 / −33.3%, real 31.40% / 1.248 / −25.0%, **19%
fewer rebalances**, *higher* real CAGR. Its expected cost is ~0.02–0.03 Sharpe
concentrated in fast crashes — "signal, but not large enough to measure", not
"no signal".

**Three independent lines now point at the same rule.** The 09-07 block
bootstrap put the max(10,30) estimator at P = 0.097 on its own; the recovery
study found it adds a certain −2.1pp/yr drag in recovery windows; this test
finds it inside noise, COVID-dependent, and the design's biggest churn item.
It was applied on 09-07 for an argument about de-levering *speed* that the
overnight/intraday line is now testing directly. This is the one
simplification candidate with real evidence behind it, for the 2026-12-07
freeze review. Nothing applied.

### Overnight vs intraday risk (2026-09-09) — protection arrives before the move; nothing argues for changing execution timing

Owner's question: are losses concentrated in overnight gaps or trading hours,
and does reducing exposure protect the period where they occur, or only sell
after it? `paper-track/overnight_intraday.py`; writeup in
`research_notes/overnight_intraday.md`. Real-era OHLC for all four
instruments added under `data/` (provenance in `data/README.md`). Live
figures reproduced on proxy, real weekly AND real daily before anything else.

**Where the losses are.** Over 2000–2026 QQQ's overnight share is ~29% of
variance, of downside semi-variance and of the worst-1% tail — but it is
regime-dependent in a way that matters: **long bears are intraday bears, short
shocks are overnight.** Dot-com's overnight share of the 1% tail is 23%,
GFC's 18%; COVID's is **78%**, 2015–16's over 100% (the gaps were the whole
event). The SPMO era runs materially more overnight than the 26-year
average (37% of variance, **48% of the 1% tail**). The strategy's own split
mirrors QQQ's (30% overnight, 37% on real instruments).

**Exposure into the worst gaps** (beta held into the event; "avoided" = the
loss LIVE did not take relative to that allocation):

| allocation | into worst-1% gaps | into worst-5% gaps | into worst-1% intraday |
|---|---|---|---|
| macro row only | 0.60 (LIVE avoided +0.95pp) | 0.89 (+0.55pp) | 0.23 (+0.36pp) |
| LIVE, vol target off | 0.47 (+0.52pp) | 0.88 (+0.49pp) | 0.33 (+0.99pp) |
| LIVE, trim off | 0.39 (+0.32pp) | 0.73 (+0.23pp) | 0.15 |
| LIVE, plain 30d estimator | 0.34 (+0.15pp) | 0.65 (+0.09pp) | 0.17 (+0.11pp) |
| **LIVE** | **0.29 → 0.27 next session** | **0.61 → 0.59** | **0.15 → 0.10** |

The vol target is the gap protector, the trim second; the fast overlay adds
beta into gaps, which is its job. **The book holds less than half the macro
row's beta into the worst gaps and does not sell after them** — beta change
into→after the worst gaps is −0.02 against an unconditional daily |change| of
0.08. Damage that follows a vol-target cut is intraday-shaped, not overnight.
This is protection, not delayed selling.

**Reaction lag, measured.** On the 20 worst gaps the live estimator is below
0.9 *before* the event in 18 (median 14 sessions ahead), below 0.7 in 14,
below 0.5 in 10 with 2 never. On the 20 worst intraday sessions: 20/20/18.
On the full worst-1% set (66 gaps), live is in place at 0.9/0.7/0.5 on
60/53/**37**, the plain 30d on 59/47/**31** with **18 "never"** at the deepest
cut vs live's 8. **This is where the max(10,30) estimator earns what it earns:
the deepest cut, in place, on the first gap of a new episode** — 2015-08-24
(0.74 in), 2016-06-24 and 2020-02-24 (1.00 in) are the misses that remain.
It is a classifier/estimator property, not an execution one.

**Execution-convention counterfactual** (decide at close, fill at the next
open, so the book never holds new weights through the gap):

| convention | proxy CAGR / Sharpe / MDD | S / H | real daily |
|---|---|---|---|
| **LIVE, fill at close** | 22.12 / 0.938 / −32.8 | 1.150 / 0.780 | 29.69 / 1.202 / −29.5 |
| fill at next open | 21.17 / 0.902 / −39.3 | 1.201 / 0.682 | 30.17 / 1.223 / −24.9 |
| one full session lag | 19.52 / 0.851 / −36.5 | 1.116 / 0.654 | 27.91 / 1.147 / −28.3 |

The difference is entirely overnight (−0.77pp/yr; intraday +0.02) and
**not systematic**: bootstrap P(≤0) = 0.79, sign reversed by era (holdout
−2.2pp/yr, SPMO era +1.2, real daily +0.4) and decided by about a dozen
sessions — 2015-08-24 alone is −16pp (a D→E flip at Friday's close before a
−7.98% gap), Brexit +7.3pp the other way. The one measurable harm is a **full
session of signal lag: −2.6pp proxy, −1.8pp real, at every cost level** —
the same figure the 09-07 execution-lag work found, now confirmed from the
overnight side. **Nothing argues for changing execution timing.**

Overnight-aware variants: 5 candidates + 4 sign-flips, exposure-matched.
Upweighting overnight variance loses monotonically. The sign-flip —
*downweighting* it — gains +0.01 Sharpe on both eras and both real harnesses
(P 0.03–0.05 at 60d blocks): small, the mirror of the hypothesis, consistent
with range_vol's finding that close-to-close is already the right estimator
in the bite region. Recorded, not proposed.

**On the estimator question the last three studies converged on.** The
interaction test found max(10,30) inside noise and COVID-dependent; the
recovery study found it costs −2.1pp/yr in recovery windows; this study finds
its benefit is real but narrow — **6 more of the 66 worst gaps with the
deepest cut already in place, 10 fewer "never"** — and, because those gaps
cluster in COVID and 2015–16, that is the same COVID dependence seen from the
other side. So the December decision is a defined trade, not a free
simplification: keep it and pay +13 rebalances/yr and ~2pp/yr of slower
recovery for a deeper cut on roughly one first-gap-of-episode in ten; or
revert to the plain 30d, which is statistically indistinguishable on every
harness, and accept a shallower cut on those few sessions. Nothing applied.

### Style / exposure attribution (2026-09-09) — the edge is the timing of exposure, and nothing else

Owner's question: does the strategy outperform after accounting for changing
Nasdaq exposure, momentum exposure, leverage and cash — timing skill, or
riding a style? `paper-track/style_attribution.py`; writeup in
`research_notes/style_attribution.md`. Fama–French daily momentum and 3
factors added under `data/` (provenance in `data/README.md`). Standing
figures reproduced; the harness's `run()` reproduced to 1e-15 by the
weight-recording copy used here. Candidate count 0 — this line measures.

**Static attribution.** Regressing LIVE's daily excess return on Nasdaq,
S&P and momentum (Newey–West): alpha **+13.4pp/yr [+6.6, +20.2]** on the
26-year proxy, +11.9 search, +12.9 holdout, +13.8 real. Momentum loading
β 0.29, worth under 1pp/yr. Sanity anchors: QQQ has alpha 0.00 / beta 1.000
on the Nasdaq factor in every era. So the alpha is real — but "alpha" here
is what a *static* model cannot see, and the strategy's exposure is not
static by design.

**The test that matters: hand the strategy's own exposure path to a passive
holder, one day late.** Realized exposure e_t from the harness weights
(core 1×, TQQQ 3×, QLD 2×, XLU ~0.5×), mean 1.245, range [0, 2.03]. Passive
P_path holds e_{t−1} in QQQ and the rest in cash — no information beyond
yesterday's exposure. That passive holder captures **20.1 of LIVE's 21.1pp/yr
excess return and 0.90 of its 0.94 Sharpe.** The residual is +0.95pp/yr
(Sharpe 0.16, P ≈ 0.2), and it is an exact identity: +2.5pp of same-day
execution value (acting at the signal close rather than the next) − 1.3pp
costs − 0.5pp leverage decay + 0.2pp XLU. **There is no selection residual.
Everything the design earns is the timing of exposure.**

| era | ē | (b) timing vs constant-ē holder | log-return CI (60d blocks) | P | ΔSharpe P |
|---|---|---|---|---|---|
| full | 1.245 | **+8.0pp/yr** | [+2.6, +18.4] | **0.004** | **0.001** |
| holdout 2000–2015 | 1.178 | **+10.3** | [+1.5, +25.7] | **0.013** | **0.006** |
| search 2015-11+ | 1.341 | +3.5 | [−3.8, +13.1] | 0.14 | 0.046 |

Placebo (same exposure values, timing destroyed by year-shuffle or 60d-block
resample, 1000 draws): actual path beats the placebo distribution at
**P ≤ 0.004** on the full proxy and holdout, P 0.004–0.010 on Sharpe in the
search era. Sign-flip (exposure mirrored around ē): full +19.1 → **−7.6**,
holdout +13.9 → **−19.1**. A real timing signal must lose when flipped; this
one loses hard.

**Three-way decomposition of the CAGR gap** (annualised log, pp/yr, exact):

| | gap vs QQQ | (a) average leverage | (b) exposure timing | (c) residual | gap vs SPY | index choice |
|---|---|---|---|---|---|---|
| **4bp, 26y** | **+11.6** | +0.6 (5%) | **+10.1 (87%)** | +0.9 (8%) | **+11.8** | +0.2 (2%) |
| 4bp holdout | +13.9 | −0.8 | +12.8 (92%) | +1.9 | +11.6 | −2.3 |
| 4bp search | +8.3 | +4.1 (49%) | +4.7 (56%) | −0.4 | +12.1 | +3.8 (31%) |
| 10bp, 26y | +9.7 | +0.6 | +10.1 (104%) | −1.0 | +9.9 | +0.2 |

Over 26 years **average leverage explains almost nothing** — 1.25× the
Nasdaq held constantly through 2000–02 and 2008 returns 9.35% vs QQQ's
8.72%. **Nor does "chose the Nasdaq"**: the index choice is worth +3.8pp/yr
since 2015 and −2.3 before it, net +0.2. In the search era — one bear and a
long levered bull — the gap splits ~50/50 between leverage and timing, which
is why the last decade alone cannot distinguish this design from a levered
Nasdaq holder, and why the holdout matters.

**Which rule produces the timing** (lag-1 (b), pp/yr): base classifier alone
+4.8 (P 0.08, and −0.3 in the search era); + vol target +5.1; + fast
overlay +6.1; + trim +6.6 (the only rule giving positive search-era timing,
+3.6 vs −0.9 without it); **LIVE +8.0, P 0.005.** Same ordering T > F > E
the interaction test found on Sharpe, seen from the attribution side.

**Timing value vs execution delay** — the number that ranks execution above
every research idea of the week: (b) at lag 0 / 1 / 2 / 5 / 10 sessions =
+10.6 / +8.0 / +6.6 / +6.0 / +4.0pp/yr. The first day of delay costs
2.5pp/yr. The live book, trading at 15:55 on the signal session, is on the
lag-0/lag-1 boundary; a morning routine would sit on lag-1.

Where the timing lives: overwhelmingly in the worst quintile of market
quarters (state F alone accounts for more than all of it), and it is
*negative* in 2010–19 (−4.6pp/yr) — positive in every decade that contained
a bear. That is the same "pays in bears, costs in corrections" profile the
recovery study measured event by event.

### Volatility estimator reverted to plain 30d — APPLIED 2026-09-09 (owner decision; freeze lifted for this change)

`VOL_ESTIMATOR_MAX_ENABLED = False` in `state.py`; `realized_vol_live()` now
returns the plain 30-day realized vol. The max(10,30) code path is kept and
`consistency_check.py` asserts it still behaves correctly when re-enabled,
so this is a flag flip, not a deletion. `improvement_search.build()` now
honours the flag, so `vol_live` in every harness IS the live estimator.
Both live Routines and this file updated; standing figures regenerated
through the harness and reproduce the interaction test's `F T —` cell
exactly.

**Why.** Three independent studies on 09-08/09 measured the max(10,30)
estimator from different angles and agreed:
- *Overlay interactions:* +0.026 Sharpe with a bootstrap CI spanning zero
  at both block lengths; its **entire edge is COVID 2020** (+0.471 inside,
  +0.013 with it dropped) and it is negative inside dot-com and 2022; it adds
  **+13 rebalances/yr** (68 vs 55) for zero CAGR. `F T —` (LIVE with the
  plain 30d) was the one cell statistically indistinguishable from LIVE on
  the full proxy, both eras and real rows.
- *Recovery study:* a certain **−2.1pp/yr of recovery-window return**, CI
  [−3.3, −1.1], from holding the multiplier down longer after troughs.
- *Overnight/intraday:* its real benefit is narrow — the deepest cut (0.5)
  already in place on **37 vs 31 of the 66 worst-1% gaps**, "never" 8 vs 18,
  and those gaps cluster in the same COVID / 2015–16 windows.
So the decision was a defined trade — a deeper cut on roughly one first-gap
of a new episode in ten, against more churn and slower recovery — and the
owner took the simpler side.

| | 26y proxy | S / H | rebalances/yr | real weekly |
|---|---|---|---|---|
| max(10,30), live 09-07..09-09 | 22.12 / 0.938 / −32.8 | 1.150 / 0.780 | ~68 | 30.67 / 1.260 / −25.3 |
| **plain 30d, live from 09-09** | **22.15 / 0.912 / −33.3** | **1.100 / 0.769** | **~55** | **31.40 / 1.248 / −25.0** |

Effect on holdings: none today — 30-day vol 19.75%, multiplier 1.0 under
either estimator, A row 50/50, no orders. The two estimators only diverge
when the 10-day reading runs above the 30-day, i.e. in the first days of a
new volatility episode.

**Ranking.** This was the only change with evidence behind it. The VXN–VIX
gap tilt remains recorded, not applied (return-positive, Sharpe inside noise,
holdout worse, edge gone at 20bp). The nine studies otherwise argued for
leaving the design alone and ranking execution discipline above any
indicator: the design's timing value falls 10.6 → 8.0 → 6.6pp/yr at 0 → 1 → 2
sessions of delay.

### Breadth and rates as regime inputs — tested 2026-09-10, NOT applied (breadth rule APPLIED 2026-09-19 as half of the state-D gate, owner override — see Part I "State D gate")

Prompted by an outside manager's 09-09 downgrade (breadth: 192 NASDAQ yearly
lows vs 35 highs; rates: ~2/3 hike odds, rising 10y, oil at a May high). Two
independent lines under `research_notes/BRIEFING.md` (+ addendum), both
reproducing the standing figures first, trailing-252 causal thresholds, six
rule families each, exposure-matched live controls, circular block bootstrap,
sign-flip placebos, candidate counts reported.

**Rates (`rates_signal.py`, `research_notes/rates_signal.md`): clean
negative.** 9 FRED series (20/60d ΔDGS2, ΔDGS10, ΔDFII10; 10y−2y level and
change; 60d Δlog WTI) × 2 signs × 6 families = 108 candidates. The manager's
sign is right (rising-rate rules beat their mirror in all 9 series) but the
size is negligible: nominal-yield rules +0.004..+0.019 Sharpe at matched
exposure, P(≤0) 0.22–0.45, every CI through zero; curve-slope rules negative
in both signs; oil nil. The one larger point estimate (10y TIPS real yield,
+0.046, 2004+ only) collapses to −0.002 (holdout −0.027) under FRED's actual
one-day publication lag. Mechanism: fast-rising yields precede LOWER forward
QQQ vol and no worse forward return than the middle quintile. Harness
cautions recorded: `downturn_review.exposure_control()` benchmarks the
macro-only design and flattered every candidate by ~+0.15 Sharpe (the script
carries a bisection over the true live function); tilt variants cannot be
exposure-matched because the vol-target cap never levers up.

**Breadth (`breadth_signal.py`, `research_notes/breadth_signal.md`): clean
negative on everything requested.** Proxies: QQEW/QQQ and RSP/SPY relative
strength (20/60d, vs own 50/200d SMA), a fixed-basket 30-name new-highs minus
new-lows (survivorship-biased, illustration only), fraction of nine sector
ETFs above 200d/50d; 45 new `data/<SYMBOL>_daily.csv` with provenance in
`data/breadth_provenance.md`. 88 requested candidates: every gate/tilt/
confirmation/replacement is inside noise at matched capital or worse than
live (best: qqew_60 de-lever 50%, CI [−0.055, +0.204], P 0.12, −0.4pp/yr);
the sector and highs-lows proxies that match the manager's argument fail
every control. Today's reading: Nasdaq-100 equal-weight is LEADING (qqew_60
pct 0.82), so even the surviving rule would be off.

**One post-hoc rule surfaced (1 of 170, scope chosen after the ladder) —
RECORDED, NOT APPLIED.** "Effective state D and 60-day QQEW/QQQ relative
strength in its trailing bottom quintile → D row to cash." On the same
4,800 rows (2007-07+): live 26.09 / 1.006 / −33.6 (S 1.103 H 0.876) →
31.71 / 1.218 / −28.5 (S 1.332 H 1.065); vs a constant-D capital match
+0.205 / +0.178; bootstrap CI [+0.067, +0.335] P 0.000 at both block
lengths; LORO all ≥ +0.16; real weekly 37.67 / 1.490 / −22.0 (13 gated
weeks at −4.3%/wk vs +2.35%/wk on the other 66 D weeks); sign-flip, QQQ
momentum and vol placebos on the same D rows fail; lag placebo decays
monotonically; random episode re-placement P 0.003. Against it: post-hoc
(1/170), 8 of 40 episodes carry 68 of 86pp, window sweep non-monotone (10d/
20d fail, 60d best of seven), RSP/SPY analogue weak in holdout, holdout is
2007+ only (dot-com untested), and it is a timing rule in a project where
~300 timing variants have failed. Classification: plausibly real, evidence
not sufficient to act. Standing instruction: freeze the rule exactly as
stated as a PRE-REGISTERED hypothesis, track it forward on the paper track,
and source a Nasdaq-100 equal-weight history covering 2000–2002 before any
re-test. Not a change candidate until then.

**2000 extension (`breadth_dgate_2000.py`, `research_notes/breadth_dgate_2000.md`,
2026-09-10): the longer history adds NO positive evidence.** A point-in-time
equal-weight Nasdaq-100 was rebuilt from the QQQ Trust's audited 1999–2006
schedules, but only 28–33% of the 2000–2002 members have price history
(45–52% for 2003–2006) — survivorship-biased, illustrative only.
Survivorship-free fallbacks (Composite/NDX, Russell 2000/NDX, NYSE/NDX)
reproduce the 2007+ SEARCH-era gain but not the holdout gain (+0.01..+0.09
vs +0.178 for QQEW), and on the full 2000+ rows their holdout deltas vs the
constant-D control are +0.012 / +0.020 / +0.051. Dot-com does not test the
rule at all: effective state D existed on 6 days in 2000-07..2003-03 and on
zero days in 2001–2002; no proxy's gate fired on any of them. The 2003–2006
slice shows no effect (−0.006..0.000). Window sweep is still not smooth (60d
remains the best of seven); the S&P analogue and the Nasdaq fallbacks are
equally holdout-weak; only QQEW/QQQ itself shows a holdout gain, on an
8-year window with 65 gated days. Candidate count behind the rule: 224.
**Verdict: pre-register only. Do not apply, not at half depth.** Today's
readings have the rule off (QQEW/QQQ pct 0.82; effective state A).

**Independent replication (outside study, 2026-09-19; not in this repo —
its `fresh_d_study.py` / `fresh_d_verify.py` and outputs were shared as a
report, baseline pinned to commit 65cf838).** A separately written
vectorized executor (asserted against `state.py`'s rebalance predicate;
baseline 22.21 / 0.914 / −33.58 vs our 22.18 / 0.913 / −33.6) scanned 79
signals × both polarities × three D branches (495 portfolios, 20 constant-
QLD/cash controls) and its family winner was THIS rule, exactly as
pre-registered. On its own conventions (excess-of-cash Sharpe; QQEW from
2006, missing observations leave D unchanged): proxy 25.72 / 0.976 /
−29.88 vs live 22.21 / 0.839 / −33.58, nearest constant-D control (90%
QLD) 21.78 / 0.845 / −31.99; **actual ETFs on a DAILY harness** (Yahoo
adjusted SPMO/TQQQ/QLD/XLU, BIL then BOXX, 2015-10..2026-08) 37.92 / 1.365
/ −24.48 vs live 31.42 / 1.117 / −32.89, nearest control (85% QLD) 30.64 /
1.147 / −29.68. Two stresses this repo had not run, both survived: one
extra session of signal lag 23.13 / 0.893 / −33.82 vs lagged live 19.74 /
0.759 / −36.80; 20bp one-way cost 19.01 / 0.752 / −33.43 vs 16.18 / 0.640 /
−37.00. An expanding-window forward replay (selection at 2010/13/16/19/22/
25 on preceding-history Sharpe, holdings carried across boundaries, costs
included) gives 29.37 / 1.078 / −30.85 vs live 26.98 / 0.963 / −33.58 over
2010–2026, five of six windows up, 2013–15 down — a changing-rule process
(10/30 cross → QQEW ratio SMA100 → 100d RS → 60d RS), not one fixed rule.
Its DMA runners-up (SMA20 ≥ SMA60 → cash, price ≥ SMA100 → cash, within
2% of the 200d → cash) point the same "fresh, unconfirmed break is the bad
part of D" direction that `d_substate_fresh.py` found independently the
same day. The study states its own limits and they match ours: selection-
biased family winners, no multiple-search correction, post-selection
bootstrap intervals, dot-com untested. **Classification unchanged:
plausibly real, evidence not sufficient to act; replication of a known
hypothesis is not an independent sample.** The forward test is the
instrument; nothing here shortens it. (Its remark that earlier repo scripts
"canceled costs" was checked: `monthly_returns.simulate` and
`d_substate_fresh.py` subtract 4bp × turnover from each day's return, and
the baselines agree to 0.03pp of CAGR.)

**Anatomy (`dgate_anatomy.py`, `research_notes/dgate_anatomy.md`, 2026-09-11)
— raised from "pre-register" to CANDIDATE (forward test with a mechanical
decision; still NOT applied, not at half depth).** What the gate is: 40
gated runs / 124 days inside 23 of 71 D episodes on the 2007+ rows; the
entire +83pp gain is the D→E breakdowns (22 runs, +97pp) against −12pp on
the D→A recoveries; 7 of the 8 largest runs end 1–2 sessions before the
200d break. Top 8 runs = 81% of the gain; 14 of 40 lose. Mechanism: on all
727 D days, bottom-quintile breadth → P(next state E/F) 0.54 vs 0.05–0.27
in the middle buckets, forward-20d QQQ −1.9% vs +2.3..+4.9%, forward vol
29.7% vs 15.6–18.2%; episode-level permutation P 0.003–0.007. On A days
the same bucket is inert (next-day +6bp), so the D-vs-A asymmetry is 99%
forward-return difference, 1% exposure (live beta 1.59 vs 1.64). Not
distance-to-200d (breadth separates the QLD leg inside both gap halves;
gap200 placebo gates fail the holdout). Robustness: lag 1 +0.170/+0.148 vs
const-D (S/H), lag 2 +0.148/+0.041 — the holdout runs are 1–3 days long,
so it needs same- or next-day execution; 20bp cost still +0.175/+0.152;
episode-block bootstrap (71 episodes) CI [+0.080, +0.321] P<0.001; 2 of 33
rolling 3-yr windows negative; a continuous ramp clip((pct−0.2)/0.3) keeps
the whole edge (S 1.337 H 1.073) and fades monotonically as it flattens;
four mechanism-consistent redefinitions (20+60d, 120d, vs 200d SMA,
cap−EW z-score) all positive both eras. Honest holdout: 10 gated episodes,
the gain rests on four single breakdown days (2015-08-20, 2008-01-02,
2011-08-02, 2010-06-28 = +32pp of +32); vs const-D CI [+0.026, +0.362]
P 0.009, but vs LIVE the log-return CI touches zero ([−0.60, +8.79],
P 0.050). **Forward test EMBEDDED 2026-09-11 as measurement:**
`paper-track/breadth_tracker.py` (the study's own `trailing_pct`; reproduces
the research reading for 2026-09-04, pct 0.867, from both Yahoo and Robinhood
data) is called by both Routines after all trading and reporting steps; every
session reports the percentile, every effective-state-D day is logged to
`data/dgate_forward_log.csv` with the next session's QLD/QQQ return, and a D-
day report entry carries one informational line (bucket, historical breakdown
rate, distance to the 200d). No weight changes; the decision is the owner's,
by the pre-registered rule. Pre-registration spec is in the note: exact rule, `trailing_pct`,
per-D-day log fields, decision after 8 gated runs or 48 months (primary:
gated-minus-ungated next-day QLD leg negative at P<0.05 under a circular-
shift null; secondary ≥5 of 8 runs negative), early-fail conditions, no
parameter changes. Candidate count behind the rule: 240. Today: pct 0.87,
state A, rule off.

**Transition model (`dstate_transition_model.py`,
`research_notes/dstate_transition_model.md`, 2026-09-11): the probability
question answered; no rule.** Label = does a D episode break down (E/F) or
recover (A); 727 D days / 71 episodes / 19 breakdowns on the 2007+ rows,
934 / 88 / 25 on the 2000+ rows with the composite proxy; episode-grouped
10-fold CV, out-of-fold only. The all-feature logistic beats the bucket
table as a probability (log-loss 0.462 vs 0.506, AUC 0.79 vs 0.67; time-
ordered forward split preserves the ordering) but the ENTIRE gain is
distance to the 200d — near-tautological for a label defined by reaching
the 200d; without gap200/gap50 the model equals the bucket table, and the
other nine features (vol, vol pct, vol ratio, 20d return, fast state,
days-in-episode, gap50, DGS2 change) flip sign in 15–45% of episode-
bootstrap refits. As a POLICY it is dominated by the one-feature gate:
cash-when-P>p* gives +0.185/+0.004 .. +0.041/+0.110 (S/H vs const-D)
against the gate's +0.205/+0.178; the bucket table's own out-of-fold P at
p*=0.4 reproduces the gate exactly; intersecting or unioning model and
gate moves it inside the gate's bootstrap interval; on the 2000+ sample
every model policy has a negative holdout. The model predicts WHICH
episodes break; the gate's money is THE DAY they break, and the feature
that knows when only knows it once the loss is small. Today's hypothetical
first D day (breadth pct 0.90, gap200 +8.8%): P(breakdown) 0.03
[0.004, 0.13] vs bucket base rate 0.30. Candidate count unchanged at 240.

**QQEW DMA overlay (`qqew_dma_overlay.py`,
`research_notes/qqew_dma_overlay.md`, 2026-09-11): the live classifier run
on the equal-weight ETF itself — clean negative on every overlay; the
descriptive picture is the deliverable.** state.py's six-state machine,
fast read and extension gaps computed on QQEW and on the QQEW/QQQ ratio,
2006-05+ (reproduces all 6,575 harness states on QQQ, 0 mismatches). QQEW
ECHOES the index: effective-state agreement 83.1% (κ 0.70), QQEW worse on
11.9% of days, better on 5.0%; downgrades come earlier on 38% of the 121
events (median 0, mean −2.2 sessions; D→E earlier 65%, median −2),
upgrades later on 34% (D→A later ~50%, mean +4..+5); cross-correlation of
rank changes 0.42 at lag 0 and ≤0.08 at every other lag. Event study:
"QQEW downgrades while QQQ holds" (80 events) carries no forward
information (20d QQQ +1.57%, P 0.65), against the pre-registered pct<0.20
flag on D days (−1.91%, P 0.036; live −3.99%, P 0.007). Overlay ladder
(18 candidates, cumulative 258): confirmation (worse-of / downgrade-only),
QQEW-only classifier, divergence as vote / D-gate / block / de-lever, QQEW
gaps as trim inputs, ratio-state gates — 0 of 16 stand-alone variants pass
both eras; the divergence D-gate is −0.200 Sharpe [−0.358, −0.049] against
the percentile gate on identical rows, and the two flags overlap on only
33 of 124 D days (Jaccard 0.15): a LEVEL condition (equal-weight already
below its average) is not the DRIFT condition (equal-weight falling behind
over 60 days), and only the drift marks the pre-break days. Today: QQEW
flipped to D on 09-10 while QQQ holds A — the uninformative event type;
pct 0.82, gate off. No change.

**QQEW volatility as a vol-target supplement (`qqew_vol_supplement.py`,
`research_notes/qqew_vol_supplement.md`, 2026-09-11): clean negative.**
Target, cap and lookback unchanged; only the estimator input varied. Equal-
weight vol is a 0.975-correlated copy of QQQ vol that reads LOWER in every
mega-cap-led stress (2018 Q4, 2020, 2022), so max/blend/replacement de-lever
less exactly when live should: −0.01..−0.04 Sharpe, bootstrap CIs at or
below zero on both eras and real rows. Dispersion (vol of the QQEW−QQQ
return) rises WITH the worst gaps, not before them (spread percentile
0.41→0.37 going in); adding it is a leverage dial (Sharpe flat ±0.02, fails
the exposure control) with a recovery cost of −4.7..−9.4pp/yr because
dispersion stays high for months after troughs. The spread-percentile boost
is beaten by its own sign-flipped placebo. The one both-era pass, max(10d
QQEW, 30d QQQ), is the reverted max(10,30) in different clothing: return
correlation 0.998, COVID-only (+0.357 alone, +0.004 dropped), +10
rebalances/yr, −2.7pp/yr in recoveries. Nine candidates, zero survivors;
the single-index 30d QQQ estimator stands. Cumulative candidates: 267.

### State D sub-state, fresh search — tested 2026-09-19, NOT applied

Owner asked for a third look at splitting state D, "start fresh, ignore the
previous finding, test various DMA lines and other concepts"
(`paper-track/d_substate_fresh.py`, `research_notes/d_substate_fresh.md`,
full log `d_substate_fresh_run.log`). The grid was built to find something:
**890 candidates** — 61 a-priori binary rules (price vs 10/20/30/100/150d
SMA, gap buckets, SMA slopes 20/50/100/200 over 5/10/20 sessions, 20/50,
20/100, 50/100 crossovers, the live fast 20/100 read, EMA variants, episode
age, depth vs 50d/200d, realised-vol regime, 252d drawdown, RSI(14), down
streaks, 20/60d momentum, range expansion, QQQ/SPY relative strength, 3m
T-bill change, VIX level/percentile/change) × rule-true/rule-false × five
actions (D → cash, 100% SPMO, 50% QLD/50% cash, 50% QLD/50% XLU, and the
A row 50/50 — the upside direction), plus 28 two-rule AND/OR pairs. Both
harnesses: 26y proxy (standing 22.18/0.913/−33.6 reproduced) and real
DAILY instruments 2015-11..2026-09 (29.66%/1.145/−32.9%, asserted equal
to `monthly_returns.simulate` day by day).

**Result: negative.** 278 of 890 pass "Sharpe up in both eras", but that
number is empty — the XLU action passes on almost any split because the
flat row "D → 50% QLD/50% XLU every day" is itself +0.111/+0.029 (a row
change rejected on isolated validation in August, not a sub-state), and
the A-row action is a flat +0.016 both eras on ~every split (a leverage
dial, no timing content; its whole column's permutation null 95th is
+0.017). **Whole-grid max-statistic permutation (200 circular shifts of the
D-day flags): null best-of-890 full-Sharpe gain median +0.101, 95th
+0.165; best real candidate #335 "D and EMA20 still above EMA50 → cash"
+0.157, p = 0.070; both-era statistic +0.127 vs null 95th +0.132,
p = 0.050. Zero of 890 clear 0.05.** #335 run through the survivor
diagnostics anyway: exposure/beta controls and leave-one-regime-out pass
(+0.13..+0.18), but the threshold is a cliff (±1% on the EMA cross →
−0.05..−0.08; the SMA20/50 analogue −0.008), the next-day profile is
U-shaped not monotonic (quintiles +39/+52/−30/−6/+31 bp), **the same rule
on an SPY core reverses sign** (dS_S −0.100, dS_H −0.188), the log-return
bootstrap spans zero (P 0.19), and real weekly CAGR falls 31.35% → 29.10%.
Its money is 25 D→E episodes (+110.6pp) against 63 D→A episodes
(−65.5pp), 2003 alone −22.2pp.

Two things learned that are worth more than the verdict: (1) **D's losing
days are the fresh break, not the deep one** — every "pullback has
deteriorated" flag (gap50 < −6%, dd252 < −10%, RSI < 30, EMA20 < EMA50,
fast read E/F) marks D days on which the QLD leg does *well* (+44 to
+276 bp/day); the negatives sit on the first sessions after the 50d break.
"Deteriorating → de-risk" has the sign backwards, and the only splits that
gain amount to selling the first days of every D episode — the behaviour
the fast re-entry overlay exists to avoid. (2) **No D half wants more
leverage than QLD** (best A-row split +0.019/+0.016 at 22.71%/0.930).

**D stays 100% QLD.** Third independent negative on this question, from a
different direction than the first two. Cumulative candidates: 267 + 890.
Adoption of anything here would need (i) a pre-registered rule confirmed
on live D episodes that did not exist when it was found, (ii) a plateau
not a cliff, (iii) the same sign on SPY or a stated Nasdaq-specific
reason, (iv) whole-grid p < 0.05 and a log-return CI excluding zero,
(v) real-instrument CAGR that does not fall — and the owner's decision.

### State D pairs and a tree of special cases — tested 2026-09-19; research verdict negative; row #10 APPLIED the same day by owner override (Part I "State D gate")

Owner asked whether two of the five D-day rules from the outside study
(breadth QQEW/QQQ 60d bottom quintile; QQQ SMA20 ≥ SMA60; QQQ ≥ SMA100;
QQQ < 2% above SMA200; 10d/30d vol ratio > 1.5) could be combined, and then
whether D could be a tree — D1 default 100% QLD, D2a/D2b/… named special
cases that go to cash. Pre-registered before any result: 41 candidates
(5 singles, 10 pairs × AND/OR, all 16 unions of 3–5 rules), action on a
flagged D day = cash, 21 constant-D exposure controls, one permutation over
the whole grid. Script `paper-track/d_pair_test.py`, write-up
`paper-track/research_notes/d_pair_test.md`. Harnesses imported from
`d_substate_fresh.py` (standing 22.18%/0.913/−33.6% and real daily
29.66%/1.145/−32.9% asserted). Zero-rate Sharpe throughout.

**Overlap.** Breadth shares almost no days with the other four (Jaccard
0.10–0.12). SMA20≥SMA60 and px≥SMA100 are one signal twice (Jaccard 0.47).
Vol-ratio (34 days) sits inside the others. But in money terms every rule's
gain is the same two episodes, Oct-2018 and Feb/Mar-2020, and all five leave
the same next floor (breadth and vol-ratio both −24.7% on 2025-02-18→04-07;
gap200 −24.6% on 2020-02-21→03-20). The near-identical max drawdowns in the
outside table are one dodged episode and one shared floor, not five
independent risk controls.

**Pairs.** Only two combinations containing breadth beat breadth in both
proxy eras, by +0.005–0.007 Sharpe (noise). Best pair by full Sharpe,
breadth OR gap200<2% (proxy 25.74%/1.077/−28.5%; real 37.75%/1.484/−19.4%):
+0.078 search, **−0.045 holdout**, bootstrap vs breadth P(≤0) 0.43 proxy /
0.11 real, drop-SPMO-era −0.045, 20 bp −0.016, SPY +0.070/−0.003. Every AND
pair is below its better member. Whole-grid permutation of "combination
beats its best member in both eras": null 95th +0.043, best real +0.024,
**p = 0.186**. Grid gains that are significant (p 0.004) are breadth itself,
already pre-registered.

**Tree.** Best union breadth|gap200|volratio: S +0.086 / **H −0.026** vs
breadth alone; real 37.77%/1.495/−19.4%. Per-case marginal accounting:
breadth is the only case that earns its place (85 unique days, QLD −32 bp/day
search, −28 bp holdout; dropping it costs Sharpe in both eras). gap200<2% is
a search-era case (unique days −40 bp in 2015+, **+21 bp in 2007–15**;
dropping it raises holdout +0.031). Vol-ratio is a duplicate (16 unique
days, ±0.02). SMA20≥SMA60 and px≥SMA100 are harmful as exit cases: their
unique days are the healthy-pullback days, QLD **+177 / +63 bp/day** (t 3.8 /
2.4); dropping each raises search Sharpe +0.190 / +0.134. Full 5-case tree
−0.126 / −0.070 vs breadth. Post-hoc per-case sizing (cash vs half) rescues
nothing (best holdout 0.867 < breadth 0.872).

**D stays 100% QLD; the breadth gate stays under its pre-registered forward
test unchanged.** No pair or tree adds to the single breadth rule on its own
terms. Cumulative candidates: 267 + 890 + 41 (+21 controls, 8 post-hoc
sizing variants reported outside the permutation).

### State E pairs and unions — tested 2026-09-19, no rule applied; E row simplified to 100% cash the same day (owner decision)

Owner asked for the D pair test to be repeated on state E. `paper-track/
e_pair_test.py`, write-up `research_notes/e_pair_test.md`. Baseline = the
CURRENT live design with the D gate (proxy 25.74%/1.077/−28.5%, real daily
37.75%/1.484/−19.4%, both asserted). 82 pre-registered candidates: the five
D-study rules (gap200 re-thresholded to "more than 2% BELOW the 200d", since
every E day is below it) as singles, AND/OR pairs and unions, × two action
families — CASH (flagged E day → 100% BOXX) and RISK (unflagged E day →
100% SPMO) — plus 22 constant-E controls. No rule was degenerate; the full
grid ran.

**Result: nothing.** The entire constant-E ladder (all cash → all XLU → all
SPMO on every E day) spans 0.013 of full-period Sharpe, which is the ceiling
on any E-row rule; live 50% XLU sits within 0.003 of the best point. Best
candidate (CASH: SMA20≥SMA60 OR volratio>1.5) is +0.011 vs live, bootstrap
P(≤0) 0.11 proxy / 0.20 real, lifetime gain +5.8 pp of which +4.8 is
Aug–Sep 2015. Whole-grid permutation: full-period p 0.495, both-era p 0.259,
combination-over-best-member p 0.383 / 0.712. The RISK family deepens the
proxy drawdown to −33/−34% and the real one to −23.9% and loses the holdout
(breadth OR gap200<−2%: −0.049; LORO negative in every drop). Power: 32
proxy / 13 real E episodes; an effect under ±0.02 Sharpe cannot be resolved,
and the whole feasible range is 0.013.

**E stays 50% XLU / 50% BOXX** was the study's verdict; later the same day the owner chose to simplify E to 100% BOXX on the study's own control ladder (Part I "State E → 100% cash"). Third negative on E substates (after
`substate_research.py` and `de_substate_search.py`). Not a forward-test
candidate. Cumulative D/E candidates: 267 + 890 + 41 + 82.

### State E outcomes: break vs reversal, what the market data said — explored 2026-09-19, descriptive only

Owner asked whether the E episodes that broke to F look different at entry
from the ones that reversed. `paper-track/e_outcome_explore.py`,
`research_notes/e_outcome_explore.md`. 32 completed E episodes on the
26-year QQQ history, 16 BREAK (exit F) / 16 REVERSAL (exit D/A); real era
13 (5/8). 27 quantities × three timings (entry, 10-session approach, mean of
E sessions 1–3): VIX level/pct/change, VXN and VXN−VIX, 2y/10y/3m levels,
slopes and changes, QQEW/QQQ and RSP/SPY breadth, distance below the 50d and
200d, the 50–200 spread and its change, drawdown from the 252-day high,
prior return, realised vol and vol ratio, time in A, prior state, days since
F, QQQ/SPY relative.

**At entry the two futures are indistinguishable.** Over the 41 pre-entry
columns the label-shuffle permutation of max |AUC−0.5| gives p = 0.70 (real
max 0.21, null median 0.23, 95th 0.33); LOO logistic AUCs 0.51–0.55. VIX,
VXN, rates, breadth levels, vol and regime history all sit at AUC 0.46–0.56.
The only robust difference is the path INSIDE E: breaks are still falling on
session 3 (entry→session-3 return −1.0% vs +0.6%, AUC 0.19, p 0.003) and end
~5% lower over ~16 sessions vs ~7 — the outcome unfolding, not a
precondition. The mechanical 50–200 spread sorts only the tails (2020-03
reversed from a 10.6% spread; 2003-01 and 2008-06 broke from <0.1%), AUC
0.41. Weak leanings (breadth approach AUC 0.71 on 22 episodes, entry depth
0.36) are inside the multiple-comparison null. Power: single-feature MDE is
|AUC−0.5| ≈ 0.20. **Nothing proposed**; consistent with the day-level E
studies. Cumulative D/E candidates unchanged (this was descriptive).

**Parts II–III (same day).** Inside E at sessions 3/5/10 the survivors'
break rate rises 0.50 → 0.56 → 0.62 → 0.65 purely by survivorship; the only
separating feature at 3/5 is depth below the 200d (permutation p 0.18 /
0.49, zero correlation with the next-20-session return), nothing by 10;
VIX/VXN, rates, breadth: non-price permutation p 0.91 / 0.59 / 0.96. Two
owner hypotheses then tested as small pre-registered rules: (a) **hold
100% SPMO for E sessions 1..k then cash**, k = 2/3/5, on the current design:
proxy Sharpe −0.017 / −0.025 / −0.023 vs live, holdout down at every k,
MaxDD deeper on both harnesses; real k = 2 +0.014 rests on three 1–2-session
reversals (bootstrap P(≤0) 0.20). Raw ingredient: QQQ over E sessions 1..k
pooled −0.04 / −0.33 / −0.11%. (b) **carry the D row (QLD) into E for k
sessions after a D → E cross**: a no-op under the live design — all 25 D→E
crosses in 26 years had the last D day gated (23 by gap200 < 2%, which is
near-mechanical since E entry needs price below the 200d; 2020-03-09/11 by
breadth 0.13/0.01), zero ungated in either era. As a counterfactual on the
retired 2026-09-09 design (no gate, E 50% XLU) the k sweep 1..10/all beats
k = 0 on full-period proxy Sharpe for 0 of 8 k, loses the holdout at every
k, permutation p 0.68; real k = 2 +0.036 is the same three short reversals
(P(≤0) 0.16). QLD over E sessions 1..k is negative in every break episode.
**E stays 100% cash from session 1; the D gate already performs the D → E
hand-off.** Candidates this line: 3 + 8 (counterfactual). Cumulative D/E:
267 + 890 + 41 + 82 + 11.

### Extension trim destination: SPMO instead of cash — tested 2026-09-20, NOT applied

Owner asked whether the trimmed A-row exposure was ever moved into SPMO
rather than BOXX. It had not been (every trim variant on record frees
weight to cash). `paper-track/trim_destination_test.py`,
`research_notes/trim_destination_test.md`. Baseline = current live design
(D gate, E cash; proxy 25.46%/1.071/−27.0%, S 1.399 H 0.825; real daily
37.30%/1.475/−18.6%, asserted). Six pre-registered A-row schedules at
1/2/3 votes: TQQQ-first never cash (75/25 → 100/0 → 100/0), TQQQ-first then
half cash, TQQQ-first then all cash, freed weight split SPMO/cash, core at
any vote, core then cash steps (100/0 → 50/0/50 → cash).

**Result: cash is the right destination.** Five of six are worse than live
on every slice (proxy full Sharpe 1.023–1.049 vs 1.071; holdout 0.787–0.804
vs 0.825; real 1.428–1.455 vs 1.475) and worse than the live design
flat-levered to their exposure (−0.013 to −0.048); the more core held at
2–3 votes, the worse. The sixth, core only at 1 vote then cash, is within
0.01 of live everywhere (1.079 / S 1.405 / H 0.834; real 1.477, CAGR
−0.31 pp), bootstrap P(≤0) 0.21 proxy / 0.47 real, permutation over the six
p = 1.00 (real gain +0.008 vs null 95th +0.122 — below the null minimum),
reverses under a one-session lag (search −0.017, real −0.023) and at 20 bp
(−0.02 to −0.03). **Why:** the trim fires on days when the core's own
next-session return is at or below cash on every harness and rung (proxy
core bp/day at 0/1/2/3 votes +9.1 / −0.8 / −2.0 / −3.9; SPMO +9.5 / +2.0 /
−1.7 / −1.0; cash +0.8), so there is no unlevered drift to capture. Distinct
from the state-A-confidence rejection (core on the best A days cost Sharpe
because those days carry drift); here core on the worst A days earns
nothing because they do not. Cumulative: +6 candidates.

**S6 anatomy (same day, Part II of the same note; +24 neighbour cells).**
Owner asked for a closer look at the one near-live schedule. Decomposed:
the 1-vote SPMO rung alone is −0.000 F / −0.005 S / +0.002 H, real −0.012,
real CAGR −0.67 pp; the 2-vote 50/0/50 rung alone is +0.005 / +0.008 /
+0.003, real +0.011 — S6's +0.008 is the 2-vote rung, and it is a variance
effect (proxy sd 150.2 → 148.5 bp/d, mean unchanged), not return (−0.89 pp
proxy, −2.48 pp real over the whole history). Its MaxDD gains are four
sessions in Dec 2004 and ONE session on the real rows (2021-11-19). 1-vote
core next-session return: search +4.7 bp/d (t 0.5), holdout −4.9 (t −0.5)
— signs disagree, neither with confidence. A 5×5 neighbour grid (1-vote row
× 2-vote row, cash at 3) is a plateau of trim DEPTH, not of the core
destination: marginals are monotone in cash (1-vote 50/0/50 +0.022 >
75/0/25 +0.016 > 100/0/0 +0.007 > live +0.005 > 75/25/0 −0.003), every cell
that keeps TQQQ at 1 vote fails the holdout, and the best cell (50/0/50 →
cash → cash: 1.103, S 1.426, H 0.860, real 1.501) is the known 1/.5/0/0
depth with the levered leg dropped first. Permutation over the 24: vs live
p 0.021, vs matched control **p 0.066**. Threshold shifts: both-era positive
only at 0/+1/+2 pp, a point on the loose side. S6 bootstrap P(≤0) 0.20
proxy / 0.49 real; reverses under lag (search −0.017, real −0.023) and 20 bp
(−0.02 to −0.03); turnover +12%. **Honest one-liner: S6 is a slightly
deeper trim that drops the levered leg first; the core as a destination adds
nothing in either era.** The surface is the trim-depth monotonicity already
recorded under "Leverage under the trim" (deeper is better, ⅓ was the
deliberate non-corner pick). Not applied.

**DEEP, the grid's best cell (Part III, full battery).** A row 50/50 → 1
vote 50% SPMO / 50% cash → 2 and 3 votes cash (exposure 2.0/0.5/0/0 vs live
2.0/1.33/0.67/0). Proxy 25.81% / 1.103 / −26.6% (S 1.426, H 0.860, exposure
59.9%); real daily 37.30% / 1.501 / −17.8% at 44.8 reb/yr (live 37.30% /
1.475 / −18.6% at 45.3) — **identical CAGR, +0.026 Sharpe, 0.8 pp shallower
drawdown**, cross-checked by two independent loops. Per-year real: the two
big years cancel (2020 −11.7, 2023 +10.9); 2017 +4.3, 2021 +3.6, 2019 +2.0
against 2024 −2.4, 2025 −2.3, 2026 −1.6, 2018 −1.2; 2015/2016/2022 exactly
zero (no vote days). **Passes:** both eras, the exposure-matched control on
both harnesses, LORO (+0.022 to +0.041, sign kept in every drop), 20 bp
(+0.007 to +0.019 — it trades less). **Fails:** block bootstrap (best P(≤0)
0.117 proxy / 0.277 real, no CI excludes zero), the Part II permutation vs
control (p 0.066), and a one-session execution lag (search −0.031, real
−0.040). Time fully in cash rises 26.6% → 31.6% of all sessions. The 2-vote
ladder is monotone to the corner and the 1-vote ladder peaks one rung PAST
DEEP, with the top four rungs flat within 0.008 — i.e. this is the same
trim-depth surface mapped on 2026-09-06 (1/.5/0/0 0.931, 1/0/0/0 0.937),
whose written warning was "do not push it toward full cash at one vote on
the strength of that monotonicity." **What DEEP measures is trim depth, not
the destination of the trimmed weight.** Not applied; the decision it really
poses is whether to revisit `EXTENSION_STEP`, chosen as a deliberate
non-corner point.

### EXTENSION_STEP ⅓ vs 0.5 — tested 2026-09-20, NOT applied

The follow-on the trim-destination note asked for: the DEEP cell measured
trim *depth*, so test depth directly, two schedules only, one decision.
`paper-track/extension_step_decision.py`,
`research_notes/extension_step_decision.md`. A row (SPMO, TQQQ, cash) at
0/1/2/3 votes — live ⅓: 50/50/0, 33/33/33, 17/17/67, 0/0/100; the 0.5 arm:
50/50/0, 25/25/50, 0/0/100, 0/0/100.

**Code fact, independent of the decision:** `state.extension_scale()` is
`1 − EXTENSION_STEP × votes` with **no clip at zero**. At ⅓ it never goes
negative (3 × ⅓ = 1.0 exactly); at 0.5 three votes gives −0.500, so
`target_weights_with_voltarget` returns negative risky weights,
`validate_weights` raises `WeightSanityError`, and the live trigger **aborts
rather than trading the intended all-cash row** on every 3-vote day.
Adopting 0.5 (or anything > ⅓) requires a one-line clip first. The research
harness clips at 0.

**Result.** Proxy 25.78% / 1.094 / −26.6% (S 1.424, H 0.846, exp 59.9%,
44.8 reb) vs live 25.46% / 1.071 / −27.0% (S 1.399, H 0.825, exp 62.2%,
47.9 reb); real daily 37.60% / 1.501 / −18.4% vs 37.30% / 1.475 / −18.6%
(+0.29 pp CAGR, +0.026 Sharpe, 0.2 pp shallower, −2.3 pp exposure),
cross-checked by an independent standalone loop on every headline and
per-year figure. **Passes** both eras (dS +0.026, dH +0.021), the
exposure-matched control on both harnesses (+0.019 to +0.023), LORO across
five dropped regimes (+0.020 … +0.029, all positive), 20 bp cost (+0.008 to
+0.009 — it trades less), real CAGR not falling, and — unlike DEEP — the
**one-session execution lag** (search +0.003, real +0.000, where DEEP was
−0.031 / −0.040). **Fails** the block bootstrap (no Sharpe CI excludes zero;
P(≤0) 0.105 / 0.113 / 0.150 / 0.179 at 60d, though the log-return comparison
against the control does pass at P 0.014–0.047) and the honest permutation:
1000 draws, vote labels shuffled among effective-A days, give the single
pre-specified candidate p = 0.000 (null median **−0.042**, i.e. a deeper trim
hurts on random vote days — the label carries information) but the menu of
four scalar steps p = 0.932 / 0.755. **Not stable** to the thresholds: at
−2 pp (8/10/13%) the ranking flips to ⅓ ahead by −0.031 proxy / −0.064 real;
stable across A rows 40/60, 50/50, 60/40.

**What it costs:** time fully in cash 26.6% → 31.6% of all sessions
(+5.0 pp everywhere; longest proxy all-cash stretch 55 → 74 sessions); the
120-session window after a trough averages −1.4 pp, worst −5.9 pp after the
2020 low. Per-year real: wins 7/12, 2020 −8.2 pp against 2023 +4.6 and 2021
+4.4, sum +3.5 pp.

**Not applied.** Recommendation on the record: keep the freeze to 7 December.
The gain is the size a search over four steps produces by chance, no Sharpe
CI excludes zero, the ranking is threshold-fragile, and it would be the third
design change in a week on top of the state-D gate and the E row, neither of
which has been observed live for a single session. Cumulative: +2 candidates
(+2 menu-only steps inside the permutation null).

### Step 0.5 with only the 10% and 15% rules — tested 2026-09-20, NOT applied

Owner's follow-up to the step study: since `extension_scale()` has no clip,
use only two trim rules so the vote count tops out at 2 and 1 − 0.5×2 = 0.0
exactly. `paper-track/two_rule_trim_test.py`,
`research_notes/two_rule_trim_test.md`. **The arithmetic is right and is worth
keeping on the record:** with `EXTENSION_RULES = ((100, 0.10), (200, 0.15))`
and `EXTENSION_STEP = 0.5`, verified against the live code, the scale at max
votes is +0.0000 — step 0.5 with **no code change**, the same arithmetic that
makes step ⅓ safe with three rules. Two ways exist to reach 0.5 safely: this,
or the one-line clip.

**But the 150d rule is where the gain lives.** Arms: LIVE (3 rules, ⅓), C3
(3 rules, 0.5), C2 (2 rules 10/15, 0.5), T2 (2 rules, ⅓ — decomposition).
Real daily vs live: C3 +0.29 pp CAGR / +0.026 Sharpe / 0.2 pp shallower;
**C2 +0.06 pp / −0.007 / 0.5 pp deeper**; T2 −0.54 pp / −0.056. C2 minus C3 is
−0.033 real Sharpe, −0.24 pp CAGR. **Mechanism:** the two-rule set trims on
*fewer* days (23.0% of effective-A days vs 25.7%), and the deeper rung does
not make it up — average real exposure **rises** to 68.0% against live's
67.2%, where C3 falls to 64.9%. C2 is a shallower design wearing a deeper
rung, not the deeper design made safe.

**Battery.** C2 passes both eras only on a rounding edge (dS +0.000, dH
+0.005) and real CAGR (+0.06 pp). It **fails**: the exposure-matched control
on real (−0.007); the block bootstrap (P 0.41–0.66, worse than a coin flip);
LORO, where the sign flips (−0.003 … +0.007 against C3's +0.020 … +0.029);
and — decisively — the **one-session execution lag at search −0.031 / real
−0.032**, the level that killed DEEP and that C3 survived at +0.003 / +0.000.
Paired permutation, 1000 draws: C3 reproduces the step study (null median
−0.041, p 0.000 — with three rules, shuffled labels make a deeper trim hurt,
so the label carries information), while **C2's null median is positive
(+0.009) and its real +0.003 sits below it, p 0.654 / 0.436** — the two-rule
vote label carries no information about whether the deeper trim helps. Menu
of 16 cells (4 rule sets × 4 steps) p 1.000 / 0.994. Threshold shifts: C2's
real delta is negative at all five. A rows 40/60, 50/50, 60/40: C2 −0.006 to
−0.008 real at all three, C3 +0.024 to +0.028.

**What C2 does win:** turnover (40.6 reb/yr vs live's 45.3), the punitive-cost
case (+0.28 pp CAGR at 20 bp, against C3's −0.12), 2020 (−1.6 pp vs C3's
−8.2), and needing no code change. Per-year real it beats live in 4 of 12
years, sum +0.6 pp, against C3's 7 of 12 and +3.5 pp.

Also on the record: every two-rule cell at step ⅓ or below is worse than live;
the only two-rule cells that beat live sit at step 1.0 (all-cash at one vote),
the corner the 2026-09-06 note warned against.

**Not applied.** The question settled a real one — there is no free route to
step 0.5. The version worth having is C3, and C3 needs the clip. Standing
recommendation unchanged: hold the freeze to 7 December; the one defensible
standalone change is the clip itself, a safety fix with no behaviour change at
step ⅓. Cumulative: +3 candidates (+12 menu-only cells inside the permutation
null).

### extension_scale floored at zero — APPLIED 2026-09-20 (owner decision, safety fix)

One line in `state.py`: `extension_scale()` now returns
`max(0.0, 1.0 - EXTENSION_STEP * votes)`. **No behaviour change at the live
step** — with `EXTENSION_STEP = 1/3` and three rules the expression lands on
exactly 0.0 at three votes, so the floor is a no-op and every figure on record
is unchanged (verified end to end: `d_substate_fresh` and
`trim_destination_test` reproduce their asserted baselines, proxy 25.46% /
1.071 / −27.0% S 1.399 H 0.825, real daily 37.30% / 1.475 / −18.6%).

**Why.** Found in `extension_step_decision.py` while testing step 0.5: the
expression had no floor, so any step above 1 / rule-count returns a negative
multiplier at maximum votes. At step 0.5 with three rules that is −0.500, and
`target_weights_with_voltarget('A', …)` yields core −0.25 / tqqq −0.25 /
cash +1.50 — `validate_weights` raises `WeightSanityError` and the live
trigger **aborts on exactly the days the trim is meant to act**. Fail-safe in
that it never trades a short, but it stops trading rather than going to cash.
The floor removes the trap so it cannot return if the step or the rule count
is ever revised.

Guarded by `check_extension_scale_floor()` in `consistency_check.py` (now 18
checks), which asserts the floor holds at every step a revision might pick
(0.25 through 2.0, `validate_weights` never raising), that it is a no-op at
every vote count at the live step, and that the live step × rule count still
lands on exactly zero. Trigger prompts unchanged — nothing the live procedure
does is different.

This is **not** the step-0.5 decision. That candidate (C3) remains not applied;
see the two entries above. The clip was applied on its own so the trap is gone
whichever way the step decision goes in December.

### Portability to an IBKR account — researched 2026-09-20, NO account action

Owner asked whether this strategy can be run in an Interactive Brokers
account. `research_notes/ibkr_portability.md`. **The strategy ports; the
automation does not.**

**The blocker is execution, not economics.** IBKR's official Claude connector
is draft-and-sign-off by design: it exposes read tools plus
`get_order_instructions`, and an instruction sits in an **AI Instructions**
tab until the owner clicks Review & Submit inside an IBKR app — IBKR's
documentation states instructions never become orders automatically. The live
design is an unattended Routine placing orders at 15:54–15:57 ET on the same
session's close proxy. Under that connector every one of ~45 rebalances a year
needs a human in a five-minute window. The cost of missing it is measured:
executing the live design one session late costs **proxy Sharpe −0.050 (search
−0.033, holdout −0.064) and real daily −0.029 Sharpe / −1.19 pp CAGR**
(37.30% → 36.11%) — several times the +0.29 pp that the whole step-0.5 debate
was about.

**Second constraint: market data.** Real-time US quotes at IBKR need a
subscription (~$4.50/mo); free data is delayed 10–20 min, or Cboe One/IEX
real-time but non-consolidated with no NBBO. A 15:50 decision on delayed data
is a 15:35 decision, silently breaking the snapshot convention every figure on
record is calibrated to. Subscriptions attach per username.

**Not problems.** All four legs (SPMO, TQQQ, QLD, BOXX) trade at IBKR;
fractional covers 10,500+ US stocks/ETFs at a $0.01 minimum (permissions must
be enabled, eligibility confirmed per ticker). Cost is a non-issue: the design
turns over **~3700% of NAV one-way per year** (490 rebalances in 10.8 yrs,
45.3/yr, average L1 drift 81.7% per rebalance), so the modelled 4 bp is
already **148 bp/yr of drag inside the 37.30% CAGR**; IBKR commissions add
**+12.9 bp/yr Pro Tiered (~$268 on $207.6k)**, +18.5 bp Pro Fixed, or $0 on
Lite — against a design re-tested and still winning at 20 bp one-way
(741 bp/yr). PDT never engages (overnight holds). A **margin** account is
required — same-session sell-to-fund-buy under T+1 risks good-faith violations
in a cash account. Code coupling is small: `state.py`, `monthly_returns.py`
and every backtest are broker-agnostic; the Robinhood dependency is entirely
in the two trigger prompts.

**One genuine IBKR upgrade:** market-on-close orders, which Robinhood lacks,
would fill at the actual official close and collapse the snapshot-vs-close
tracking error `fill_quality.py` measures. Not free — MOC cutoffs are 15:45 ET
(NYSE) / 15:50 (Nasdaq), *before* the current trigger, so the signal would move
to ~15:40 and orders become uncancellable. A different convention; it would
need its own study.

**Routes.** (a) Official connector with owner sign-off — works today, loses
unattended execution. (b) Self-hosted TWS-API MCP bridge — the only route that
keeps autonomy, but TWS/IB Gateway must run persistently and IBKR does not
support headless sessions (needs Xvfb + IBC on an always-on machine); **this
cloud session cannot host it**, being ephemeral. (c) Stay at Robinhood.

**Recommendation: do not move the live account.** Nothing about IBKR improves
this strategy's economics, and the move either surrenders unattended execution
or takes on infrastructure IBKR does not support for unattended use. If IBKR
is wanted for other reasons, run it as a **shadow book** for a quarter with
`fill_quality.py` recording IBKR fills against the official close alongside
Robinhood's — that answers the only genuinely open question (does IBKR Pro
fill better than Robinhood's PFOF routing?) with data, at no risk to the live
account. No account action taken.

### Where to cut max drawdown — researched 2026-09-20, NOTHING applied

Owner asked where drawdown could be cut. `paper-track/drawdown_study.py`,
`research_notes/drawdown_study.md`. **Framing:** any risk cut reduces
drawdown, so the null is not "no change" but **flat de-levering** (all four
risky legs × k daily), which traces a (CAGR, MaxDD) frontier. Levers are
scored as arm MaxDD minus the frontier's MaxDD at the same CAGR; positive =
shallower than simply holding less.

**Where the damage comes from.** Census of every episode deeper than 5%, plus
regime/leg attribution inside the worst three on each harness. Three facts:
(i) **it is always the leveraged legs** — TQQQ or QLD accounts for essentially
the whole loss in every episode, core and BOXX are flat or positive (proxy
2004-12→2005-10 −27.0%: state D −30.0 pp over 48 days, QLD leg −28.3 pp; real
2021-11→2023-01 −18.6%: state A −16.5 pp over 43 days, TQQQ −13.4 pp);
(ii) **in the long bears the classifier already worked** — average exposure
through the 2000–02 episode was 15.6% (374 of 531 sessions in F) and through
2021–23 31.9% (150 in F), so the drawdown is the residual risk-on days, not a
failure to de-risk; (iii) **the fastest episodes are uncatchable** — the second
worst real drawdown is −17.8% in **nine sessions** at 80% exposure, which no
30-day vol target and no realised-loss brake can react to.

**The null's exchange rate.** De-levering buys ~**0.53 pp of MaxDD per 1 pp of
CAGR**, strikingly stable across k = 1.00 → 0.60, and **Sharpe rises** as k
falls (1.475 → 1.543). Real daily: k 0.85 → 31.83% / −15.5%; k 0.75 → 28.28% /
−13.6%; k 0.60 → 22.96% / −11.0%.

**Nineteen levers tested; one beats the null on both harnesses, by 0.1 pp.**
Only `drift band 3%` is positive on both (+0.11 real / +0.07 proxy) — noise.
Instructive failures: **widening the D gate is the worst thing tested**
(gap200 < 5% takes real CAGR 37.29% → 30.10% and makes MaxDD **deeper**,
−18.6% → −30.4%, scoring −15.74 vs the frontier — a wider gate sells after the
fall and sits out the recovery); **NAV brakes are structurally late** (−10% →
cash takes real CAGR to 3.55%; every variant loses on at least one harness);
**vol-target and leverage-cap changes essentially are the frontier** (within
±0.6 pp on real, below it on the proxy) because turning the vol target down
just is de-levering, and making it state-contingent adds nothing.

**Conclusion.** There is no free drawdown reduction in this design. If less
drawdown is wanted, de-lever and price it honestly from the section-2 menu.
**Tension stated for the record:** the standing objective is to outperform SPY
and QQQ; de-levering is fairly priced in Sharpe terms but directly reduces
expected outperformance. That is an owner call on risk appetite — research
says only that the price is fair and no cheaper route exists. Cumulative:
+19 candidates.

### Where to cut max drawdown, Part II: the general question — 2026-09-20, NOTHING applied

Owner asked the broader version: across the whole strategy, not just its knobs.
`paper-track/drawdown_study2.py`, `research_notes/drawdown_study2.md`. Four
angles, same null as Part I (flat de-levering frontier).

**A. It is mostly beta, and the classifier has already taken the slack.**
Episode-level split into avg effective beta × QQQ move vs a timing residual:
the residual is **6–32% of each real drawdown**. Reference — hold a constant
beta equal to the design's own average (proxy 1.20, real 1.31): proxy MaxDD
**−86.7%** and CAGR 8.89%, against the design's −27.0% / 25.46%; real **−45.0%**
and 23.65%, against −18.6% / 37.29%. The timing machinery already converts a
−87% drawdown into −27% while nearly tripling return.

**B. State A carries the drawdown by volume; D by intensity.** Across all
sessions (real): A is 68.0% of time at 78.2% exposure and **72.9% of all
drawdown loss** (70.3% of downside semi-variance, −39.6 bp/day while in
drawdown); D is 10.7% of time but **−78.4 bp/day**, twice as damaging per day,
22.7% of the loss. E, F and gated-D contribute ~0.2% — the cash states work.
Seven leverage redistributions between states were tested; none clears the
frontier on both harnesses. **"D as TQQQ 70/30 cash" (same ~2.1× beta, different
vehicle) scores exactly +0.00 real / −0.55 proxy** — the cleanest confirmation
that only the size of the beta matters. Taking leverage out of D is the worst
(−7.03 real), consistent with the same-day D-row test.

**C. It is not a speed problem.** The macro classifier recomputed end to end at
50/150, 40/150, 30/200, 30/120 and 20/100 — **every faster pair is worse on both
axes at once**: 40/150 is −3.49 pp CAGR and 1.96 pp deeper; 20/100 is −16.26 pp
and 10.1 pp deeper. Whipsaw costs more than the early exit saves. (The 50/200
row reproduces LIVE exactly — asserted.)

**D. A bond sleeve does not help.** 10/20/30% of the risky book carved into a
10y-note proxy (DGS10 carry − 8.5 × Δy, full history): all below the frontier
(real −0.43 / −1.19 / −1.74). The sleeve's own MaxDD over the real era is
**−26.8%**, deeper than the strategy's, at 0.52% CAGR — bonds fell in the same
episodes. This closes the cheap version of the diversification question, not
the general one.

**Conclusion: the only lever that works is the size of the beta.** Price from
Part I: ~0.53 pp of MaxDD per 1 pp of CAGR, Sharpe-positive as you de-lever.
That is an owner call on risk appetite against the standing objective of
outperforming SPY and QQQ. Genuinely untested: convexity (puts/collars, which
pay premium instead of cutting exposure) and non-bond diversifiers; options
cannot be evaluated on this history with the data here. Cumulative:
+16 candidates.

### Maximize Sharpe (BOXX as cash) — researched 2026-09-20, NOTHING applied

Owner: "then maximize sharpe" / "treat boxx as cash". `paper-track/sharpe_study.py`,
`research_notes/sharpe_study.md`. **Metric:** BOXX is the risk-free leg, so
Sharpe = excess return over the cash leg. This matters — a raw Sharpe drifts up
as the book de-levers (real 1.475 → 1.576 at k=0.50) purely because BOXX pays
~2.3%/yr at 0.17% vol; excess Sharpe is flat under scaling (1.376 → 1.378
real), which makes the objective well posed. **LIVE: real 1.376; proxy 0.990
(search 1.305, holdout 0.754).**

**The naive maximum overfits, and the holdout catches it.** A 46-setting
one-at-a-time sweep over 9 knobs, then every setting that raises search-era
Sharpe on both harnesses stacked: proxy search 1.305 → **1.360**, proxy holdout
0.754 → **0.683**, MaxDD −27.0% → **−48.5%**; re-levered to live's CAGR the
proxy drawdown is −46.3%, **19.3 pp worse**. The stack switches off the vol
target and the gap200 gate. **Switching the vol target off raises search-era
Sharpe on BOTH harnesses (+0.004 proxy, +0.016 real) and costs −0.111 on the
proxy holdout, taking MaxDD to −51.3%** — the search era does not contain the
event the vol target exists for. This is the strongest argument on record for
keeping the vol target, and it exists only because the holdout does.

**One survivor worth a second look: state D held as 70% TQQQ / 30% BOXX instead
of 100% QLD** (same ~2.1× beta, different vehicle). Real Sharpe +0.014 and
CAGR +1.01 pp at unchanged MaxDD, bootstrap Sharpe P 0.018 / return P 0.000;
proxy +0.015 full, +0.021 search, +0.010 holdout, bootstrap P 0.000 on both;
LORO positive in all five windows; re-levered to live's CAGR, MaxDD better by
0.47 pp real / 0.37 pp proxy. **It clears more bars than anything tested this
month.** Cautions: no clean mechanism (drag should be *worse* for 0.7×3× than
1.0×2×, so the gain is path/interaction, not theory), it is Sharpe-positive but
NOT drawdown-positive (+0.00 against the drawdown frontier in
`drawdown_study2`), and it is a maximum over a 46-cell menu with **no menu
permutation run** — historically where candidates die.

Two weaker survivors, both proxy-only in substance: **B row 100/0** (real
bootstrap P 0.320; state B is 0.7% of real sessions) and **D gate gap200 half
OFF** (real P 0.454, proxy P 0.245) — the latter proposes undoing half of the
state-D gate applied 2026-09-19; it fails the bootstrap, but it is on the
record that the gap200 half is Sharpe-negative in both proxy eras.

**Nothing applied.** **SUPERSEDED 2026-09-21 — the D-row candidate is
WITHDRAWN**; see "Leverage decay: 70% TQQQ vs 100% QLD" below. Cumulative:
+46 candidates.

### Leverage decay: 70% TQQQ vs 100% QLD in state D — 2026-09-21, candidate WITHDRAWN

Owner asked what decay does to the `sharpe_study` D-row candidate. It kills it,
and exposes a missing control. `paper-track/research_notes/leverage_decay_dq.md`.

**CORRECTED 2026-09-22 (see "Is 50/50 the right A row?" below):** the figures in
the next paragraph are fees + financing only. Total decay vs L × QQQ is TQQQ
**−20.01%/yr** (variance −14.99, carry −5.02) and QLD **−7.39%/yr** (−4.96,
−2.43); variance decay matches theory. Per beta TQQQ 6.67%/yr vs QLD 3.70%/yr —
the conclusion holds, more strongly.

**Decay measured on actual fund prices** (2015-10..2026-09, QQQ vol 22.16%),
against the L × QQQ daily-compounded ideal: TQQQ realizes **−7.21%/yr** of
drag, QLD **−3.27%/yr** (naive theory 14.73% / 4.91% — realized runs about half
because QQQ trends, but the ordering holds). **Per unit of beta TQQQ costs
2.40%/yr against QLD's 1.64%/yr — the 3× route is ~0.77%/yr more expensive for
the same exposure.** Holding period is there for it to bite: real D episodes
have a median length of 8 sessions and 96% of D days sit in episodes longer
than 3.

**The control I failed to apply: 0.70 × 3 = 2.10, not 2.00.** The tested row
carried 5% more beta than the QLD row it beat. Beta-matched and daily
rebalanced over the whole era: **100% QLD +32.84%/yr vs 66.7% TQQQ / 33.3%
BOXX +31.45%/yr — QLD wins by 1.39%/yr.** On the 291 ungated real D days
themselves: QLD **+52.5 bp/day** vs beta-matched TQQQ +51.9. The as-tested
70/30 row's +54.5 bp/day is the extra leverage, not the vehicle.

**What survived beta-matching is 48 observations.** Beta-matching costs a
quarter of the harness gain (real Sharpe +0.014 → +0.011); attributing the
rest by bucket gives ungated D days +0.68 pp over eleven years (291 sessions),
**first day AFTER a D episode +1.54 pp over 48 sessions**, all other 2386
sessions exactly +0.00. **69% of the edge is 48 handoff days** — a transition
artifact, not a property of the instrument.

**Withdrawn. QLD stays the state-D vehicle.** This corrects the 2026-09-20
sharpe_study write-up, which called it the strongest candidate of the line
while noting it had no clean mechanism; the mechanism was a missing exposure
control plus a 48-day artifact. The lesson is the standing one — an edge with
no mechanism gets a beta-matched control *before* it gets written up as strong.
The vol-target finding from that study is unaffected and stands.

### Is SPMO the right core leg? — tested 2026-09-21, CONFIRMED (no change)

The core-leg choice had **never been tested** — no prior entry — despite the
core being 50% of state A, 75% of B, 100% of C and ~48% of the live book.
`research_notes/core_leg_spmo_vs_qqq.md`.

**Standalone** (2015-11..2026-09): SPMO +17.50% / Sharpe 0.887 / MaxDD −31.3%
vs QQQ +18.51% / 0.876 / −35.6%; **beta 0.773, correlation 0.833, annualised
alpha +3.22%**.

**Inside the design**, swapping core SPMO → QQQ at identical 67.2% exposure:
SPMO 37.29% / Sharpe(ex-cash) 1.376 / −18.6% against QQQ 36.74% / 1.300 /
**−25.5%**. **SPMO dominates outright — higher CAGR, +0.076 Sharpe, a 6.9 pp
shallower drawdown, at LOWER beta.** No exposure control is needed; any control
de-levers the QQQ arm and widens the gap. (Opposite shape to the state-D
TQQQ/QLD result, where the apparent winner was hidden leverage.)

**The edge is risk, not return, and that part is stable.** ΔSharpe is +0.069 to
+0.091 in every slice — first half, second half, pre-2024, 2024+. ΔCAGR is not:
**−0.32 pp over the eight years to 2023**, +3.63 pp in 2024-2026. So the recent
momentum run is a bonus, not the case. **Hard limit: SPMO's inception is
2015-10-09, so this can never be holdout-tested** — which is why the stable
Sharpe matters more than the CAGR figure.

**Concentration concern (holdings 2026-09-18 — the PRE-reconstitution book;
see the September-rebalance note below).** $22.1B AUM, 0.13% ER, 44% turnover — but **top 3 = 26.3%** (MU
**10.84%**, NVDA 9.05%, AVGO 6.43%), top 10 = 51.7%, **~44.8% semiconductors
plus memory/storage**, IT sector 52.5%, and **50.6% of the top-25 weight is
also in the Nasdaq-100 — doubled up with the TQQQ/QLD sleeve**. The entire case
for SPMO rests on beta 0.773 / correlation 0.833, i.e. on it NOT being the
Nasdaq. **Action: re-measure SPMO's beta and correlation to QQQ on a trailing
6-month window each quarter.** If the rolling beta drifts toward 1.0 the
diversification that justifies the core leg is gone and this test must be
re-run. Forward-looking observation from current holdings, not a backtested
finding.

**Conclusion: SPMO stays. Nothing applied.** Cumulative: +1 candidate.

**QUALIFIED 2026-09-22 — the stated mechanism does not hold.**
`research_notes/spmo_beta_instability.md`. SPMO's beta to QQQ measured *within
each reconstitution cycle* ranges from **0.045 to 1.255** (spread 1.21; cycle
mean 0.715 against the 0.771 pooled figure). Trailing windows on the book held
through 18 Sep: 3yr 0.989, 12m 1.112, **6m 1.239**, 3m 1.291, with SPMO vol up
from 20.6% to 30.8%. **The March–September 2026 cycle was the most Nasdaq-like
in the fund's history**, and beta is past 1.0, not merely drifting toward it.
The historical result above (SPMO dominates QQQ in-design) **stands**; what
fails is the reason given for it. "It works because it is not the Nasdaq" is
true of the eleven-year average and false of any particular six months —
diversification against the leveraged sleeve is an accident of the last
reconstitution, resets twice a year, and cannot be forecast. **Correct framing:
SPMO is held because it beat QQQ over eleven years inside this design, NOT
because it reliably diversifies.** Action: log beta and correlation per
reconstitution cycle; a cycle beta above ~1.1 means core and satellite are the
same bet. Do not reverse the core-leg decision on one cycle.

**OPEN ITEM (owner, 2026-09-21): the September reconstitution has not been
measured yet.** The index rebalanced effective after the 2026-09-18 close
(semi-annual, third Friday of March and September, reference date the last
business day of February and August — so 2026-08-31, our stored snapshot). The
holdings published as of 18-Sep are still the PRE-reconstitution book: same 25
names, zero entries, zero exits, 1.15 pp of pure price drift. Owner confirmed
these are not the reconstituted numbers and held the check over to 2026-09-22
(reminder `trig_01Rm43Fd2cFQ1wpKo3XTuHv7`). **A third-party report passed on by
the owner (21 Sep, unverified) says 54 substitutions, ~40% turnover, AAPL and
MRK the top additions, NVDA DELETED and MU #2 at 8.99%.** Neither data source
confirms it — Webull's 21-Sep 07:37 ET snapshot still shows NVDA at 9.02% with
a uniform +28.1% share-count change across every name (fund creations, not a
rebalance). **CORROBORATED 21 Sep by a second, independent source** — Seoul Economic
Daily on Kiwoom's US S&P 500 Momentum ETF, a Korean fund tracking the identical
index, so index changes must match. Both agree on 54 substitutions (of 99
holdings), **AAPL added at ~9.0–9.2%** (Invesco's 21-Sep file has MU still #1 at 9.21%, AAPL #2 at 9.04%), **NVDA deleted**,
MU trimmed to ~8.95%. The Korean source adds the fact the first omitted:
**Broadcom was deleted too** — NVDA + AVGO together were 15.48 pp of the old
book and its two largest high-beta semis. Also reported: INTC and AMD both
raised to 4.89%; Dell, Marvell, Lumentum added; **Merck and UnitedHealth**
(healthcare +3.55 pp) and **Valero and Marathon** (energy +2.35 pp).
Semiconductors & equipment **−13.00 pp**, tech hardware **+12.10 pp**, IT
overall barely moved (53.14% → 52.22%).

**This cuts AGAINST the concentration concern above.** Nasdaq-100 overlap falls
only ~4.6 pp on the named moves — AAPL replaces NVDA+AVGO in the *overlap* —
but not in the *risk*: Apple carries roughly market beta where NVDA and AVGO are
among the highest-beta names in the index, and ~6 pp moves into healthcare and
energy. **Expected direction: SPMO's beta and correlation to QQQ go DOWN**,
which strengthens the core-leg case rather than undermining it. Largest single
position improves from MU 10.84% to AAPL 9.23%. Caveat: semis are down 13 pp,
not gone — MU still ~9%, INTC and AMD at 4.89% each. Still **no primary
confirmation** (both holdings feeds carry the old book; Webull's 21 Sep 07:37 ET
snapshot still shows NVDA at 9.02%), so tomorrow's check stands with specific
claims to test. See
`research_notes/spmo_sep2026_rebalance.md` for the schedule, why today's price
action cannot resolve it, and the follow-up steps. Measurement only — SPMO is a
single ETF and Invesco bears the turnover; no account action is implied.

### Dashboard refresh Routine — ADDED 2026-09-21 (owner request)

Owner asked for daily dashboard updates after the close. New Routine
**"Dashboard refresh — after the close (Mon–Fri 16:30 ET)"**,
`trig_01NkDsF5kye81aGy1r1YxNHW`, cron `30 20 * * 1-5` UTC, firing into this
session. It refreshes
<https://claude.ai/artifact/HoxQpURsWcALzFG7hGr5ck> on the **official close**.

Placed at 16:30 ET so it runs *after* both the 16:10 watchdog and the 16:15
summary push — the watchdog may have executed a fallback trade, and the
dashboard must show the settled result.

**Reporting only.** The Routine may not trade, may not edit `state.py`,
`STRATEGY.md` or the trigger prompts, and may not override a guard. It carries
a market-day guard (no republish on a closed market), the requirement to read
the artifact before republishing, instructions to edit the saved `index.html`
surgically rather than retype it, and a pre-publish sanity check. It leaves the
six-states table, the occupancy/duration charts and the yearly bars alone —
those are backtest figures — and touches the Research section only when there
is genuinely new research.

**DST:** the cron is UTC, so 16:30 ET holds only while Eastern is on daylight
time. **When EDT ends on 1 Nov 2026 this must move to `30 21 * * 1-5`**, along
with the other account Routines (daily check `50 19 * * 1-4`, weekly `50 19 * *
5`, watchdog `10 20 * * 1-5`).

Account Routines now: daily regime check 15:50 ET Mon–Thu, weekly rebalance
15:50 ET Fri, execution watchdog 16:10 ET Mon–Fri, dashboard refresh 16:30 ET
Mon–Fri.

### Top-N momentum paper track — STARTED 2026-09-22 (owner request), PAPER ONLY

Owner asked for a background paper trail of concentrated momentum baskets.
`paper-track/topn_momentum_track.py`, log `data/topn_momentum_paper.csv`, state
`data/topn_momentum_state.json`. Weekly Routine
`trig_01DMVuvCVQdHdKWEMyLDGsac`, cron `45 20 * * 5` (Fri 16:45 ET), firing into
this session. **Holds nothing real; must never influence the live account.**

**Construction.** Top 5 / 10 / 15 names of the S&P 500 Momentum Index,
proportional index weights rescaled to 100%, rebalanced weekly at Friday's
close, 4 bp one-way cost on traded drift. Benchmarks SPMO, QQQ, SPY.
**Share classes are combined** — GOOGL and GOOG are one company, held in
GOOGL — so a top-10 basket is ten businesses, not ten lines. Seeded at the
2026-09-21 close with the post-reconstitution book, all six series at 1.0000.

Current baskets: **top-5** AAPL/MU/GOOGL 24.4/24.4/23.9%, AMD 13.8%, INTC 13.5%
(37.7% of the index rescaled); **top-10** adds JNJ, XOM, SNDK, LRCX, AMAT
(53.5%); **top-15** adds CSCO, MRK, STX, CAT, WDC (63.9%).

**Prior art, recorded so the result is read correctly.** Until 2026-08-31 the
live core WAS a 15-stock proportionally-weighted mirror of SPMO, dropped because
the ETF beat it on every axis (Sharpe 1.065 vs 1.043, MaxDD −30.4% vs −33.0%)
while removing a weekly scrape, 15 positions and core-side wash-sale tracking.
**So top-15 re-runs a settled question; top-5 and top-10 carry the new
information.** A forward paper track also cannot answer this on its own — a few
weeks of NAV is noise, and the sample will take years to say anything. It is a
log, not a test.

### Is 50/50 the right A row? — tested 2026-09-22, KEEP (no change)

Owner: "is 50/50 the right ratio? Consider drift decay everything."
`paper-track/research_notes/a_ratio_study.md`.

- **The ratio is a leverage dial on a flat Sharpe ridge.** Each +10 pp TQQQ adds
  ~+2.4 pp CAGR real / +1.5 pp proxy almost linearly; excess Sharpe spans 0.028
  (real) / 0.003 (proxy) from 70/30 to 40/60 and no difference is significant
  (bootstrap). Return differences are significant: the dial moves risk and
  return together.
- **Decay:** TQQQ is only held in A, where QQQ vol is ~16% vs ~31–35% elsewhere,
  so it pays −12%/yr of drag there vs −37%/yr elsewhere. At 50/50 that costs the
  book −2.9%/yr real / −2.5% proxy; each +10 pp TQQQ costs ~0.55 pp of decay
  for ~1.5–2.4 pp of return.
- **Drift:** the 5% band holds every ratio within ~1.5 pp of target, ~8×/yr
  fires regardless of ratio.
- **Beta-matched QLD** (SPMO = TQQQ = c, QLD = 1 − 2c): saves decay but raises
  measured beta (1.85 → 1.99) and ends at the same return with 2.4 pp deeper
  MaxDD and −0.044 Sharpe. Live earns the most per unit of beta.
- Against simply scaling 50/50 to the same CAGR, only 55/45–45/55 stay within
  ±0.55 pp MaxDD on both eras (60/40 −1.1 pp proxy, 40/60 −1.0 pp real).
  **Verdict: 50/50 stays.** 60/40 (Sharpe) or 40/60 (return) are defensible
  risk-appetite choices with no efficiency case. Frozen to 7 December.
  Also corrected the 2026-09-21 decay figures (above). This line: 15 candidates
  (10 ratios + 5 beta-matched rows), none adopted.

### Protection during the fall (state A) — tested 2026-09-22/23; **APPLIED 2026-09-23 as extension trim v2 (owner decision)**

Owner: "consider how we can add protection during the fall".
`paper-track/research_notes/fall_protection_study.md`. 12 pre-registered arms
scored against the flat-de-levering null.

- **Found a real flaw:** the extension trim releases as an extended market
  breaks (the gap shrinks, votes fall away), so the live design **re-levers
  into the fall** — February 2018: cash on 29 Jan, full 50/50 by 1 Feb, then
  −8.1% and −8.2% days.
- **Trim memory** (votes = max over the last 20–40 sessions) is the first lever
  on record to beat flat de-levering materially on both harnesses (edge +1.5 real,
  +2.1 proxy; real Sharpe +0.20 to +0.25), smooth for N 15–40.
- **Not applied:** fails the 2000–2015 holdout on return and Sharpe (−2.3 pp,
  −0.052), rests on a few events (2018 +29.6 pp, 2021 +33.3 vs 2020 −18.4,
  2024 −14.9, 2026 −12.0), bootstrap P 0.06–0.28. Short-drawdown and 10d-SMA
  triggers are the null or worse.
- Next step, if pursued after the freeze: a pre-registered release rule that
  only lets the trim come off when QQQ is not falling. Untested.
  This line: 12 candidates (+7 smoothness), none adopted.
- **Follow-up, "keep the trim til exit A" (latch; parameter-free):** real 37.64% /
  −17.8% (edge +0.98, Sharpe +0.139), proxy 24.80% / −23.9% (edge +2.23, best of
  the family), holdout Sharpe −0.014 (near neutral) but holdout CAGR −1.4 pp;
  real years 2024 −10.4, 2025 −6.5, 2026 −12.2 pp; bootstrap P 0.12 / 0.23.
  Does not meet the both-era bar. Owner call; not applied.
- **Release rules** (votes may only fall on a close above the 10d SMA / at a new
  20d high): 10d SMA is worst of the family (edge −0.88 real, −2.61 proxy: it
  releases on the first bear-rally bounce and holds through bull-run dips);
  new-20d-high ≈ the latch (edge +1.11 / +1.93) with a worse holdout (Sharpe
  −0.044). The latch remains the best of the family. Not applied.
- **Volatility release** (votes may only fall when 10d vol < 30d vol, or 10d
  vol < 20%): both below the null on both harnesses (edge −1.20 / −1.92 and
  −0.73 / −1.69), −1.5 to −2.3 pp CAGR, 2021–23 bear untouched — the dangerous
  falls start with vol still low, so the votes release anyway. Rejected.
- **Trim shape** (cut TQQQ only, or TQQQ faster than SPMO; under live release and
  the latch): cutting only TQQQ is worse (to SPMO: proxy edge −2.89). **Asymmetric
  (TQQQ ½ per vote, SPMO ⅙, freed weight to cash)** under the live release
  improves every point estimate in both eras (real +0.35 pp / −18.3% / +0.020;
  proxy +0.17 pp / −26.6% / +0.012 F, +0.010 holdout) but is inside noise
  (bootstrap P 0.17 / 0.15). **Latch + asymmetric** is the best drawdown result
  on record (proxy −23.3%, edge +2.74, holdout Sharpe −0.002) at −1.2 pp holdout
  CAGR and weak 2024–26. Neither applied; frozen to 7 December.
- **Vote vs de-leverage** (`fall_protection_r7.py`): at matched leverage, which
  leg the trim cuts is worth ≤0.006 Sharpe (TQQQ-first best, core-heavy and
  SPMO-first slightly worse); half of the asymmetric schedule's gain is its
  deeper leverage path, half composition. Ranking: release rule (latch, ~+0.13
  real Sharpe, 3 pp proxy MaxDD) >> leverage path (~0.007) ≈ leg (≤0.006).
  A vote is a de-leverage instruction; what matters is how long it is held.
- **30/70 + latch + asymmetric trim** (`fall_protection_r8.py`): real 41.88% /
  −19.6% / exSh 1.500 (live 37.29% / −18.6% / 1.376); proxy 27.41% / −25.5%
  (edge +3.95, largest on record); holdout 2000–15 18.41% / −25.5% / 0.755 vs
  live 17.84% / −27.0% / 0.754 — both proxy eras improve on point estimates.
  Costs: 2025 +22.9% vs +37.3%, 2026 +27.7% vs +38.8%, 2020 +36.4% vs +54.9%.
  Bootstrap P 0.17–0.24; assembled after ~50 arms (post hoc). Strongest
  candidate on the record; NOT applied. Proposed: pre-register and paper-shadow
  until 7 December.
- **Quicker de-leverage at 30/70** (`fall_protection_r9.py`): cutting TQQQ faster
  per vote is monotonically better (Sharpe, MaxDD, holdout); all TQQQ out at the
  first vote: real 43.21% / −19.6% / 1.573, proxy 27.91% / −24.7% / 1.070,
  holdout 0.764. Not specific to the higher base (same gain at 50/50). SPMO cut
  rate irrelevant; earlier votes rejected (real −6.1 pp). Costs: 2025 +18.3% /
  2026 +25.0% real vs live +37.3% / +38.8%. Bootstrap P 0.12–0.16; post hoc.
  Not applied.
- **"Seems this becomes a profit cap" — yes** (`fall_protection_r10.py`). Over the
  A spells where the latch engages: CAP spells (QQQ kept rising) real 6 / 473
  days / −7.2 pp/yr, SAVE spells 11 / 199 days / +8.7 pp/yr, net +0.9 (proxy
  −0.4). Largest caps: Dec 23–Apr 24 −22.0, Jun–Nov 25 −20.9, May–Jul 26 −15.6 pp.
  Up-capture falls to 0.95× QQQ (30/70 live trim 1.18×). Break-even on its own
  spells; it buys drawdown shape, not return — misaligned with "outperform".
- **Stepped re-entry inside A** (`fall_protection_r11.py`; 30/70, TQQQ out at the
  first vote, held votes step down one at a time): stepping on each new 20-day
  high is the best of the latch family — real 44.83% / −19.6% / exSh 1.606,
  proxy 28.31% / −24.7% (edge +5.90), same crash protection as the latch, 2024
  recovered (+80.6%) — but 2025/2026 still capped (+20.7% / +25.0% vs live
  +37.3% / +38.8%) and holdout Sharpe 0.749 vs 0.754. Time steps unstable in N.
  Full cut with the live release has the best holdout (20.49% / 0.792).
  Bootstrap P 0.08 / 0.15; post hoc. Not applied.
- **Step on an N-day high, N = 5/10/15/20/30** (`fall_protection_r12.py`): 5 is bad
  (steps off into falls on every bounce); 10 misses the 2024 recovery; 15/20/30
  are a plateau (20 = 30), 15 marginally best: real 45.05% / −19.6% / 1.612,
  proxy 28.50% / −24.7% (edge +6.16), holdout 18.27% / 0.755 vs 17.84% / 0.754.
  2025/2026 cap unchanged. Bootstrap P 0.06 / 0.14; post hoc. Not applied.
- **Graded TQQQ re-entry** (`fall_protection_r13.py`; exit all TQQQ on a fresh
  vote, return a third per new 15-day high): with the floor, best real result on
  record (45.54% / −19.6% / 1.616, up-capture 1.01×, 2025 +28.8%) but FAILS the
  holdout (2000–15 17.51% / 0.721 vs live 0.754, one-step 0.755) by re-entering
  2000–02 bear rallies. No floor: whipsaw, worse everywhere. One-step stays the
  shadow pick. Not applied.
- **N sweep for graded re-entry** (`fall_protection_r14.py`, N = 5–60): N matters
  only below ~10 (N = 5 fails both versions). Graded is flat from 10 to 60 (real
  45.0–45.5%, Sharpe 1.60–1.62) and fails the holdout at every N (0.710–0.721 vs
  live 0.754) — structural, not a parameter problem. One-step on a 15-day high
  remains the shadow pick. Not applied.

### Core leg is SPY from 2026-11-20 (owner decision)

Every row that says "SPMO" (A 40/60, B 50/50, C 100%, D1 50/50) trades **SPY** in the live account from the
2026-11-20 run (`state.CORE_INSTRUMENT`). Reason: the owner's IRA holds SPMO, and an IRA purchase within 30 days
of a loss sale of SPMO here would make that loss permanent. Inside the live design the core is a small lever:
2015-11 to 2026, total return, current design, sleeve off, SPMO 45.7% / Sharpe 1.95 / −19.3% vs SPY 44.5% /
1.92 / −19.3%; 2018-03 to 2026 45.2% / 1.87 vs 44.8% / 1.90. Research figures in this file were produced with
SPMO as the core and are not restated.

### Pre-committed rules — 2026-11-19 (owner decision)

Decided in advance, while the account is calm, so no rule is invented in the middle of a drawdown.
1. **Risk brake (automatic).** When the strategy NAV (`data/live_nav_index.csv`, cash-flow-blind) is 40% or
   more below its peak, every non-BOXX leg runs at half size, the rest in BOXX. Full size returns once the
   full-size strategy, rebuilt from the live returns while the brake is on, is back within 20% of the peak.
   Monte Carlo (500 × 10-year paths): costs 0.0–0.8 pp of median CAGR, cuts the 5th-percentile max drawdown by
   4–7 pp, fires on 21–51% of 10-year paths; it would never have fired in history (worst about −21%). A −30%
   trigger fires on most paths for a deeper cut; going to cash or stopping for good locks in the loss; a
   12-month gap to QQQ fires on nearly every path. None of these rules adds money in bad paths: the brake
   buys a shallower worst drawdown.
2. **Pause (operational).** A broken machine, not a bad market: the same guard on 3 runs in a row, or live
   trailing the model by 3 pp or more cumulative, writes `data/trading_paused.json`; nothing trades until the
   owner deletes it.
3. **One-year review against a simple yardstick (owner, 2026-11-19).** Around 2027-11-19, compare the live
   account with the simple S&P rule's paper track (`data/simple_sp_paper.csv`: 2x S&P above SPY's 200-day,
   T-bills below; 76-year record 15.5% vs 11.4% S&P, max DD -39% vs -55%; after federal tax since 1990
   10.3% vs 9.7%; `research_notes/ira_2026_11/`), on after-tax return and max drawdown over the same year, and
   on SPY/QQQ total return for context. If the live strategy trails the simple rule on both, the default is to
   switch the Robinhood account to the simple rule (owner decides). One year is noisy: a trendless year is the
   live design's known weak case.
4. **Review flag (judgment).** From 2029-09, a rolling 3-year live return below the T-bill return flags a
   full strategy review for the owner. Nothing changes automatically.

### Monte Carlo of the live design — 2026-10-21/22 (max(10d, 30d) estimator RE-ENABLED 2026-10-22, owner decision)

`paper-track/monte_carlo.py` re-implements the live weight path in numpy,
vectorised across paths. `--verify` checks it against this file's functions
and finds 0 mismatches over 6,378 sessions. It also reproduces every release's
single-path figures above to within ~0.5 pp. Paths are stationary
block-bootstrapped 10-year runs (1,000 per cell), with every signal recomputed
from the synthetic QQQ path.

The cells are three panels × four mean block lengths L = 20 / 60 / 120 / 250
sessions. The panels:
- 26-year QQQ-core proxy;
- the same proxy cut at 2015-10 (holdout);
- real ETFs, 2015-11 to 2026-08.

Not modelled: VIXM, taxes.

**The live design against benchmarks** (`research_notes/monte_carlo.md`).
- Results depend on how long trends last. Against buy-and-hold QQQ, the
  design's 10-year CAGR is higher on 22–35% of paths at L ≤ 20, 66% at L60,
  89% at L120 and 96% at L250 (proxy).
- It beats same-volatility and same-leverage QQQ at about the same rates, so
  the edge is timing, not leverage.
- The holdout shows the same pattern, smaller. Short-L worlds lose to QQQ
  with deeper drawdowns.
- The p5 MaxDD is −43% to −85% across cells, against the single-path −19% to
  −27% above.

**Past releases** (`monte_carlo_versions.md`, paired on shared paths).
- No earlier release beats live in the central case (proxy L60–120).
- The 2026-09-23 A 50/50 release has a shallower MaxDD than live on 94–97% of
  paths in every cell, at about the same Sharpe and 1.4–7 pp lower median
  CAGR. That is the A split acting as a leverage dial.
- The release before the D gate (09-07) leads slightly on the holdout at L60.

**Improvement candidates** (`monte_carlo_improve.md`, fixed before running).
- Removing the D gate or the extension trim is clearly worse in most cells.
- A breadth-only gate and vol targets of 18% or 22% move along the
  risk/return line.
- One session of execution lag costs 0.2–3.1 pp of median CAGR.
- **max(10d, 30d) passes in all 12 cells**: higher Sharpe on 55–73% of paths,
  shallower MaxDD on 79–93%, CAGR −1.3..+0.6 pp, about +7 rebalances/yr.
- Against plain 30d at the exposure-matched target (18.2–18.6%) it still wins
  all 12 cells: Sharpe +0.002..+0.016, MaxDD +0.0..+1.5 pp. Roughly a third of
  the gain is timing and two thirds is lower exposure.
- It holds on the holdout panel, which has no COVID 2020 (the 09-09
  objection), and under one session of lag.

Still standing from the 09-09 revert: more churn and the slower-recovery cost.
The VIXM sleeve's stress test stays on the plain 30d it was validated on.
