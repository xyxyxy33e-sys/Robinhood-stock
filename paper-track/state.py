"""SPMO core + TQQQ satellite regime overlay -- state machine, ported from
xyxyxy33e-sys/robinhood research/leverage_ma.md so the paper track has no
dependency on that repo staying checked out.

Six-state classifier on QQQ (market signal, per the study's finding 3),
1% hysteresis buffer, 50/200-day SMAs.
"""
import csv
import os

def load_csv(path):
    out = {}
    for r in csv.DictReader(open(path)):
        try: out[r['d']] = float(r['c'])
        except Exception: pass
    return out

def sma(v, i, n):
    return sum(v[i-n+1:i+1])/n if i >= n-1 else None

def compute_states(dates, px, buf=0.01, short_n=50, long_n=200):
    """Six-state classifier: price vs short_n-day SMA, price vs long_n-day
    SMA, short SMA vs long SMA, 1% hysteresis. Defaults (50, 200) are the
    live macro classifier. Also used with (30, 150) as the "micro"
    classifier for the A/D micro-overlay -- see MICRO_SHORT_N/MICRO_LONG_N
    and compute_micro_agreement() below. Never call with untested windows
    for live weights -- paper-track/ma_window_sweep.py and
    three_ma_classifier.py found every OTHER window pair or a merged
    3-MA classifier performs worse or fails search/holdout; only (50,200)
    as the macro classifier and (30,150) as the micro overlay are validated.
    """
    v = [px[d] for d in dates]
    s50 = s200 = None
    out = []
    for i, d in enumerate(dates):
        m50, m200 = sma(v, i, short_n), sma(v, i, long_n)
        if m200 is None:
            out.append('F'); continue
        if v[i] > m50*(1+buf): s50 = True
        elif v[i] < m50*(1-buf): s50 = False
        if v[i] > m200*(1+buf): s200 = True
        elif v[i] < m200*(1-buf): s200 = False
        cross = m50 > m200
        if s50 and s200 and cross: out.append('A')
        elif s50 and s200 and not cross: out.append('B')
        elif s50 and not s200: out.append('C')
        elif not s50 and s200: out.append('D')
        elif not s50 and not s200 and cross: out.append('E')
        else: out.append('F')
    return out


# Micro overlay windows -- validated 2026-09-01, paper-track/micro_macro_sweep.py
# and turnover_cost_model.py. The MICRO classifier is the SAME six-state machine
# as the macro one, just computed with faster windows -- it's never used as a
# state in its own right, only to ask "does the fast reading currently agree
# with the slow (macro) one" for states A and D.
MICRO_SHORT_N = 30
MICRO_LONG_N = 150


def compute_micro_agreement(dates, px, buf=0.01):
    """Per-date bool: does the MICRO (30/150) classifier currently read A or
    B (the two "trend confirmed" states)? Used only to gate the A/D micro
    overlay in MICRO_OVERLAY_WEIGHTS below -- never a state on its own."""
    micro_states = compute_states(dates, px, buf=buf, short_n=MICRO_SHORT_N, long_n=MICRO_LONG_N)
    return {d: (s in ('A', 'B')) for d, s in zip(dates, micro_states)}

# Study default (research/leverage_ma.md, 35% cap variant). Kept for reference/backtests.
SAT_WEIGHT_35 = dict(A=0.35, B=0.35, C=0.0, D=0.15, E=0.15, F=0.0)

# TARGET_WEIGHTS is the single source of truth: (core, tqqq, qld, cash) per state,
# each row summing to 1.0. QLD (ProShares Ultra QQQ, 2x) joined TQQQ (3x) as a
# second satellite instrument 2026-08-31, after paper-track/four_leg_overlay.py
# searched each state's (core, tqqq, qld) split independently against the prior
# TQQQ-only baseline (cash implied as the remainder), varying one state at a time,
# full-timeline Sharpe as the objective, search period pre-2020-01-01 only, then
# checked against the 2020+ holdout -- see below per state for what was tested and
# why, and what did NOT survive that check. cash is deployed into CASH_INSTRUMENT
# (BOXX), not held as raw buying power. QLD confirmed tradable/fractional in the
# live account (576391551) on 2026-08-31.
#
# Why QLD at all: TQQQ's daily-rebalancing volatility decay scales with k(k-1) for
# leverage k -- 3x TQQQ's decay coefficient is 6 (3x2) vs 2x QLD's 2 (2x1), a 3x
# higher structural drag, confirmed against realized data (QQQ 2015-2026: TQQQ lost
# ~14.9%/yr to decay alone vs QLD's ~5.0%/yr). QLD trades lower raw CAGR for better
# Sharpe and shallower drawdown in every core/satellite combination tested.
#
# A (0.65->0.80 core, 0.35->0.20 tqqq, 0.0 qld, 0.0 cash) -- established uptrend,
#   60.4% of history, 351 weeks. Four-leg search: trims satellite from 35% to 20%
#   (all TQQQ, QLD not used), +0.030 full-timeline Sharpe (0.988->1.013 -- note this
#   backtest predates the QLD change and used a slightly different core baseline
#   Sharpe than the 3-leg number above; treat the DELTA as the finding, not the
#   absolute levels across the two studies), CONFIRMED on the 2020+ holdout slice
#   (1.116, an improvement over baseline there too). Largest state by far (62% of
#   weeks) so this is the best-evidenced change in this update.
#
# B (0.25, 0.75, 0.0, 0.0) -- UNCHANGED. Four-leg search on B found a "better"
#   search-period weight (0.90 core / 0.10 tqqq) but it made FULL-timeline Sharpe
#   WORSE (-0.036 vs baseline) -- classic search-only overfit, consistent with B's
#   already-flagged 4-episode/28-week sample. Kept at the existing 25/75/0/0 split;
#   see the original per-state note below for that rationale.
#
# C (1.0, 0.0, 0.0, 0.0) -- UNCHANGED. Four-leg search found switching to 100% TQQQ
#   satellite, but full-timeline Sharpe was WORSE (-0.069) -- another search-only
#   overfit on a thin (28-week) sample. Confirms the existing "stay 100% core"
#   conclusion rather than displacing it.
#
# D (0.55/0.20/0.0/0.25 -> 0.0/0.0/0.70/0.30) -- pullback in uptrend, 13.5% of
#   history, 79 weeks, second-most after A. Four-leg search: drops core AND TQQQ
#   entirely in favor of 70% QLD + 30% cash, +0.025 full-timeline Sharpe, CONFIRMED
#   on the 2020+ holdout (1.088). Re-examined 2026-09-01 (user request) with a full
#   2D QLD x XLU grid via state_d_deep_dive.py: the grid-wide "optimum" (QLD=0/
#   XLU=0/cash=100%) is a corner-solution artifact -- search Sharpe 15.695 but
#   holdout CAGR only 2.98%, MaxDD -0.17% -- rejected as economically meaningless,
#   same pattern as the corner solutions caught elsewhere in this file. Excluding
#   that corner, the legitimate interior region is QLD 10-30% / XLU 20-50% / cash
#   ~30%, consistent with the original per-state XLU-for-D subagent finding.
#   Episode-by-episode check (28 episodes since 2015) found XLU only helps in 9 of
#   them -- concentrated in the sharp drawdowns (Dec 2015, Oct 2018, Mar 2020 COVID,
#   Jan 2022, Mar 2025, Feb-Mar 2026) -- and hurts in the other 19, mostly
#   rally/recovery episodes where QLD's leverage captures more upside. User briefly
#   adopted the XLU tilt (30% QLD/40% XLU/30% cash) the same day, then reverted
#   back to 70% QLD/30% cash after a full-portfolio backtest comparison showed the
#   tilt costs CAGR and Sharpe at the whole-portfolio level (net Sharpe 1.098 vs
#   1.109, CAGR 22.13% vs 22.91%) even though it improves state D's OWN isolated
#   Sharpe (1.729 vs 1.610) and roughly halves state D's own MaxDD (-8.59% vs
#   -12.04%) -- state D is only 13.5% of history, so the isolated improvement
#   doesn't carry through to the full portfolio. REVERTED 2026-09-01 (user
#   decision) to the original 70% QLD / 30% cash; the interior region and the
#   isolated-state numbers above are kept as a documented option, not adopted.
#
# E (0.50, 0.0, 0.0, 0.50) -- UNCHANGED. Four-leg search's "best" was 100% cash --
#   a corner solution (cash's near-zero variance trivially wins a Sharpe objective
#   regardless of real foregone return, confirmed as a recurring artifact across
#   this project's search work) -- REJECTED regardless of its Sharpe number, not
#   adopted. Kept at the existing 50/0/0/50 split.
#
# B (0.75, 0.25, 0.0, 0.0, 0.0) -- CHANGED 2026-09-02 from (0.25, 0.75, 0, 0, 0),
#   applied together with the return-frontier step below. Full-history re-sweep (paper-track/improvement_search.py
#   and improvement_search_r2.py) is MONOTONIC -- less leverage in B is better at
#   every step in BOTH eras on CAGR, Sharpe and MaxDD (25/75 -> 75/25: 11.61% /
#   0.682 / -38.8% -> 12.30% / 0.765 / -29.8%; beta-matched control 0.686, PASS).
#   Mechanism: B ends by failing (exit to C/F) in 14 of 27 episodes and QQQ is
#   negative inside 17 of 27; the live 25/75 was fit on 4 episodes that all
#   happened to succeed. Cost on real SPMO-era instruments: -1.74pp CAGR
#   (20.02% -> 18.28%), +0.022 Sharpe. Same lesson as F: thin recent window.
#   See STRATEGY.md "Improvement search on full history".
#
# A (0.70, 0.30, 0, 0, 0) and D (0, 0, 0.85, 0, 0.15) -- CHANGED 2026-09-02 from
#   A (0.80, 0.20) / D (0, 0, 0.70, 0, 0.30), together with the micro overlay being
#   DISABLED (MICRO_OVERLAY_ENABLED below). These three are NOT an edge: they are a
#   deliberate step up the RETURN FRONTIER (paper-track/return_frontier.py, STRATEGY.md
#   "The return frontier"), chosen by the user after asking how to raise CAGR. Leverage
#   in the trend states A/D moves CAGR and MaxDD together with Sharpe nearly flat
#   (proxy 0.765 -> 0.752 across the step), so the choice is a risk preference, not a
#   finding. Combined design vs the previous live design:
#     26y proxy   15.69% / 0.752 / -32.4%   vs   11.61% / 0.682 / -38.8%  (better on all 3
#                                                because the B fix buys ~9pp of drawdown)
#     real SPMO   23.25% / 1.061 / -26.7%   vs   20.02% / 1.116 / -19.3%  (COVID-shaped
#                                                events now ~-27% instead of ~-19%)
#   Leverage was NOT added to B, C, E or F: the search showed leverage in the
#   counter-trend states (50 < 200) is harmful, not merely risky -- C=80/20 cost 4.9pp
#   in 2022 on real instruments. The vol target is not a return lever (20% is the CAGR
#   peak). If drawdowns ever need to come back down, walk this exact path in reverse:
#   A first (costs the most Sharpe), then D, then re-enable the micro overlay.
#
# F (0.0, 0.0, 0.0, 0.0, 1.00) -- CHANGED 2026-09-02 from (0.30, 0, 0, 0, 0.70)
#   to 100% cash. Earlier four-leg search had found switching to 20% TQQQ / 80%
#   QLD was the single WORST result in that whole study (full-timeline Sharpe
#   -0.106 vs baseline) -- "satellite hurts in F, lean into cash" was already the
#   conclusion; this change follows it to the corner. Evidence is the 2000-2026
#   QQQ-core stress test (paper-track/long_history_backtest.py +
#   drift_band_test.py, with vol targeting and the 3% band live):
#     LIVE (F=30/70)   CAGR 11.36%  Sharpe 0.665  MaxDD -42.1%  42.5 rebal/yr
#     F -> 100% cash   CAGR 11.61%  Sharpe 0.682  MaxDD -38.8%  38.6 rebal/yr
#   A Pareto improvement on all three, and it trades LESS. Why this is not the
#   usual cash-corner artifact (cf. state E below, where 100% cash was rejected):
#   it PASSES the exposure-matched control -- flatly de-levering the live design
#   to the same average equity exposure gives 11.12% / 0.667 / -41.4%, i.e. worse
#   than the F-specific cash move, so the gain is from WHEN the cash is held, not
#   merely from holding less risk. Caveats, stated honestly:
#     - The benefit is concentrated in 2000-2015 (7.37%/0.479 vs 6.88%/0.451);
#       2015-2026 is a dead heat. This is an out-of-sample-era result, which is
#       the good direction, but it is not confirmed in the recent era.
#     - It helps in only 8 of 27 F episodes; the live design wins the other 19.
#       The aggregate gain is a positively-skewed insurance payoff -- a few large
#       avoided losses paying for many small foregone gains. Expect it to feel
#       wrong most of the time it fires.
#     - Dot-com improves -32.1% -> -21.7%; the 2011 whipsaw WORSENS -14.0% ->
#       -16.0%. It is protection against sustained declines, not against chop.
#   Also tested and NOT adopted: E+F -> cash (11.33%/0.671/-36.2%, gives up CAGR
#   for drawdown) and D+E+F -> cash (8.64%/0.566/-34.8%, clearly worse).
#
# Below-state substate research (VIX/credit-spread/breadth/utilities-relative-
# strength, both LEVEL and RATE-OF-CHANGE versions, paper-track/substate_research.py
# and substate_research_deltas.py) found nothing that survived a corner-solution
# check, a holdout check, AND a placebo check (random splits cleared the same
# "looks like a finding" bar ~10% of the time by chance) -- concluded not worth
# pursuing further; the six states are treated as the right granularity, not a
# stepping stone to a finer one. See STRATEGY.md for the full writeup.
#
# RE-RUN 2026-09-02 for states D and E specifically (the user asked whether they
# hide a bigger-cash substate the way F turned out to), on the full 1999-2026 QQQ
# history rather than the thin 2015+ window -- paper-track/de_substate_search.py.
# Still nothing. Nine QQQ-only signals x 3 split points x 2 cash depths = 108
# candidates; 6 improved Sharpe in both eras, best by +0.007 (vs +0.017 for the F
# change), and ALL SIX FAILED a max-statistic permutation test at p=0.580 -- the
# null best-of-108 gain has median +0.009, i.e. a RANDOM split of state E's days
# typically beats the best real signal. Flat cash increases are no better: D is
# strictly worse the more cash it holds, E's cash axis is nearly flat. Two
# independent negative results now; do not re-run without a genuinely new signal
# source. F's success came from fixing the SAMPLE WINDOW, not from finer
# conditioning -- that is the transferable lesson, not "look for more substates".
#
# --- Original 3-leg (TQQQ-only satellite) history below, preserved since B/C/E/F
# --- are unchanged and this is still their operative rationale ---
#
# A (0.65, 0.35, 0.0) [pre-QLD] -- Sharpe plateau 0.30-0.40 satellite (~0.964),
#   0.35 sat inside it. Core/cash axis tested separately: shallow peak near
#   core=55%/cash=10% (Sharpe +0.0015 over full deployment) -- inside the noise
#   floor of everything else tested, left alone. Superseded by the four-leg result
#   above.
#
# B (0.25, 0.75, 0.0) -- reclaim, 3.5% of history, only 4 independent episodes
#   (22/16/30/29 trading days each) in the whole 10.9yr window. EVERY axis tested
#   here points the same direction -- more satellite, not less, no cash -- and the
#   curve doesn't turn over until ~80% satellite (Sharpe 0.976) or on the core/cash
#   axis at all (monotonic to full deployment). Search/holdout split (2020-01-01)
#   improves in BOTH halves as satellite rises (search 1.045->1.077, holdout
#   0.960->0.966 at 30/70), which is some evidence against pure overfitting, but
#   with only 4 episodes that "holdout confirmation" is really 1-2 episodes on each
#   side reshuffled, not independent validation. 25/75 chosen by the user as a
#   deliberately conservative pick relative to the ~80% satellite peak the raw
#   sweep found -- treat the DIRECTION as more trustworthy than the MAGNITUDE.
#
# C (1.0, 0.0, 0.0) -- bounce in downtrend, 4.2% of history. Confirmed: satellite
#   strictly hurts (never tested nonzero, no data suggested it should be), and core
#   weight vs cash is monotonic all the way to 100% core -- stay fully invested.
#
# D (0.55, 0.20, 0.25) [pre-QLD] -- pullback in uptrend, 13.5% of history,
#   second-most after A. Satellite sweep flattens 20-25%, core/cash sweep
#   (satellite held fixed) plateaus at core 50-57% (peak Sharpe 0.964).
#   Search/holdout: FULL 0.957->0.964, SEARCH 0.995->1.047 (improvement), HOLDOUT
#   0.970->0.959 (small decline) -- roughly a wash to modestly positive. 25% cash
#   chosen by the user as a round number inside the flat part of the plateau.
#   Superseded by the four-leg result above.
#
# E (0.50, 0.0, 0.50) -- breakdown, 4.2% of history. Satellite: adding ANY strictly
#   hurts (monotonic decline from 0%). Core/cash: broad plateau 44-50% core, current
#   50% sits in it (peak ~47%, indistinguishable from 50% given the flatness).
#
# F (0.30, 0.0, 0.70) [SUPERSEDED 2026-09-02 by 100% cash -- see the F block
#   above for the change and its evidence; kept here as the operative rationale
#   for the 30/70 split that stood until then]
#   -- established downtrend, 14.3% of history, THIRD-most after
#   A and D -- not a fringe case. Satellite: same as E, adding any strictly hurts,
#   and hurts FASTER than E does. Core/cash: unlike every other state tested, max
#   drawdown is COMPLETELY PINNED at -32.3% across the entire 0-100% core sweep --
#   whatever sets the account's worst drawdown, it isn't happening during F. Peak
#   Sharpe 0.9654-0.9655 on a broad plateau at core 27-37%; the old EF_CORE_WEIGHT
#   design shared 50% with E, which was too high specifically because of F. 30%
#   chosen inside that plateau.
#
# Combined effect of the B and F changes vs the prior uniform-B/EF design, tested
# together 2026-08-29: SPMO-core full window Sharpe 0.964->0.978 (CAGR 25.4%->26.5%,
# MDD unchanged -32.3%), mirror-core Sharpe 1.021->1.027. Same drawdown either way on
# both cores -- this reads as a real efficiency gain, not a risk trade-off, but B's
# thin sample (4 episodes) means it carries much less confidence than F's (which
# rests on 14.3% of history, the same order of evidence as D).
#
# E (0.50/0.0/0.0/0.0/0.50 -> 0.0/0.0/0.0/0.50/0.50) -- breakdown, 4.2% of
# history, 32 weeks. Added 2026-08-31: XLU (utilities sector, ~0.08% expense
# ratio, cheaper than SPMO itself) as a FIFTH leg, used only in this state --
# not blended into core. Fully replaces E's 50% core allocation with 50% XLU;
# the 50% cash leg is untouched. This is the one candidate from an extensive
# defensive-instrument search (paper-track/five_leg_xlu_search.py,
# five_leg_search_all_candidates.py testing SCHD/VYM/USMV, a standalone BRK.B
# test) to survive THREE independent validation passes: (1) the four/five-leg
# per-state search vs. the live baseline over the full continuous timeline,
# holdout-confirmed; (2) a finer-grid robustness check; (3) fully isolated
# single-state validation (paper-track/isolated_state_validation.py) using
# ONLY state E's own discontiguous weeks, split into pre/post-2020
# search/holdout with NO anchoring to the rest of the portfolio's variance --
# candidate beat live weights on isolated holdout (+7.5% return, Sharpe 0.873
# vs live's +4.5%, Sharpe 0.635). A parallel test of the SAME candidate leg in
# state D, and of BRK.B in state E, both looked promising under method (1) but
# FAILED isolated validation (3) -- D's apparent gain was an artifact of
# blending with the rest of the portfolio's variance, not a real property of
# D's own weeks; BRK.B's E gain likewise didn't survive in isolation. Only
# E/XLU passed all three. Full calendar-year comparison (paper-track's
# ad-hoc year-by-year check, 2026-08-31): this change flips 2016 from -4.0% to
# +4.5%, improves 2022 from -16.6% to -14.3%, and every other year is
# untouched (states outside E don't reference this leg) -- cumulative return
# over the full 10.9yr window improves from +1130.8% to +1305.4%. Still rests
# on state E's thin sample (32 weeks total, 19 in the isolated holdout) --
# treat as the best-evidenced speculative change in this file, not a settled
# one, and revisit if E's live behavior ever looks off.
# 2026-09-06 -- SECOND STEP UP THE RETURN FRONTIER (user decision, "apply A
# 50/50 and D 100% QLD"). paper-track/strategy_review*.py and the ad-hoc
# frontier ladder run that day (STRATEGY.md, "Return frontier, step 2"):
#   A 70/30 -> 50/50 core/TQQQ (effective exposure 1.6x -> 2.0x)
#   D 85% QLD / 15% cash -> 100% QLD (1.7x -> 2.0x)
#   B, C, E, F, vol target (20%), drift band: UNCHANGED. The same ladder showed
#   raising VOL_TARGET_PA is the expensive rung (+0.2pp CAGR for a -26% instead
#   of -22% 2022-type year) and B leverage has NEGATIVE expected return on the
#   26y record -- neither was taken.
# Evidence: 26y proxy 15.69%/0.752/-32.4% -> ~18%/0.74/-36% (both eras
# monotone: A leverage costs ~0.01 Sharpe per 10pp step, D leverage ~free);
# real SPMO era 23.25%/1.061/-26.7% -> ~27%/1.0/-32%. This is a deliberate
# return-for-drawdown trade, NOT an edge: worst case is now about -36% on the
# proxy and a 2022-type year is about -25%. Do not read the higher CAGR as a
# discovery -- it is bought with drawdown, and the owner priced it.
TARGET_WEIGHTS = {
    'A': (0.50, 0.50, 0.00, 0.00, 0.00),   # 2026-09-07: REVERTED from (0.40, 0.60). The 09-06 step up spent the step-1/3 trim's Sharpe gain on leverage; the owner stepped back after the block bootstrap showed real-instrument Sharpe falls monotonically as A leverage rises and only the trim itself survives a persistence-respecting test. Earlier: (0.70, 0.30), (0.80, 0.20)
    'B': (0.50, 0.00, 0.00, 0.00, 0.50),   # 2026-11-11 (owner, "change b"): was (0.75, 0.25, ...) -- research_notes/deep_e_2026_11/bx_test.log; 2026-09-02: was (0.25, 0.75, ...)
    'C': (1.00, 0.00, 0.00, 0.00, 0.00),
    'D': (0.00, 0.00, 1.00, 0.00, 0.00),   # 2026-09-06: was (0,0,0.85,0,0.15) -- frontier step 2; 2026-09-02: was (0,0,0.70,0,0.30)
    'E': (0.00, 0.00, 0.00, 0.00, 1.00),   # 2026-09-19 (owner decision): was (0,0,0,0.50,0.50) -- XLU leg dropped from E; see the block below
    'F': (0.00, 0.00, 0.00, 0.00, 1.00),
}

# 2026-09-19, STATE E -> 100% CASH (owner decision after the E pair/union
# study, STRATEGY.md "State E -> 100% cash"). The E study's constant-E ladder
# showed the whole feasible range of E rows (all cash .. all XLU .. all SPMO)
# spans 0.013 of 26y Sharpe, i.e. the choice is inside noise; among the
# rows, 100% cash has the shallowest max drawdown on BOTH harnesses (real
# daily 37.30% / 1.475 / -18.6% vs 37.75% / 1.484 / -19.4% for 50% XLU; proxy
# 25.46% / 1.071 / -27.0% vs 25.74% / 1.077 / -28.5%, holdout 0.825 vs 0.828)
# and removes an instrument. Half-SPMO (+0.002 real Sharpe, -20.6% DD,
# holdout 0.818) and half-QQQ (+0.006, -21.1%) were the alternatives and were
# declined for the deeper tail. NOT an edge: a simplification with a neutral
# to slightly better tail, recorded as such. The XLU column stays in the
# weight tuple (weight 0) so every harness, log and guard keeps its shape;
# DEFENSIVE_INSTRUMENT is retained for the same reason.
# 2026-11-11, STATE B -> 50% SPMO / 50% CASH (owner decision 2026-11-10, "change b"). On the
# effective-B sessions that hold the B row (0.7% of real sessions, 3 spells; 1.2% proxy, 15 spells --
# the fast overlay turns 80-87% of macro-B days into A), holding less helped on both panels and grew
# monotonically toward cash: 75/25 SPMO/TQQQ -> 50% SPMO / 50% cash, on the design with deep-E and
# VIX-panic, real 52.7% / 2.039 / -18.3% -> 53.2% / 2.054 / -18.3%, proxy 33.8% / 1.384 / -23.6% ->
# 34.4% / 1.412 / -22.1%; holds ex-2020 and one session late; proxy 2001-02 and 2008 both better.
# Thin: the real evidence is 3 spells and the gain is small because the row rarely binds. 100% cash
# scored a little higher and was not taken. B's history: QQQ -11.6%/yr while in it.
# Canonical copy, taken at import (2026-09-23). Several research modules
# (d_substate_fresh and everything that imports it: drawdown_study,
# fall_protection_*) re-pin TARGET_WEIGHTS['E'] to the old 50% XLU row for
# their own reproductions. Any process that imports one of them alongside
# the live path would silently trade the wrong E row, so
# live_target_weights() refuses to run when the table differs from this.
_CANONICAL_TARGET_WEIGHTS = dict(TARGET_WEIGHTS)

# Instrument for each column of TARGET_WEIGHTS, in order.
TARGET_WEIGHT_LEGS = ('core', 'tqqq', 'qld', 'xlu', 'cash')

# Derived for backward compatibility with anything that reads a combined satellite
# weight (TQQQ + QLD together) rather than the two legs separately (e.g. earlier
# trigger prompts, the published evaluation artifact -- both predate the QLD split).
SAT_WEIGHT_LIVE = {s: w[1] + w[2] for s, w in TARGET_WEIGHTS.items()}

# The "cash" leg of target_weights() is held as BOXX (Alpha Architect 1-3 Month Box
# ETF), not literal uninvested buying power -- user preference, 2026-08-29. Backtested
# effect is negligible (BOXX tracks the T-bill proxy within ~0.16pp/yr, its own expense
# ratio; whole-strategy Sharpe identical to 3 decimal places using either as the cash
# return). The reason to hold it instead of plain cash is tax deferral: BOXX has no
# current income while held, unlike a cash sweep or a T-bill, which both pay taxable
# interest every period. Its 60/40 long-term/short-term blended rate under Section 1256
# does NOT apply here -- every gated state here runs weeks to months, so any BOXX sale
# will still be a short-term gain, same as everything else in this account. Confirmed
# tradable, fractional, in the live account (576391551) on 2026-08-29.
CASH_INSTRUMENT = 'BOXX'

# The "core" leg of target_weights() is held directly as the SPMO ETF itself,
# not the 15-stock proportionally-weighted mirror -- changed 2026-08-31 after
# paper-track/backtest_overlay_etf.py (ETF core) vs backtest_overlay_mirror.py
# (mirror core) showed SPMO-ETF-as-core wins on every axis paired with the same
# satellite/cash overlay: better Sharpe (1.065 vs 1.043 with the current
# post-QLD weights; 1.013 vs 0.987 with the prior TQQQ-only weights) and a
# materially shallower max drawdown (-30.4% vs -33.0%), not just a marginal
# CAGR edge either way. Removes the weekly Invesco top-15 scrape and its
# failure modes (stale data, reconstitution-week uncertainty), collapses 15
# core positions into 1, and eliminates core-side wash-sale tracking (the
# satellite/cash legs still churn and still need it). Confirmed tradable,
# fractional, in the live account (576391551) on 2026-08-31.
CORE_INSTRUMENT = 'SPMO'

# Core is pure SPMO -- NOT blended with gold. History: gold was blended INTO
# the core at a fixed 75/25 SPMO/gold split from 2026-08-31 to 2026-09-01,
# superseded the same day by moving gold OUT of the core into its own
# standalone leg (see STANDALONE_GOLD_FRAC below) after a stress test found
# the in-core design had a structural flaw: because core_weight is 0% in
# states D and E, the in-core blend meant gold exposure silently dropped to
# ZERO exactly during pullback/breakdown -- the states where a safe-haven
# asset matters most. A standalone top-slice, present in every state
# regardless of core_weight, tested better on EVERY metric in EVERY period
# (full timeline, pre-2020 search, 2020-24 holdout, and with gold's outlier
# +62.3% 2025 excluded) -- see the "Gold: from core-blend to standalone
# top-slice" section of STRATEGY.md for the full comparison, including the
# isolation check confirming this is gold's own diversification value, not
# just generic de-risking (an equal-weight cash slice underperforms the gold
# slice on Sharpe and CAGR in every period).
CORE_SPMO_FRAC = 1.0
CORE_GLD_FRAC = 0.0

# Both satellite instruments, in TARGET_WEIGHTS column order. TQQQ (3x) is the
# higher-return/higher-decay leg; QLD (2x) is the lower-decay/better-Sharpe leg
# (see the TARGET_WEIGHTS comment block above). A state can use either, both, or
# neither -- there's no requirement that a state pick exactly one.
SATELLITE_INSTRUMENTS = ('TQQQ', 'QLD')

# Defensive leg, used only in state E as of 2026-08-31 -- see the TARGET_WEIGHTS
# comment block for the three-pass validation this survived. Confirmed
# tradable/fractional (regular hours only, no extended-hours fractional) in the
# live account (576391551) on 2026-08-31.
DEFENSIVE_INSTRUMENT = 'XLU'

def target_weights(state):
    """Returns (core_weight, tqqq_weight, qld_weight, xlu_weight, cash_weight) for
    a given state letter, straight from TARGET_WEIGHTS -- the single source of
    truth. cash_weight is deployed into CASH_INSTRUMENT (BOXX), not held as raw
    buying power. Five legs since 2026-08-31 (XLU joined as a defensive leg used
    only in state E) -- see TARGET_WEIGHT_LEGS for the column order and
    SAT_WEIGHT_LIVE for a combined-satellite (TQQQ+QLD only, excludes XLU) view
    if a caller only needs total leveraged exposure. core_weight itself is a
    fixed 75/25 SPMO/GLD blend (CORE_SPMO_FRAC/CORE_GLD_FRAC), not pure SPMO
    -- split core_weight * account_value into those two instruments in that
    ratio, in every state that has a nonzero core_weight."""
    return TARGET_WEIGHTS[state]

# Micro overlay -- added 2026-09-01, paper-track/micro_macro_sweep.py,
# turnover_cost_model.py, and the lambda-interpolation frontier that found
# lambda=0.8 as the genuine Pareto-best point (better Sharpe AND CAGR than
# the full lambda=1.0 endpoint, for only slightly worse MaxDD). This is the
# ONE idea from an extensive session of research (MA-window sweeps, 3-MA
# classifiers, state-A "confidence" signals from four independently
# corroborating sources, a majority-vote composite) that survived every
# check: search/holdout, corner-solution, full-timeline blending, and
# turnover-cost modeling (net Sharpe 1.149 vs live's 1.111 at lambda=1.0,
# even better at lambda=0.8's 1.154 -- see STRATEGY.md). Everything else
# from that research either failed search/holdout, failed a corner-solution
# check, or -- most instructively -- validated in isolation but reversed
# once tested at the full-timeline level (the state-A "confidence" line,
# composite_turnover_cost.py): DO NOT re-derive a similar overlay from an
# isolated-cell result alone; always re-check at the full-timeline,
# cost-adjusted level before trusting it, the way this one was.
#
# Mechanism: split states A and D by whether a faster "micro" reading
# (compute_micro_agreement, 30/150-day SMAs, same six-state machine as the
# macro classifier) currently agrees with the macro (50/200) one:
#   A, micro agrees (reads A or B)   -> de-lever modestly (less TQQQ)
#   D, micro diverges (reads C/D/E/F) -> shift from QLD into core+cash
# States B, C, E, F are untouched -- those splits never had enough sample
# to test (see STRATEGY.md). lambda=0.8 blend between live and the fully
# micro-adjusted weight (see micro_macro_sweep.py for the fully-adjusted
# endpoint):
#
# DISABLED 2026-09-02 (MICRO_OVERLAY_ENABLED = False). The full-history improvement
# search (paper-track/improvement_search.py, _r2.py) re-examined it on 2000-2026:
# the overlay's A-half is simply a de-lever of state A (88/12 instead of 80/20 when
# the fast classifier agrees), and the A sweep shows Sharpe flat at 0.693-0.699 from
# 10% to 40% TQQQ while CAGR and MaxDD climb together -- i.e. it is a RISK DIAL, not
# the edge the 2015+ window made it look like (better Sharpe in 2015+, worse in
# 2000-2015: the fitted-era signature). Turned off as part of the user's move up
# the return frontier. The machinery below is kept intact and the function
# signatures are unchanged, so it can be re-enabled by flipping the flag; the
# _LIVE_* values are the A/D rows it was designed against, NOT today's rows -- if
# it is ever re-enabled, re-derive them from the current TARGET_WEIGHTS first.
MICRO_OVERLAY_ENABLED = False
MICRO_LAMBDA = 0.8
_LIVE_A, _NEW_A = (0.80, 0.20, 0.00, 0.00, 0.00), (0.90, 0.10, 0.00, 0.00, 0.00)
_LIVE_D, _NEW_D = (0.00, 0.00, 0.70, 0.00, 0.30), (0.70, 0.00, 0.00, 0.00, 0.30)
MICRO_OVERLAY_WEIGHTS = {
    ('A', True): tuple(round((1 - MICRO_LAMBDA) * b + MICRO_LAMBDA * n, 4) for b, n in zip(_LIVE_A, _NEW_A)),
    ('D', False): tuple(round((1 - MICRO_LAMBDA) * b + MICRO_LAMBDA * n, 4) for b, n in zip(_LIVE_D, _NEW_D)),
} if MICRO_OVERLAY_ENABLED else {}
# enabled: {('A', True): (0.88, 0.12, 0.0, 0.0, 0.0), ('D', False): (0.56, 0.0, 0.14, 0.0, 0.3)}
# disabled: {} -> target_weights_with_micro() returns TARGET_WEIGHTS[state] for every input


def target_weights_with_micro(state, micro_agrees):
    """target_weights(state), refined by the micro overlay for states A and
    D only -- WHEN MICRO_OVERLAY_ENABLED. It is disabled as of 2026-09-02, so
    this currently returns TARGET_WEIGHTS[state] regardless of micro_agrees;
    the parameter is kept so callers (live triggers, backtests) need no change.
    micro_agrees: bool from compute_micro_agreement() for the same
    date target_weights() is being called for -- whether the fast (30/150)
    classifier currently reads A or B. For every state/agreement combo NOT
    in MICRO_OVERLAY_WEIGHTS (B, C, E, F always; A when micro diverges; D
    when micro agrees), returns the plain target_weights(state) unchanged.
    Returns 5 legs (core, tqqq, qld, xlu, cash) -- see
    target_weights_with_gold() for the 6-leg version that also applies the
    standalone gold overlay; that is the one live triggers should call."""
    return MICRO_OVERLAY_WEIGHTS.get((state, micro_agrees), TARGET_WEIGHTS[state])

# Standalone gold top-slice -- added 2026-09-01, superseding the in-core
# 75/25 SPMO/gold blend the same day (see the CORE_SPMO_FRAC/CORE_GLD_FRAC
# comment above for why). Validated via gold_standalone_test.py and
# gold_offense_defense.py: a FLAT, UNIFORM weight across all six states beats
# every alternative tested, including per-state optimization (which overfit
# badly on thin per-state samples -- states C/E "optimized" to a nonsensical
# 0% with search-Sharpe >4.8, a corner-solution artifact from 10-13-week
# samples; states B/D/F pushed to the grid edge and state F's holdout Sharpe
# collapsed from 3.81 search to 0.058 holdout, textbook overfitting) and a
# defense-tilted design (more gold in D/E/F than A/B/C, testing the
# hypothesis that gold should lean in specifically during downturns) -- every
# tested tilt away from uniform, in either direction, UNDERPERFORMED flat on
# the honest 2020-24 holdout; the offense/defense Sharpe surface ridges along
# offense-weight == defense-weight, not toward extra defense weight. 20% beat
# 15% on every metric in every period tested (no tradeoff), so 20% was
# chosen over the also-defensible 15%. This weight trades off against EVERY
# other leg proportionally, not against cash alone -- see
# target_weights_with_gold() below.
#
# REMOVED 2026-09-01 (same day, user decision) -- STANDALONE_GOLD_FRAC set to
# 0.0. Gold is out of the live design entirely, by explicit user instruction,
# not because the backtest evidence turned against it -- an extensive
# follow-up research pass (candidate replacements BTAL/TLT/DBC/PDBC/KMLM,
# downturn-only variants, alternate uses of the freed-up slot -- cash, extra
# leverage, extra core -- both uniform and bucketed offense/defense, and a
# full continuous-fraction sensitivity sweep of all of the above) never found
# anything that beat gold's own risk-adjusted numbers. Kept here as a
# complete, working code path (not deleted) in case gold is reconsidered
# later -- flip STANDALONE_GOLD_FRAC back to reactivate it; every other
# function in this file (target_weights_with_gold, validate_weights_6leg,
# TARGET_WEIGHT_LEGS_WITH_GOLD) still works correctly at 0.0, it just
# degenerates to the plain 5-leg target_weights_with_micro() design with an
# always-zero gold leg.
STANDALONE_GOLD_FRAC = 0.0
GOLD_INSTRUMENT = 'IAU'

def target_weights_with_gold(state, micro_agrees):
    """The full live weight function -- target_weights_with_micro(), with the
    standalone gold overlay applied on top. Returns 6 legs in
    TARGET_WEIGHT_LEGS_WITH_GOLD order: (core, tqqq, qld, xlu, gold, cash).
    Gold is a flat STANDALONE_GOLD_FRAC in EVERY state (unlike XLU, which is
    state E only) -- every other leg is scaled down by (1 -
    STANDALONE_GOLD_FRAC) to make room, preserving their RELATIVE
    proportions from target_weights_with_micro().

    SUPERSEDED 2026-09-01 as the live entry point: triggers must now call
    target_weights_with_voltarget(), which applies the volatility-target
    overlay. This function remains correct and is kept for the gold code
    path (inert at STANDALONE_GOLD_FRAC=0.0)."""
    core, tqqq, qld, xlu, cash = target_weights_with_micro(state, micro_agrees)
    scale = 1 - STANDALONE_GOLD_FRAC
    return (core * scale, tqqq * scale, qld * scale, xlu * scale,
            STANDALONE_GOLD_FRAC, cash * scale)

# Instrument for each column of target_weights_with_gold()'s output, in order.
TARGET_WEIGHT_LEGS_WITH_GOLD = ('core', 'tqqq', 'qld', 'xlu', 'gold', 'cash')

# ---------------------------------------------------------------------------
# Volatility targeting -- added 2026-09-01. THE OUTERMOST OVERLAY: it runs on
# top of target_weights_with_micro(), and target_weights_with_voltarget() is
# what a live trigger should call.
#
# Mechanism: scale the four RISKY legs (core/tqqq/qld/xlu) by
#     multiplier = min(VOL_TARGET_CAP, VOL_TARGET_PA / realized_vol)
# and put whatever is freed into cash. Unlike every other part of this file,
# this reacts to REALIZED VOLATILITY rather than to a price-vs-moving-average
# state, so it responds in days instead of in 50/200-crossover time.
#
# WHY THIS AND NOTHING ELSE: an extensive 2026-09-01 search for a second
# defensive layer went 0-for-6 -- VIX level/change, credit spreads (Baa-10Y
# and its 252d-median deviation), breadth (% of a 510-name universe in
# uptrend), cross-asset ETFs (DBC/UUP/KMLM/VXUS/GLD/TLT/BTAL/TAIL/...), QQQ's
# own DMA slope+acceleration, and substate splits ALL failed out-of-sample.
# The DMA-slope rule looked strongest until an exposure-matched control showed
# ~2/3 of its "edge" was simply holding more, and a 3.2x larger sample (197
# state-F weeks instead of 62) moved its p-value the WRONG way (0.083 ->
# 0.189) and flipped its episode record from 11-helped/2-hurt to 11/15.
# Volatility targeting is the one idea that survived the same gauntlet.
#
# VALIDATION (paper-track/voltarget_and_sp500_test.py, 2000-2026, QQQ-core
# proxy with validated synthetic 2x/3x legs, net of the 4bps cost model):
#   period                  live CAGR/Sharpe/MaxDD   vol-target 20%
#   2000-07..2015-10 (OOS)   4.51% /0.311/ -65.1%    8.03% /0.512/ -37.9%
#   2015-11..2026-08 (fit)  23.11% /1.051/ -26.7%   20.60% /1.060/ -20.1%
#   FULL 2000..2026         11.84% /0.617/ -65.1%   13.06% /0.746/ -37.9%
# Pareto-better over the full window on ALL THREE metrics, and it improves the
# OUT-OF-SAMPLE slice far more than the fitted one -- the opposite of an
# overfit signature.
#
# It passes the exposure-confound control that killed the DMA rule: flat
# de-levering to the SAME average beta (0.96) returns only 4.45% with -60.4%
# MaxDD in the OOS slice, vs vol targeting's 8.03%/-37.9%. The edge is in
# WHEN it de-levers, not how much on average. Turnover is also slightly LOWER
# than live (12.0x vs 12.9x/yr) -- it smooths some state transitions.
#
# PARAMETERS. Lookback 30 TRADING days = 6.0 calendar weeks (median-verified).
# Chosen from a 2wk..12wk sweep at three target levels: full-period Sharpe
# peaks at 6-7wk in every target column, and 6-8wk is a flat PLATEAU, not a
# spike. Shorter is worse on every axis AT ONCE -- lower CAGR, lower Sharpe,
# deeper drawdown AND higher turnover, because a noisier vol estimate trades
# more (3wk: 12.64%/0.716/-41.0%/13.2x vs 6wk: 13.06%/0.746/-37.9%/12.0x).
# All 18 (lookback x target) combinations tested beat live on full-period
# Sharpe and MaxDD, so the DECISION to vol-target is robust to the parameter;
# only the fine-tuning is uncertain.
#
# VOL_TARGET_PA = 0.20 targets return; 0.15 is the also-defensible
# drawdown-floor choice (full period 11.71%/0.757/-28.3%) -- one-line change.
#
# CAP MUST STAY AT 1.0 (de-lever only, never lever up). cap=1.5 was tested and
# is WORSE where it matters: it levers up into the calm before a crash, taking
# COVID from -16.2% to -22.3%.
#
# WHAT IT DOES NOT FIX: COVID-style crashes. A 5-week crash and 20-week
# recovery is faster than any 6-week vol estimate (-16.2% vs live's -15.9%).
# Its value is in SUSTAINED declines: the dot-com goes from -54.7% to -28.6%
# and 2011's whipsaw from -22.2% to -18.4%. Do not expect crash protection.
#
# CAVEAT: validated on a QQQ-core proxy because SPMO does not exist before
# 2015. The mechanism is instrument-independent so it should carry, but the
# exact CAGR figures do not transfer -- on the real SPMO-era instruments the
# cost in that (bull-dominated) window is smaller than the proxy suggests.
VOL_TARGET_PA = 0.20        # annualized target volatility for the risky sleeve
VOL_LOOKBACK_DAYS = 30      # trading days (= 6.0 calendar weeks)
# 2026-09-07: the volatility ESTIMATOR became max(vol10, vol30) -- the fast
# window only ever RAISES the estimate, so it can only de-lever, never lever
# up. Idea came from an outside report; tested on the live design in
# vol_estimator_family.py / vol_estimator_daily.py. Real DAILY with the drift
# band (the harness that matches how we actually trade): 31.86% / 1.154 /
# -33.2% -> 31.94% / 1.206 / -30.1%, holding at 10bp and 20bp costs, turnover
# essentially unchanged (17.1 -> 17.2x/yr) though rebalances rise 55 -> 69/yr.
# 26y proxy 0.918 -> 0.942 with BOTH eras up (search 1.112 -> 1.158, holdout
# 0.771 -> 0.781). It is a surface, not a spike: every max(fast, slow) pair
# beats its own single-window counterpart and 10 is an interior optimum
# (max(5,30) 1.208 Sharpe but 81 rebalances/yr and a worse drawdown;
# max(15,30) 1.185). KNOWN COST, accepted by the owner: real WEEKLY CAGR
# falls 33.34% -> 32.49% and weekly MaxDD widens -27.0% -> -27.4%, so this
# did NOT clear the usual "better on proxy AND real on every metric" bar --
# the weekly harness re-decides only weekly, which largely wastes a 10-day
# reading. It also raises execution sensitivity: an extra session of lag
# costs this estimator 2.2pp of CAGR against 1.4pp for vol30 alone.
# 2026-09-09 REVERT (owner decision; the 09-07 change freeze was lifted for
# this one change). The max(10,30) estimator was applied 2026-09-07 on a
# de-levering-speed argument. Three independent studies on 09-08/09 measured it:
#   - overlay_interactions: +0.026 Sharpe with a CI spanning zero, its entire
#     edge inside COVID 2020, negative inside dot-com and 2022, +13
#     rebalances/yr (68 vs 55) for zero CAGR; LIVE with the plain 30d is the
#     ONE cell statistically indistinguishable from LIVE on the full proxy,
#     both eras and real rows (22.15/0.912/-33.3, real 31.40/1.248/-25.0).
#   - recovery_study: a certain -2.1pp/yr of recovery-window return, CI
#     [-3.3,-1.1], from holding the multiplier down longer after troughs.
#   - overnight_intraday: its real benefit is narrow -- the deepest cut (0.5)
#     already in place on 37 vs 31 of the 66 worst-1% gaps, "never" 8 vs 18.
# Net: a defined trade -- a deeper cut on ~1 in 10 first-gaps of a new episode
# against more churn and slower recovery -- resolved by the owner for the
# simpler estimator. The code path is kept and tested so it can be re-enabled
# by flag; realized_vol_live() returns the plain 30d when disabled.
# 2026-10-22 RE-ENABLED (owner decision: "Embed the change"), on the Monte
# Carlo (paper-track/monte_carlo_improve.py, research_notes/monte_carlo_improve.md):
# paired against the live 2026-10-09 design on 1,000 block-bootstrapped
# 10-year paths in 12 cells (proxy / 2000-2015 holdout / real ETFs x mean
# block 20/60/120/250), max(10,30) has the higher Sharpe on 55-73% of paths
# and the shallower MaxDD on 79-93% in EVERY cell, median CAGR -1.3..+0.6pp,
# ~+7 rebalances/yr. Against plain 30d at the exposure-matched target
# (18.2-18.6%) it still wins all 12 cells (Sharpe +0.002..+0.016, MaxDD
# +0.0..+1.5pp), so about a third of the gain is timing and two thirds is
# lower average exposure. It holds on the holdout panel, which has no COVID
# 2020 (the 09-09 objection), and under one session of execution lag. Still
# standing from 09-09: more churn and the slower-recovery cost.
# The VIXM sleeve's stress test stays on the plain 30d (vixm_state), as the
# sleeve was specified and validated on it.
VOL_FAST_LOOKBACK_DAYS = 10   # trading days; the fast leg of the max
VOL_ESTIMATOR_MAX_ENABLED = True    # RE-ENABLED 2026-10-22 (owner); was reverted 2026-09-09: see notes above
VOL_TARGET_CAP = 1.0        # never exceed the un-scaled weights; do NOT raise
TRADING_DAYS_PER_YEAR = 252


def realized_vol(dates, px, as_of=None, lookback=VOL_LOOKBACK_DAYS):
    """Annualized realized volatility of daily returns over the trailing
    `lookback` TRADING days ending at `as_of` (default: the last date).
    dates must be sorted ascending and px keyed by those dates -- the same
    (dates, px) pair passed to compute_states(). Returns None when there is
    not enough history, which callers must treat as "no scaling" (multiplier
    1.0), never as zero. Uses only data at or before `as_of`: no lookahead."""
    if as_of is None:
        as_of = dates[-1]
    try:
        end = dates.index(as_of)
    except ValueError:
        return None
    if end < lookback:
        return None
    rets = [px[dates[i]] / px[dates[i - 1]] - 1 for i in range(end - lookback + 1, end + 1)]
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / (len(rets) - 1)
    return (var ** 0.5) * (TRADING_DAYS_PER_YEAR ** 0.5)


def realized_vol_live(dates, px, as_of=None):
    """THE volatility estimate live triggers must use (2026-09-07).

    max(realized_vol(30d), realized_vol(10d)) when VOL_ESTIMATOR_MAX_ENABLED,
    otherwise the plain 30-day figure. Taking the MAX means the fast window
    can only ever raise the estimate, hence only ever shrink the multiplier:
    this de-levers faster into a shock and never levers up faster out of one.

    Returns None only when the SLOW window has insufficient history (the
    same condition the 30-day estimator returned None for), so callers keep
    the existing "None -> multiplier 1.0" fallback unchanged. A None fast
    reading with a valid slow one degrades to the slow reading."""
    slow = realized_vol(dates, px, as_of=as_of, lookback=VOL_LOOKBACK_DAYS)
    if slow is None or not VOL_ESTIMATOR_MAX_ENABLED:
        return slow
    fast = realized_vol(dates, px, as_of=as_of, lookback=VOL_FAST_LOOKBACK_DAYS)
    return slow if fast is None else max(slow, fast)


def vol_target_multiplier(vol, target=VOL_TARGET_PA, cap=VOL_TARGET_CAP):
    """min(cap, target/vol), with vol=None/0 -> 1.0 (no scaling). Never
    exceeds `cap`, so with cap=1.0 this can only ever REDUCE risk."""
    if not vol or vol <= 0:
        return 1.0
    return min(cap, target / vol)


# Rebalance drift band -- added 2026-09-01, together with the removal of the
# old per-leg "$100 or 0.3%" trade threshold (user decision: gate on how wrong
# the WHOLE portfolio is, not on how small each individual leg's trade is).
#
# THE PROBLEM IT SOLVES. Before volatility targeting, live weights only moved
# on a regime change, so "check daily, act on change" was exact. With vol
# targeting the target drifts a little EVERY day, so acting on any difference
# would trade ~250x/year, while a weekly-only rule can sit badly off-target
# during a fast vol spike -- precisely when being off-target costs most.
#
# THE RULE (paper-track/drift_band_test.py): rebalance when the regime changes
# (always, regardless of drift) OR when L1 drift -- sum over the 5 legs of
# |target_i - held_i| -- exceeds REBALANCE_DRIFT_BAND. Because the legs must
# each sum to 1.0, an L1 drift of X corresponds to roughly X/2 of the
# portfolio sitting in the wrong leg; the 0.03 band is therefore about "1.5
# percentage points of the portfolio is misallocated".
#
# WHY 0.03. A daily-resolution simulation that lets held weights DRIFT with
# realised returns between rebalances (more realistic than this repo's weekly
# backtests, which silently reset to target every week) found performance is
# FLAT across the whole 2%-20% band range -- full-period CAGR 11.35-11.43%,
# Sharpe 0.664-0.669, MaxDD -41.4% to -42.5%. The band is therefore
# essentially free in return terms and was chosen on operational grounds:
#
#   band     reb/yr   turn/yr    CAGR   Sharpe   median gap   max gap
#   2%         52.4    15.92x  11.35%    0.665        1 day     51 days
#   3%  (live) 42.5    15.77x  11.36%    0.665        2 days    74 days
#   5%         32.7    15.49x  11.35%    0.665        3 days    93 days
#   8%         26.9    15.28x  11.42%    0.667        3 days   118 days
#   10%        24.5    15.09x  11.40%    0.666        4 days   128 days
#   weekly     66.1    15.48x  11.35%    0.668        3 days     4 days
#
# 0.03 was picked (user decision 2026-09-01, after briefly running 0.05) for
# tighter tracking: max gap 74 days vs 5%'s 93, median 2 days vs 3, and it is
# the only band in the range that also improves MaxDD (-42.1% vs -42.5%), at
# the cost of ~10 more rebalances/year. 2% was considered and rejected -- it
# adds ~20 rebalances/year over 3% for literally identical CAGR and Sharpe and
# a slightly WORSE drawdown, and at a 1-day median gap it would trade most
# days, multiplying wash-sale surface and tax-lot fragmentation for nothing.
#
# The honest summary is that the whole 2%-10% range is one flat plateau on
# return (CAGR 11.35-11.42%, Sharpe 0.665-0.667), so this constant is an
# OPERATIONAL choice about trade frequency, not a return one. The two eras
# disagree on the "best" band by margins well inside noise (OOS prefers 10%,
# the fitted window prefers 5%) -- a reason not to fine-tune further. Costs
# the 4bps model does NOT capture -- wash sales, tax-lot fragmentation, and
# execution risk on each live order -- all argue against going tighter than
# this, and are the real reason 2% was declined.
#
# RESPONSIVENESS CHECK (the point of the band). Traced through the COVID
# crash, the band fires repeatedly and fast: at 0.03 it rebalances through the
# crash walking the risky sleeve from 100% down to ~13% as realised vol goes
# 14% -> 79% (5% fires 12 times in that window, 2% fires 17, 10% fires 9 --
# all of them catch the move; the tighter bands only add refinements). It then
# correctly HOLDS through the late-March plateau, when vol stayed high but
# stopped changing. Regime changes bypass the band entirely, so genuine state
# transitions are never delayed by it.
#
# NOTE for the drift-aware view of the overlay: in that same daily simulation
# vol targeting still wins clearly over no vol targeting -- full period 11.43%
# /0.669/-41.6% (band 20%) vs 9.56%/0.517/-69.9% -- though both CAGRs are
# lower than the weekly backtests report, because weekly backtests reset to
# target every week and so quietly assume free rebalancing.
# 2026-09-09 (owner, execution item 3): 3% -> 5%. drift_band_test.py re-run
# under the reverted 30d estimator: 5% is performance-neutral (full 18.02/
# 0.740/-36.3 vs 17.98/0.739/-36.4 at 3%; OOS 12.72/0.594 vs 12.74/0.595 at 2%;
# search 25.97/0.923 vs 25.85/0.921) at 33 vs 42 rebalances/yr on the base
# design; full live design 22.18/0.913/-33.6 (S 1.103 H 0.768) at 47 vs
# 22.15/0.912/-33.3 (S 1.100 H 0.769) at 55 rebalances/yr, L1 turnover
# 31.6x vs 31.8x. Fewer trades = fewer chances for a same-session trade to become a
# next-session one, which the 09-09 studies priced at ~2.5pp/yr per slipped
# session -- far more than the band itself moves. Regime changes and the
# zero-leg sweep bypass the band as before.
REBALANCE_DRIFT_BAND = 0.05

# A leg whose TARGET is exactly zero but which is still HELD above this weight
# fires a rebalance on its own, regardless of total L1 drift. Added 2026-09-04.
#
# THE SYMPTOM. On 2026-09-04 realised vol fell below the 20% target, so the
# multiplier hit 1.0 and the cash target became exactly 0.00%. The account held
# 0.50% BOXX. Total drift was 0.99%, inside the band, so nothing traded -- and
# nothing would, until some unrelated move pushed drift past 3%. A leg the
# design says should not exist would have sat there indefinitely.
#
# WHY THIS IS NOT THE PER-LEG THRESHOLD THAT WAS REMOVED. The "$100 or 0.3%"
# per-leg skip deleted on 2026-09-01 decided which legs to SKIP once a
# rebalance had already fired, and it left small legs permanently adrift. This
# is the opposite: it only ever ADDS a reason to fire, never suppresses one,
# and when it fires every leg still goes to target. Do not read the 2026-09-01
# rule as forbidding this one.
#
# WHAT THE EVIDENCE ACTUALLY SAYS (paper-track/zero_leg_sweep_test.py, daily
# 2000-2026 proxy). This change is FREE, not PROFITABLE -- CAGR, Sharpe and
# MaxDD are identical to three decimal places in all three eras (full 15.69% /
# 0.752 / -32.4%; OOS 11.25% / 0.603; fitted 22.29% / 0.941), for +0.2
# rebalances/yr and +0.01x turnover. It is adopted for COHERENCE, not return:
# "target 0% means hold 0%". Anyone re-deriving this should know the numbers
# do not argue for it, and would not argue against removing it either.
#
# The stub is also rarer than it looks: a zero leg set to exactly 0 stays at 0
# under drift (0 * (1+r) = 0), so it can only reappear when the TARGET changes
# to zero while something is still held. Stub days are 0.7% of history without
# this rule, 0.0% with it at 0.001. It cannot oscillate.
#
# 0.001 (0.10%) fully clears it; 0.0025 and 0.005 test identically but leave
# ~0.16% stubs standing. 0.10% of a $100k account is ~$100, comfortably above
# fractional-fill dust, so the tighter value was taken.
ZERO_LEG_EPS = 0.001


def weight_drift(target, held):
    """L1 distance between a target and a held weight tuple: sum |t_i - h_i|.
    Both must be same-length weight tuples (5 legs, in TARGET_WEIGHT_LEGS
    order). Returns 0.0 when held is None/empty (nothing held yet)."""
    if not held:
        return 0.0
    return sum(abs(t - h) for t, h in zip(target, held))


def needs_rebalance(target, held, regime_changed, band=REBALANCE_DRIFT_BAND,
                    zero_leg_eps=ZERO_LEG_EPS, legs=None):
    """Should a trigger rebalance right now?

    Rebalance if the regime changed (ALWAYS -- a state transition is never
    gated by the band), if L1 drift from target exceeds `band`, if a leg whose
    target is exactly zero is still held above `zero_leg_eps` (see
    ZERO_LEG_EPS), or if nothing is held yet. Returns (bool, drift, reason) so
    the caller can log WHY it traded.

    Pass zero_leg_eps=None to get the pre-2026-09-04 behaviour (band only)."""
    if not held:
        return True, 0.0, 'initial allocation'
    drift = weight_drift(target, held)
    if regime_changed:
        return True, drift, 'regime change'
    if drift > band:
        return True, drift, f'drift {drift*100:.1f}% > band {band*100:.0f}%'
    if zero_leg_eps is not None:
        stubs = [i for i, (t, h) in enumerate(zip(target, held))
                 if t == 0.0 and h > zero_leg_eps]
        if stubs:
            legs = legs or {8: LIVE_LEGS8, 7: LIVE_LEGS7, 6: LIVE_LEGS}.get(len(target), TARGET_WEIGHT_LEGS)
            names = ', '.join(f'{legs[i]} {held[i]*100:.2f}%' for i in stubs)
            return True, drift, (f'zero-target leg held: {names} '
                                 f'(drift {drift*100:.1f}% was within band)')
    return False, drift, f'drift {drift*100:.1f}% within band {band*100:.0f}%'


# ---------------------------------------------------------------------------
# FAST RE-ENTRY OVERLAY -- added 2026-09-06 (paper-track/fast_ma_overlay_test.py,
# fast_ma_overlay_r2.py; STRATEGY.md "Fast re-entry overlay").
#
# The 50/200 classifier re-enters after a bottom in three steps -- C (100%
# core) -> B (75/25) -> A (50/50) -- which is what lost 2025 to a plain
# TQQQ/cash switch on the SAME 50-day line (May 1 -> Nov 18 2025: switch +73%,
# live +29%). This overlay reads the SAME six-state machine on a faster
# 20/100-day pair and uses it ONLY to skip rungs of that ladder:
#     macro B or C, fast A or B      -> hold state-A weights now
#     macro F,      fast A, B or C   -> hold state-C weights (100% core) now
# Nothing changes in A, D or E. It is NOT a state of its own and never
# de-risks -- it only ever adds exposure on the way back up.
#
# Evidence (26y proxy, live design 17.98% / 0.739 / -36.4%): 19.77% / 0.779 /
# -34.8%, Sharpe up in BOTH eras (search 0.922->0.937, holdout 0.594->0.655,
# the largest out-of-sample gain of anything tested 2026-09-06), exposure-
# and beta-matched controls pass at k=1.000 (same average exposure -- the gain
# is timing), max-statistic permutation over a 9-window grid p=0.01, and a
# plateau from 20/80 to 30/100. Real SPMO-era weekly: 26.60% -> 27.99%,
# Sharpe 1.004 -> 1.030, MaxDD unchanged. Cost: bear-market rallies -- 2022
# real -13.1% -> -16.9%, 2000 proxy -8pp. Short windows FAIL: 10-15-day fast
# windows push MaxDD to -41..-47% and lose the holdout gain (15/60: holdout
# 0.586 < live). 20/60 has ~1pp more real-era return but -38% MaxDD; 20/100
# is the Pareto point. Combining 20/60 and 20/100 (AND / OR / 3-MA stack)
# adds nothing beyond one or the other. Do not shorten FAST_SHORT_N below 20.
#
# The 30/150 micro overlay (disabled 2026-09-02) was a different thing: it
# changed A and D weights, was fit on 2015+ and did nothing on holdout. This
# one touches only B/C/F and is validated on the holdout first.
FAST_REENTRY_ENABLED = True
FAST_SHORT_N = 20
FAST_LONG_N = 100
FAST_REENTRY_MAP = {          # (macro state, fast state) -> state whose weights to hold
    ('B', 'A'): 'A', ('B', 'B'): 'A',
    ('C', 'A'): 'A', ('C', 'B'): 'A',
    ('F', 'A'): 'C', ('F', 'B'): 'C', ('F', 'C'): 'C',
}


def compute_fast_states(dates, px, buf=0.01):
    """Per-date fast (20/100) six-state reading -- the SAME classifier as
    compute_states(), faster windows. Feed the result for the decision date
    to target_weights_with_voltarget(fast_state=...)."""
    return dict(zip(dates, compute_states(dates, px, buf=buf,
                                          short_n=FAST_SHORT_N, long_n=FAST_LONG_N)))


def effective_state(state, fast_state):
    """The state whose TARGET_WEIGHTS row is held, after the fast re-entry
    overlay. fast_state=None (or overlay disabled) -> the macro state. A
    change in THIS value is what counts as a regime change for
    needs_rebalance() -- it is what actually moves the weights."""
    if not FAST_REENTRY_ENABLED or fast_state is None:
        return state
    return FAST_REENTRY_MAP.get((state, fast_state), state)


# MAIN WINS ON A DOWNGRADE (owner 2026-12-31 "Put these two to live"; research_notes/macro_first_2026_12, setup MD).
# When the main (50/200) state drops to a weaker one, the fast 20/100 read may not lift it (F -> C, B/C -> A) until
# the fast read itself changes. Weaker is by rank: A, D, B/C, E, F. Few cases (8 since 2001): an owner decision,
# not a proven gain. Applied through the fast read: a suppressed day carries FAST_SUPPRESSED, which lifts nothing.
MAIN_WINS_ENABLED = True
MAIN_WINS_FROM_SESSION = '2026-12-31'
STATE_RANK = {'A': 0, 'D': 1, 'B': 2, 'C': 2, 'E': 3, 'F': 4}
FAST_SUPPRESSED = 'F'


def main_wins_series(dates, states, fast):
    """{date: True while the main state overrules the fast read}. On when the main state drops a rank, kept until the
    fast read changes or the main state moves without dropping. states: list by date; fast: {date: state}."""
    out, on = {}, False
    for i, d in enumerate(dates):
        if i and states[i] != states[i - 1]:
            on = STATE_RANK[states[i]] > STATE_RANK[states[i - 1]]
        elif i and fast[d] != fast[dates[i - 1]]:
            on = False
        out[d] = on
    return out


def live_fast_states(dates, px, states=None, fast=None):
    """compute_fast_states with the days on which the main state wins set to FAST_SUPPRESSED (from
    MAIN_WINS_FROM_SESSION). Every live reading uses this one."""
    fast = fast if fast is not None else compute_fast_states(dates, px)
    if not MAIN_WINS_ENABLED:
        return dict(fast)
    states = states if states is not None else compute_states(dates, px)
    won = main_wins_series(dates, states, fast)
    return {d: FAST_SUPPRESSED if won[d] and d >= MAIN_WINS_FROM_SESSION else fast[d] for d in dates}


# ---------------------------------------------------------------------------
# EXTENSION TRIM -- added 2026-09-06 (paper-track/research_plan_gaps.py,
# research_plan_gaps_r2.py; STRATEGY.md "Extension trim").
#
# When the EFFECTIVE state is A and QQQ's close is more than EXTENSION_GAP
# above its 200-day SMA, hold the A row at EXTENSION_SCALE of its risky size
# (25% SPMO / 25% TQQQ / 50% BOXX at the live 50/50 row) instead of full.
# Nothing else changes. This is an "overheated" signal -- the opposite end
# from the 2026-09-01 "state-A confidence" line (micro agreement, price vs
# 20d, vol/VIX percentiles), which asked whether to de-lever CONFIRMED trend
# and was rejected; that rejection does not cover this rule.
#
# Evidence (26y proxy, live design with the 20/100 overlay 19.77% / 0.779 /
# -34.8%): 20.75% / 0.844 / -33.3%, Sharpe up in BOTH eras (search 0.937 ->
# 1.058, holdout 0.655 -> 0.680), exposure-matched (k=0.963, 0.742) and
# beta-matched (0.783) controls PASS, max-statistic permutation over a
# 9-threshold grid p=0.00, plateau 12-20% all both-era. Real SPMO-era weekly
# 27.99% / 1.030 / -31.4% -> 29.49% / 1.149 / -26.4%; real daily with the
# drift band 27.35% / 0.986 / -33.4% -> 29.40% / 1.105 / -32.6%. Improves
# the 80/20, 70/30 and 50/50 A rows alike, so it is not a leverage artifact.
# Cost: sits half-out through post-crash melt-ups (2009 -18pp proxy, 2020
# -4.5pp; real 2023 -3, 2024 -4). Rests on 65 episodes / 669 days in ~8
# extension regimes. The trim size is monotone (x0.75 .. x0.0 all improve):
# 0.5 is a deliberately non-corner pick -- do NOT push it toward 0.0 on the
# strength of that monotonicity (the project's standing corner-solution
# warning). ~+2 rebalances/yr.
EXTENSION_TRIM_ENABLED = True
# 2026-09-06 (later the same day): the single 200d/15% trim was replaced by a
# GRADED three-window version after the owner asked "can we do both, like a
# step down". Votes = how many of these are true on the decision date; the
# four risky legs of the A row are scaled by 1 - EXTENSION_STEP * votes
# (originally x0.75 / x0.5 / x0.25; step 1/3 since the third revision below).
# Each threshold sits at roughly the 90th-95th
# percentile of A-day gaps for its window, so it is one rule measured three
# ways, not three rules. Evidence vs the single trim (20.75% / 0.844 /
# -33.3%): 26y proxy 21.73% / 0.890 / -33.3%, holdout Sharpe 0.680 -> 0.748,
# exposure-matched (k=0.929) 0.744 and beta-matched 0.846 controls PASS;
# real SPMO-era weekly 29.49% / 1.149 / -26.4% -> 30.72% / 1.211 / -25.3%.
# Better on the proxy AND on real instruments on every metric, which is the
# bar. Other stepped variants (two-step on 200d, linear ramps, both-windows
# x0.25, 2-of-3 vote) all land between the single trim and this one.
# The REVERSED rule (step exposure UP when far BELOW the averages in C/E/F)
# was tested and rejected: MaxDD -51% to -68% on the proxy, holdout Sharpe
# 0.48-0.61 -- 2001/2002 falling knives; it only looks good on 2015+.
EXTENSION_RULES = ((100, 0.10), (150, 0.12), (200, 0.15))   # (SMA window, gap threshold)
# 2026-09-06 (third revision, owner decision): EXTENSION_STEP 0.25 -> 1/3, so
# the A row is scaled x2/3 / x1/3 / x0 -- at three votes the A row is 100%
# cash. Found while testing "does the trim make more leverage sensible"
# (leverage_under_trim*.py): trim depth is monotone and the gain comes from
# the bottom rung reaching zero, not from the window count (4/5-window sets
# at step 0.2 land on the 0.25 figures). Step 1/3 at A 50/50: proxy 21.73% /
# 0.890 / -33.3% -> 22.15% / 0.912 / -33.3%, holdout 0.748 -> 0.769,
# exposure-matched control 0.747 PASS, max-stat permutation over 8
# schedules p=0.00, real weekly 30.72% / 1.211 / -25.3% -> 31.40% / 1.248 /
# -25.0%, real daily 29.27% / 1.122 -> 29.62% / 1.146. Deeper schedules
# (1/.5/0/0, 1/0/0/0) test even better; 1/3 is the deliberate non-corner
# pick -- do NOT push it to zero-at-one-vote on that monotonicity. The
# owner then moved A to 40/60 (leverage is a pure risk dial: beta-matched
# control Sharpe == live at every rung), net: proxy 23.60% / 0.918 / -35.2%
# (search 1.112, holdout 0.771), real weekly 33.34% / 1.233 / -27.0%, real
# daily with the band 31.86% / 1.154 / -33.2%.
EXTENSION_STEP = 1.0 / 3.0                                  # trim per vote (x2/3, x1/3, x0)
EXTENSION_GAP = 0.15          # kept for reporting / the legacy single-window path
EXTENSION_SCALE = 0.5


def compute_gap200(dates, px):
    """Per-date close / 200-day SMA - 1 (None during the 200d warm-up).
    Reporting helper; live weights use compute_extension_gaps()."""
    v = [px[d] for d in dates]
    out = {}
    for i, d in enumerate(dates):
        m = sma(v, i, 200)
        out[d] = None if m is None else v[i] / m - 1
    return out


def compute_extension_gaps(dates, px):
    """Per-date dict {window: close / SMA(window) - 1} for every window in
    EXTENSION_RULES (None during warm-up). Feed the decision date's dict to
    target_weights_with_voltarget(gaps=...)."""
    v = [px[d] for d in dates]
    out = {}
    for i, d in enumerate(dates):
        g = {}
        for n, _ in EXTENSION_RULES:
            m = sma(v, i, n)
            g[n] = None if m is None else v[i] / m - 1
        out[d] = g
    return out


def extension_votes(eff_state, gaps):
    """How many of EXTENSION_RULES fire (0-3). Only effective state A can be
    extended; a None gap (warm-up) never votes."""
    if not EXTENSION_TRIM_ENABLED or gaps is None or eff_state != 'A':
        return 0
    return sum(1 for n, t in EXTENSION_RULES if gaps.get(n) is not None and gaps[n] > t)


def extension_scale(eff_state, gaps):
    """Multiplier on the four risky legs: 1 - EXTENSION_STEP * votes, floored
    at zero (a full trim is 100% cash; it is never a short).

    2026-09-20 (owner decision, safety fix -- NO behaviour change at the live
    EXTENSION_STEP). Found while testing step 0.5 in extension_step_decision.py:
    this expression had no floor, so any EXTENSION_STEP above 1/3 returns a
    NEGATIVE multiplier at maximum votes -- at 0.5 and three votes it is -0.5,
    target_weights_with_voltarget then yields core -0.25 / tqqq -0.25 /
    cash +1.50, validate_weights raises WeightSanityError, and the live trigger
    ABORTS on exactly the days the trim is meant to act (fail-safe, but it stops
    trading rather than going to cash). At EXTENSION_STEP = 1/3 with three rules
    the expression lands on exactly 0.0 at three votes, so max() is a no-op and
    every figure on record is unchanged -- asserted in consistency_check.py.
    The floor exists so the failure mode cannot return if the step or the rule
    count is ever revised."""
    return max(0.0, 1.0 - EXTENSION_STEP * extension_votes(eff_state, gaps))


def is_extended(eff_state, gaps_or_gap200):
    """True when the trim is active (>= 1 vote). Accepts the gaps dict from
    compute_extension_gaps(), or a bare 200d gap for the legacy single-window
    check. A change in THIS value -- or in extension_votes() -- is a regime
    change for needs_rebalance()."""
    if not EXTENSION_TRIM_ENABLED or gaps_or_gap200 is None:
        return False
    if isinstance(gaps_or_gap200, dict):
        return extension_votes(eff_state, gaps_or_gap200) > 0
    return eff_state == 'A' and gaps_or_gap200 > EXTENSION_GAP


# ---------------------------------------------------------------------------
# EXTENSION TRIM v2 -- APPLIED 2026-09-23, OWNER DECISION ("apply everything we
# talked about today, but not the 30/70 -- leave that to the next time we enter
# A"). Research: paper-track/research_notes/fall_protection_study.md, follow-ups
# 1-12; STRATEGY.md "Extension trim v2". The 2026-09-07 change freeze is lifted.
#
# Why: the v1 trim (x2/3 / x1/3 / x0 per vote) RE-LEVERED INTO FALLS -- its votes
# read distance above the averages, so when an extended market breaks the gap
# shrinks, the votes fall away and the book went from trimmed back to full
# 50/50 within days (Feb 2018: cash on 29 Jan, full on 1 Feb, then -8.1% and
# -8.2% days). 19 of the 20 worst A days carried zero votes.
#
# v2, inside effective state A only (B/C remapped to A weights included):
#   * EXIT FAST. The A row at `held` votes is core x (1 - held/6), TQQQ out
#     entirely at held >= 1, freed weight to cash (BOXX). At 50/50:
#     50/50/0 -> 41.7/0/58.3 -> 33.3/0/66.7 -> 25/0/75.
#   * HOLD. `held` rises at once to the raw vote count, but may only come DOWN
#     one vote at a time, on a session whose close is a new
#     EXTENSION_REENTRY_HIGH_N-session closing high, and never below the raw
#     count. TQQQ therefore comes back only when held reaches 0.
#   * RESET when the effective state has been out of A for > A_SPELL_GAP_CARRY
#     (3) sessions (held -> 0, new spell); a shorter gap carries both through.
#   * BASE ROW by spell: an A spell that STARTS on/after 2026-09-23 holds 40/60
#     SPMO/TQQQ (set to 30/70 first, moved to 40/60 the same day by the owner:
#     fall_protection_study.md follow-ups 19-22 -- Sharpe is flat across the
#     splits and 40/60 is the cheapest step in long-run drawdown); the spell in
#     progress on 2026-09-23 keeps 50/50 (A_BASE_ROWS).
# Everything is a pure function of QQQ closes (a_trim_state), so a missed run
# or a restart reconstructs it exactly -- there is no stored state.
#
# Evidence (fall_protection_r11-r14; real = SPMO era daily with band and 4bp,
# proxy = 26y QQQ-core): 50/50 real 37.30% / 1.475 / -18.6% -> 39.32% / 1.717 /
# -17.8%; proxy 25.46% / 1.071 / -27.0% (S 1.398, H 0.825) -> 25.41% / 1.161 /
# -21.9% (S 1.619, H 0.829). 30/70: real 45.05% / 1.711 / -19.6%; proxy 28.50% /
# 1.162 / -24.7% (S 1.631, H 0.824). N = 15 sits on a plateau (10-60 alike;
# 5 fails). Costs, stated: it is a partial PROFIT CAP in persistent melt-ups --
# real 2025 +20.9% and 2026 +25.0% at 30/70 vs +37.3% / +38.8% under v1 -- and
# the whole configuration was assembled post hoc from ~90 arms; bootstrap vs v1
# P(not better) 0.06 real / 0.14 proxy. An owner decision, not a research pass.
# With the whipsaw carry (standing figures): 50/50 real 41.03% / 1.797 / -17.8%,
# proxy 26.11% / 1.194 / -21.9% (S 1.694, H 0.834); 40/60 real 44.18% / 1.804 /
# -18.7%, proxy 27.78% / 1.199 / -22.6% (S 1.709, H 0.834).
EXTENSION_TRIM_V2_ENABLED = True
EXTENSION_REENTRY_HIGH_N = 15
EXTENSION_CORE_CUT_PER_VOTE = 1.0 / 6.0
A_BASE_ROWS = (('0000-00-00', (0.50, 0.50)),   # (first spell-start date, (core, tqqq))
               ('2026-09-23', (0.40, 0.60)),   # 2026-09-23: 40/60, owner ("make it 40/60"); was 30/70 earlier the same day
               ('2026-10-09', (0.25, 0.75)),   # 2026-10-09: 25/75 with the D ladder, owner ("I will do pick"; next A spell)
               ('2026-10-22', (0.40, 0.60)),   # 2026-10-22: back to 40/60, owner ("change to 40/60")
               ('2026-10-30', (0.20, 0.80)),   # 2026-10-30: 20/80, owner ("Change to 20/80")
               ('2026-11-06', (0.40, 0.60)))   # 2026-11-06: back to 40/60, owner ("change to 40/60")
# Session overrides: from each SESSION on, every A session holds that base whatever its spell start.
# 2026-10-08 evening ET (owner: "actually change to 75/25 tomorrow when market open"): the spell
# running since 2026-08-04 moved 50/50 -> 25/75 SPMO/TQQQ at the 2026-10-09 session (one-time rebalance).
# 2026-10-22 (owner: "change to 40/60", after the drawdown-profile comparison of 25/75 .. 50/50):
# every A session from 2026-10-22 holds 40/60. The book was in D that day, so it takes effect at
# the next A session. The D ladder's D3 row followed to 40/60 the same day (owner: "Change d3
# also"), then went to 100% TQQQ (owner: "Change d3 to 100 tqqq"; D_LADDER_ROWS). A_BASE_FROM_SESSION is the LATEST override (research
# harnesses replace it to pin one base); the earlier ones stay in A_BASE_FROM_SESSION_PRIOR so a
# replay of 2026-10-09..10-21 still reads 25/75.
# 2026-10-30 (owner: "Change to 20/80", after the 0/100 .. 50/50 comparison and the drawdown
# profiles of 20/80 vs 40/60): every A session from 2026-10-30 holds 20/80. The book is in D2 that
# day, so it takes effect at the next A session. Engine, real 2015-11..2026-10 with VIXM: 40/60
# 47.2% / 1.959 / -18.4% -> 20/80 53.5% / 1.911 / -20.3%; proxy 2001-2026 30.7% / 1.321 / -22.2% ->
# 33.9% / 1.301 / -26.5%; time >15% under the high 0.9% -> 6.9% of days real, 9.1% -> 14.2% proxy.
# 2026-11-05 evening (owner: "change to 40/60", after the through-5-Nov re-run: 2026 YTD 40/60
# +19.4% / 2026 max DD -16.8% vs 20/80 +19.5% / -19.1%; 2022 -8.1% vs -11.1%): every A session
# from the 2026-11-06 session holds 40/60. The book is in E that day, so it takes effect at the
# next A session.
A_BASE_FROM_SESSION_PRIOR = (('2026-10-09', (0.25, 0.75)), ('2026-10-22', (0.40, 0.60)), ('2026-10-30', (0.20, 0.80)))
A_BASE_FROM_SESSION = ('2026-11-06', (0.40, 0.60))


def a_base_row(spell_start):
    """(core, tqqq) base row for an A spell that started on spell_start."""
    base = A_BASE_ROWS[0][1]
    for since, row in A_BASE_ROWS:
        if spell_start is not None and spell_start >= since:
            base = row
    return base


def a_base_for(spell_start, session):
    """(core, tqqq) base row held on `session` inside an A spell that started on
    spell_start: the spell's row, or the latest session override (A_BASE_FROM_SESSION,
    then A_BASE_FROM_SESSION_PRIOR) whose date the session has reached."""
    if session is not None:
        since, row = A_BASE_FROM_SESSION
        if session >= since:
            return row
        for since, row in sorted(A_BASE_FROM_SESSION_PRIOR, reverse=True):
            if since < A_BASE_FROM_SESSION[0] and session >= since:
                return row
    return a_base_row(spell_start)


def a_trim_row(base, held):
    """5-leg A row (core, tqqq, qld, xlu, cash) at `held` trim votes, before the
    vol target. TQQQ is out entirely at held >= 1."""
    c0, t0 = base
    held = max(0, min(3, int(held)))
    core = c0 * max(0.0, 1.0 - EXTENSION_CORE_CUT_PER_VOTE * held)
    tqqq = t0 if held == 0 else 0.0
    return (core, tqqq, 0.0, 0.0, 1.0 - core - tqqq)


def a_trim_series(dates, px, fast=None):
    """Per-date trim-v2 state over the whole history: {date: dict(eff, in_a,
    spell_start, base, raw, held)}. Pure function of the closes."""
    dates = list(dates)
    closes = [px[d] for d in dates]
    st = compute_states(dates, px)
    fa = fast if fast is not None else compute_fast_states(dates, px)
    gp = compute_extension_gaps(dates, px)
    n = EXTENSION_REENTRY_HIGH_N
    out = {}; held = 0; start = None; gapn = 0
    for i, d in enumerate(dates):
        eff = effective_state(st[i], fa[d])
        if eff != 'A':
            # A_SPELL_GAP_CARRY (2026-09-23): a non-A gap of <= 3 sessions does not end the
            # A spell -- the spell start (so the base row) and the held votes carry through.
            gapn += 1
            if gapn > A_SPELL_GAP_CARRY:
                held = 0; start = None
            out[d] = dict(date=d, eff=eff, in_a=False, spell_start=None, base=None, raw=0, held=0)
            continue
        gapn = 0
        if start is None:
            start = d
        raw = extension_votes('A', gp[d])
        if raw > held:
            held = raw
        elif held > raw and closes[i] >= max(closes[max(0, i - n + 1):i + 1]):
            held -= 1
        out[d] = dict(date=d, eff='A', in_a=True, spell_start=start, base=a_base_for(start, d), raw=raw, held=held)
    return out


# Whipsaw carry (fix 3 of the 2026-09-23 critique; pre-registered test
# fall_protection_r16.py, research_notes/fall_protection_study.md follow-up 14):
# before this, ANY non-A session reset the held votes, so a 1-day dip out of A
# put TQQQ straight back in (7 Feb 2018: -8.2% vs -1.1% with the carry; 1-2 Mar
# 2021). Held votes and the spell start now survive a non-A gap of up to this
# many sessions; the non-A days themselves trade their own state's row as before.
# Real 50/50: 39.32% / exSh 1.605 -> 41.03% / 1.683, MaxDD unchanged; proxy
# holdout 16.56% -> 16.64%. A handful of events (3 real, 6 proxy) -- adopted on
# the mechanism and a pre-registered no-harm rule, not on the size of the gain.
A_SPELL_GAP_CARRY = 3

A_TRIM_MIN_HISTORY = 400     # sessions of closes needed (classifier converges within 323; see a_trim_state)
A_TRIM_BACKFILL_CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                   'data', 'qqq_long_history.csv')


def a_trim_state(dates, px, as_of=None, backfill=True):
    """THE live input for the v2 trim: today's dict from a_trim_series().
    Pass it to live_target_weights(..., a_trim). as_of defaults to the last
    date. A change in `held` (or entering/leaving A) is a regime change for
    needs_rebalance().

    History length matters (found in review, 2026-09-23): compute_states() is
    path-dependent (1% hysteresis), so on a short series its readings -- and
    therefore the A spell start, the held votes and the base row -- only
    converge after up to 323 sessions (120 random windows: median 209, p90
    272, max 323). A 24-month pull (~500 sessions) was measured to disagree
    with the full history on 44-60 sessions of 2025. So:
      * backfill=True (default) prepends split-adjusted QQQ closes from
        data/qqq_long_history.csv for every date EARLIER than the caller's
        first date (the caller's own closes always win where both exist);
      * both as_of and the spell start must sit at least A_TRIM_MIN_HISTORY
        sessions into the series used, else MissingOverlayInputs."""
    dates = list(dates)
    if as_of is None:
        as_of = dates[-1]
    if as_of not in px:
        raise MissingOverlayInputs(f"a_trim_state: no close for {as_of}")
    px2 = dict(px)
    if backfill and dates and os.path.exists(A_TRIM_BACKFILL_CSV):
        first = min(dates)
        with open(A_TRIM_BACKFILL_CSV) as fh:
            for r in csv.DictReader(fh):
                if r['d'] < first:
                    px2[r['d']] = float(r['c'])
    upto = sorted(d for d in px2 if d <= as_of)
    if len(upto) - 1 < A_TRIM_MIN_HISTORY:
        raise MissingOverlayInputs(
            f"a_trim_state: only {len(upto) - 1} sessions before {as_of}; need >= {A_TRIM_MIN_HISTORY} "
            f"for the regime classifier to converge -- pull more history")
    out = a_trim_series(upto, px2, live_fast_states(upto, px2))[as_of]
    if out['in_a']:
        k = upto.index(out['spell_start'])
        if k < A_TRIM_MIN_HISTORY:
            raise MissingOverlayInputs(
                f"a_trim_state: the A spell starting {out['spell_start']} is only {k} sessions into the "
                f"series; need >= {A_TRIM_MIN_HISTORY} for the regime classifier to converge -- pull more history")
    return out


# ---------------------------------------------------------------------------
# STATE-D GATE -- APPLIED 2026-09-19 by OWNER OVERRIDE of the change
# discipline (STRATEGY.md "State D gate"). On a macro state-D day the whole
# row goes to cash (BOXX) when EITHER
#   * breadth: the 60-session QQEW/QQQ relative-strength reading is in its
#     trailing-252 bottom quintile (pct < D_GATE_BREADTH_PCT; the reading is
#     breadth_tracker.breadth_reading(), the pre-registered forward-test
#     rule), OR
#   * gap200: QQQ's close is less than D_GATE_GAP200 above its 200-day SMA
#     (gaps[200] < 0.02 -- the same gap the extension trim already computes).
# Otherwise D holds its normal row (100% QLD). Macro D never remaps under the
# fast overlay and nothing remaps to D, so macro D == effective D here.
#
# Evidence (paper-track/d_pair_test.py, research_notes/d_pair_test.md, #10
# "breadth OR gap200<2%"): 26y proxy 22.18% / 0.913 / -33.6% -> 25.74% /
# 1.077 / -28.5%; real daily SPMO era 29.66% / 1.145 / -32.9% -> 37.75% /
# 1.484 / -19.4%; search-era Sharpe 1.103 -> 1.410; HOLDOUT 0.768 -> 0.828
# but 0.872 for breadth ALONE, i.e. the gap200 half LOSES -0.045 in
# 2007-2015 and the pair failed the both-era bar, the bootstrap against
# breadth (P<=0 0.43 proxy / 0.11 real) and the SPY holdout. The owner chose
# to apply it on the SPMO-era evidence (every top-5 drawdown under 20%,
# robust to a one-session lag and 20bp). Not a research result -- an owner
# decision, recorded as such. The breadth forward log keeps running so the
# gate can be judged on live D episodes.
D_GATE_ENABLED = True
D_GATE_BREADTH_PCT = 0.20     # == breadth_tracker.GATE_PCT; frozen
D_GATE_GAP200 = 0.02          # close / SMA200 - 1 below this -> flag; frozen
D_GATE_STATE = 'D'


def d_gate_flags(breadth_pct, gap200):
    """(breadth_flag, gap200_flag). None inputs never flag (warm-up)."""
    b = breadth_pct is not None and breadth_pct < D_GATE_BREADTH_PCT
    g = gap200 is not None and gap200 < D_GATE_GAP200
    return b, g


# D GATE ON THE DAY'S HIGH ("L1") -- APPLIED 2026-11-11, owner decision ("Embed L1",
# live from the 11 Nov 15:50 run). The gap200 half of the gate reads the better of the
# 15:50 price and QQQ's intraday HIGH up to the run (regular session, from
# get_equity_historicals), each against the same 200-day SMA (which includes the 15:50
# price, as before): the gap flag clears when the day's high has been 2% above the
# 200-day, even if the 15:50 price is back under it. The trade still fills at 15:50.
# Breadth half, ladder zone and every other rule unchanged. Research (daily H/L,
# fill at the close; research_notes/deep_e_2026_11 gx4 notes): real 53.1% / 2.053 /
# -18.3% -> 56.0% / 2.109 / -18.3%, proxy 34.4% / 1.411 / -22.1% -> 37.1% / 1.485 /
# -22.9%; 12 extra entries on real (2015-), 33 on proxy. CAVEATS: the daily high in the
# research includes 15:50-16:00 (a look-ahead the live run does not have; a crude cut
# kept ~80% of the gain with maxDD -20.4% / -24.5%), the sample is small, and it was
# the best of several variants tested on the same data. Rollback: DGATE_HIGH_ENABLED = False.
# SWITCHED OFF 2026-11-17 (owner: "turn L1 off"). The research above read the close after
# 2026-09-04 because data/qqq_ohlc.csv ended there. With complete highs L1 opens the gate on
# 2026-11-04 (high 701.45 at 10:15 ET, +3.07% over the 200-day; close +1.67%) and the book is
# 2.0x long into the -6.4% QQQ day of 11-05: real 51.1% / 2.100 / -16.5% without L1 vs 50.6% /
# 2.064 / -25.4% with it; none of 21 variants passed (research_notes/l1_variants_2026_11/).
# The gate reads the 15:50 price only again. qqq_high is still fetched and logged so
# l1_tracker.py can follow L1 on paper.
DGATE_HIGH_ENABLED = False
DGATE_HIGH_FROM_SESSION = '2026-11-11'


def gate_gap200(gap200, close, high, session):
    """gap200 used by the D gate: max(close gap, intraday-high gap) from
    DGATE_HIGH_FROM_SESSION; the plain close gap before it, or with no high."""
    if (not DGATE_HIGH_ENABLED or high is None or gap200 is None or close is None
            or session < DGATE_HIGH_FROM_SESSION):
        return gap200
    sma = close / (1.0 + gap200)
    return max(gap200, float(high) / sma - 1.0)


def d_gate_active(state, breadth_pct, gap200):
    """True when the D row must be held as 100% cash. A change in THIS value
    is a regime change for needs_rebalance() (it moves the whole row)."""
    if not D_GATE_ENABLED or state != D_GATE_STATE:
        return False
    b, g = d_gate_flags(breadth_pct, gap200)
    return b or g


# ---------------------------------------------------------------------------
# STATE-D LADDER -- APPLIED 2026-10-09, owner decision ("I will do pick").
# An ungated macro-D day no longer holds one row (100% QLD). The row depends
# on how deep QQQ sits under its moving averages, read from the same gaps
# dict the extension trim uses (gap = close / SMA - 1):
#   D1  close above the 100-day SMA (gaps[100] > 0)        50% SPMO / 50% QLD    1.5x
#   D2  below the 100-day, above the 150-day (gaps[150] > 0) 50% TQQQ / 50% QLD  2.5x
#   D3  below the 150-day (still above the 200-day: macro D) 100% TQQQ        3.0x
#       (25/75 SPMO/TQQQ 2.5x from 2026-10-09; 40/60 2.2x earlier on 2026-10-22; neither held live)
# D3 was the A row, untrimmed: 25/75 with the 2026-10-09 release, then 40/60 on 2026-10-22 when
# the owner moved A back to 40/60 ("Change d3 also"). Later on 2026-10-22 the owner set D3 to
# 100% TQQQ (3.0x, the most leveraged row in the design; D3 no longer follows A). Engine
# (monte_carlo.py, max(10d, 30d) vol, no VIXM, A 40/60), D3 40/60 -> 100% TQQQ: real 44.0% / 1.887 /
# -17.7% -> 44.5% / 1.892 / -18.4%, proxy 29.9% / 1.309 / -24.2% -> 30.4% / 1.320 / -24.6%,
# holdout 20.2% / 0.959 -> 20.8% / 0.973. An ungated D3 day is rare (9 days / 8 episodes in
# 2015-2026, 24 days / 17 episodes since 2001): the D gate usually has the book in cash below
# the 150-day, so this row rests on very few events.
# The owner's ordering: the shallow dip carries the least leverage; the deeper
# dip and A carry more. The D gate still wins (whole row to cash) and the vol
# target scales every row. A change of zone is a regime change for
# needs_rebalance(), like the D gate.
#
# Why. Next-session QQQ return inside D depends on depth: D1 (still above the
# 100-day) +0.12% real / +0.08% proxy vs D2 +0.51% / +0.32%. D1 is the weakest
# D zone in both eras (research repo: research/d_substates_dma.py,
# d_three_levels.py, leverage_ladder.py, d1_leverage.py, d_zone_boundaries.py).
# Evidence for the released design (A 25/75 + this ladder) vs live (A 40/60,
# D 100% QLD), real ETFs 2015-11..2026-10 with VIXM / proxy 2001-2026:
#   live   47.7% / Sharpe 1.912 / MaxDD -18.7%  |  28.7% / 1.226 / -23.5%
#   pick   54.7% / 1.977 / -19.4%               |  32.7% / 1.275 / -27.7%
# Against the plain A 25/75 split with D 100% QLD (same top leverage): Sharpe
# +0.08 real (bootstrap P 0.06) / +0.05 proxy (P 0.03); above the plain-split
# CAGR-vs-MaxDD frontier on both datasets. Cut lines 90/140 .. 110/160: the
# ladder beats the plain split at every setting; a first line at 90 is the
# weak one (real MaxDD -22.0%), 100 and longer hold. Cost, stated: the proxy
# MaxDD is 4 pp deeper than live and every year's worst dip runs 1-3 pp deeper
# (higher A leverage, not the ladder). An owner decision on research results.
D_LADDER_ENABLED = True
D_LADDER_ROWS = {             # zone -> (core, tqqq, qld), before the vol target
    'D1': (0.50, 0.00, 0.50),
    'D2': (0.00, 0.50, 0.50),
    'D3': (0.00, 1.00, 0.00),   # 2026-10-22: 100% TQQQ (owner); was 40/60 earlier that day, 25/75 from 10-09
}
D_LADDER_WINDOWS = (100, 150)  # gaps[] keys of the D1/D2 and D2/D3 cut lines


def d_zone(gaps):
    """'D1' / 'D2' / 'D3' from the {window: gap} dict, or None when a cut-line
    gap is missing (warm-up). Only meaningful on a macro-D day."""
    if not isinstance(gaps, dict):
        return None
    g1, g2 = (gaps.get(n) for n in D_LADDER_WINDOWS)
    if g1 is None or g2 is None:
        return None
    return 'D1' if g1 > 0 else 'D2' if g2 > 0 else 'D3'


# 2026-10-29, owner ("add it then"): a +/-0.5% buffer on both ladder lines. On 16-29 Oct 2026
# QQQ sat on its 100-day and the book went A->D2->D1->D2->D1->D2, each flip swapping ~40% of
# the account between SPMO and TQQQ. With the buffer the zone moves one step deeper only when
# the gap is below -D_ZONE_BUFFER and back up only when it is above +D_ZONE_BUFFER; in between
# it keeps the previous session's zone. The memory starts fresh (plain d_zone) on the first
# effective-D session of a spell and runs through gated D days, so the zone is rebuilt from
# price history alone (d_zone_series) -- nothing is stored between runs.
# Evidence (d_zone_buffer_study.py, pre-registered, VIXM out of every arm; real ETFs
# 2015-11..2026-10 / proxy 2001-2026 / holdout 2001-2015): Sharpe 1.831 -> 1.849 real,
# 1.306 -> 1.321 proxy, 0.973 -> 0.988 holdout; at 20 bp per side +0.030 / +0.027; max DD
# unchanged real, 2.5 pp shallower proxy; D zone changes 6.2 -> 4.3 a year. Small: the
# bootstrap does not separate it from no buffer (P 0.23 / 0.12) and it was the best of six
# arms (1% / 2% buffers, 3-close confirmation and SPMO-favouring stays all failed).
D_ZONE_BUFFER_ENABLED = True
D_ZONE_BUFFER = 0.005


def d_zone_step(prev, gaps, b=D_ZONE_BUFFER):
    """Buffered zone for today given yesterday's buffered zone `prev` ('D1'/'D2'/'D3');
    None when a cut-line gap is missing."""
    if not isinstance(gaps, dict):
        return None
    g1, g2 = (gaps.get(n) for n in D_LADDER_WINDOWS)
    if g1 is None or g2 is None:
        return None
    if prev == 'D1' and g1 < -b:
        return 'D3' if g2 < -b else 'D2'
    if prev == 'D2' and g1 > b:
        return 'D1'
    if prev == 'D2' and g2 < -b:
        return 'D3'
    if prev == 'D3' and g2 > b:
        return 'D1' if g1 > b else 'D2'
    return prev


def d_zone_series(dates, px, states=None, fast=None, gaps=None):
    """{date: buffered ladder zone} on every effective-D session (gated ones included),
    None elsewhere. The first D session of a spell takes the plain d_zone; later ones
    step with d_zone_step. With the buffer disabled this is plain d_zone."""
    states = states if states is not None else compute_states(dates, px)
    fast = fast if fast is not None else compute_fast_states(dates, px)
    gaps = gaps if gaps is not None else compute_extension_gaps(dates, px)
    out, cur = {}, None
    for i, d in enumerate(dates):
        if effective_state(states[i], fast[d]) != 'D' or d_zone(gaps[d]) is None:
            cur = None
        elif cur is None or not D_ZONE_BUFFER_ENABLED:
            cur = d_zone(gaps[d])
        else:
            cur = d_zone_step(cur, gaps[d])
        out[d] = cur
    return out


def d_ladder_row(gaps, zone=None):
    """5-leg D row (core, tqqq, qld, xlu, cash) before the vol target, or None
    when the zone cannot be read. `zone` (the buffered zone from d_zone_series)
    wins over the plain reading of gaps."""
    z = zone or d_zone(gaps)
    if z is None:
        return None
    c, t, q = D_LADDER_ROWS[z]
    return (c, t, q, 0.0, 1.0 - c - t - q)


# 2026-11-11, owner ("add the 2.0x cap and VIXY swap"): gross exposure cap. After the vol target,
# a 5-leg target whose exposure (SPMO 1x + TQQQ 3x + QLD 2x + XLU 1x per $) exceeds GROSS_CAP is
# scaled down to GROSS_CAP; the rest goes to the cash leg. Binds in A 40/60 (2.2x), D2 (2.5x) and
# D3 (3.0x) when the vol target has not already cut them. Evidence (review_2026_11/
# followup_risk_exec.py and review_tests_2568.py, 11 Nov design, 2 bp): real 2015-11..2026-11
# 53.6% / 2.068 / -18.3% -> 49.5% / 2.070 / -16.5%; proxy 2001-2026 34.8% / 1.425 / -22.1% ->
# 31.9% / 1.410 / -22.1%; bootstrap median 10-year max DD -21.4% -> -19.9% real, -25.2% -> -23.7%
# proxy; a -20% QQQ day costs at most -40% instead of up to -60% (D3). Missed the pre-registered
# 3 pp bootstrap bar (1.4-1.5 pp): an owner risk choice, Sharpe-neutral, ~3-4 pp CAGR a year.
# The deep-E / VIX-panic QQQ legs come out of the cash leg after the cap (as tested).
GROSS_CAP_ENABLED = True
GROSS_CAP = 2.0
GROSS_EXPOSURE = (1.0, 3.0, 2.0, 1.0)        # per $ of core, tqqq, qld, xlu


def apply_gross_cap(w5, cap=GROSS_CAP):
    """5-leg (core, tqqq, qld, xlu, cash) with exposure scaled down to `cap` when above it."""
    core, tqqq, qld, xlu, cash = w5
    gross = sum(w * m for w, m in zip((core, tqqq, qld, xlu), GROSS_EXPOSURE))
    if cap is None or gross <= cap:
        return w5
    f = cap / gross
    core, tqqq, qld, xlu = (x * f for x in (core, tqqq, qld, xlu))
    return (core, tqqq, qld, xlu, 1.0 - core - tqqq - qld - xlu)


def target_weights_with_voltarget(state, micro_agrees, vol, fast_state=None, gap200=None, gaps=None,
                                  d_gate=None, a_trim=None, d_ladder=None, d_zone=None, gross_cap=None):
    """THE LIVE WEIGHT FUNCTION as of 2026-09-01. target_weights_with_micro(),
    then scaled by the volatility-target multiplier.

    vol: annualized realized volatility from realized_vol() on the SAME QQQ
    series used for the state, as of the SAME date. Pass None when there is
    insufficient history -- the multiplier degrades to 1.0 and this returns
    target_weights_with_micro() unchanged, which is the correct fallback.

    Returns 5 legs (core, tqqq, qld, xlu, cash). The four risky legs are
    scaled by the multiplier and the freed weight goes to cash, so the tuple
    still sums to 1.0. With cap=1.0 the multiplier is <=1, so cash can only
    increase and never goes negative.

    fast_state: the 20/100 reading for the same date from compute_fast_states()
    (added 2026-09-06). Live triggers MUST pass it -- omitting it silently
    runs the pre-overlay design. None is accepted so old backtests still run.

    gaps: the {window: gap} dict for the same date from
    compute_extension_gaps() -- the graded three-window extension trim
    (2026-09-06). Live triggers MUST pass it. gap200 (a bare 200d gap) is the
    legacy single-window trim, honoured only when gaps is None.

    a_trim: the v2 trim state for the same date from a_trim_state()
    (2026-09-23). When given and the effective state is A, the A row is
    a_trim_row(base, held) and the v1 gaps scaling is NOT applied. None keeps
    the v1 path, which is what every pre-2026-09-23 backtest gets.

    d_gate: the state-D gate reading for the same date from d_gate_active()
    (2026-09-19). True on a macro-D day sends the WHOLE row to cash (the vol
    multiplier is irrelevant to a cash row). None/False leaves D at its
    normal row, which is also what every pre-gate backtest gets.

    d_ladder: True on the live path (2026-10-09) -- an ungated D day holds
    d_ladder_row(gaps) instead of the single D row. None/False keeps the
    single 100% QLD row, which is what every pre-2026-10-09 backtest gets.

    d_zone: the buffered ladder zone from d_zone_series() (2026-10-29). None
    reads the plain zone from gaps, which is what every earlier backtest gets."""
    eff = effective_state(state, fast_state)
    if d_gate and D_GATE_ENABLED and state == D_GATE_STATE:
        return (0.0, 0.0, 0.0, 0.0, 1.0)
    core, tqqq, qld, xlu, cash = target_weights_with_micro(eff, micro_agrees)
    if d_ladder and D_LADDER_ENABLED and eff == 'D':
        row = d_ladder_row(gaps, d_zone)
        if row is None:
            raise MissingOverlayInputs(f"d_ladder needs gaps[{D_LADDER_WINDOWS[0]}] and gaps[{D_LADDER_WINDOWS[1]}]")
        core, tqqq, qld, xlu, cash = row
    elif a_trim is not None and EXTENSION_TRIM_V2_ENABLED and eff == 'A':
        # v2 trim (2026-09-23): the whole A row comes from the held-vote state.
        if not a_trim.get('in_a'):
            raise MissingOverlayInputs(
                f"a_trim says the book is not in A ({a_trim.get('eff')!r}) but the effective state is A")
        core, tqqq, qld, xlu, cash = a_trim_row(a_trim['base'], a_trim['held'])
    elif gaps is not None:
        f = extension_scale(eff, gaps)
        core, tqqq, qld, xlu = (x * f for x in (core, tqqq, qld, xlu))
    elif is_extended(eff, gap200):
        core, tqqq, qld, xlu = (x * EXTENSION_SCALE for x in (core, tqqq, qld, xlu))
    mult = vol_target_multiplier(vol)
    risky = core + tqqq + qld + xlu
    w5 = (core * mult, tqqq * mult, qld * mult, xlu * mult, 1.0 - risky * mult)
    return apply_gross_cap(w5, gross_cap) if gross_cap is not None else w5


class MissingOverlayInputs(ValueError):
    """A live weight call omitted a mandatory overlay input."""


def live_target_weights(state, micro_agrees, vol, fast_state, gaps, breadth_pct, a_trim, *, zone=None):
    """THE function live triggers must call (added 2026-09-07).

    Identical maths to target_weights_with_voltarget(), but `fast_state` and
    `gaps` are REQUIRED POSITIONAL arguments and are validated. Why this
    exists: target_weights_with_voltarget() accepts fast_state=None and
    gaps=None so pre-overlay backtests still run, which means a live caller
    that forgets either one silently trades the OLD design and looks
    successful doing it. Research keeps the permissive function; live gets a
    function that cannot fail quietly.

    Raises MissingOverlayInputs when an overlay is enabled and its input is
    absent or malformed. `vol=None` is still allowed and still degrades the
    multiplier to 1.0 -- that is a genuine fallback, not a missing input.

    breadth_pct (REQUIRED since 2026-09-19, the state-D gate): today's
    breadth_tracker.breadth_reading(dates, qqew, qqq, as_of=today)['pct'],
    a float in [0, 1]. None is REFUSED: the live reading needs >= 312 common
    QQEW/QQQ sessions, so None means too little history was pulled, not a
    market condition. The gap200 half of the gate is read from gaps[200].

    a_trim (REQUIRED since 2026-09-23, extension trim v2): today's
    a_trim_state(dates, px, as_of=today) dict. Refused when missing or when
    it disagrees with the effective state (a date mix-up), because without it
    a caller would silently trade the v1 trim.

    D ladder (2026-10-09): on an effective-D day gaps[100] and gaps[150] must
    be numbers (they pick D1/D2/D3); the live path always passes d_ladder.

    zone (REQUIRED on an ungated effective-D day since 2026-10-29, the zone
    buffer): d_zone_series(dates, px)[<date>]. Refused when missing there,
    because without it a caller would silently trade the unbuffered zone."""
    if TARGET_WEIGHTS != _CANONICAL_TARGET_WEIGHTS:
        raise MissingOverlayInputs(
            "TARGET_WEIGHTS was modified in this process (a research module re-pins state E); "
            "run the live path in a process that does not import research harnesses")
    if FAST_REENTRY_ENABLED:
        if fast_state is None:
            raise MissingOverlayInputs(
                "fast_state is required: pass compute_fast_states(dates, px)[<date>]")
        if fast_state not in STATE_LABEL:
            raise MissingOverlayInputs(f"fast_state {fast_state!r} is not a state A-F")
    if EXTENSION_TRIM_ENABLED:
        if not isinstance(gaps, dict):
            raise MissingOverlayInputs(
                "gaps is required: pass compute_extension_gaps(dates, px)[<date>]")
        missing = [n for n, _ in EXTENSION_RULES if n not in gaps]
        if missing:
            raise MissingOverlayInputs(f"gaps is missing window(s) {missing}")
    gate = None
    if D_GATE_ENABLED:
        if not isinstance(breadth_pct, (int, float)) or isinstance(breadth_pct, bool) \
                or not (0.0 <= breadth_pct <= 1.0):
            raise MissingOverlayInputs(
                "breadth_pct is required: pass breadth_reading(dates, qqew, qqq, as_of=<date>)['pct'] "
                "(a float in [0,1]; None means insufficient QQEW/QQQ history was pulled)")
        if not isinstance(gaps, dict) or 200 not in gaps:
            raise MissingOverlayInputs("gaps[200] is required for the state-D gate")
        gate = d_gate_active(state, breadth_pct, gaps[200])
    if EXTENSION_TRIM_V2_ENABLED:
        need = ('eff', 'in_a', 'held', 'base', 'raw', 'spell_start')
        if not isinstance(a_trim, dict) or any(k not in a_trim for k in need):
            raise MissingOverlayInputs(
                "a_trim is required: pass a_trim_state(dates, px, as_of=<date>) (extension trim v2)")
        eff = effective_state(state, fast_state)
        if bool(a_trim['in_a']) != (eff == 'A') or (eff == 'A' and a_trim['base'] is None):
            raise MissingOverlayInputs(
                f"a_trim (eff {a_trim['eff']!r}, in_a {a_trim['in_a']}) disagrees with the effective state "
                f"{eff!r} -- was it computed for the same date?")
    if D_LADDER_ENABLED and effective_state(state, fast_state) == 'D' and d_zone(gaps) is None:
        raise MissingOverlayInputs(
            f"the D ladder needs gaps[{D_LADDER_WINDOWS[0]}] and gaps[{D_LADDER_WINDOWS[1]}] as numbers on a D day")
    if zone is not None and zone not in D_LADDER_ROWS:
        raise MissingOverlayInputs(f"zone {zone!r} is not one of {sorted(D_LADDER_ROWS)}")
    if D_LADDER_ENABLED and D_ZONE_BUFFER_ENABLED and effective_state(state, fast_state) == 'D' \
            and not gate and zone is None:
        raise MissingOverlayInputs(
            "zone is required on an ungated D day (zone buffer): pass d_zone_series(dates, px)[<date>]")
    return target_weights_with_voltarget(
        state, micro_agrees, vol, fast_state=fast_state, gaps=gaps, d_gate=gate, a_trim=a_trim,
        d_ladder=D_LADDER_ENABLED, d_zone=zone if D_ZONE_BUFFER_ENABLED else None,
        gross_cap=GROSS_CAP if GROSS_CAP_ENABLED else None)

STATE_LABEL = dict(
    A='established uptrend', B='reclaim', C='bounce in downtrend',
    D='pullback in uptrend', E='breakdown', F='established downtrend',
)

class WeightSanityError(ValueError):
    """Raised when a computed weight tuple fails validation. Every live
    trigger must call a validate_weights* function before placing any order
    and abort the rebalance (report, do not trade) if this raises -- added
    2026-08-29 after the strategy grew to three weight legs across 17
    instruments with no guard between "compute a state" and "place real
    orders"; extended 2026-08-31 to four legs when QLD joined TQQQ as a second
    satellite instrument, then to five legs the same day when XLU joined as a
    defensive leg used only in state E, then to six legs 2026-09-01 when gold
    became a standalone leg present in every state (see validate_weights_6leg
    for that case)."""
    pass

def validate_weights(state, core, tqqq, qld, xlu, cash, tol=0.005):
    """5-leg validator, for target_weights()/target_weights_with_micro()
    output. Live triggers should use validate_weights_6leg() instead, for
    target_weights_with_gold()'s output -- this is kept for any caller still
    working with the pre-gold-overlay 5-leg weights."""
    if state not in STATE_LABEL:
        raise WeightSanityError(f"state {state!r} is not one of {sorted(STATE_LABEL)}")
    legs = (('core', core), ('tqqq', tqqq), ('qld', qld), ('xlu', xlu), ('cash', cash))
    for name, w in legs:
        if not (-tol <= w <= 1.0 + tol):
            raise WeightSanityError(f"{name}_weight={w!r} out of [0,1] range for state {state}")
    total = core + tqqq + qld + xlu + cash
    if abs(total - 1.0) > tol:
        raise WeightSanityError(
            f"weights for state {state} sum to {total:.4f}, expected 1.0 +/- {tol} "
            f"(core={core}, tqqq={tqqq}, qld={qld}, xlu={xlu}, cash={cash})"
        )

def validate_weights_6leg(state, core, tqqq, qld, xlu, gold, cash, tol=0.005):
    """6-leg validator for target_weights_with_gold()'s output -- the one
    live triggers must call after 2026-09-01's standalone-gold overlay went
    live. Same checks as validate_weights(), plus the gold leg."""
    if state not in STATE_LABEL:
        raise WeightSanityError(f"state {state!r} is not one of {sorted(STATE_LABEL)}")
    legs = (('core', core), ('tqqq', tqqq), ('qld', qld), ('xlu', xlu), ('gold', gold), ('cash', cash))
    for name, w in legs:
        if not (-tol <= w <= 1.0 + tol):
            raise WeightSanityError(f"{name}_weight={w!r} out of [0,1] range for state {state}")
    total = core + tqqq + qld + xlu + gold + cash
    if abs(total - 1.0) > tol:
        raise WeightSanityError(
            f"weights for state {state} sum to {total:.4f}, expected 1.0 +/- {tol} "
            f"(core={core}, tqqq={tqqq}, qld={qld}, xlu={xlu}, gold={gold}, cash={cash})"
        )


class CircuitBreakerTripped(RuntimeError):
    """Raised when the account's actual move doesn't match what its own holdings
    should have produced -- added 2026-08-30. This is deliberately NOT a "the
    market moved a lot" check (large moves are expected and priced into this
    design -- 1.7x effective exposure means a bad day is supposed to be a bad
    day). It's an "the numbers don't add up" check: a live trigger must call
    circuit_breaker_check() with the account's actual total_value and the value
    IMPLIED by summing each held position's quantity * its live quote, using
    quote.adjusted_previous_close for the prior-close side of the comparison
    (both sides self-contained from a single get_portfolio + get_equity_quotes
    call, no persisted state needed across trigger firings). A real mismatch
    here means a data error, a bad fill, an unaccounted-for position, or a bug
    -- not market volatility -- and should halt automated trading and alert
    rather than push another trade into an already-wrong state."""
    pass

def circuit_breaker_check(actual_total_value, implied_total_value, tol=0.02):
    """actual_total_value: get_portfolio's total_value right now.
    implied_total_value: sum over held positions of quantity * live quote,
    reconstructed independently from get_equity_positions + get_equity_quotes.
    These should agree to within `tol` (default 2%, to absorb bid/ask and
    intraday timing noise) -- they are two views of the SAME thing, not two
    different predictions, so a real gap means something is wrong, not that
    the market moved. Raises CircuitBreakerTripped if they diverge beyond tol;
    callers must halt (report, do not trade) rather than catch and continue."""
    if implied_total_value <= 0:
        raise CircuitBreakerTripped(
            f"implied_total_value={implied_total_value!r} is not positive -- "
            "can't reconcile, treat as a data problem"
        )
    pct = abs(actual_total_value - implied_total_value) / implied_total_value
    if pct > tol:
        raise CircuitBreakerTripped(
            f"account total_value ({actual_total_value:.2f}) diverges from the "
            f"sum of its own positions at live quotes ({implied_total_value:.2f}) "
            f"by {pct*100:.1f}%, more than the {tol*100:.0f}% tolerance -- "
            "reconciliation failed, do not trade"
        )
    return pct


# ---------------------------------------------------------------------------
# VIXM SLEEVE IN THE CASH LEG -- APPLIED 2026-10-08 (owner decision; STRATEGY.md
# "VIXM sleeve in the cash leg"; research_notes/vixm_cash_sleeve.md).
#
# Everything above is unchanged: states, rows, trims, D gate and the vol target
# still decide how much of the book is risky and how much is "cash". This layer
# only decides what the cash leg HOLDS. While the signal below is on, a fixed
# share of the cash leg is held as VIXM (ProShares VIX Mid-Term Futures, months
# 4-7) instead of BOXX:
#
#   latch  ON  when VIX closes at or below VIXM_ENTRY_VIX (18.5; '<=' owner 2026-12-18) and VIX <= VIX3M;
#          OFF when VIX closes above VIX3M (the futures curve has inverted:
#          the spike has arrived -- take it). Stays ON in between, even with
#          VIX above 18: insurance bought cheap is kept until the spike pays.
#   stress QQQ's live realized vol >= VIXM_MIN_VOL (0.20, the vol target).
#          The cash only holds VIXM when the BOXX is there because of real
#          stress (the vol target cutting), not because the trim moved an
#          extended, calm market to BOXX -- that case (June 2023) is where
#          an unfiltered rule bled -7.4pp in a month.
#   fade   sell VIXM early when VIX is VIXM_FADE (25%) below its highest close
#          since VIXM was bought in the current stress stretch; no re-buy
#          until QQQ vol has dipped below 0.20 and come back (or the latch
#          resets). The spike is over and VIXM is pure decay from there.
#   cap    sold after VIXM_CAP_SESSIONS (15) sessions, bought back on a quick signal (vixm_cap, 2026-12-24).
#   size   VIXM = VIXM_CASH_SHARE (0.75) x the cash leg; the rest stays BOXX.
#
# Evidence (2016-08..2026-08, the Regime Tape weights, real instruments, 4bp):
# 44.8% / -17.7% / Sharpe 1.79 -> 50.4% / -17.7% / 1.93 with BOTH halves up
# (2.20 -> 2.29, 1.40 -> 1.61); same-session signal (how this runs) 47.9% /
# 1.90 / halves 2.26 & 1.56; 86 of 108 neighbouring parameter sets beat live
# on both halves; robust to 30bp VIXM cost (1.90). NOT tested on the 26y proxy:
# VIXM starts 2011 and the CBOE futures files 2013, so this rests on one
# ~10-year window -- the same class of evidence as the D gate, adopted as an
# owner decision. Gains are concentrated (Aug 2024 is about a third), VIXM is
# held ~9-12% of days, and ONE EXTRA SESSION OF LAG erases most of it
# (Sharpe 1.80, recent half 1.40 == live): the VIXM leg must trade in the
# same 15:5x window as everything else, never "tomorrow".
VIXM_OVERLAY_ENABLED = True
# 2026-11-11, owner ("add the 2.0x cap and VIXY swap"): the sleeve trades VIXY (1-month VIX futures,
# ~2x VIXM's daily moves, ~100x its volume; on Robinhood regular hours only, like VIXM) at 35% of the cash leg instead of
# VIXM at 75%: the same latch / stress / fade / D2-off timing. Evidence (vixm_followups_2026_11/
# vixy_test.py; review_2026_11/followup_risk_exec.py): real 2015-11..2026-11 53.6% / 2.068 / -18.3% ->
# 53.1% / 2.055 / -18.3%, 2022 -3.3% -> +2.2%; the sleeve's NAV share drops from up to 75% to up to 35%,
# and the 30 Oct VIXM buy (4-13% of its day's volume) becomes <1% of VIXY's. Research engines still
# read data/vixm_daily.csv as the sleeve: use the VIXY file for studies of the live sleeve from here.
# The 'vixm' leg name is kept internally (LIVE_LEGS); VIXM_INSTRUMENT is the ticker it trades.
VIXM_INSTRUMENT = 'VIXY'
# Core leg ticker (owner 2026-11-19, "Switch to SPY"): the 'core' leg trades SPY instead of SPMO from the
# 2026-11-20 run. Inside the live design the core choice moves real 2015-26 by ~1 pp (research_notes/ira_2026_11);
# SPY frees the owner's IRA to hold SPMO with no wash-sale overlap. Research panels keep SPMO as 'core'.
CORE_INSTRUMENT = 'SPY'
# Core rotation for wash sales (owner 2026-12-16, "build the SPY/VTI rotation"; core_rotation.py): from this session
# the core OPENS in the first of CORE_CANDIDATES with no loss sale in the last WASH_WINDOW_DAYS calendar days, and stays
# in that ticker while held. CORE_INSTRUMENT stays the leg's default name (SPY) everywhere else.
CORE_PRIMARY = ('SPY', 'VTI')
# Ranked backups (owner 2026-12-18, "rank these as backup"; research_notes/core_2026_12/README.md): used only when SPY and
# VTI are both blocked. Order: a third index family first (IWB Russell 1000), then Dow Jones (SCHX), CRSP Large Cap (VV),
# VONE (same index as IWB), ITOT (S&P family), SCHB (near-identical to VTI). All ~51% / 2.09 / -16.8% as the core.
CORE_BACKUPS = ('IWB', 'SCHX', 'VV', 'VONE', 'ITOT', 'SCHB')
CORE_CANDIDATES = CORE_PRIMARY + CORE_BACKUPS
CORE_ROTATION_FROM_SESSION = '2026-12-17'
WASH_WINDOW_DAYS = 30
VIXM_ENTRY_VIX = 18.5         # 2026-12-18: owner tried 19 ("Do 19"), went back to 18, then "change to 18.5" the same day; research_notes/vixy_entry_2026_12 (18.5: 52.3% / 2.12 / -16.8%)
VIXM_EXIT_RATIO = 1.0
VIXM_MIN_VOL = 0.20          # == VOL_TARGET_PA; frozen
VIXM_CASH_SHARE = 0.35          # 2026-11-11: VIXY at 35% (was VIXM at 75%)
VIXM_FADE = 0.25
# Session cap with buy-back (owner 2026-12-24, "Add it"; research_notes/vixy_exit_2026_12, cap15.py / cap15n.py): the sleeve is sold
# VIXM_CAP_SESSIONS sessions after it came on, and comes back while the signal is still on as soon as ANY of these holds against the
# sale day: VIX up 3% from its low since, VIXY 3% below its price then, QQQ 1% below its high since. A buy-back restarts the count.
# Real 2015-26 53.7% / 2.152 -> 53.7% / 2.158, max DD unchanged: a tie, 6 sessions out of VIXY in 11 years, and 13/14/16/17/18
# sessions are all below no cap. An owner decision, not a measured edge. None = no cap (needed to reproduce studies before 2026-12-24).
VIXM_CAP_SESSIONS = 15
VIXM_REBUY = dict(vix_up=0.03, vixy_down=0.03, qqq_down=0.01)
LIVE_LEGS = ('core', 'tqqq', 'qld', 'xlu', 'vixm', 'cash')


def vixm_series(dates, vix, vix3m, qqq_vol):
    """Replay the VIXM latch over `dates` (ascending ISO strings).
    vix, vix3m: {date: close}; qqq_vol: {date: plain 30d realized_vol as of that
    date, or None}. Dates missing either index level are skipped (they neither
    set nor clear anything). Returns {date: dict(on, stress, allowed, faded,
    vix, vix3m, ratio, vol, vix_high)}: `allowed` is the only field that moves
    weight."""
    on = killed = False
    hi = None
    out = {}
    for d in dates:
        v, v3 = vix.get(d), vix3m.get(d)
        if v is None or v3 is None or v3 <= 0:
            continue
        ratio = v / v3
        if not on and v <= VIXM_ENTRY_VIX and ratio <= VIXM_EXIT_RATIO:
            on, killed, hi = True, False, None
        elif on and ratio > VIXM_EXIT_RATIO:
            on = False
        rv = qqq_vol.get(d)
        stress = rv is not None and rv >= VIXM_MIN_VOL
        if not stress:
            killed, hi = False, None
        allowed = on and not killed and stress
        faded = False
        if allowed:
            hi = v if hi is None else max(hi, v)
            if v <= hi * (1 - VIXM_FADE):
                killed, allowed, faded = True, False, True
        out[d] = dict(on=on, stress=stress, allowed=allowed, faded=faded or killed,
                      vix=v, vix3m=v3, ratio=ratio, vol=rv, vix_high=hi)
    return out


def vixm_cap(out, vixy_px, qqq_px):
    """Apply the session cap to a vixm_series() replay. Returns a new dict; `allowed` is switched off while the cap has the sleeve out,
    and each day gains cap_n (sessions since the sleeve came on, None when off) and capped (sale date while out, else None).
    A buy-back test whose price is missing is skipped (old dates before the VIXY file); vixm_state refuses that for today."""
    if VIXM_CAP_SESSIONS is None:
        return out
    res, n, sold, lo, p0, hi = {}, 0, None, None, None, None
    for d in sorted(out):
        o = dict(out[d], cap_n=None, capped=None)
        if o['allowed']:
            v, p, q = o['vix'], vixy_px.get(d), qqq_px.get(d)
            if sold:
                lo, hi = min(lo, v), max(hi or 0.0, q or 0.0)
                if (v >= lo * (1 + VIXM_REBUY['vix_up']) or (p and p0 and p <= p0 * (1 - VIXM_REBUY['vixy_down']))
                        or (q and q <= hi * (1 - VIXM_REBUY['qqq_down']))):
                    sold, n = None, 0
            elif n >= VIXM_CAP_SESSIONS:
                sold, lo, p0, hi = d, v, p, q
            if sold:
                o['allowed'], o['capped'] = False, sold
            else:
                o['cap_n'], n = n, n + 1
        else:
            n, sold = 0, None
        res[d] = o
    return res


VIXM_MIN_HISTORY = 250       # sessions of index history the latch must replay


def vixm_state(dates, px, vix, vix3m, as_of=None, backfill=True, vixy=None):
    """THE live input for the VIXM sleeve: today's dict from vixm_series().

    dates/px: the SAME QQQ series (today's 15:5x snapshot appended) passed to
    compute_states(); QQQ realized vol per date is computed here with the
    plain 30-day realized_vol(), backfilled from data/qqq_long_history.csv like
    a_trim_state. (2026-10-22: pinned to the 30d the sleeve was specified and
    validated on, so it does not follow VOL_ESTIMATOR_MAX_ENABLED.) vix/vix3m:
    {date: close} with today's 15:5x readings appended (vol_curve.load_vix_inputs builds both). The latch is path
    dependent, so the whole index history is replayed every run -- no stored
    state, and a missed run reconstructs it exactly. vixy: {date: VIXY price} incl. as_of, for the session cap (vixm_cap).

    Raises MissingOverlayInputs when today's VIX/VIX3M/QQQ reading is absent
    or the replay is too short; callers that cannot get the data must pass
    vixm_unavailable(reason) instead (VIXM 0%, reported), never guess."""
    dates = list(dates)
    if as_of is None:
        as_of = dates[-1]
    if as_of not in px:
        raise MissingOverlayInputs(f"vixm_state: no QQQ close for {as_of}")
    if as_of not in vix or as_of not in vix3m:
        raise MissingOverlayInputs(f"vixm_state: no VIX/VIX3M reading for {as_of}")
    if VIXM_CAP_SESSIONS is not None and not (vixy or {}).get(as_of):
        raise MissingOverlayInputs(f"vixm_state: no VIXY price for {as_of} (the session cap needs it)")
    px2 = dict(px)
    if backfill and dates and os.path.exists(A_TRIM_BACKFILL_CSV):
        first = min(dates)
        with open(A_TRIM_BACKFILL_CSV) as fh:
            for r in csv.DictReader(fh):
                if r['d'] < first:
                    px2[r['d']] = float(r['c'])
    qd = sorted(d for d in px2 if d <= as_of)
    idx_dates = sorted(d for d in vix if d <= as_of and d in vix3m)
    if len(idx_dates) < VIXM_MIN_HISTORY:
        raise MissingOverlayInputs(
            f"vixm_state: only {len(idx_dates)} VIX/VIX3M sessions up to {as_of}; need >= {VIXM_MIN_HISTORY}")
    qset = set(qd)
    vols = {}
    for d in idx_dates:
        if d in qset:
            vols[d] = realized_vol(qd, px2, as_of=d, lookback=VOL_LOOKBACK_DAYS)
    out = vixm_cap(vixm_series(idx_dates, vix, vix3m, vols), vixy or {}, px2)
    if as_of not in out:
        raise MissingOverlayInputs(f"vixm_state: replay produced no reading for {as_of}")
    res = dict(out[as_of])
    res['as_of'] = as_of
    res['available'] = True
    res['panic'] = vix_panic_series(idx_dates, vix).get(as_of, False)     # VIX >= 30 QQQ leg (2026-11-11)
    return res


def vixm_unavailable(reason):
    """Explicit 'no VIXM today' input: the cash leg stays 100% BOXX (the
    pre-2026-10-08 design). Use ONLY when the index data cannot be fetched;
    the run must report `reason`."""
    return dict(available=False, allowed=False, panic=False, reason=str(reason))


def apply_vixm(weights5, vixm):
    """5-leg (core, tqqq, qld, xlu, cash) -> 6-leg LIVE_LEGS tuple."""
    core, tqqq, qld, xlu, cash = weights5
    v = cash * VIXM_CASH_SHARE if (VIXM_OVERLAY_ENABLED and vixm.get('allowed')) else 0.0
    return (core, tqqq, qld, xlu, v, cash - v)


# 2026-10-22, owner ("turn off vixm in d2 only"): no VIXM on an ungated effective-D day in
# these ladder zones; the cash leg stays all BOXX there. Evidence (vixm_by_state.py, real ETFs
# 2015-11..2026-08, live design): D2 was the only state where the sleeve lost (-1.4%, 32% of
# VIXM days up, 2 spells / 19 days); switching it off there: 47.7% / 2.005 -> 47.9% / 2.006,
# max DD unchanged, bootstrap P(not better) 0.40 -- inside noise, an owner decision. Entering or
# leaving D2 is already a regime trigger (zone change), so no new rebalance rule is needed.
VIXM_OFF_D_ZONES = ('D2',)
# 2026-12-24, owner ("I'd go for 2.162"): no VIXY in FULL C, i.e. when the macro state itself is C (and effective C). In fast C
# (macro F lifted to C by the 20/100 read) the sleeve stays on. Real 2015-26 53.7% / 2.158 -> 53.9% / 2.162, max DD unchanged
# (research_notes/vix_ratio_2026_12, no_c.py): a tie on 28 sessions, an owner decision. The latch and the session cap keep
# counting while the sleeve is blocked.
VIXM_OFF_FULL_C = True


def vixm_blocked(state, fast_state, gaps, breadth_pct, zone=None):
    """True when the VIXM sleeve is switched off for this session's row: an ungated
    effective-D day whose ladder zone (the buffered `zone` when given) is in VIXM_OFF_D_ZONES,
    or a full-C day (macro C and effective C, VIXM_OFF_FULL_C)."""
    if VIXM_OFF_FULL_C and state == 'C' and effective_state(state, fast_state) == 'C':
        return True
    if effective_state(state, fast_state) != 'D' or not isinstance(gaps, dict):
        return False
    if D_GATE_ENABLED and d_gate_active(state, breadth_pct, gaps.get(200)):
        return False
    return D_LADDER_ENABLED and (zone or d_zone(gaps)) in VIXM_OFF_D_ZONES


def live_target_weights_with_vixm(state, micro_agrees, vol, fast_state, gaps, breadth_pct, a_trim, vixm, *,
                                  zone=None):
    """THE live weight function from 2026-10-08: live_target_weights() (every
    existing guard and overlay, unchanged) followed by apply_vixm(). Returns
    6 legs in LIVE_LEGS order. `vixm` is REQUIRED: vixm_state(...) or, when
    the index data cannot be had, vixm_unavailable(reason). From 2026-10-22 the
    sleeve is off in the D ladder zones in VIXM_OFF_D_ZONES (D2), from 2026-12-24 also in full C."""
    if not isinstance(vixm, dict) or 'allowed' not in vixm or 'available' not in vixm:
        raise MissingOverlayInputs(
            "vixm is required: pass vixm_state(dates, px, vix, vix3m, as_of=<date>) "
            "or vixm_unavailable(<reason>)")
    w5 = live_target_weights(state, micro_agrees, vol, fast_state, gaps, breadth_pct, a_trim, zone=zone)
    if vixm_blocked(state, fast_state, gaps, breadth_pct, zone if D_ZONE_BUFFER_ENABLED else None):
        return apply_vixm(w5, dict(vixm, allowed=False))
    return apply_vixm(w5, vixm)


# DEEP-E QQQ LEG -- APPLIED 2026-11-11 (owner decision 2026-11-10: "50%", instrument QQQ).
# On an effective-E day with QQQ at least 5% below its 200-day (gaps[200] <= DEEP_E_GAP200),
# DEEP_E_CASH_SHARE (50%) of the cash leg (BOXX + VIXM) is held in QQQ instead, after the VIXM
# sleeve takes its share: qqq = min(0.5 x cash leg, what VIXM left in BOXX). It leaves as soon as
# either condition ends (no hysteresis: the hysteresis exit tested worse). A flip is a regime
# trigger. Evidence (research_notes/deep_e_2026_11/, live design, 2bp): real 2015-11..2026-11
# 46.6% / 1.928 / -18.3% -> 50.4% / 2.021 / -18.3%; proxy 2001-2026 30.5% / 1.314 / -24.3% ->
# 32.4% / 1.372 / -22.1%; ex-2020 +1.75 real / +1.13 proxy; 16/18 real and 27/33 proxy spells
# won; random-E placebos never matched it (P 0.000, 300 draws); entry 4-7% all positive. Costs,
# stated: ~54% of the real gain is 2020; E days 2-5% under the 200-day LOSE (-2.7 pts), so the
# edge sits in the deepest layer only and the 5% was picked after a first look; one session of
# lag cuts the real gain to +1.5. NDX 1987-2026 QQQ-only check: 42 spells, 36 won, worst -3.3 pts
# (Aug 1990); it stayed out of 2001-02 and autumn 2008 (the classifier was in F by then).
DEEP_E_ENABLED = True
DEEP_E_GAP200 = -0.05
DEEP_E_CASH_SHARE = 0.50
DEEP_E_FROM_SESSION = '2026-11-11'
# HOLD THROUGH F -- APPLIED 2026-11-23 (owner decision 2026-11-21: "Go with option 1"). Once on, the leg
# stays on while QQQ's 200-day gap is at or below DEEP_E_GAP200, in ANY effective state (so a turn from E to
# F no longer sells it); it still enters only on an effective-E day, and it leaves only when the gap rises
# above the line (the -5% recovery exit is kept). Evidence (harness_live, live design, data to 2026-11-20):
# real 2015-11..2026-11 50.9% / 2.09 / -16.5% -> 51.3% / 2.09 / -16.5%; proxy 2001-2026 34.1% / 1.48 /
# -22.1% -> 34.3% / 1.48 / -22.1%; years that differ: 2003 +2.0, 2006 +1.7, 2008 -0.1, 2016 +0.7, 2022 +0.7,
# 2025 +1.4. Costs, stated: it binds on a handful of spells only (too few to call it evidence), and in a slide
# that stays 5%+ under the 200-day into F the leg rides it until the gap recovers. Rejected the same day:
# entering in F too (proxy max drawdown -38.5%) and holding until the state leaves E/F (real 49.8% / 2.02 /
# -18.3%: it keeps QQQ through bounces and second legs down, 2020 -14.7 pts).
DEEP_E_HOLD_THROUGH_F = True
DEEP_E_HOLD_FROM_SESSION = '2026-11-23'
# ENTRY/EXIT BAND -- APPLIED 2026-11-23 (owner decision 2026-11-21: "Switch to -6/-4"). From DEEP_E_BAND_FROM_SESSION
# the leg enters on an effective-E day with the 200-day gap at or below DEEP_E_ENTRY_GAP200 (-6%) and, once on,
# stays on (any state, with the hold above) while the gap is at or below DEEP_E_EXIT_GAP200 (-4%). Before that
# session both lines are DEEP_E_GAP200 (-5%), so replays of earlier runs are unchanged. Evidence (harness_live,
# hold-through-F design, data to 2026-11-20): real 51.3% / 2.093 / -16.5% -> 51.0% / 2.088 / -16.8%; proxy 34.3% /
# 1.484 / -22.1% -> 34.2% / 1.481 / -22.1%; round trips real 19 -> 10, proxy 34 -> 18 (spells of <= 3 sessions
# 12 -> 5 / 22 -> 7, re-entries within 5 sessions 8 -> 3 / 13 -> 3) with the same days held. Adopted for fewer
# ~half-book round trips and wash-sale chances in a taxable account (not in the backtest's 2bp cost); not for
# return. Grid entry -4..-8% x exit: flat plateau, exit above -4% loses (research_notes/deep_e_hold_2026_11/).
DEEP_E_ENTRY_GAP200 = -0.06
DEEP_E_EXIT_GAP200 = -0.04
DEEP_E_BAND_FROM_SESSION = '2026-11-23'


def deep_e_lines(session=None):
    """(entry line, exit line) for the deep-E leg's 200-day gap on `session`."""
    if session is not None and session >= DEEP_E_BAND_FROM_SESSION:
        return DEEP_E_ENTRY_GAP200, DEEP_E_EXIT_GAP200
    return DEEP_E_GAP200, DEEP_E_GAP200


LIVE_LEGS7 =('core', 'tqqq', 'qld', 'xlu', 'vixm', 'qqq', 'cash')

# VIX-PANIC QQQ LEG -- APPLIED 2026-11-11 (owner decision 2026-11-10: "QQQ with 25% of the cash leg
# when VIX >= 30"). A latch on VIX closes: ON when VIX closes at or above VIX_PANIC_ON (30), OFF when
# it closes below VIX_PANIC_OFF (25). While ON, VIX_PANIC_CASH_SHARE (25%) of the cash leg is QQQ, in
# any state, after VIXM and the deep-E leg take theirs (it shares the QQQ slot). A flip is a regime
# trigger. Evidence (research_notes/deep_e_2026_11/bp_test.log, on top of the design with deep-E, 2bp):
# real 2015-11..2026-11 50.35% / 2.021 / -18.3% -> 52.03% / 2.022 / -18.3%; proxy 2001-2026 32.38% /
# 1.372 / -22.1% -> 33.76% / 1.384 / -23.6%; ex-2020 +1.14 real / +1.19 proxy; one session of lag
# +1.72 / +1.37; random-day placebos below it. Costs, stated: bootstrap P(Sharpe not better) is high
# (0.82 real / 0.91 proxy at 100%; the extra return comes with matching risk); it buys VIX spikes all
# the way down a bear (2008 on the proxy cost -22 pts at 100%, so about -5.5 at 25%); on 905 proxy
# sessions (~14% of days), most of them in 2008-09 and 2020.
VIX_PANIC_ENABLED = True
VIX_PANIC_ON = 30.0
VIX_PANIC_OFF = 25.0
VIX_PANIC_CASH_SHARE = 0.25
VIX_PANIC_FROM_SESSION = '2026-11-11'


def vix_panic_series(dates, vix):
    """Replay the VIX-panic latch over `dates`: {date: bool}. Days without a VIX close are skipped."""
    on, out = False, {}
    for d in dates:
        v = vix.get(d)
        if v is None:
            continue
        if on and v < VIX_PANIC_OFF:
            on = False
        elif not on and v >= VIX_PANIC_ON:
            on = True
        out[d] = on
    return out


def vix_panic_active(vixm, session=None):
    """True when the VIX-panic QQQ leg is on: the latch (vixm_state()['panic']) from VIX_PANIC_FROM_SESSION on."""
    if not VIX_PANIC_ENABLED or not isinstance(vixm, dict) or not vixm.get('panic'):
        return False
    return session is None or session >= VIX_PANIC_FROM_SESSION


def deep_e_active(state, fast_state, gaps, session=None, latched=None):
    """True when the deep-E QQQ leg is on for this reading: effective state E and
    QQQ's 200-day gap at or below DEEP_E_GAP200, from DEEP_E_FROM_SESSION on.
    `latched` (from deep_e_series, hold through F from DEEP_E_HOLD_FROM_SESSION) overrides the
    one-day rule when given: the leg is then on if it was on yesterday and the gap is still at or
    below the line, whatever the state."""
    if not DEEP_E_ENABLED or not isinstance(gaps, dict):
        return False
    if session is not None and session < DEEP_E_FROM_SESSION:
        return False
    g = gaps.get(200)
    if g is None or g != g:
        return False
    if latched is not None:
        return bool(latched)
    return effective_state(state, fast_state) == 'E' and g <= deep_e_lines(session)[0]


def deep_e_series(dates, states, fast_states, gaps_by_date):
    """Replay the deep-E leg over `dates` (ascending): {date: bool}, from DEEP_E_FROM_SESSION.
    states: list aligned with dates (compute_states); fast_states / gaps_by_date: {date: ...}.
    Before DEEP_E_HOLD_FROM_SESSION (or with DEEP_E_HOLD_THROUGH_F off) a day is on only when it is
    effective E with the 200-day gap at or below DEEP_E_GAP200. From that session, a day is on when the
    gap is at or below the line AND (it is effective E OR the leg was on the previous session)."""
    out, on = {}, False
    for d, st in zip(dates, states):
        if d < DEEP_E_FROM_SESSION:
            continue
        g = (gaps_by_date.get(d) or {}).get(200)
        ok = g is not None and g == g
        entry, exit_ = deep_e_lines(d)
        is_e = effective_state(st, fast_states.get(d)) == 'E'
        hold = DEEP_E_HOLD_THROUGH_F and d >= DEEP_E_HOLD_FROM_SESSION
        if on:       # held: stays while the gap is at or below the exit line (and, before the hold, only in E)
            on = bool(ok and g <= exit_ and (is_e or hold))
        else:        # enters only on an effective-E day at or below the entry line
            on = bool(ok and is_e and g <= entry)
        out[d] = on
    return out


def apply_deep_e(weights6, active, panic=False):
    """6-leg LIVE_LEGS tuple -> 7-leg LIVE_LEGS7 tuple (QQQ before cash). The QQQ slot takes the
    deep-E share first, then the VIX-panic share, each of the whole cash leg (BOXX + VIXM), each
    capped by what is still in BOXX."""
    core, tqqq, qld, xlu, vixm, cash = weights6
    leg = vixm + cash
    q1 = min(DEEP_E_CASH_SHARE * leg, cash) if active else 0.0
    q2 = min(VIX_PANIC_CASH_SHARE * leg, cash - q1) if panic else 0.0
    return (core, tqqq, qld, xlu, vixm, q1 + q2, cash - q1 - q2)


def live_target_weights7(state, micro_agrees, vol, fast_state, gaps, breadth_pct, a_trim, vixm, *,
                         zone=None, session=None, deep_e=None):
    """THE live weight function from 2026-11-11: live_target_weights_with_vixm() (every guard and
    overlay, unchanged) followed by apply_deep_e(). Returns 7 legs in LIVE_LEGS7 order.
    `session` (the reading's date) is REQUIRED so a replay of a day before
    DEEP_E_FROM_SESSION keeps the 6-leg design."""
    if session is None:
        raise MissingOverlayInputs("session is required: pass the reading's date")
    w6 = live_target_weights_with_vixm(state, micro_agrees, vol, fast_state, gaps, breadth_pct, a_trim, vixm,
                                       zone=zone)
    return apply_deep_e(w6, deep_e_active(state, fast_state, gaps, session, latched=deep_e),
                        vix_panic_active(vixm, session))


# ---------------------------------------------------------------------------
# SQQQ ON BREADTH-GATED D DAYS -- owner 2026-12-18 ("Live 25%"), from the 2026-12-18 session.
# On an effective-D day whose macro state is D and whose breadth reading is in the gate's bottom quintile
# (pct < D_GATE_BREADTH_PCT), SQQQ_GATE_SHARE of the account moves from the cash leg into SQQQ. Only the breadth half
# of the D gate: the 200-day-gap half failed out of sample. Research: research_notes/sqqq_def_2026_12 (real 2015-26
# 51.7 -> 54.4% CAGR, Sharpe 2.106 -> 2.163, max DD unchanged -16.8%; positive also on proxy 2010-26 and the untouched
# 2001-10; one session late and at 10x costs). Not vol-scaled; it never exceeds the cash leg.
LIVE_LEGS8 = ('core', 'tqqq', 'qld', 'xlu', 'vixm', 'qqq', 'sqqq', 'cash')
SQQQ_GATE_ENABLED = True
SQQQ_FROM_SESSION = '2026-12-18'
SQQQ_GATE_SHARE = 0.25


def sqqq_gate_active(state, eff, breadth_pct, session):
    """True on a breadth-gated D day (macro D, effective D, breadth pct < D_GATE_BREADTH_PCT) from SQQQ_FROM_SESSION."""
    return bool(SQQQ_GATE_ENABLED and session and session >= SQQQ_FROM_SESSION and state == 'D' and eff == 'D'
                and breadth_pct is not None and breadth_pct < D_GATE_BREADTH_PCT)


def to_live8(w7, sqqq_on):
    """live_target_weights7 output -> the 8-leg live target (LIVE_LEGS8): SQQQ before cash, taken from the cash leg.
    Owner 2026-12-18 ("sqqq shouldn't be hold along with qqq or other positive positions, it's either or"): SQQQ is held
    only when the target holds NO long equity leg (core, TQQQ, QLD, XLU, QQQ); if any is on (e.g. the VIX-panic QQQ leg on
    a gate day) the longs win and SQQQ is 0. Backtest of the exclusive rule: real +0.044 / proxy +0.054 / 2001-10 +0.041
    Sharpe vs live (research_notes/sqqq_def_2026_12)."""
    core, tqqq, qld, xlu, vixm, qqq, cash = w7
    longs = max(core, tqqq, qld, xlu, qqq) > 1e-9
    s = min(SQQQ_GATE_SHARE, max(cash, 0.0)) if sqqq_on and not longs else 0.0
    return (core, tqqq, qld, xlu, vixm, qqq, s, cash - s)


# XLU RETIRED -- owner 2026-12-18 ("Delete everything relate to xlu"). XLU's target has been 0 in every state since
# 2026-09-19 (E -> 100% BOXX). The live book drops the slot: LIVE_LEGS_NOW is LIVE_LEGS8 without 'xlu', and
# drop_xlu() removes it after the 8-leg validator has run (it refuses a non-zero XLU weight). The internal weight
# functions keep their historical tuple shapes so every research study still reproduces.
LIVE_LEGS_NOW = ('core', 'tqqq', 'qld', 'vixm', 'qqq', 'sqqq', 'cash')


# HALF RISK IN D WHILE RSP IS WEAKER THAN SPY (owner 2026-12-31; rsp_rule.py reads the states)
RSP_HALF_ENABLED = True
RSP_HALF_FROM_SESSION = '2026-12-31'
RSP_HALF_SCALE = 0.5


def rsp_half(w8):
    """8-leg live target with the risk legs (core, TQQQ, QLD, QQQ) halved into cash. VIXY keeps its size."""
    core, tqqq, qld, xlu, vixm, qqq, sqqq, cash = w8
    k = RSP_HALF_SCALE
    return (core * k, tqqq * k, qld * k, xlu, vixm, qqq * k, sqqq, cash + (core + tqqq + qld + qqq) * (1 - k))


def drop_xlu(w8, tol=1e-9):
    """8-leg live target (LIVE_LEGS8) -> the 7-leg book without XLU (LIVE_LEGS_NOW)."""
    if abs(w8[3]) > tol:
        raise WeightSanityError(f"XLU weight {w8[3]!r} is non-zero but XLU is retired (2026-12-18)")
    return tuple(w8[:3]) + tuple(w8[4:])


def validate_weights_live8(state, core, tqqq, qld, xlu, vixm, qqq, sqqq, cash, tol=0.005):
    validate_weights_live7(state, core, tqqq, qld, xlu, vixm, qqq, sqqq + cash, tol=tol)
    if not (-tol <= sqqq <= SQQQ_GATE_SHARE + tol):
        raise WeightSanityError(f"sqqq {sqqq!r} outside [0, {SQQQ_GATE_SHARE}]")
    if sqqq > tol and state != 'D':
        raise WeightSanityError(f"sqqq {sqqq:.4f} outside macro D (state {state})")
    if sqqq > tol and max(core, tqqq, qld, xlu, qqq) > tol:
        raise WeightSanityError("sqqq held together with a long equity leg (owner rule: either SQQQ or longs, never both)")


def validate_weights_live7(state, core, tqqq, qld, xlu, vixm, qqq, cash, tol=0.005):
    """7-leg validator for live_target_weights7()'s output."""
    validate_weights_live(state, core, tqqq, qld, xlu, vixm, qqq + cash, tol=tol)
    if not (-tol <= qqq <= 1.0 + tol) or not (-tol <= cash <= 1.0 + tol):
        raise WeightSanityError(f"qqq {qqq!r} / cash {cash!r} out of [0,1] for state {state}")
    cap = DEEP_E_CASH_SHARE + VIX_PANIC_CASH_SHARE
    if qqq > tol and qqq > (vixm + qqq + cash) * cap + tol:
        raise WeightSanityError(f"qqq {qqq:.4f} exceeds {cap:.0%} of the cash leg")


def validate_weights_live(state, core, tqqq, qld, xlu, vixm, cash, tol=0.005):
    """6-leg validator for live_target_weights_with_vixm()'s output."""
    if state not in STATE_LABEL:
        raise WeightSanityError(f"state {state!r} is not one of {sorted(STATE_LABEL)}")
    legs = (('core', core), ('tqqq', tqqq), ('qld', qld), ('xlu', xlu), ('vixm', vixm), ('cash', cash))
    for name, w in legs:
        if not (-tol <= w <= 1.0 + tol):
            raise WeightSanityError(f"{name}_weight={w!r} out of [0,1] range for state {state}")
    total = core + tqqq + qld + xlu + vixm + cash
    if abs(total - 1.0) > tol:
        raise WeightSanityError(
            f"weights for state {state} sum to {total:.4f}, expected 1.0 +/- {tol} "
            f"(core={core}, tqqq={tqqq}, qld={qld}, xlu={xlu}, vixm={vixm}, cash={cash})")
    if vixm > tol and vixm > (vixm + cash) * VIXM_CASH_SHARE + tol:
        raise WeightSanityError(f"vixm {vixm:.4f} exceeds {VIXM_CASH_SHARE:.0%} of the cash leg {vixm + cash:.4f}")
