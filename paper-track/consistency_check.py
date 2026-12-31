"""Automated consistency checks for the live strategy, meant to be run on
demand (or wired into a trigger) rather than relied on only at trade time.

Two checks, both aimed at classes of bug that have actually happened in this
project:

1. TARGET_WEIGHTS integrity -- every state's 5 legs (core, tqqq, qld, xlu,
   cash) must be within [0, 1] and sum to 1.0. validate_weights() in
   state.py already enforces this per-call at trigger runtime, but nothing
   previously asserted it for every state up front, independent of which
   states happen to fire live. Run this after any edit to TARGET_WEIGHTS.

2. P&L arithmetic cross-check -- given a list of raw trade P&L records
   (as returned by get_pnl_trade_history) and the account's own
   independently-reported aggregate (get_realized_pnl / a P&L bucket
   total), verify that summing the raw records reproduces the aggregate.
   This directly targets the 2026-08-31 bug where a weekly report's
   headline "today's realized P&L" and "new cumulative" figures were
   composed by hand from partial sums and ended up double-counting a
   pre-existing loss. The rule going forward: any such figure must be
   computed in code from raw records, never composed by hand in prose --
   this script is the code that does it.

Usage as a library (intended use -- import into a trigger run or REPL):

    from consistency_check import check_target_weights, check_pnl_sum

    check_target_weights()  # raises AssertionError with a clear message on failure

    check_pnl_sum(trade_pnls, expected_total, label="August 2026 bucket")
    # trade_pnls: list of per-trade realized P&L floats (dollars)
    # expected_total: the account's own reported aggregate for the same set
    # raises AssertionError if they don't match within a cent
"""

from state import (TARGET_WEIGHTS, TARGET_WEIGHT_LEGS, validate_weights,
                    CORE_SPMO_FRAC, CORE_GLD_FRAC, MICRO_OVERLAY_WEIGHTS,
                    STATE_LABEL, target_weights_with_gold, validate_weights_6leg,
                    target_weights_with_voltarget, vol_target_multiplier,
                    VOL_TARGET_PA, VOL_TARGET_CAP,
                    needs_rebalance, weight_drift, REBALANCE_DRIFT_BAND)


def check_core_blend_fracs(tol=0.005):
    """Assert the core's SPMO/GLD split sums to 1.0. Run alongside
    check_target_weights() after any edit to state.py's core-blend constants."""
    total = CORE_SPMO_FRAC + CORE_GLD_FRAC
    assert abs(total - 1.0) <= tol, (
        f"core blend fractions sum to {total:.4f}, not 1.0: "
        f"CORE_SPMO_FRAC={CORE_SPMO_FRAC}, CORE_GLD_FRAC={CORE_GLD_FRAC}"
    )
    print(f"OK: core blend fractions (SPMO={CORE_SPMO_FRAC}, gold={CORE_GLD_FRAC}) sum to 1.0")


def check_target_weights(tol=0.005):
    """Assert every state in TARGET_WEIGHTS is internally consistent.

    Raises AssertionError (via validate_weights' WeightSanityError, caught
    and re-raised with state context) on the first bad state found.
    """
    for state, legs in TARGET_WEIGHTS.items():
        assert len(legs) == len(TARGET_WEIGHT_LEGS), (
            f"state {state}: expected {len(TARGET_WEIGHT_LEGS)} legs "
            f"{TARGET_WEIGHT_LEGS}, got {len(legs)}: {legs}"
        )
        core, tqqq, qld, xlu, cash = legs
        try:
            validate_weights(state, core, tqqq, qld, xlu, cash, tol=tol)
        except Exception as exc:
            raise AssertionError(f"state {state} failed validate_weights: {exc}") from exc
    print(f"OK: all {len(TARGET_WEIGHTS)} states in TARGET_WEIGHTS sum to 1.0 within tol={tol}")


def check_micro_overlay_weights(tol=0.005):
    """Assert every MICRO_OVERLAY_WEIGHTS entry (the A/D micro-overlay refinement,
    added 2026-09-01) is internally consistent, same as check_target_weights()."""
    for (state, agree), legs in MICRO_OVERLAY_WEIGHTS.items():
        assert len(legs) == len(TARGET_WEIGHT_LEGS), (
            f"micro overlay ({state}, agree={agree}): expected {len(TARGET_WEIGHT_LEGS)} legs, got {len(legs)}: {legs}"
        )
        core, tqqq, qld, xlu, cash = legs
        try:
            validate_weights(state, core, tqqq, qld, xlu, cash, tol=tol)
        except Exception as exc:
            raise AssertionError(f"micro overlay ({state}, agree={agree}) failed validate_weights: {exc}") from exc
    print(f"OK: all {len(MICRO_OVERLAY_WEIGHTS)} MICRO_OVERLAY_WEIGHTS entries sum to 1.0 within tol={tol}")
    from state import MICRO_OVERLAY_ENABLED, target_weights_with_micro, TARGET_WEIGHTS as _TW
    if not MICRO_OVERLAY_ENABLED:
        assert MICRO_OVERLAY_WEIGHTS == {}, "overlay disabled but MICRO_OVERLAY_WEIGHTS is non-empty"
        for st in _TW:
            for ag in (True, False):
                assert target_weights_with_micro(st, ag) == _TW[st], (st, ag)
        print("OK: micro overlay DISABLED -- target_weights_with_micro() == TARGET_WEIGHTS for all 12 inputs")


def check_gold_overlay(tol=0.005):
    """Assert target_weights_with_gold()'s 6-leg output sums to 1.0 for
    every state, both with and without the micro overlay active (A/D each
    checked at micro_agrees True and False) -- added 2026-09-01 when gold
    moved from an in-core blend to a standalone top-slice present in every
    state. Run this after any edit to STANDALONE_GOLD_FRAC or the micro
    overlay weights."""
    n = 0
    for state in STATE_LABEL:
        for micro_agrees in (True, False):
            core, tqqq, qld, xlu, gold, cash = target_weights_with_gold(state, micro_agrees)
            try:
                validate_weights_6leg(state, core, tqqq, qld, xlu, gold, cash, tol=tol)
            except Exception as exc:
                raise AssertionError(
                    f"state {state} (micro_agrees={micro_agrees}) failed validate_weights_6leg: {exc}"
                ) from exc
            n += 1
    print(f"OK: all {n} (state, micro_agrees) combinations from target_weights_with_gold() sum to 1.0 within tol={tol}")


def check_voltarget_overlay(tol=0.005):
    """Assert target_weights_with_voltarget()'s output stays a valid 5-leg
    weight tuple across every state, both micro settings, and a wide range of
    realized-vol inputs -- including the degenerate ones. Added 2026-09-01
    when volatility targeting became the outermost live overlay.

    Specifically guards the three ways this overlay could break a rebalance:
      * vol=None / 0 (insufficient history, or a bad vol computation) must
        degrade to multiplier 1.0 and return the un-scaled weights, NOT zero
        out the portfolio;
      * cash must never go negative, which holds only while VOL_TARGET_CAP
        <= 1.0 -- this asserts that invariant directly, so raising the cap
        without re-deriving the math trips here instead of at trade time;
      * every leg must stay in [0,1] and the tuple must still sum to 1.0.
    """
    assert VOL_TARGET_CAP <= 1.0, (
        f"VOL_TARGET_CAP={VOL_TARGET_CAP} > 1.0 would lever the risky legs UP and can drive "
        f"the cash leg negative; target_weights_with_voltarget()'s cash formula assumes cap<=1"
    )
    vols = [None, 0.0, 0.05, 0.10, VOL_TARGET_PA, 0.25, 0.40, 0.80, 2.0]
    n = 0
    for state in STATE_LABEL:
        for micro_agrees in (True, False):
            for vol in vols:
                core, tqqq, qld, xlu, cash = target_weights_with_voltarget(state, micro_agrees, vol)
                try:
                    validate_weights(state, core, tqqq, qld, xlu, cash, tol=tol)
                except Exception as exc:
                    raise AssertionError(
                        f"state {state} (micro_agrees={micro_agrees}, vol={vol}) failed "
                        f"validate_weights: {exc}"
                    ) from exc
                if cash < -tol:
                    raise AssertionError(
                        f"state {state} (micro_agrees={micro_agrees}, vol={vol}) produced "
                        f"negative cash={cash!r}"
                    )
                n += 1
    # None/0 vol must be a no-op, not a wipeout
    for state in STATE_LABEL:
        for micro_agrees in (True, False):
            base = target_weights_with_gold(state, micro_agrees)
            base5 = (base[0], base[1], base[2], base[3], base[5])
            for vol in (None, 0.0):
                got = target_weights_with_voltarget(state, micro_agrees, vol)
                if max(abs(a - b) for a, b in zip(got, base5)) > tol:
                    raise AssertionError(
                        f"state {state} (micro_agrees={micro_agrees}) with vol={vol} should be a "
                        f"no-op but returned {got} vs expected {base5}"
                    )
    assert vol_target_multiplier(VOL_TARGET_PA) == 1.0
    assert vol_target_multiplier(VOL_TARGET_PA * 2) < 1.0
    print(f"OK: all {n} (state, micro_agrees, vol) combinations from "
          f"target_weights_with_voltarget() are valid, cash never negative, "
          f"vol=None/0 is a no-op, cap={VOL_TARGET_CAP} <= 1.0")


def check_rebalance_band():
    """Assert the drift-band rebalance gate behaves, especially at its edges.

    The band exists to stop volatility targeting from trading every day, but
    it must NEVER delay a genuine regime change and must never wedge the
    portfolio permanently off-target. Guards:
      * a regime change always rebalances, no matter how small the drift;
      * nothing held yet always rebalances (initial allocation);
      * drift strictly above the band rebalances, drift at/below it does not;
      * the band is in (0, 2] -- L1 drift between two weight tuples that each
        sum to 1.0 cannot exceed 2.0, so a band >= 2 could never trigger and
        would silently disable vol-driven rebalancing entirely.
    """
    assert 0 < REBALANCE_DRIFT_BAND < 2.0, (
        f"REBALANCE_DRIFT_BAND={REBALANCE_DRIFT_BAND} must be in (0, 2): L1 drift between two "
        f"weight tuples summing to 1.0 maxes out at 2.0, so a band at or above that can never "
        f"fire and would disable vol-driven rebalancing"
    )
    base = (0.88, 0.12, 0.0, 0.0, 0.0)
    # regime change always wins, even at zero drift
    do, _, why = needs_rebalance(base, list(base), regime_changed=True)
    assert do and why == 'regime change', f"regime change must always rebalance, got {why!r}"
    # nothing held -> initial allocation
    do, _, why = needs_rebalance(base, None, regime_changed=False)
    assert do and 'initial' in why, f"empty holdings must rebalance, got {why!r}"
    # identical weights, no regime change -> hold
    do, drift, _ = needs_rebalance(base, list(base), regime_changed=False)
    assert not do and drift == 0.0, "identical weights must not trigger a rebalance"
    # just inside vs just outside the band (drift is 2x the per-leg shift:
    # moving x out of core and into cash changes two legs by x each)
    half = REBALANCE_DRIFT_BAND / 2
    inside = (base[0] - half * 0.98, base[1], 0.0, 0.0, base[4] + half * 0.98)
    outside = (base[0] - half * 1.02, base[1], 0.0, 0.0, base[4] + half * 1.02)
    do_in, d_in, _ = needs_rebalance(inside, list(base), regime_changed=False)
    do_out, d_out, _ = needs_rebalance(outside, list(base), regime_changed=False)
    assert not do_in, f"drift {d_in:.4f} should be inside band {REBALANCE_DRIFT_BAND}"
    assert do_out, f"drift {d_out:.4f} should be outside band {REBALANCE_DRIFT_BAND}"
    assert abs(weight_drift(base, base)) == 0.0

    # zero-target-leg sweep (ZERO_LEG_EPS, added 2026-09-04): a leg the design
    # says should be empty must not be able to sit inside the band forever.
    from state import ZERO_LEG_EPS
    assert 0 < ZERO_LEG_EPS < REBALANCE_DRIFT_BAND, (
        f"ZERO_LEG_EPS={ZERO_LEG_EPS} must be in (0, {REBALANCE_DRIFT_BAND}): at or above the "
        f"band it could never add a fire the band did not already cause, making it dead code"
    )
    zt = (0.70, 0.30, 0.0, 0.0, 0.0)              # target: no cash at all
    stub = (0.6985, 0.2965, 0.0, 0.0, 0.0050)     # 0.50% cash held, drift 0.99% -- inside band
    do, d, why = needs_rebalance(zt, stub, regime_changed=False)
    assert do and 'zero-target leg' in why, (
        f"a zero-target leg held at 0.50% must fire even at drift {d*100:.2f}%, got {why!r}")
    assert d < REBALANCE_DRIFT_BAND, "test case must be INSIDE the band or it proves nothing"
    # opting out reproduces the old behaviour exactly
    do_off, _, _ = needs_rebalance(zt, stub, regime_changed=False, zero_leg_eps=None)
    assert not do_off, "zero_leg_eps=None must restore the pre-2026-09-04 band-only rule"
    # dust below the epsilon is left alone
    dust = (0.6995, 0.2997, 0.0, 0.0, ZERO_LEG_EPS * 0.8)
    do_dust, _, _ = needs_rebalance(zt, dust, regime_changed=False)
    assert not do_dust, "holdings below ZERO_LEG_EPS must not fire"
    # a leg with a NONZERO target near it is not a stub, however close to zero
    do_nz, _, _ = needs_rebalance((0.0, 0.0, 0.85, 0.0, 0.15),
                                  (0.0, 0.0, 0.855, 0.0, 0.145), regime_changed=False)
    assert not do_nz, "only EXACTLY-zero targets are stubs; a small nonzero target is not"

    print(f"OK: rebalance drift band {REBALANCE_DRIFT_BAND*100:.0f}% (L1) gates correctly -- "
          f"regime changes always fire, empty holdings always fire, "
          f"drift {d_in*100:.1f}% holds and {d_out*100:.1f}% trades")
    print(f"OK: zero-target-leg sweep at {ZERO_LEG_EPS*100:.2f}% fires on a stub inside the band, "
          f"ignores dust below it, and is a no-op with zero_leg_eps=None")


def check_pnl_sum(trade_pnls, expected_total, label="", cent_tol=0.01):
    """Assert summing raw per-trade P&L records matches an independently
    reported aggregate. Use this instead of hand-adding subtotals in prose.

    trade_pnls: iterable of per-trade realized P&L floats (dollars).
    expected_total: the independently-reported aggregate for the identical
        set of trades (e.g. from get_realized_pnl or an account P&L bucket).
    label: optional description used in the assertion message / printout.
    """
    computed = sum(trade_pnls)
    diff = computed - expected_total
    tag = f" ({label})" if label else ""
    assert abs(diff) <= cent_tol, (
        f"P&L mismatch{tag}: summed {len(list(trade_pnls)) if hasattr(trade_pnls, '__len__') else 'N/A'} "
        f"raw trades = {computed:.2f}, but reported aggregate = {expected_total:.2f} "
        f"(diff = {diff:.2f}). Do not report either figure until this is reconciled."
    )
    print(f"OK: raw trade sum {computed:.2f} matches reported aggregate {expected_total:.2f}{tag}")
    return computed


if __name__ == "__main__":
    check_target_weights()
    check_core_blend_fracs()
    check_micro_overlay_weights()
    check_gold_overlay()
    check_voltarget_overlay()
    check_rebalance_band()

def check_fast_reentry():
    """Fast re-entry overlay (2026-09-06): only B/C/F ever change, only toward
    MORE exposure, never with a fast reading that is itself defensive."""
    from state import (effective_state, FAST_REENTRY_MAP, FAST_REENTRY_ENABLED,
                       FAST_SHORT_N, FAST_LONG_N, target_weights_with_voltarget,
                       TARGET_WEIGHTS)
    assert FAST_REENTRY_ENABLED and (FAST_SHORT_N, FAST_LONG_N) == (20, 100), "fast window must stay 20/100"
    for m in 'ABCDEF':
        for f in 'ABCDEF':
            e = effective_state(m, f)
            if m in 'ADE':
                assert e == m, f"overlay must not touch {m}"
            if f in 'DEF':
                assert e == m, f"a defensive fast reading must never change {m}"
            if e != m:
                assert (m, f) in FAST_REENTRY_MAP
                assert sum(TARGET_WEIGHTS[e][:4]) >= sum(TARGET_WEIGHTS[m][:4]), "overlay only adds exposure"
        assert effective_state(m, None) == m
        assert target_weights_with_voltarget(m, False, 0.15) == target_weights_with_voltarget(m, False, 0.15, fast_state=None)
    assert effective_state('C', 'A') == 'A' and effective_state('B', 'B') == 'A' and effective_state('F', 'C') == 'C'
    assert effective_state('F', 'D') == 'F' and effective_state('C', 'C') == 'C'
    import state as _S                                   # main wins on a downgrade (owner 2026-12-31)
    _d = ['2027-01-0%d' % k for k in range(1, 9)]; _st = ['C', 'F', 'F', 'F', 'F', 'A', 'B', 'B']; _f = dict(zip(_d, 'CCCDCAAB'))
    assert list(_S.main_wins_series(_d, _st, _f).values()) == [False, True, True, False, False, False, True, False]
    assert _S.effective_state('B', _S.FAST_SUPPRESSED) == 'B' and _S.effective_state('C', _S.FAST_SUPPRESSED) == 'C' \
        and _S.effective_state('F', _S.FAST_SUPPRESSED) == 'F'
    print("OK: fast re-entry overlay touches only B/C/F, only adds exposure, and is a no-op without a fast reading")

check_fast_reentry()

def check_extension_trim():
    """Graded extension trim (2026-09-06): only effective state A, one vote
    per window above its threshold, x2/3 / x1/3 / x0 (step 1/3), no-op
    without gaps; the legacy single-window path still works."""
    from state import (extension_votes, extension_scale, is_extended, EXTENSION_RULES,
                       EXTENSION_STEP, EXTENSION_TRIM_ENABLED, target_weights_with_voltarget)
    assert EXTENSION_TRIM_ENABLED and EXTENSION_RULES == ((100, 0.10), (150, 0.12), (200, 0.15)) and abs(EXTENSION_STEP - 1/3) < 1e-12
    hot = {100: 0.2, 150: 0.2, 200: 0.2}; cold = {100: 0.0, 150: 0.0, 200: 0.0}
    for st in 'BCDEF':
        assert extension_votes(st, hot) == 0 and not is_extended(st, hot)
        assert target_weights_with_voltarget(st, False, 0.15, gaps=hot) == target_weights_with_voltarget(st, False, 0.15)
    assert extension_votes('A', cold) == 0 and extension_votes('A', hot) == 3
    assert extension_votes('A', {100: 0.11, 150: 0.0, 200: 0.0}) == 1
    assert extension_votes('A', {100: 0.11, 150: 0.13, 200: 0.0}) == 2
    assert extension_votes('A', {100: None, 150: None, 200: 0.16}) == 1
    assert abs(extension_scale('A', hot)) < 1e-12 and extension_scale('A', cold) == 1.0
    full = target_weights_with_voltarget('A', False, 0.15, fast_state='A', gaps=cold)
    for votes, g in ((1, {100: 0.11, 150: 0.0, 200: 0.0}), (2, {100: 0.11, 150: 0.13, 200: 0.0}), (3, hot)):
        t = target_weights_with_voltarget('A', False, 0.15, fast_state='A', gaps=g)
        f = 1 - votes / 3
        assert abs(sum(t) - 1.0) < 1e-9 and all(abs(t[i] - full[i] * f) < 1e-9 for i in range(4)), votes
    assert target_weights_with_voltarget('C', False, 0.15, fast_state='A', gaps=hot) == target_weights_with_voltarget('A', False, 0.15, fast_state='A', gaps=hot)
    assert target_weights_with_voltarget('A', False, 0.15, gaps=None) == target_weights_with_voltarget('A', False, 0.15)
    legacy = target_weights_with_voltarget('A', False, 0.15, gap200=0.2)
    assert all(abs(legacy[i] - full[i] * 0.5) < 1e-9 for i in range(4))
    print("OK: graded extension trim -- effective A only, one vote per window, x2/3 / x1/3 / x0, no-op without gaps, legacy path intact")


check_extension_trim()


def check_strategy_md_matches_code():
    """STRATEGY.md's Part I weight tables must match state.py (2026-09-07).

    An outside review found the detailed weight table still showing A =
    50/50 and the overlay chain still showing 0.25 per vote, two days after
    the code moved to 40/60 and 1/3 -- a live spec that contradicted the
    code it documents. The tables are now generated by gen_live_tables.py;
    this asserts the file agrees with the generator."""
    import os
    from gen_live_tables import full_table, glance_table
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'STRATEGY.md')
    part1 = open(path).read().split('# Part II')[0]
    for name, tbl in (('full weight table', full_table()), ('at-a-glance table', glance_table())):
        for row in tbl.split('\n')[2:]:
            assert row in part1, f"STRATEGY.md {name} disagrees with state.py; missing row:\n  {row}\nRun: python3 paper-track/gen_live_tables.py"
    print("OK: STRATEGY.md Part I weight tables match state.py")


def _capped(w5):
    """The live 2.0x gross cap (state.apply_gross_cap) applied to an expected 5-leg target."""
    import state
    return state.apply_gross_cap(tuple(w5)) if state.GROSS_CAP_ENABLED else tuple(w5)


def _at(eff, held=0, base=(0.50, 0.50)):
    """A minimal a_trim dict (extension trim v2) for unit checks."""
    if eff == 'A':
        return dict(date='x', eff='A', in_a=True, spell_start='2026-08-04', base=base, raw=0, held=held)
    return dict(date='x', eff=eff, in_a=False, spell_start=None, base=None, raw=0, held=0)


def check_live_target_weights_strict():
    """live_target_weights() must REFUSE missing overlay inputs (2026-09-07).

    target_weights_with_voltarget() accepts fast_state=None/gaps=None so old
    backtests still run; a live caller that forgot one silently traded the
    pre-overlay design. The live entry point now raises instead."""
    from state import (live_target_weights, MissingOverlayInputs,
                       target_weights_with_voltarget, FAST_REENTRY_ENABLED,
                       EXTENSION_TRIM_ENABLED)
    assert FAST_REENTRY_ENABLED and EXTENSION_TRIM_ENABLED
    good = {100: 0.0, 150: 0.0, 200: 0.0}
    for bad_fast, bad_gaps, why in ((None, good, 'fast_state None'),
                                    ('Z', good, 'fast_state invalid'),
                                    ('A', None, 'gaps None'),
                                    ('A', {100: 0.0}, 'gaps missing windows')):
        try:
            live_target_weights('A', False, 0.15, bad_fast, bad_gaps, 0.5, _at('A'))
        except MissingOverlayInputs:
            pass
        else:
            raise AssertionError(f"live_target_weights accepted {why}")
    for bad_at, why in ((None, 'a_trim None'), ({}, 'a_trim empty'), (_at('C'), 'a_trim not in A on an A day')):
        try:
            live_target_weights('A', False, 0.15, 'A', good, 0.5, bad_at)
        except MissingOverlayInputs:
            pass
        else:
            raise AssertionError(f"live_target_weights accepted {why}")
    try:
        live_target_weights('C', False, 0.15, 'C', good, 0.5, _at('A'))
    except MissingOverlayInputs:
        pass
    else:
        raise AssertionError("live_target_weights accepted an in-A a_trim on a C day")
    a = live_target_weights('A', False, 0.15, 'A', good, 0.5, _at('A'))
    b = target_weights_with_voltarget('A', False, 0.15, fast_state='A', gaps=good, a_trim=_at('A'))
    assert a == b, "live_target_weights must not change the maths"
    assert live_target_weights('A', False, None, 'A', good, 0.5, _at('A'))  # vol=None still allowed
    print("OK: live_target_weights rejects missing/!invalid overlay inputs, maths unchanged")


check_strategy_md_matches_code()
check_live_target_weights_strict()


def check_d_gate():
    """State-D gate (APPLIED 2026-09-19, owner override): breadth pct < 0.20
    OR close < 2% above the 200d SMA sends a macro-D day to 100% cash; every
    other state is untouched; the live function refuses a missing breadth
    reading; the permissive function with d_gate=None is the pre-gate design."""
    from state import (D_GATE_ENABLED, D_GATE_BREADTH_PCT, D_GATE_GAP200, d_gate_flags, d_gate_active,
                       live_target_weights, target_weights_with_voltarget, MissingOverlayInputs, STATE_LABEL)
    import breadth_tracker as BT
    assert D_GATE_ENABLED, "the state-D gate is applied (2026-09-19); flipping it off is a design change"
    assert D_GATE_BREADTH_PCT == BT.GATE_PCT == 0.20, "gate percentile must equal breadth_tracker.GATE_PCT"
    assert D_GATE_GAP200 == 0.02
    assert d_gate_flags(0.19, 0.05) == (True, False) and d_gate_flags(0.5, 0.019) == (False, True)
    assert d_gate_flags(0.20, 0.02) == (False, False), "thresholds are strict '<'"
    assert d_gate_flags(None, None) == (False, False), "warm-up never flags"
    cold = {100: 0.05, 150: 0.05, 200: 0.05}; hot = {100: 0.05, 150: 0.05, 200: 0.01}
    for st in STATE_LABEL:
        assert d_gate_active(st, 0.1, 0.0) == (st == 'D'), f"gate must only act in D, not {st}"
        if st != 'D':
            from state import effective_state as _eff
            at = _at(_eff(st, st))
            assert live_target_weights(st, False, 0.15, st, hot, 0.1, at) == \
                target_weights_with_voltarget(st, False, 0.15, fast_state=st, gaps=hot, a_trim=at), f"gate moved state {st}"
    cash = (0.0, 0.0, 0.0, 0.0, 1.0)
    assert live_target_weights('D', False, 0.15, 'D', cold, 0.5, _at('D'), zone='D1') == (0.5, 0.0, 0.5, 0.0, 0.0), \
        "ungated D above the 100-day is the D1 ladder row (2026-10-09; was 100% QLD)"
    assert live_target_weights('D', False, 0.15, 'D', hot, 0.5, _at('D')) == cash, "gap200 half must gate"
    assert live_target_weights('D', False, 0.15, 'D', cold, 0.1, _at('D')) == cash, "breadth half must gate"
    assert live_target_weights('D', False, 0.50, 'D', cold, 0.1, _at('D')) == cash, "gate ignores the vol multiplier"
    assert target_weights_with_voltarget('D', False, 0.15, fast_state='D', gaps=hot) == (0.0, 0.0, 1.0, 0.0, 0.0), \
        "d_gate=None must be the pre-gate design (research harnesses depend on this)"
    for bad in (None, 'x', 1.5, -0.1, True):
        try:
            live_target_weights('D', False, 0.15, 'D', cold, bad, _at('D'))
        except MissingOverlayInputs:
            pass
        else:
            raise AssertionError(f"live_target_weights accepted breadth_pct={bad!r}")
    print("OK: state-D gate -- breadth<0.20 OR gap200<2% -> cash on D only; live function refuses a missing breadth reading")


check_d_gate()


def check_d_ladder():
    """State-D ladder (APPLIED 2026-10-09, owner): an ungated D day holds D1 / D2 / D3 by
    QQQ's depth under its 100- and 150-day SMAs; the gate still wins; the vol target scales
    every row; the permissive function without d_ladder keeps 100% QLD (old backtests);
    the live function refuses a D day without the cut-line gaps; the A base for spells
    starting on/after 2026-10-09 is 25/75 and the running spell keeps its row; from the
    2026-10-22 session every A session holds 40/60, from the 2026-10-30 session 20/80, from the 2026-11-06 session 40/60; D3 is 100% TQQQ
    (owner, 2026-10-22)."""
    from state import (D_LADDER_ENABLED, D_LADDER_ROWS, D_LADDER_WINDOWS, d_zone, d_ladder_row,
                       live_target_weights, target_weights_with_voltarget, MissingOverlayInputs,
                       vol_target_multiplier, a_base_row, A_BASE_ROWS, effective_state, STATE_LABEL)
    assert D_LADDER_ENABLED, "the D ladder is applied (2026-10-09); flipping it off is a design change"
    assert D_LADDER_WINDOWS == (100, 150)
    assert D_LADDER_ROWS == {'D1': (0.50, 0.00, 0.50), 'D2': (0.00, 0.50, 0.50), 'D3': (0.00, 1.00, 0.00)}
    assert D_LADDER_ROWS['D3'] == (0.0, 1.0, 0.0), "D3 is 100% TQQQ (owner, 2026-10-22; no longer the A row)"
    lev = lambda r: r[0] + 3 * r[1] + 2 * r[2]
    # owner's ordering: the shallow dip carries the least leverage, the deep dip the most
    # (D3 100% TQQQ 3.0x > D2 2.5x > D1 1.5x since 2026-10-22).
    assert lev(D_LADDER_ROWS['D1']) < lev(D_LADDER_ROWS['D2']) <= lev(D_LADDER_ROWS['D3']), "owner's ordering"
    z = lambda a, b: {100: a, 150: b, 200: 0.05}
    assert d_zone(z(0.001, 0.03)) == 'D1' and d_zone(z(0.0, 0.03)) == 'D2', "D1 needs close strictly above the 100d"
    assert d_zone(z(-0.02, 0.001)) == 'D2' and d_zone(z(-0.02, 0.0)) == 'D3' and d_zone(z(-0.05, -0.01)) == 'D3'
    assert d_zone(z(None, 0.01)) is None and d_zone(None) is None
    for name, gp in (('D1', z(0.01, 0.03)), ('D2', z(-0.01, 0.02)), ('D3', z(-0.04, -0.01))):
        c, t, q = D_LADDER_ROWS[name]
        for vol in (0.15, 0.30):
            m = vol_target_multiplier(vol)
            w = live_target_weights('D', False, vol, 'D', gp, 0.5, _at('D'), zone=name)
            want = (c * m, t * m, q * m, 0.0, 1.0 - (c + t + q) * m)
            want = _capped(want)          # 2.0x gross cap from 2026-11-11
            assert all(abs(a - b) < 1e-12 for a, b in zip(w, want)), (name, vol, w, want)
            assert abs(sum(w) - 1.0) < 1e-12
        assert d_ladder_row(gp)[:3] == (c, t, q)
        gated = dict(gp); gated[200] = 0.01
        assert live_target_weights('D', False, 0.15, 'D', gated, 0.5, _at('D')) == (0.0, 0.0, 0.0, 0.0, 1.0), "gate wins"
        assert live_target_weights('D', False, 0.15, 'D', gp, 0.1, _at('D')) == (0.0, 0.0, 0.0, 0.0, 1.0), "gate wins"
        assert target_weights_with_voltarget('D', False, 0.15, fast_state='D', gaps=gp) == (0.0, 0.0, 1.0, 0.0, 0.0), \
            "d_ladder=None must keep the pre-ladder D row (research harnesses depend on this)"
    try:
        live_target_weights('D', False, 0.15, 'D', z(None, 0.01), 0.5, _at('D'))
    except MissingOverlayInputs:
        pass
    else:
        raise AssertionError("live_target_weights accepted a D day without gaps[100]")
    gp = z(-0.01, 0.02)      # a D2 reading must not touch any other state
    for st in STATE_LABEL:
        if st == 'D':
            continue
        e = effective_state(st, st)
        at = _at(e)
        assert live_target_weights(st, False, 0.15, st, gp, 0.5, at) == \
            target_weights_with_voltarget(st, False, 0.15, fast_state=st, gaps=gp, a_trim=at), f"ladder moved {st}"
    assert a_base_row('2026-08-04') == (0.50, 0.50), "the A spell running since 2026-08-04 keeps 50/50"
    assert a_base_row('2026-09-23') == (0.40, 0.60) and a_base_row('2026-10-08') == (0.40, 0.60)
    assert a_base_row('2026-10-09') == (0.25, 0.75) and a_base_row('2026-10-21') == (0.25, 0.75)
    assert a_base_row('2026-10-22') == (0.40, 0.60) and a_base_row('2026-10-29') == (0.40, 0.60)
    assert a_base_row('2026-10-30') == (0.20, 0.80) and a_base_row('2026-11-05') == (0.20, 0.80)
    assert a_base_row('2026-11-06') == (0.40, 0.60) and a_base_row('2027-01-04') == (0.40, 0.60)
    from state import a_base_for, A_BASE_FROM_SESSION, A_BASE_FROM_SESSION_PRIOR
    assert A_BASE_FROM_SESSION == ('2026-11-06', (0.40, 0.60)), "owner 2026-11-05: every A session from the 11-06 session holds 40/60"
    assert A_BASE_FROM_SESSION_PRIOR == (('2026-10-09', (0.25, 0.75)), ('2026-10-22', (0.40, 0.60)), ('2026-10-30', (0.20, 0.80))), \
        "owner: 25/75 from the 2026-10-09 session, 40/60 from 2026-10-22, 20/80 from 2026-10-30"
    assert a_base_for('2026-08-04', '2026-10-08') == (0.50, 0.50) and a_base_for('2026-08-04', '2026-10-09') == (0.25, 0.75)
    assert a_base_for('2026-08-04', '2026-10-21') == (0.25, 0.75) and a_base_for('2026-10-12', '2026-10-21') == (0.25, 0.75)
    assert a_base_for('2026-08-04', '2026-10-22') == (0.40, 0.60) and a_base_for('2026-10-12', '2026-10-23') == (0.40, 0.60)
    assert a_base_for('2026-09-25', '2026-10-08') == (0.40, 0.60) and a_base_for('2026-10-12', '2026-10-29') == (0.40, 0.60)
    assert a_base_for('2026-08-04', '2026-10-30') == (0.20, 0.80) and a_base_for('2026-11-02', '2026-11-02') == (0.20, 0.80)
    assert a_base_for('2026-11-02', '2026-11-05') == (0.20, 0.80) and a_base_for('2026-11-02', '2026-11-06') == (0.40, 0.60)
    assert a_base_for('2026-08-04', '2027-01-04') == (0.40, 0.60) and a_base_for('2026-11-09', '2026-11-09') == (0.40, 0.60)
    w = live_target_weights('A', False, 0.15, 'A', {100: 0.0, 150: 0.0, 200: 0.0}, 0.5,
                            _at('A', base=a_base_row('2026-10-12')))
    assert all(abs(x - y) < 1e-12 for x, y in zip(w, _capped((0.25, 0.75, 0.0, 0.0, 0.0)))), w   # 2.5x -> capped 2.0x
    print("OK: D ladder -- D1 above the 100d 50/0/50, D2 100-150d 0/50/50, D3 below the 150d 0/100/0 "
          "(SPMO/TQQQ/QLD), gate wins, vol-scaled, other states untouched; A at 25/75 from the 2026-10-09 session, "
          "40/60 from the 2026-10-22 session, 20/80 from the 2026-10-30 session, 40/60 from the 2026-11-06 session (running spell included)")


def check_d_zone_buffer():
    """D ladder zone buffer (APPLIED 2026-10-29, owner): +/-0.5% on both cut lines, memory
    from the first effective-D session of a spell (plain zone there), through gated D days,
    reset off D; the live function refuses an ungated D day without the buffered zone;
    the engine's d_buffer reproduces state.d_zone_series; the 16-29 Oct 2026 path."""
    import state as S
    import monte_carlo as MC
    import numpy as np
    assert S.D_ZONE_BUFFER_ENABLED and S.D_ZONE_BUFFER == 0.005, "owner 2026-10-29: +/-0.5% zone buffer"
    z = lambda a, b: {100: a, 150: b, 200: 0.05}
    st = S.d_zone_step
    assert st('D1', z(-0.004, 0.03)) == 'D1' and st('D1', z(-0.006, 0.03)) == 'D2' and st('D1', z(-0.006, -0.006)) == 'D3'
    assert st('D2', z(0.004, 0.03)) == 'D2' and st('D2', z(0.006, 0.03)) == 'D1' and st('D2', z(-0.03, -0.004)) == 'D2'
    assert st('D2', z(-0.03, -0.006)) == 'D3' and st('D3', z(-0.03, 0.004)) == 'D3' and st('D3', z(-0.03, 0.006)) == 'D2'
    assert st('D3', z(0.006, 0.006)) == 'D1' and st('D1', z(None, 0.01)) is None
    # live function: zone required on an ungated D day, not on a gated one or off D; the zone picks the row
    for bad in (None, 'D4'):
        try:
            S.live_target_weights('D', False, 0.15, 'D', z(-0.003, 0.03), 0.5, _at('D'), zone=bad)
        except S.MissingOverlayInputs:
            pass
        else:
            raise AssertionError(f"live_target_weights accepted zone={bad!r} on an ungated D day")
    assert S.live_target_weights('D', False, 0.15, 'D', z(-0.003, 0.03), 0.1, _at('D')) == (0, 0, 0, 0, 1.0)
    assert S.live_target_weights('A', False, 0.15, 'A', z(-0.003, 0.03), 0.5, _at('A'))
    held = S.live_target_weights('D', False, 0.15, 'D', z(-0.003, 0.03), 0.5, _at('D'), zone='D1')
    assert held == (0.5, 0.0, 0.5, 0.0, 0.0), "a held D1 keeps the D1 row though the plain reading is D2"
    on = dict(available=True, allowed=True)
    w6 = S.live_target_weights_with_vixm('D', False, 0.30, 'D', z(0.003, 0.03), 0.5, _at('D'), on, zone='D2')
    assert w6[4] == 0.0, "VIXM follows the buffered zone (held D2 -> off)"
    # spell memory on a synthetic path: D spell, wiggle around the 100d, leave D, re-enter
    dates = [f'd{i:02d}' for i in range(8)]
    states = ['D'] * 3 + ['A'] + ['D'] * 4
    g = [z(0.01, 0.03), z(-0.004, 0.03), z(-0.006, 0.03), z(0.01, 0.03), z(-0.003, 0.03), z(0.004, 0.03),
         z(-0.004, 0.03), z(0.006, 0.03)]
    zs = S.d_zone_series(dates, None, states=states, fast=dict(zip(dates, states)), gaps=dict(zip(dates, g)))
    assert [zs[d] for d in dates] == ['D1', 'D1', 'D2', None, 'D2', 'D2', 'D2', 'D1'], zs
    # engine == state.py on the proxy history, every effective-D session
    p = MC.load_panel('proxy'); dates = p['dates']; qpx = 100 * np.cumprod(1 + p['qqq'])
    sig = MC.signals(qpx[None], (100 * np.cumprod(1 + p['ew']))[None])
    zs = S.d_zone_series(dates, dict(zip(dates, qpx)))
    ez = MC._zone(sig, dict(MC.LIVE, d_buffer=S.D_ZONE_BUFFER))[0]
    nd = sum(1 for d in dates if zs[d])
    bad = sum(1 for i, d in enumerate(dates) if zs[d] and zs[d] != f'D{ez[i]}')
    assert nd > 800 and bad == 0, (nd, bad)
    assert (MC._zone(sig, MC.LIVE) == sig['zone']).all(), "no d_buffer keeps the plain zone (old designs)"
    # the 16-29 Oct 2026 live closes: 27 Oct holds D2 (gap100 +0.31%), the rest as traded
    import live_run as L
    c = L.load_closes(); q = c['QQQ']; ds = sorted(q)
    if '2026-10-29' in q:
        zs = S.d_zone_series([d for d in ds if d <= '2026-10-29'], q)
        got = [zs[d] for d in ('2026-10-16', '2026-10-21', '2026-10-22', '2026-10-27', '2026-10-28', '2026-10-29')]
        assert got == ['D2', 'D1', 'D2', 'D2', 'D1', 'D2'], got
    print(f"OK: D zone buffer +/-{S.D_ZONE_BUFFER:.1%} -- steps, spell memory, live refuses a missing zone, "
          f"VIXM follows it, engine == state.py on {nd} proxy D sessions, Oct 2026 path")


check_d_ladder()
check_d_zone_buffer()


def check_extension_scale_floor():
    """extension_scale() is floored at zero (APPLIED 2026-09-20, owner
    decision -- a safety fix with NO behaviour change at the live step).

    Without the floor any EXTENSION_STEP above 1 / len(EXTENSION_RULES) returns
    a negative multiplier at maximum votes, target_weights_with_voltarget hands
    back negative risky weights, validate_weights raises, and the live trigger
    ABORTS on exactly the days the trim should act. This check asserts (a) the
    floor holds at every step a future revision might pick, (b) it is a no-op
    at the live step, so every figure on record still stands, and (c) the live
    step and rule count are still the pair that lands on exactly zero."""
    import state as _S
    from state import (extension_scale, extension_votes, EXTENSION_STEP, EXTENSION_RULES,
                       target_weights_with_voltarget, validate_weights)
    nrules = len(EXTENSION_RULES)
    hot = {n: t + 0.10 for n, t in EXTENSION_RULES}          # every rule fires
    cold = {n: t - 0.05 for n, t in EXTENSION_RULES}         # none fires
    assert extension_votes('A', hot) == nrules and extension_votes('A', cold) == 0

    # (c) live step x rule count lands on exactly zero -- the reason no floor was needed before
    assert abs(1.0 - EXTENSION_STEP * nrules) < 1e-12, \
        "live EXTENSION_STEP x rule count must land on exactly 0.0 at full votes"
    # (b) no-op at the live step: the floor changes nothing at any vote count
    for v in range(nrules + 1):
        g = {n: (t + 0.10 if i < v else t - 0.05) for i, (n, t) in enumerate(EXTENSION_RULES)}
        assert abs(extension_scale('A', g) - (1.0 - EXTENSION_STEP * v)) < 1e-12, \
            f"floor must be a no-op at the live step ({v} votes)"
    # (a) the floor holds for any step a revision might pick, and the row stays sane
    base = _S.EXTENSION_STEP
    try:
        for step in (0.25, 1.0 / 3.0, 0.4, 0.5, 0.75, 1.0, 2.0):
            _S.EXTENSION_STEP = step
            for g in (cold, hot):
                sc = extension_scale('A', g)
                assert sc >= 0.0, f"extension_scale went negative at step {step}"
                assert sc <= 1.0 + 1e-12
            w = target_weights_with_voltarget('A', False, 0.15, fast_state='A', gaps=hot)
            validate_weights("A", *w)         # must not raise at any step
            assert abs(sum(w) - 1.0) < 1e-12 and min(w) >= -1e-12, f"weights unsane at step {step}"
        _S.EXTENSION_STEP = 0.5
        assert target_weights_with_voltarget('A', False, 0.15, fast_state='A', gaps=hot)[4] == 1.0, \
            "at step 0.5 and full votes the A row must be 100% cash, not a short"
    finally:
        _S.EXTENSION_STEP = base
    assert _S.EXTENSION_STEP == base
    print(f"OK: extension_scale floored at 0 -- no-op at the live step {EXTENSION_STEP:.4f} "
          f"x {nrules} rules, and no step can produce a negative risky weight")


check_extension_scale_floor()


def check_vol_estimator():
    """max(vol10, vol30) estimator (2026-09-07, reverted 09-09, RE-ENABLED
    2026-10-22): may only RAISE the vol estimate, hence only shrink the
    multiplier; None-handling unchanged; the flag-off path still works; the
    VIXM sleeve stays on the plain 30d."""
    import math
    from state import (realized_vol, realized_vol_live, VOL_LOOKBACK_DAYS,
                       VOL_FAST_LOOKBACK_DAYS, VOL_ESTIMATOR_MAX_ENABLED,
                       vol_target_multiplier)
    import state as _S
    assert VOL_ESTIMATOR_MAX_ENABLED is True, "2026-10-22: the max(10,30) leg is ENABLED by owner decision; flip this assertion deliberately, not by accident"
    assert VOL_FAST_LOOKBACK_DAYS == 10 and VOL_LOOKBACK_DAYS == 30
    # a calm series with one violent recent stretch: fast must dominate
    dates = [f"d{i:03d}" for i in range(80)]
    px = {}
    v = 100.0
    for i, d in enumerate(dates):
        v *= 1 + (0.0005 if i < 65 else (0.05 if i % 2 else -0.05))
        px[d] = v
    slow = realized_vol(dates, px, lookback=30)
    fast = realized_vol(dates, px, lookback=10)
    live = realized_vol_live(dates, px)
    assert fast > slow, "test series should have a hotter fast window"
    assert live == max(slow, fast) == fast, "flag ON: realized_vol_live must take the hotter 10d"
    assert vol_target_multiplier(live) <= vol_target_multiplier(slow), "max estimator must not lever UP"
    # the plain-30d path must still work if the flag is turned off again
    _S.VOL_ESTIMATOR_MAX_ENABLED = False
    try:
        assert realized_vol_live(dates, px) == slow, "flag OFF: realized_vol_live must be the plain 30d"
    finally:
        _S.VOL_ESTIMATOR_MAX_ENABLED = True
    # calm throughout: fast below slow -> live must equal slow, never the lower fast
    # volatile through i=69 then calm: the 30d window (50..79) straddles both,
    # the 10d window (70..79) is calm, so fast < slow.
    dates2 = [f"e{i:03d}" for i in range(80)]
    px2 = {}
    v = 100.0
    for i, d in enumerate(dates2):
        v *= 1 + (0.0005 if i >= 70 else (0.04 if i % 2 else -0.04))
        px2[d] = v
    s2 = realized_vol(dates2, px2, lookback=30)
    f2 = realized_vol(dates2, px2, lookback=10)
    assert f2 < s2 and realized_vol_live(dates2, px2) == s2, "must be the SLOW reading"
    # insufficient history -> None, same as the 30d estimator
    short = [f"s{i:02d}" for i in range(12)]
    spx = {d: 100.0 + i for i, d in enumerate(short)}
    assert realized_vol(short, spx, lookback=30) is None
    assert realized_vol_live(short, spx) is None, "None-handling must match the 30d estimator"
    assert vol_target_multiplier(None) == 1.0
    # the VIXM sleeve's stress test is pinned to the plain 30d (2026-10-22)
    import inspect
    src = inspect.getsource(_S.vixm_state)
    assert 'realized_vol_live(' not in src and 'lookback=VOL_LOOKBACK_DAYS' in src, \
        "vixm_state must use the plain 30d realized_vol, not the live estimator"
    print("OK: vol estimator -- max(10,30) live (re-enabled 2026-10-22), plain-30d path still correct if disabled, None-safe; VIXM on plain 30d")


check_vol_estimator()


def check_fill_quality():
    """Execution-quality tracker (2026-09-07): slippage must be COST-POSITIVE
    for both sides, notional-weighted, and must refuse bad input rather than
    returning a plausible-looking number."""
    import tempfile, os
    from fill_quality import slippage_bps, record_fill, summarize
    # a buy filled ABOVE the reference is a cost; a sell BELOW it is a cost
    assert abs(slippage_bps('buy', 101.0, 100.0) - 100.0) < 1e-9
    assert abs(slippage_bps('sell', 99.0, 100.0) - 100.0) < 1e-9
    # beating the reference is negative (a gain)
    assert slippage_bps('buy', 99.0, 100.0) < 0 and slippage_bps('sell', 101.0, 100.0) < 0
    assert slippage_bps('buy', 100.0, 100.0) == 0.0
    for bad in (('buy', None, 100.0), ('buy', 100.0, None), ('buy', 0.0, 100.0),
                ('buy', 100.0, -1.0), ('hold', 100.0, 100.0)):
        try:
            slippage_bps(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"slippage_bps accepted {bad!r}")
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'fq.csv')
        # big leg slightly bad, tiny leg very bad -> weighted must track the BIG one
        record_fill('2026-09-08', 'TQQQ', 'buy', 1000, 100.10, 100.0, path=p)
        record_fill('2026-09-08', 'BOXX', 'sell', 1, 99.0, 100.0, path=p)
        s = summarize(path=p)
        assert s['n'] == 2
        assert 9.0 < s['weighted_bps'] < 12.0, s['weighted_bps']
        assert 54.0 < s['simple_bps'] < 56.0, s['simple_bps']
        assert s['worst']['symbol'] == 'BOXX' and len(s['flagged']) == 1
        assert summarize(path=os.path.join(d, 'missing.csv'))['n'] == 0
    print("OK: fill-quality tracker -- cost-positive both sides, notional-weighted, rejects bad input")


check_fill_quality()


def check_breadth_tracker():
    """The breadth forward test is measurement only: the percentile function is
    the research one, the gate flag follows GATE_PCT, the log round-trips, and
    nothing here can change a weight (no import of the weight functions)."""
    import tempfile, os
    from breadth_tracker import (trailing_pct, breadth_reading, bucket_base_rate, record_d_day,
                                 fill_next_returns, summarize, GATE_PCT, LOOKBACK, WINDOW)
    assert (GATE_PCT, LOOKBACK, WINDOW) == (0.20, 60, 252), "frozen for the forward test"
    v = list(range(300))
    p = trailing_pct(v, 252)
    assert p[250] is None and p[251] is not None and abs(p[299] - (251.5 / 252)) < 1e-12
    assert trailing_pct([1.0, None, 2.0] * 200, 3) == [None] * 600, "a None must reset the window"
    n = 400; dates = [f'{i:04d}' for i in range(n)]
    qqq = {d: 100.0 * (1.0005 ** i) for i, d in enumerate(dates)}
    qqew = {d: 100.0 * (1.0005 ** i) * (0.999 ** max(0, i - (n - 60))) for i, d in enumerate(dates)}
    r = breadth_reading(dates, qqew, qqq)
    assert r['pct'] is not None and r['pct'] < GATE_PCT and r['gate'] is True
    r0 = breadth_reading(dates[:100], qqew, qqq)
    assert r0['pct'] is None and r0['gate'] is False, "insufficient history must read None/False"
    assert bucket_base_rate(0.1) == 0.54 and bucket_base_rate(0.5) == 0.05 and bucket_base_rate(1.0) == 0.30
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'log.csv')
        assert record_d_day('2030-01-02', 'D', r['x60'], r['pct'], r['gate'], path=path) is True
        assert record_d_day('2030-01-02', 'D', r['x60'], r['pct'], r['gate'], path=path) is False, "idempotent"
        try:
            record_d_day('2030-01-03', 'A', 0.0, 0.5, False, path=path)
        except ValueError:
            pass
        else:
            raise AssertionError("record_d_day accepted a non-D day")
        fill_next_returns('2030-01-02', -0.02, -0.01, path=path)
        sm = summarize(path)
        assert sm['n_d_days'] == 1 and sm['n_gated_runs'] == 1 and sm['runs_negative'] == 1 and sm['decision_due'] is False
    print("OK: breadth tracker -- research percentile, gate flag, log round-trip, measurement only")


check_breadth_tracker()


def check_funding_policy():
    """Funding amounts are computed in code, never hand-added in prose (the
    project's standing rule). Frozen constants: 2% base, mild escalation
    1/1.5/2/2.5x at the four DD_THRESHOLDS tiers, turn at the flat base."""
    from funding_policy import (BASE_PCT, TIER_MULT, TURN_MULT, tier_funding_amount,
                                turn_funding_amount, schedule_table)
    from drawdown_tracker import DD_THRESHOLDS
    assert BASE_PCT == 0.02
    assert TIER_MULT == {0.05: 1.0, 0.10: 1.5, 0.15: 2.0, 0.20: 2.5}
    assert TURN_MULT == 1.0
    assert set(TIER_MULT) == set(DD_THRESHOLDS), "funding tiers must match the drawdown tiers exactly"
    assert tier_funding_amount(198_000, 0.05) == 3960
    assert tier_funding_amount(198_000, 0.20) == 9900
    assert turn_funding_amount(198_000) == 3960
    assert tier_funding_amount(100_000, 0.05) == turn_funding_amount(100_000) == 2000, "tier 1 == turn at the same account value (both 1x base)"
    sched = schedule_table(500_000)
    assert sched[0.20] == 25_000 and sched['turn'] == 10_000
    for bad in (0.0, -100):
        try:
            tier_funding_amount(bad, 0.05)
        except ValueError:
            pass
        else:
            raise AssertionError(f"tier_funding_amount accepted account_value={bad!r}")
    try:
        tier_funding_amount(198_000, 0.25)
    except ValueError:
        pass
    else:
        raise AssertionError("tier_funding_amount accepted an unknown tier")
    print("OK: funding policy -- 2% base, mild escalation, tiers match DD_THRESHOLDS, rejects bad input")


check_funding_policy()


def check_extension_trim_v2():
    """Extension trim v2 (APPLIED 2026-09-23, owner decision): TQQQ out entirely
    at the first held vote, core x (1 - held/6), held votes rise at once and come
    off one at a time only on a new 15-session closing high and never below the
    raw count, reset on leaving A; A spells starting on/after 2026-09-23 hold
    40/60, on/after 2026-10-09 25/75, on/after 2026-10-22 40/60, on/after 2026-10-30 20/80, on/after 2026-11-06 40/60. Checked on the real QQQ history (a pure function of closes)."""
    import csv, os
    from state import (EXTENSION_TRIM_V2_ENABLED, EXTENSION_REENTRY_HIGH_N, EXTENSION_CORE_CUT_PER_VOTE,
                       A_BASE_ROWS, a_base_row, a_trim_row, a_trim_series, a_trim_state, validate_weights,
                       target_weights_with_voltarget, live_target_weights)
    assert EXTENSION_TRIM_V2_ENABLED and EXTENSION_REENTRY_HIGH_N == 15 and abs(EXTENSION_CORE_CUT_PER_VOTE - 1 / 6) < 1e-12
    assert a_base_row('2026-08-04') == (0.50, 0.50) and a_base_row('2026-09-23') == (0.40, 0.60) and a_base_row('2026-10-09') == (0.25, 0.75) \
        and a_base_row('2026-10-22') == (0.40, 0.60) and a_base_row('2026-10-30') == (0.20, 0.80) and a_base_row('2027-01-04') == (0.40, 0.60)
    for base in ((0.50, 0.50), (0.40, 0.60), (0.25, 0.75), (0.20, 0.80)):
        for held in range(4):
            r = a_trim_row(base, held)
            validate_weights('A', *r)
            assert (r[1] == base[1]) if held == 0 else (r[1] == 0.0), "TQQQ is all-in at 0 held votes, all-out otherwise"
            assert abs(r[0] - base[0] * (1 - held / 6)) < 1e-12
    assert a_trim_row((0.5, 0.5), 3) == (0.25, 0.0, 0.0, 0.0, 0.75)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    px = {r['d']: float(r['c']) for r in csv.DictReader(open(os.path.join(root, 'data', 'qqq_long_history.csv')))}
    ds = sorted(px); ser = a_trim_series(ds, px); closes = [px[d] for d in ds]
    prev = None; nsteps = 0
    for i, d in enumerate(ds):
        x = ser[d]
        if not x['in_a']:
            assert x['held'] == 0 and x['base'] is None
        else:
            assert x['held'] >= x['raw'], f"{d}: held below raw"
            # 2026-11-17: the base row is session-dependent (state.a_base_for applies the A_BASE_FROM_SESSION overrides); the
            # old a_base_row(spell_start) form only held while qqq_long_history.csv ended before the 2026-10-09 override
            from state import a_base_for
            assert x['base'] == a_base_for(x['spell_start'], d)
            if prev is not None and prev['in_a'] and x['held'] < prev['held']:
                assert prev['held'] - x['held'] == 1, f"{d}: stepped more than one vote"
                assert closes[i] >= max(closes[max(0, i - EXTENSION_REENTRY_HIGH_N + 1):i + 1]), f"{d}: stepped without a 15-session high"
                nsteps += 1
        prev = x
    assert nsteps >= 20, "the step-down rule fires (25 times on the 1999-2026 history)"
    t = a_trim_state(ds, px, as_of='2026-09-04')
    assert t['in_a'] and t['spell_start'] == '2026-08-04' and t['held'] == 0 and t['base'] == (0.50, 0.50), t
    x = ser['2018-02-02']
    assert x['in_a'] and x['held'] == 3, "Feb 2018: v2 holds the trim through the break (v1 had re-levered)"
    # whipsaw carry (A_SPELL_GAP_CARRY, 2026-09-23): 5 Feb 2018 was a 1-day D; the spell and the
    # 3 held votes carry into 6 Feb instead of resetting (the reset put TQQQ back in before -8% on 7 Feb)
    from state import A_SPELL_GAP_CARRY
    assert not ser['2018-02-05']['in_a'] and ser['2018-02-06']['held'] == 3 \
        and ser['2018-02-06']['spell_start'] == ser['2018-02-02']['spell_start'], "Feb 2018 whipsaw carry"
    ncarry = nnew = 0; last_start = None; gap = 0
    for d in ds:
        y = ser[d]
        if not y['in_a']:
            gap += 1; continue
        if gap:
            if gap <= A_SPELL_GAP_CARRY:
                assert y['spell_start'] == last_start, f"{d}: a {gap}-session gap must not start a new spell"
                ncarry += 1
            else:
                assert y['spell_start'] == d, f"{d}: a {gap}-session gap must start a new spell"
                nnew += 1
        gap = 0; last_start = y['spell_start']
    assert ncarry >= 3 and nnew >= 20, (ncarry, nnew)
    w = target_weights_with_voltarget('A', False, 0.15, fast_state='A', gaps={100: 0.0, 150: 0.0, 200: 0.0},
                                      a_trim=dict(t, held=2))
    assert w == a_trim_row((0.50, 0.50), 2), "a_trim overrides the v1 gaps scaling in A"
    # history-length safety (review 2026-09-23): a 24-month pull + backfill equals the full history;
    # without backfill a short series is REFUSED rather than read wrongly
    from state import A_TRIM_MIN_HISTORY, MissingOverlayInputs
    tail = ds[-504:]; sub = {d: px[d] for d in tail}
    for d in tail[-40:]:
        assert a_trim_state(tail, sub, as_of=d) == ser[d], f"{d}: 24-month pull + backfill disagrees with full history"
    short = ds[-(A_TRIM_MIN_HISTORY - 10):]
    try:
        a_trim_state(short, {d: px[d] for d in short}, backfill=False)
    except MissingOverlayInputs:
        pass
    else:
        raise AssertionError("a_trim_state accepted a series shorter than A_TRIM_MIN_HISTORY")
    print(f"OK: extension trim v2 -- TQQQ out at the first held vote, one-vote steps only on new "
          f"{EXTENSION_REENTRY_HIGH_N}-day highs ({nsteps} steps since 1999), never below raw, reset after a non-A gap > {A_SPELL_GAP_CARRY} sessions ({ncarry} short gaps carried, {nnew} new spells), "
          f"40/60 for A spells from 2026-09-23; 24-month pull + backfill == full history; short series refused")


check_extension_trim_v2()


def check_shadow_tracker():
    """Shadow tracks + pre-registered revert rule (fix 1 of the 2026-09-23 critique), and the
    guard that refuses the live path when a research import has re-pinned TARGET_WEIGHTS."""
    import os, tempfile
    import state
    import shadow_tracker as ST
    path = os.path.join(tempfile.mkdtemp(), 'shadow.csv')
    g0 = {100: 0.05, 150: 0.05, 200: 0.08}; g1 = {100: 0.11, 150: 0.05, 200: 0.08}
    a0 = dict(eff='A', in_a=True, spell_start='2026-10-01', base=(0.5, 0.5), raw=0, held=0)
    a1 = dict(a0, raw=1, held=1)
    px = {'SPMO': 100.0, 'TQQQ': 100.0, 'QLD': 100.0, 'XLU': 100.0, 'BOXX': 100.0}
    ST.update('2026-10-01', px, 600.0, 'A', False, 0.15, 'A', g0, 0.5, a0, path=path)
    px2 = dict(px, SPMO=101.0, TQQQ=103.0)
    o = ST.update('2026-10-02', px2, 606.0, 'A', False, 0.15, 'A', g0, 0.5, a0, path=path)
    assert all(abs(o[t][0] - 0.02) < 1e-12 and o[t][2] == 0 for t in ST.TRACKS), o   # 0.5*1% + 0.5*3%, inside the band
    o = ST.update('2026-10-05', px2, 606.0, 'A', False, 0.15, 'A', g1, 0.5, a1, path=path)
    rows = ST.load(path); last = {r['track']: r for r in rows if r['date'] == '2026-10-05'}
    w = lambda t: tuple(round(float(last[t][f'w_{l}']), 4) for l in ST.LEGS)
    assert w('v2') == w('fastcut') == (0.4167, 0.0, 0.0, 0.0, 0.5833), (w('v2'), w('fastcut'))
    assert w('sep19') == (0.3333, 0.3333, 0.0, 0.0, 0.3333), w('sep19')                    # v1: x2/3 at one vote
    assert all(o[t][2] == 1 for t in ST.TRACKS), "a vote is a key change for every track"
    n = len(rows)
    ST.update('2026-10-05', px2, 606.0, 'A', False, 0.15, 'A', g1, 0.5, a1, path=path)
    assert len(ST.load(path)) == n, "re-running the latest date must replace, not append"
    try:
        ST.update('2026-10-02', px2, 606.0, 'A', False, 0.15, 'A', g0, 0.5, a0, path=path)
    except ValueError:
        pass
    else:
        raise AssertionError("an older date must be refused")

    # the revert rule on hand-built rows: two completed vote spells, then out of A
    def mk(spec):
        out = []
        for i, (in_a, spell, raw, qqq, nav) in enumerate(spec):
            d = f'2027-01-{i + 1:02d}'
            for t in ST.TRACKS:
                out.append(dict(date=d, track=t, nav=nav[t], qqq=qqq, in_a='1' if in_a else '0',
                                spell_start=spell if in_a else '', raw=raw))
        return out
    flat = lambda v2, fc: {'v2': v2, 'fastcut': fc, 'sep19': fc}
    gap = lambda q, v2, fc: [(False, '', 0, q, flat(v2, fc))] * 4        # 4 sessions out of A: spell completed
    # v2 flat, fast-cut +12%, same (zero) drawdown -> REVERT
    rev = ([(True, 's1', 1, 100, flat(100, 100)), (True, 's1', 1, 101, flat(100, 106))] + gap(101, 100, 106)
           + [(True, 's2', 1, 102, flat(100, 110)), (True, 's2', 0, 103, flat(100, 112))] + gap(103, 100, 112))
    rc = ST.revert_check(mk(rev))
    assert rc['verdict'] == 'REVERT', rc
    # QQQ -13% inside the window, v2 DD -3% vs fast-cut -10% -> AFFIRM
    aff = ([(True, 's1', 1, 100, flat(100, 100)), (True, 's1', 2, 87, flat(97, 90))] + gap(90, 98, 93)
           + [(True, 's2', 1, 95, flat(99, 96)), (True, 's2', 0, 99, flat(101, 99))] + gap(99, 101, 99))
    rc = ST.revert_check(mk(aff))
    assert rc['verdict'] == 'AFFIRM', rc
    # v2 trails by 12 points but its drawdown is 5 points shallower -> INCONCLUSIVE, not REVERT
    inc = ([(True, 's1', 1, 100, flat(100, 100)), (True, 's1', 1, 97, flat(98, 94))] + gap(97, 99, 104)
           + [(True, 's2', 1, 102, flat(100, 108)), (True, 's2', 0, 103, flat(100, 112))] + gap(103, 100, 112))
    rc = ST.revert_check(mk(inc))
    assert rc['verdict'] == 'INCONCLUSIVE', rc
    assert ST.revert_check(mk(rev[:6]))['verdict'] == 'WAITING'
    # a 3-session dip out of A does not complete the spell
    short = rev[:2] + gap(101, 100, 106)[:3] + [(True, 's1', 0, 101, flat(100, 106))] + gap(101, 100, 106)
    assert ST.revert_check(mk(short))['verdict'] == 'WAITING'

    # the guard: a research import that re-pins E makes the live function refuse
    at = dict(eff='E', in_a=False, held=0, base=None, raw=0, spell_start=None)
    gE = {100: -0.1, 150: -0.1, 200: -0.05}
    saved = state.TARGET_WEIGHTS['E']
    state.TARGET_WEIGHTS['E'] = (0.0, 0.0, 0.0, 0.5, 0.5)
    try:
        state.live_target_weights('E', False, 0.3, 'E', gE, 0.5, at)
    except state.MissingOverlayInputs:
        pass
    else:
        raise AssertionError("live_target_weights ran with a modified TARGET_WEIGHTS")
    finally:
        state.TARGET_WEIGHTS['E'] = saved
    print("OK: shadow tracks -- v2 / fast-cut / 19 Sep engine, idempotent re-run, older date refused; "
          "revert rule REVERT / AFFIRM / WAITING on built paths, 3-session dip keeps the spell; "
          "live path refuses a re-pinned TARGET_WEIGHTS")


check_shadow_tracker()


def check_cash_sweep():
    """Idle-cash sweep (2026-09-30): small cash waits, dividend-sized cash fills
    the under-target legs, a zero-target leg never gets any, E/F cash goes
    to BOXX, and the deposit plan / 20% rule take precedence."""
    import os, tempfile, csv, cash_sweep as CS
    vals = dict(SPMO=257183.20, TQQQ=258563.37, QLD=0.0, XLU=0.0, BOXX=0.0)
    tv = sum(vals.values()) + 224.06
    o, why = CS.plan_sweep((0.5, 0.5, 0, 0, 0), vals, 224.06, tv, all_to_boxx=False)
    assert set(o) == {'SPMO'} and abs(o['SPMO'] - 224.06) < 0.01, (o, why)  # SPMO is the short leg
    assert sum(o.values()) <= 224.06
    o, _ = CS.plan_sweep((0.5, 0.5, 0, 0, 0), dict(SPMO=1000.0, TQQQ=1000.0), 150.0, 2150.0, all_to_boxx=False)
    assert o == {'SPMO': 75.0, 'TQQQ': 75.0}, o
    assert CS.plan_sweep((0.5, 0.5, 0, 0, 0), vals, 0.99, tv)[0] == {}, 'under the $1 order minimum waits'
    # trim held: TQQQ target 0 -> a TQQQ dividend is not reinvested into TQQQ
    o, _ = CS.plan_sweep((0.4167, 0, 0, 0, 0.5833), dict(SPMO=41000.0, TQQQ=500.0, BOXX=58000.0), 500.0, 100000.0, all_to_boxx=False)
    assert 'TQQQ' not in o and abs(sum(o.values()) - 500.0) < 0.02, o
    o, _ = CS.plan_sweep((0, 0, 0, 0, 1.0), dict(BOXX=99000.0), 1000.0, 100000.0)
    assert o == {'BOXX': 1000.0}, o
    assert CS.plan_sweep((0.5, 0.5, 0, 0, 0), vals, 224.06, tv, plan_active=True)[0] == {}
    assert CS.plan_sweep((0.5, 0.5, 0, 0, 0), dict(SPMO=40.0, TQQQ=40.0), 30.0 * 1000, 30080.0)[0] == {}
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 's.csv')
        CS.log_sweep('2026-09-30', 224.06, tv, {'SPMO': 224.06}, path=path)
        CS.log_sweep('2026-09-30', 224.06, tv, {'SPMO': 224.06}, path=path)
        assert len(list(csv.DictReader(open(path)))) == 1
    # owner 2026-12-17: the live sweep puts ALL idle cash into BOXX, down to the $1 minimum
    o, _ = CS.plan_sweep((0.458, 0, 0, 0, 0, 0, 0.542), dict(SPY=317000.0, BOXX=373700.0), 197.84, 690900.0)
    assert o == {'BOXX': 197.84}, o
    o, _ = CS.plan_sweep((0.458, 0, 0, 0, 0, 0, 0.542), dict(SPY=317000.0, BOXX=373700.0), 99.0, 690800.0)
    assert o == {'BOXX': 99.0}, o
    print("OK: cash sweep -- live: ALL idle cash >= $1 to BOXX (owner 2026-12-17); research paths: shortfall split, "
          "zero-target legs get nothing, E/F cash to BOXX, deposit plan and the 20% rule take precedence")


def check_deposit_plan():
    """Staged deposit (2026-09-24): reserve arithmetic, the tranche calendar,
    idempotent arrivals, the oversize refusal, and that with no plan every
    formula is the normal one."""
    import copy, deposit_plan as DP
    from state import needs_rebalance
    base = dict(name='t', planned_total=400000, tranches=4, every_sessions=5,
                status='awaiting_deposit', arrived=[], start_date=None, released=[])
    days = [f'2026-10-{d:02d}' for d in (1, 2, 5, 6, 7, 8, 9, 12, 13, 14, 15, 16, 19, 20, 21, 22, 23, 26)]
    # no plan / completed plan -> reserve 0, weights are the plain ones
    assert DP.reserve(None, days, days[0]) == 0.0
    vals = dict(SPMO=100.0, TQQQ=100.0, QLD=0.0, XLU=0.0, BOXX=0.0)
    assert DP.held_weights(vals, 0.0, 200.0, 0.0) == (0.5, 0.5, 0.0, 0.0, 0.0)
    # "stage from today": the first arrival starts the clock and is tranche 1
    p = copy.deepcopy(base)
    assert DP.next_release(p, days, days[0]) == (1, None)
    DP.record_arrival(p, days[0], 100007)
    DP.record_arrival(p, days[0], 100007)          # same-date re-run replaces, not adds
    assert DP.arrived_total(p) == 100007 and p['start_date'] == days[0] and p['status'] == 'deploying'
    assert DP.reserve(p, days[:1], days[0]) == 7.0          # $100k out, the $7 waits for tranche 2
    assert DP.next_release(p, days[:1], days[0]) == (2, 5)
    # $200k lands on session 2: it waits; session 5 releases one $100k
    DP.record_arrival(p, days[2], 200000)
    assert DP.reserve(p, days[:3], days[2]) == 200007
    assert DP.reserve(p, days[:6], days[5]) == 100007
    # the last $100k is late (session 12, after tranche 3's date): released at once
    assert DP.reserve(p, days[:11], days[10]) == 7.0
    DP.record_arrival(p, days[12], 99993)
    assert DP.reserve(p, days[:13], days[12]) == 100000
    assert DP.reserve(p, days[:16], days[15]) == 0.0
    DP.mark_complete_if_done(p, days[:16], days[15])
    assert p['status'] == 'complete' and DP.reserve(p, days, days[-1]) == 0.0
    # all tranche dates passed but money still missing -> stays open, reserve 0
    r = copy.deepcopy(base)
    DP.record_arrival(r, days[0], 100000)
    DP.mark_complete_if_done(r, days[:17], days[16])
    assert r['status'] == 'deploying' and DP.reserve(r, days[:17], days[16]) == 0.0
    try:
        DP.record_arrival(r, '2026-09-30', 1000)
    except ValueError:
        pass
    else:
        raise AssertionError("an arrival dated before the clock must be refused")
    # oversize money is not this plan's
    q = copy.deepcopy(base)
    try:
        DP.record_arrival(q, days[0], 450000)
    except ValueError:
        pass
    else:
        raise AssertionError("arrival above 1.10 x planned must be refused")
    # reserve in BOXX is invisible to the strategy: a $218k account at target plus
    # $300k parked reads as zero drift; releasing $100k reads as a cash-heavy drift
    tv, res = 218000 + 400000, 300000
    tgt = (0.5, 0.5, 0.0, 0.0, 0.0)
    vals = dict(SPMO=159000.0, TQQQ=159000.0, QLD=0.0, XLU=0.0, BOXX=300000.0)
    h = DP.held_weights(vals, 0.0, tv, res)
    assert abs(sum(h) - 1) < 1e-12 and h == (0.5, 0.5, 0.0, 0.0, 0.0)
    assert not needs_rebalance(tgt, h, False)[0]
    h2 = DP.held_weights(vals, 0.0, tv, 200000)
    do, drift, _ = needs_rebalance(tgt, h2, False)
    assert do and abs(drift - 2 * 100000 / 418000) < 1e-9
    dt = DP.dollar_targets(tgt, tv, 200000)
    assert abs(sum(dt.values()) - tv) < 1e-6 and dt['BOXX'] == 200000 and dt['SPMO'] == 209000
    # the committed plan file parses and is in a legal state
    live = DP.load()
    if live is not None:
        assert live['status'] in ('awaiting_deposit', 'deploying', 'complete')
        assert live['tranches'] >= 1 and live['every_sessions'] == 5 and live['planned_total'] > 0
    print("OK: deposit plan -- first arrival starts the clock, $100k tranches on sessions 0/5/10/15 capped by "
          "what has arrived, early money waits, late money goes at once, oversize refused, reserve invisible to the band")


check_deposit_plan()
check_cash_sweep()


def check_vixm_overlay():
    """VIXM sleeve in the cash leg (2026-10-08): the latch, the stress filter,
    the fade exit, the 75% split, the strict live entry point, the 6-leg
    validator, and the 6-leg paths in needs_rebalance / deposit_plan /
    cash_sweep."""
    import state as S
    import deposit_plan as DP, cash_sweep as CS
    assert S.VIXM_OVERLAY_ENABLED and S.VIXM_MIN_VOL == S.VOL_TARGET_PA
    # --- latch / stress / fade on a synthetic path
    days = [f"d{i:02d}" for i in range(14)]
    vix = dict(zip(days, [19, 16, 17, 17, 22, 26, 30, 22, 21, 21, 31, 17, 17, 17]))
    v3 = dict(zip(days, [20, 19, 19, 19, 21, 25, 26, 25, 25, 25, 28, 20, 20, 20]))
    vol = dict(zip(days, [.25, .15, .15, .22, .25, .30, .35, .33, .19, .21, .40, .25, .15, .25]))
    s = S.vixm_series(days, vix, v3, vol)
    st = [(s[d]['on'], s[d]['allowed']) for d in days]
    assert st[0] == (False, False), "VIX 19 >= 18: the latch must not start"
    assert st[1] == (True, False) and st[2] == (True, False), "on, but QQQ vol < 20%: no VIXM"
    assert st[3] == (True, True), "on + stress: VIXM"
    assert st[4] == (False, False), "VIX 22 > VIX3M 21: inversion turns the latch off (and VIXM with it)"
    assert not any(s[d]['on'] for d in ('d05', 'd06', 'd07', 'd08', 'd09', 'd10')), \
        "no re-entry while VIX >= 18, even once the curve is back in contango (d07-d09)"
    assert s['d11']['on'] and s['d11']['allowed'], "VIX 17 < 18 and not inverted: on again, stress -> VIXM"
    assert s['d12']['on'] and not s['d12']['allowed'], "stress gone: no VIXM"
    assert s['d13']['allowed'], "stress back: VIXM again"
    # fade: highest VIX since entry 30, then 22 (-26.7%) -> blocked until stress dips and returns
    days = [f"f{i}" for i in range(6)]
    vix = dict(zip(days, [17, 24, 30, 22, 21, 23]))
    v3 = dict(zip(days, [20, 26, 31, 26, 26, 26]))
    vol = dict(zip(days, [.22, .25, .30, .28, .19, .24]))
    s = S.vixm_series(days, vix, v3, vol)
    assert [s[d]['allowed'] for d in days] == [True, True, True, False, False, True], \
        [s[d]['allowed'] for d in days]
    assert s['f3']['faded'], "a 25% fade from the high must block VIXM"
    # --- the split
    assert S.VIXM_CASH_SHARE == 0.35 and S.VIXM_INSTRUMENT == 'VIXY', "owner 2026-11-11: VIXY at 35% of the cash leg"
    assert all(abs(x - y) < 1e-12 for x, y in zip(S.apply_vixm((0.25, 0, 0, 0, 0.75), dict(allowed=True, available=True)), (0.25, 0, 0, 0, 0.2625, 0.4875)))
    assert S.apply_vixm((0.25, 0, 0, 0, 0.75), dict(allowed=False, available=True))[4] == 0.0
    assert S.apply_vixm((0.5, 0.5, 0, 0, 0.0), dict(allowed=True, available=True))[4] == 0.0, "no cash, no VIXM"
    assert S.apply_vixm((0, 0, 0, 0, 1.0), S.vixm_unavailable('test'))[4] == 0.0
    # --- strict live entry point: vixm required, maths otherwise unchanged
    good = {100: 0.0, 150: 0.0, 200: 0.0}
    for bad in (None, {}, dict(allowed=True)):
        try:
            S.live_target_weights_with_vixm('E', False, 0.30, 'E', good, 0.5, _at('E'), bad)
        except S.MissingOverlayInputs:
            pass
        else:
            raise AssertionError(f"live_target_weights_with_vixm accepted vixm={bad!r}")
    on = dict(allowed=True, available=True)
    w6 = S.live_target_weights_with_vixm('E', False, 0.30, 'E', good, 0.5, _at('E'), on)
    assert all(abs(x - y) < 1e-12 for x, y in zip(w6, (0, 0, 0, 0, 0.35, 0.65))), w6
    w5 = S.live_target_weights('A', False, 0.30, 'A', good, 0.5, _at('A'))
    w6 = S.live_target_weights_with_vixm('A', False, 0.30, 'A', good, 0.5, _at('A'), on)
    assert w6[:4] == w5[:4] and abs(w6[4] + w6[5] - w5[4]) < 1e-12 and abs(w6[4] - S.VIXM_CASH_SHARE * w5[4]) < 1e-12
    S.validate_weights_live('A', *w6)
    # --- 2026-10-22 (owner): VIXM off in ungated D2 only; D1, D3 and a gated D day keep it
    assert S.VIXM_OFF_D_ZONES == ('D2',), "owner: VIXM off in D2 only"
    d1, d2, d3 = ({100: 0.01, 150: 0.03, 200: 0.05}, {100: -0.01, 150: 0.02, 200: 0.05},
                  {100: -0.04, 150: -0.01, 200: 0.05})
    for gp, want_on in ((d1, True), (d2, False), (d3, True)):
        w5 = S.live_target_weights('D', False, 0.30, 'D', gp, 0.5, _at('D'), zone=S.d_zone(gp))
        w6 = S.live_target_weights_with_vixm('D', False, 0.30, 'D', gp, 0.5, _at('D'), on, zone=S.d_zone(gp))
        assert w6[:4] == w5[:4] and abs(w6[4] + w6[5] - w5[4]) < 1e-12
        assert (w6[4] > 0) == want_on, (S.d_zone(gp), w6)
        S.validate_weights_live('D', *w6)
    gated = dict(d2); gated[200] = 0.01
    w6 = S.live_target_weights_with_vixm('D', False, 0.30, 'D', gated, 0.5, _at('D'), on)
    assert all(abs(x - y) < 1e-12 for x, y in zip(w6, (0, 0, 0, 0, 0.35, 0.65))), "a gated D2 day is all cash, and the sleeve stays on"
    assert not S.vixm_blocked('A', 'A', d2, 0.5) and S.vixm_blocked('D', 'D', d2, 0.5)
    # full C only (owner 2026-12-24): macro C with effective C is off; fast C (macro F) and C lifted to A by the fast read keep it
    assert S.VIXM_OFF_FULL_C and S.vixm_blocked('C', 'C', d2, 0.5) and not S.vixm_blocked('F', 'C', d2, 0.5)
    assert S.effective_state('F', 'C') == 'C' and S.effective_state('C', 'A') == 'A' and not S.vixm_blocked('C', 'A', d2, 0.5)
    try:
        S.validate_weights_live('E', 0, 0, 0, 0, 0.9, 0.1)
    except S.WeightSanityError:
        pass
    else:
        raise AssertionError("validate_weights_live accepted the sleeve above its share of the cash leg")
    try:
        S.vixm_state(['2026-01-02'], {'2026-01-02': 1.0}, {}, {}, as_of='2026-01-02')
    except S.MissingOverlayInputs:
        pass
    else:
        raise AssertionError("vixm_state accepted a missing VIX reading")
    # --- 6-leg plumbing: rebalance on a VIXM exit (zero-target leg), held weights, dollar targets, sweep
    do, _, why = S.needs_rebalance((0, 0, 0, 0, 0.0, 1.0), (0, 0, 0, 0, 0.002, 0.998), False)
    assert do and 'vixm' in why, why
    vals = dict(SPMO=0.0, TQQQ=0.0, QLD=0.0, XLU=0.0, VIXM=75000.0, BOXX=25000.0)
    assert DP.held_weights(vals, 0.0, 100000.0, 0.0, with_vixm=True) == (0, 0, 0, 0, 0.75, 0.25)
    dt = DP.dollar_targets((0, 0, 0, 0, 0.75, 0.25), 100000.0, 0.0)
    assert dt['VIXM'] == 75000.0 and dt['BOXX'] == 25000.0
    o, _ = CS.plan_sweep((0, 0, 0, 0, 0.75, 0.25), dict(VIXM=74000.0, BOXX=25000.0), 1000.0, 100000.0, all_to_boxx=False)
    assert set(o) == {'VIXM'} and abs(o['VIXM'] - 1000.0) < 0.01, o
    print("OK: VIXM sleeve -- latch on VIX<18 / off on VIX>VIX3M, only with QQQ vol >= 20%, 25% fade blocks "
          "until stress resets, VIXY at 35% of cash (VIXM 75% until 2026-11-10), off in ungated D2 (2026-10-22), strict live entry point, 6-leg validator/rebalance/deposit/sweep paths")


check_vixm_overlay()


def check_vixm_cap():
    """VIXY session cap with buy-back (owner 2026-12-24): sold on session 15, back on any one quick signal, count restarts, a signal that
    goes off clears it, None switches it off, no VIXY price today = no reading, and it can only ever remove the sleeve."""
    import state as S
    assert S.VIXM_CAP_SESSIONS == 15 and S.VIXM_REBUY == dict(vix_up=0.03, vixy_down=0.03, qqq_down=0.01), "owner 2026-12-24"
    n = 40
    ds = [f'd{i:02d}' for i in range(n)]
    base = lambda vix, off=(): {d: dict(on=True, stress=True, allowed=i not in off, faded=False, vix=vix[i]) for i, d in enumerate(ds)}
    px = lambda v: dict(zip(ds, v))
    flat = [16.0] * n
    on = lambda o: [i for i, d in enumerate(ds) if o[d]['allowed']]
    a = S.vixm_cap(base(flat), px([20.0] * n), px([600.0] * n))
    assert on(a) == list(range(15)) and a['d04']['cap_n'] == 4 and a['d20']['capped'] == 'd15', 'sold on session 15, stays out while nothing moves'
    step = lambda x, y, k=18: [x] * k + [y] * (n - k)
    for lab, args in (('VIX +3%', (base(step(16.0, 16.49)), px([20.0] * n), px([600.0] * n))),
                      ('VIXY -3%', (base(flat), px(step(20.0, 19.39)), px([600.0] * n))),
                      ('QQQ -1%', (base(flat), px([20.0] * n), px(step(600.0, 593.9))))):
        o = S.vixm_cap(*args)
        assert on(o)[:18] == list(range(15)) + [18, 19, 20] and o['d18']['cap_n'] == 0 and not o['d33']['allowed'], (lab, on(o))
    small = S.vixm_cap(base(step(16.0, 16.4)), px(step(20.0, 19.5)), px(step(600.0, 595.0)))
    assert on(small) == list(range(15)), 'moves below the three lines must not buy back'
    r = S.vixm_cap(base(flat, off=(17,)), px([20.0] * n), px([600.0] * n))
    assert r['d18']['allowed'] and r['d18']['cap_n'] == 0, 'the signal going off clears the cap'
    old = S.VIXM_CAP_SESSIONS
    try:
        S.VIXM_CAP_SESSIONS = None
        assert on(S.vixm_cap(base(flat), {}, {})) == list(range(n)), 'None = no cap'
    finally:
        S.VIXM_CAP_SESSIONS = old
    try:
        S.vixm_state(['x'], {'x': 1.0}, {'x': 16.0}, {'x': 18.0}, as_of='x', vixy={})
    except S.MissingOverlayInputs as e:
        assert 'VIXY price' in str(e), e
    else:
        raise AssertionError('vixm_state accepted a missing VIXY price')
    print('OK: VIXY session cap -- sold on session 15, any one quick signal buys back, resets with the signal, off switch, no price = no reading')


check_vixm_cap()


def check_live_run_orders():
    """live_run.plan_orders (2026-10-08): sells before buys; a 0% leg is whole
    shares at a limit plus the fractional stub at market; limits never more
    than 0.3% through the last; dollar targets sum to the account."""
    import live_run as L
    q = {s: dict(last=100.0, bid=99.9, ask=100.1) for s in L.LEGS6}
    q['VIXM'] = dict(last=12.0, bid=11.0, ask=13.0)          # wide quote: the 0.3% cap must bind
    qty = dict(SPMO=500.25, TQQQ=500.0)
    vals = {s: qty.get(s, 0.0) * q[s]['last'] for s in L.LEGS6}
    tv = sum(vals.values())
    o = L.plan_orders((0, 0, 0, 0, 0.75, 0.25), vals, qty, q, tv)
    sides = [x['side'] for x in o]
    assert sides == sorted(sides, key=lambda s: s != 'sell'), "sells must come first"
    spmo = [x for x in o if x['symbol'] == 'SPMO']
    assert spmo[0]['kind'] == 'limit' and spmo[0]['quantity'] == 500 and spmo[1]['kind'] == 'market_qty' \
        and abs(spmo[1]['quantity'] - 0.25) < 1e-9, spmo
    v = [x for x in o if x['symbol'] == 'VIXM' and x['kind'] == 'limit'][0]
    assert v['limit'] <= 12.0 * 1.003 + 1e-9, v
    bought = sum(x['dollars'] for x in o if x['side'] == 'buy')
    assert abs(bought - tv) < 1.0, (bought, tv)
    assert L.plan_orders((0.5, 0.5, 0, 0, 0, 0), {'SPMO': 50.0, 'TQQQ': 50.0}, {}, q, 100.0) == [], \
        "no order below $1"
    # cent rounding must not push a limit off the touch: 152.33*100 is 15233.000000000002 in floats
    for bid in (152.33, 118.29, 0.57, 1.1, 88.37):
        assert L.cents_up(bid) == bid and L.cents_down(bid) == bid, bid
    q2 = {s: dict(last=152.34, bid=152.33, ask=152.35) for s in L.LEGS6}
    q2['BOXX'] = dict(last=118.49, bid=118.48, ask=118.50)
    o2 = L.plan_orders((0.4, 0, 0, 0, 0, 0.6), {'SPMO': 100 * 152.34}, {'SPMO': 100.0}, q2, 100 * 152.34)
    s2 = [x for x in o2 if x['symbol'] == 'SPMO' and x['kind'] == 'limit'][0]
    b2 = [x for x in o2 if x['symbol'] == 'BOXX' and x['kind'] == 'limit'][0]
    assert s2['limit'] == 152.33 and b2['limit'] == 118.50, (s2, b2)
    print("OK: live_run orders -- sells first, 0% legs = whole-share limit + fractional market stub, "
          "limits at the touch to the cent, capped 0.3% through the last, buys sum to the account")


check_live_run_orders()


def check_margin_funding():
    """Margin-funded drawdown deposits (owner 2026-10-13, margin_funding.py):
    cap = min(4% account, 25% collateral), draws stack to the cap, recovery or
    252-session repay, the repay hold leaves cash unswept and untraded, and the
    loan closes only once the raised cash has left the account."""
    import margin_funding as MF
    live_flag = MF.DRAWS_ENABLED
    MF.DRAWS_ENABLED = True          # exercise the draw path; the live switch is tested at the end
    led = {'collateral_value': 139_000.0}
    assert abs(MF.cap(led, 200_000) - 20_000) < 1e-6 and abs(MF.cap(led, 1_000_000) - 34_750) < 1e-6
    led, a, _ = MF.request_draw(led, '2026-10-13', 'tier-5', 10_000, 200_000, '2026-10-06', 1.11, 1.05)
    assert a == 10_000 and led['status'] == 'open' and led['peak_value'] == 1.11
    led, a2, _ = MF.request_draw(led, '2026-10-13', 'tier-5', 10_000, 200_000, '2026-10-06', 1.11, 1.05)
    assert a2 == 10_000 and MF.principal(led) == 10_000, "idempotent per date+kind"
    led, a3, _ = MF.request_draw(led, '2026-10-20', 'tier-10', 15_000, 200_000, '2026-10-06', 1.11, 0.99)
    assert a3 == 10_000 and MF.principal(led) == 20_000, "stack only to the cap"
    led, a4, msg = MF.request_draw(led, '2026-10-21', 'turn', 10_000, 200_000, '2026-10-06', 1.11, 0.99)
    assert a4 == 0 and 'cap full' in msg
    _, _, m0 = MF.request_draw({}, '2026-10-13', 'turn', 5_000, 200_000, '2026-10-06', 1.11, 1.12)
    assert 'at its high' in m0, "no loan that would repay at once"
    sess = ['2026-10-%02d' % d for d in range(13, 31)]
    assert MF.repay_check(led, [('x', 0, 1.05)], sess, '2026-10-30')[0] is None
    assert MF.repay_check(led, [('x', 0, 1.11)], sess, '2026-10-30')[0] == 'recovery'
    long = ['2026-10-13'] + ['d%03d' % i for i in range(260)]
    assert MF.repay_check(dict(led, first_draw='2026-10-13'), [('x', 0, 1.0)], [d for d in long],
                          'zzz')[0] == 'deadline'
    assert MF.net_value(led, 200_000, '2026-10-13') == 180_000, 'net = gross - principal on day 0'
    owed = MF.owed(led, '2027-10-13')
    assert 20_000 < owed < 20_000 * 1.0526, owed
    led = MF.mark_repay_due(led, '2026-10-30', 'recovery')
    hold = MF.repay_hold(led)
    assert hold >= MF.owed(led, '2026-10-30') and hold % 10 == 0
    led2, closed = MF.settle_if_sent(json_copy(led), '2026-10-31', 50.0)
    assert not closed, "never close before the cash was raised"
    led['repay']['raised'] = '2026-10-30'
    led3, closed = MF.settle_if_sent(json_copy(led), '2026-10-31', hold)
    assert not closed, "cash still in the account"
    led4, closed = MF.settle_if_sent(json_copy(led), '2026-11-02', 10.0)
    assert closed and led4['status'] == 'closed' and MF.principal(led4) == 0 and led4['history']
    # whole-share basket (owner: "calculate based on full share so can be bought after hours")
    bk, cost = MF.whole_share_basket(10_290, {'SPY': 0.25, 'TQQQ': 0.75, 'BOXX': 0.0},
                                     {'SPY': 148.0099, 'TQQQ': 78.8099, 'BOXX': 118.57})
    assert set(bk) == {'SPY', 'TQQQ'} and all(isinstance(b['shares'], int) for b in bk.values())
    assert cost <= 10_290 and cost > 10_290 - 160, cost
    assert bk['TQQQ']['limit'] == 79.04 and bk['SPY']['limit'] == 148.45, bk
    lb, a5, _ = MF.request_draw({'collateral_value': 139_000.0}, '2026-10-13', 'tier-5', 10_290, 500_000,
                                '2026-10-06', 1.11, 1.05, weights={'SPY': 0.25, 'TQQQ': 0.75},
                                prices={'SPY': 148.0099, 'TQQQ': 78.8099})
    assert a5 == float(int(a5)) and a5 >= cost and lb['draws'][-1]['basket'], "whole-dollar draw = basket cost"
    _, a6, _ = MF.request_draw({'collateral_value': 139_000.0}, '2026-10-13', 'tier-5', 50_000, 500_000,
                               '2026-10-06', 1.11, 1.05, weights={'SPY': 0.25, 'TQQQ': 0.75},
                               prices={'SPY': 148.0099, 'TQQQ': 78.8099})
    assert a6 <= 34_750, "basket respects the cap (25% of the collateral)"
    import live_run as L
    q = {s: dict(last=100.0, bid=100.0, ask=100.0) for s in L.LEGS6}
    vals = {'SPMO': 250_000.0, 'TQQQ': 750_000.0}
    o = L.plan_orders((0.25, 0.75, 0, 0, 0, 0), vals, {'SPMO': 2500.0, 'TQQQ': 7500.0}, q, 1_000_000 - 20_000)
    freed = sum(x['dollars'] for x in o if x['side'] == 'sell') - sum(x['dollars'] for x in o if x['side'] == 'buy')
    assert abs(freed - 20_000) < 1.0, freed
    # netting (owner 2026-10-16): no BOXX while a loan is drawn; the BOXX leg pays it down
    n0 = {'collateral_value': 139_180.0}
    n0, _, _ = MF.request_draw(n0, '2026-10-13', 'tier-5', 10_300, 524_000, '2026-10-06', 1.108, 1.05)
    n0, _, _ = MF.request_draw(n0, '2026-10-15', 'tier-10', 9_400, 496_000, '2026-10-06', 1.108, 0.99)
    tv = 473_000.0
    n, p, push, _, _ = MF.net_step(json_copy(n0), '2026-10-19', 0.0, 70.0, tv)
    assert p == dict(T=0.0, hold=0.0, gap=0.0) and push is None, "no BOXX, nothing to net"
    n, p, push, _, _ = MF.net_step(json_copy(n0), '2026-10-19', 500.0, 70.0, tv)
    assert p['hold'] == 0 and push is None and 'net_pending' not in n, "a sub-1% move is left alone"
    b = 0.02 * tv
    n, p, push, _, _ = MF.net_step(json_copy(n0), '2026-10-19', b, 70.0, tv)
    assert push is None and p['hold'] == 9_460 and p['T'] == 9_460, ("session 1: cash kept back, no push", p)
    n, p, push, _, _ = MF.net_step(n, '2026-10-20', b, 9_530.0, tv)
    assert push.startswith('MARGIN REPAY: transfer $9,460') and n['net_pending']['raised'] == '2026-10-20', push
    w = (0.0, 0.49, 0.49, 0.0, 0.0, 0.02)
    nd = MF.net_dollar_targets(w, L.LEGS6, tv - p['hold'], tv, p)
    assert abs(nd['BOXX']) < 0.01 and abs(nd['TQQQ'] - 0.49 * tv) < 0.01, ("no BOXX bought, risky dollars kept", nd)
    n, p, _, line, _ = MF.net_step(n, '2026-10-20', b, 9_530.0, tv)
    assert p['hold'] == 9_460 and 'waiting' in line, "same day: not settled"
    n, p, _, line, _ = MF.net_step(n, '2026-10-21', b, 70.0, tv - 9_460)
    assert MF.netted(n) == 9_460 and MF.outstanding(n) == 10_240 and 'seen' in line, line
    assert MF.owed(n, '2026-10-21') < MF.owed(n0, '2026-10-21') - 9_460 + 1, "interest stops on the netted part"
    n, p, push, _, _ = MF.net_step(n, '2026-10-22', 0.0, 70.0, tv - 9_460)
    assert push is None and p['T'] == 9_460, "re-borrow waits for the second session"
    n, p, push, _, _ = MF.net_step(n, '2026-10-23', 0.0, 70.0, tv - 9_460)
    assert 'borrow $9,460' in push and p['gap'] == 9_460, ("re-borrow restores the netted amount, cap or not", push)
    nd = MF.net_dollar_targets((0.0, 0.5, 0.5, 0.0, 0.0, 0.0), L.LEGS6, tv - 9_460, tv, p)
    assert abs(sum(nd.values()) - (tv - 9_460)) < 0.01 and nd['BOXX'] < 0.01, "risky legs scaled to cash on hand"
    n, p, _, line, _ = MF.net_step(n, '2026-10-26', 0.0, 9_530.0, tv)
    assert MF.netted(n) == 0 and MF.outstanding(n) == 19_700 and 'arrived' in line, line
    n, p, push, _, _ = MF.net_step(json_copy(n0), '2026-10-19', 0.4 * tv, 70.0, tv)
    assert p['T'] == 19_700, "a BOXX leg over the loan nets all of it; only the rest is bought"
    nd = MF.net_dollar_targets((0.0, 0.3, 0.3, 0.0, 0.0, 0.4), L.LEGS6, tv - 19_700, tv, p)
    assert abs(nd['BOXX'] - (0.4 * tv - 19_700)) < 0.01
    full = json_copy(n0)
    full.update(netted=19_700.0, net_events=[dict(date='2026-10-15', amount=19_700.0)])
    full['draws'] = [dict(date='2026-10-15', kind='x', amount=19_700.0)]
    full = MF.mark_repay_due(full, '2026-10-15', 'recovery')
    assert full['status'] == 'closed' and full['history'][-1]['repay']['note'] == 'fully netted'
    # draws off (owner 2026-10-16, 6826 bonus hold): no draw, no re-borrow; netting repays still work
    MF.DRAWS_ENABLED = False
    _, a7, m7 = MF.request_draw(json_copy(n0), '2026-10-19', 'tier-20', 20_000, tv, '2026-10-06', 1.108, 0.88)
    assert a7 == 0 and 'draws are off' in m7
    off = json_copy(n0)
    off.update(netted=9_460.0, net_events=[dict(date='2026-10-21', amount=9_460.0)])
    off, p, push, _, _ = MF.net_step(off, '2026-10-22', 0.0, 70.0, tv)
    off, p, push, _, _ = MF.net_step(off, '2026-10-23', 0.0, 70.0, tv)
    assert push is None and p['gap'] == 0 and MF.netted(off) == 9_460, "no re-borrow while draws are off"
    off, p, push, _, _ = MF.net_step(json_copy(n0), '2026-10-22', 0.4 * tv, 70.0, tv)
    assert p['T'] == 19_700, "a BOXX leg still nets (repays) the loan"
    MF.DRAWS_ENABLED = live_flag
    print("OK: margin funding -- cap min(10% acct, 25% collateral), draws stack to the cap and are idempotent, "
          "draws are whole-share baskets in whole dollars, no loan at the NAV high, recovery / 252-session repay, the hold is freed as cash and the loan "
          "closes only after the raised cash leaves; netting: the BOXX leg pays the loan down (cash kept back from "
          "session 1, MARGIN REPAY on session 2), the netted amount re-borrowed in full on the way out of BOXX, risky "
          "dollars unchanged, sub-1% moves ignored")


def json_copy(x):
    import json
    return json.loads(json.dumps(x))


check_margin_funding()


def check_deep_e_hold():
    """Deep-E hold through F (owner 2026-11-21, live from the 2026-11-23 session): enters only on effective E with
    the 200-day gap <= -5%; once on, stays on in any state while the gap stays <= -5%; off when the gap recovers.
    Before DEEP_E_HOLD_FROM_SESSION the one-day rule (sell at F) still applies, so replays of old runs are unchanged."""
    import state as S
    assert S.DEEP_E_HOLD_THROUGH_F and S.DEEP_E_HOLD_FROM_SESSION == '2026-11-23'
    assert (S.DEEP_E_ENTRY_GAP200, S.DEEP_E_EXIT_GAP200, S.DEEP_E_BAND_FROM_SESSION) == (-0.06, -0.04, '2026-11-23')
    assert S.deep_e_lines('2026-11-20') == (-0.05, -0.05) and S.deep_e_lines('2026-11-23') == (-0.06, -0.04)
    ds = ['2026-11-20', '2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27', '2026-11-30', '2026-12-01']
    st = ['E', 'F', 'F', 'F', 'F', 'E', 'E', 'E']
    fast = {d: 'F' for d in ds}
    gp = [-0.10, -0.08, -0.04, -0.035, -0.07, -0.055, -0.065, -0.045]
    gaps = {d: {200: g} for d, g in zip(ds, gp)}
    on = S.deep_e_series(ds, st, fast, gaps)
    # held into F; still held at exactly -4%; off above -4%; no re-entry in F; no entry in E at -5.5%; entry at -6.5%;
    # held at -4.5% (inside the band)
    assert [on[d] for d in ds] == [True, True, True, False, False, False, True, True], on
    # before the hold session: E -> F sells (old rule)
    ds0 = ['2026-11-19', '2026-11-20']; on0 = S.deep_e_series(ds0, ['E', 'F'], {d: 'F' for d in ds0},
                                                             {d: {200: -0.08} for d in ds0})
    assert on0 == {'2026-11-19': True, '2026-11-20': False}, on0
    # the latch overrides the one-day rule inside the weight function
    off = dict(allowed=False, available=True)
    w = S.live_target_weights7('F', False, 0.40, 'F', {100: -0.1, 150: -0.1, 200: -0.08}, 0.1, _at('F'), off,
                               session='2026-11-24', deep_e=True)
    assert abs(w[5] - 0.5) < 1e-9, w
    w = S.live_target_weights7('F', False, 0.40, 'F', {100: -0.1, 150: -0.1, 200: -0.08}, 0.1, _at('F'), off,
                               session='2026-11-24')
    assert w[5] == 0.0, w
    print("OK  deep-E hold through F + band: enters on E at -6% (from 2026-11-23; -5% before), held in any state while the 200d gap <= -4%, off above it")


def check_deep_e():
    """Deep-E QQQ leg (owner 2026-11-10, live from the 2026-11-11 session): on an effective-E day
    with QQQ >= 5% under its 200-day, 50% of the cash leg (BOXX + VIXM) is QQQ, after VIXM takes
    its share; off otherwise; off before DEEP_E_FROM_SESSION; 7-leg plumbing in live_run."""
    import state as S, live_run as L, deposit_plan as DP, cash_sweep as CS
    assert S.DEEP_E_ENABLED and S.DEEP_E_GAP200 == -0.05 and S.DEEP_E_CASH_SHARE == 0.50
    assert S.DEEP_E_FROM_SESSION == '2026-11-11'
    deep = {100: -0.09, 150: -0.08, 200: -0.06}
    shallow = {100: -0.05, 150: -0.04, 200: -0.04}
    assert S.deep_e_active('E', 'F', deep, '2026-11-11') and S.deep_e_active('E', 'E', {200: -0.05}, '2026-11-12')
    assert not S.deep_e_active('E', 'F', shallow, '2026-11-11'), "needs the gap at or below -5%"
    assert not S.deep_e_active('E', 'F', deep, '2026-11-10'), "not before the go-live session"
    assert not S.deep_e_active('F', 'F', deep, '2026-11-11') and not S.deep_e_active('D', 'D', deep, '2026-11-11')
    assert not S.deep_e_active('E', 'F', {200: None}, '2026-11-11')
    off = dict(allowed=False, available=True); on = dict(allowed=True, available=True)
    w = S.live_target_weights7('E', False, 0.40, 'F', deep, 0.5, _at('E'), off, session='2026-11-11')
    assert w == (0, 0, 0, 0, 0.0, 0.5, 0.5), w
    S.validate_weights_live7('E', *w)
    w = S.live_target_weights7('E', False, 0.40, 'F', deep, 0.5, _at('E'), on, session='2026-11-11')
    assert all(abs(x - y) < 1e-12 for x, y in zip(w, (0, 0, 0, 0, 0.35, 0.5, 0.15))), "sleeve first, QQQ takes up to 50% of what is left"
    S.validate_weights_live7('E', *w)
    w = S.live_target_weights7('E', False, 0.40, 'F', shallow, 0.5, _at('E'), off, session='2026-11-11')
    assert w == (0, 0, 0, 0, 0.0, 0.0, 1.0)
    try:
        S.live_target_weights7('E', False, 0.40, 'F', deep, 0.5, _at('E'), off)
    except S.MissingOverlayInputs:
        pass
    else:
        raise AssertionError("live_target_weights7 accepted a missing session")
    try:
        S.validate_weights_live7('E', 0, 0, 0, 0, 0, 0.8, 0.2)
    except S.WeightSanityError:
        pass
    else:
        raise AssertionError("validate_weights_live7 accepted QQQ above 75% of the cash leg (deep-E 50% + VIX-panic 25%)")
    assert L.LEGS7 == ('SPY', 'TQQQ', 'QLD', 'XLU', 'VIXY', 'QQQ', 'BOXX') and S.CORE_INSTRUMENT == 'SPY'  # core SPY from 2026-11-20 (owner)
    assert L.LEGS8 == ('SPY', 'TQQQ', 'QLD', 'XLU', 'VIXY', 'QQQ', 'SQQQ', 'BOXX')   # SQQQ leg from 2026-12-18
    assert L.LEGS == L.LEGS_NOW == ('SPY', 'TQQQ', 'QLD', 'VIXY', 'QQQ', 'SQQQ', 'BOXX') and 'XLU' not in L.SYMS   # XLU retired 2026-12-18
    assert 'SPMO' in L.SYMS, 'legacy SPMO closes column kept for the shadow tracks'
    assert 'VIXM' in L.SYMS, "keep the VIXM closes column (sleeve until 2026-11-10)"
    assert L.to7([0.1, 0.2, 0.3, 0.0, 0.25, 0.15]) == [0.1, 0.2, 0.3, 0.0, 0.25, 0.0, 0.15], "old 6-leg run files"
    t = DP.dollar_targets((0, 0, 0, 0, 0, 0.5, 0.5), 1000.0, 0.0)
    assert t['QQQ'] == 500.0 and t['BOXX'] == 500.0 and t['VIXY'] == 0.0
    h = DP.held_weights(dict(QQQ=500.0, BOXX=400.0), 100.0, 1000.0, 0.0, with_vixm=True, with_qqq=True)
    assert h == (0.0, 0.0, 0.0, 0.0, 0.0, 0.5, 0.5)
    q = {s: dict(last=100.0, bid=99.9, ask=100.1) for s in L.LEGS7}
    orders = L.plan_orders((0, 0, 0, 0, 0, 0.5, 0.5), dict(BOXX=1000.0), dict(BOXX=10.0), q, 1000.0)
    assert [o['symbol'] for o in orders if o['side'] == 'sell'] == ['BOXX'] and \
        any(o['symbol'] == 'QQQ' and o['side'] == 'buy' for o in orders)
    sw, _ = CS.plan_sweep((0, 0, 0, 0, 0, 0.5, 0.5), dict(QQQ=4000.0, BOXX=4800.0), 200.0, 9000.0, all_to_boxx=False)
    assert set(sw) == {'QQQ'} and abs(sum(sw.values()) - 200.0) < 0.02, sw
    do, _, why = S.needs_rebalance((0, 0, 0, 0, 0, 0.0, 1.0), (0, 0, 0, 0, 0, 0.02, 0.98), False)
    assert do and 'qqq' in why, "a leftover QQQ stub after deep-E ends is sold"
    print("OK: deep-E QQQ -- effective E and 200d gap <= -5% puts 50% of the cash leg in QQQ after VIXM, off "
          "otherwise and before 2026-11-11; 7-leg targets/held/orders/sweep/stub-sale; old 6-leg run files padded")


check_deep_e()
check_deep_e_hold()


def check_vix_panic():
    """VIX-panic QQQ leg (owner 2026-11-10, live from 2026-11-11): latch on at a VIX close >= 30, off
    below 25; 25% of the cash leg in QQQ after VIXM and deep-E; in any state; off before go-live."""
    import state as S
    assert S.VIX_PANIC_ENABLED and (S.VIX_PANIC_ON, S.VIX_PANIC_OFF, S.VIX_PANIC_CASH_SHARE) == (30.0, 25.0, 0.25)
    ds = ['d1', 'd2', 'd3', 'd4', 'd5', 'd6']
    ser = S.vix_panic_series(ds, dict(d1=24, d2=31, d3=27, d4=25, d5=24.9, d6=29.9))
    assert [ser[d] for d in ds] == [False, True, True, True, False, False], ser
    p_on = dict(allowed=False, available=True, panic=True)
    shallow = {100: -0.05, 150: -0.04, 200: -0.04}; deep = {100: -0.09, 150: -0.08, 200: -0.06}
    w = S.live_target_weights7('E', False, 0.40, 'F', shallow, 0.5, _at('E'), p_on, session='2026-11-11')
    assert w == (0, 0, 0, 0, 0.0, 0.25, 0.75), w
    w = S.live_target_weights7('E', False, 0.40, 'F', deep, 0.5, _at('E'), p_on, session='2026-11-11')
    assert w == (0, 0, 0, 0, 0.0, 0.75, 0.25), "deep-E 50% + panic 25% share the QQQ slot"
    S.validate_weights_live7('E', *w)
    both = dict(allowed=True, available=True, panic=True)
    w = S.live_target_weights7('E', False, 0.40, 'F', deep, 0.5, _at('E'), both, session='2026-11-11')
    assert all(abs(x - y) < 1e-12 for x, y in zip(w, (0, 0, 0, 0, 0.35, 0.65, 0.0))), "sleeve, then deep-E 50%, panic gets the 15% left"
    w = S.live_target_weights7('E', False, 0.40, 'F', shallow, 0.5, _at('E'), p_on, session='2026-11-10')
    assert w[5] == 0.0, "not before go-live"
    assert S.vix_panic_active(S.vixm_unavailable('x'), '2026-11-12') is False
    print("OK: VIX-panic QQQ -- latch in at VIX >= 30, out below 25; 25% of the cash leg in QQQ after VIXM and "
          "deep-E (shared QQQ slot, 75% cap), any state, off before 2026-11-11 and when VIX data is unavailable")


check_vix_panic()


def check_gross_cap():
    """2.0x gross exposure cap (owner 2026-11-11): after the vol target, a target above 2.0x
    (SPMO 1x, TQQQ 3x, QLD 2x, XLU 1x) is scaled to 2.0x, the rest to cash; the engine's
    cfg['gross_cap'] matches state.apply_gross_cap; research calls without it are uncapped."""
    import state as S
    import monte_carlo as MC
    import numpy as np
    assert S.GROSS_CAP_ENABLED and S.GROSS_CAP == 2.0 and S.GROSS_EXPOSURE == (1.0, 3.0, 2.0, 1.0)
    for w5, want in (((0.4, 0.6, 0, 0, 0), 2.0), ((0, 1.0, 0, 0, 0), 2.0), ((0, 0.5, 0.5, 0, 0), 2.0),
                     ((0.5, 0, 0.5, 0, 0), 1.5), ((0.5, 0, 0, 0, 0.5), 0.5), ((0, 0, 0, 0, 1.0), 0.0)):
        c = S.apply_gross_cap(w5)
        gross = sum(x * m for x, m in zip(c[:4], S.GROSS_EXPOSURE))
        assert abs(gross - want) < 1e-12 and abs(sum(c) - 1.0) < 1e-12 and min(c) >= -1e-12, (w5, c)
        if want < 2.0: assert c == w5, "below the cap nothing changes"
    good = {100: 0.0, 150: 0.0, 200: 0.0}
    w = S.live_target_weights('A', False, 0.10, 'A', good, 0.5, _at('A', base=(0.40, 0.60)))
    assert all(abs(x - y) < 1e-12 for x, y in zip(w, (0.4 / 1.1 * 1.0, 0.6 / 1.1, 0, 0, 1 - 1.0 / 1.1))), w
    unc = S.target_weights_with_voltarget('A', False, 0.10, fast_state='A', gaps=good, a_trim=_at('A', base=(0.40, 0.60)))
    assert unc == (0.4, 0.6, 0.0, 0.0, 0.0), "research path (no gross_cap) stays uncapped"
    w = S.live_target_weights('A', False, 0.30, 'A', good, 0.5, _at('A', base=(0.40, 0.60)))
    assert sum(x * m for x, m in zip(w[:4], S.GROSS_EXPOSURE)) <= 2.0 + 1e-12   # vol target already below the cap
    # engine == state on random 5-leg targets
    rng = np.random.default_rng(1)
    for _ in range(200):
        a = rng.dirichlet(np.ones(5))
        a[3] = 0.0; a /= a.sum()
        w = a[None, None, :].copy(); gc = 2.0
        gross = (w[..., :4] * np.array(S.GROSS_EXPOSURE)).sum(-1)
        w[..., :4] *= np.where(gross > gc, gc / np.maximum(gross, 1e-12), 1.0)[..., None]; w[..., 4] = 1 - w[..., :4].sum(-1)
        assert np.allclose(w[0, 0], S.apply_gross_cap(tuple(a))), (a, w)
    print("OK: gross cap 2.0x -- live rows above 2.0x scaled to 2.0x (A 40/60, D2, D3), rest to cash; below the cap "
          "unchanged; research path uncapped; engine formula == state.apply_gross_cap")


check_gross_cap()


def check_risk_brake():
    """Pre-committed rules (owner 2026-11-19): risk brake halves every non-BOXX leg at a -40% NAV drawdown and
    releases once the rebuilt full-size path is within 20% of the peak; a pause file stops all trading."""
    import live_run as L
    assert L.RISK_BRAKE_ENABLED and (L.RISK_BRAKE_ON, L.RISK_BRAKE_OFF, L.RISK_BRAKE_SHARE) == (-0.40, -0.20, 0.5)
    w = (0.10, 0.30, 0.0, 0.0, 0.05, 0.10, 0.45)
    s = L.brake_scale(w, 0.5)
    assert abs(sum(s) - 1) < 1e-12 and all(abs(a - b / 2) < 1e-12 for a, b in zip(s[:-1], w[:-1])) and abs(s[-1] - 0.725) < 1e-12
    off = (-0.39, '2026-01-01', 1.0, '2026-06-01', 0.61)
    st, f = L.brake_step(None, off, [], {})
    assert not st['on'] and f is None
    on = (-0.41, '2026-01-01', 1.0, '2026-06-01', 0.59)
    st, f = L.brake_step(None, on, [], {})
    assert st['on'] and f == 'on' and st['full'] == 0.59 and st['peak'] == 1.0
    # live +6% on a day BOXX +0.02% at half size -> full-size ~ +11.98%: 0.59 * 1.1198 = 0.6607 (-33.9%), still on
    boxx = {'2026-06-01': 100.0, '2026-06-02': 100.02}
    st2, f2 = L.brake_step(st, on, [('2026-06-02', 0.06, 0.6254)], boxx)
    assert st2['on'] and f2 is None and abs(st2['full'] - 0.59 * (1 + (0.06 - 0.5 * 0.0002) / 0.5)) < 1e-12
    boxx['2026-06-03'] = 100.04
    st3, f3 = L.brake_step(dict(st2), on, [('2026-06-02', 0.06, 0.6254), ('2026-06-03', 0.10, 0.688)], boxx)
    assert st3['on'] and f3 is None and abs(st3['full'] - 0.7927) < 1e-3   # full-size +19.98% -> -20.7%, still on
    st4, f4 = L.brake_step(dict(st2), on, [('2026-06-02', 0.06, 0.6254), ('2026-06-03', 0.12, 0.70)], boxx)
    assert not st4['on'] and f4 == 'off'          # full-size +23.98% -> 0.819, -18.1%: released
    assert L.PAUSE_PATH.endswith('trading_paused.json')
    print("OK: risk brake halves non-BOXX legs at a -40% drawdown and releases on the rebuilt full-size path above -20%; pause file guard wired")


check_risk_brake()


def check_preflight_and_fit_buys():
    """Operations fixes (owner 2026-11-30): preflight stops the 15:50 run after an early close before it writes
    anything; fit-buys resizes printed buys to the cash the sells actually left."""
    import datetime as _dt
    from zoneinfo import ZoneInfo
    import live_run as L
    tz = ZoneInfo('America/New_York')
    assert L.cmd_preflight(_dt.datetime(2026, 11, 27, 15, 51, tzinfo=tz)) == 3
    assert L.cmd_preflight(_dt.datetime(2026, 11, 27, 12, 51, tzinfo=tz)) == 0
    assert L.cmd_preflight(_dt.datetime(2026, 11, 28, 15, 51, tzinfo=tz)) == 3
    assert L.cmd_preflight(_dt.datetime(2026, 12, 1, 15, 51, tzinfo=tz)) == 0
    orders = [dict(symbol='QQQ', side='sell', kind='limit', quantity=499, limit=661.43),
              dict(symbol='BOXX', side='buy', kind='limit', quantity=2770, limit=119.29),
              dict(symbol='BOXX', side='buy', kind='market_dollars', dollars=44.27)]
    b, same = L.fit_buys(orders, 400000.0)
    assert same and b[0]['quantity'] == 2770
    b, same = L.fit_buys(orders, 329961.37)          # 2026-11-30: the QQQ sale filled $0.98 under its limit
    tot = sum(o['quantity'] * o['limit'] if o['kind'] == 'limit' else o['dollars'] for o in b)
    assert not same and tot <= 329961.37 and 329961.37 - tot < 2.0 and b[0]['quantity'] == 2765, b
    assert L.final_sweep(197.849, 690000.0) == (197.84, 'leftover cash to BOXX')
    assert L.final_sweep(0.99, 690000.0)[0] == 0.0, 'under the $1 minimum'
    assert L.final_sweep(150000.0, 690000.0)[0] == 0.0, 'over 20% left means an unfilled order: never swept blind'
    # 15:54 reprice (owner 2026-12-17): limits to the fresh touch, capped 0.3% from the 15:50 last; quantities unchanged
    q50 = dict(QQQ=dict(last=664.30, bid=664.29, ask=664.32), SPY=dict(last=716.70, bid=716.68, ask=716.70))
    od = [dict(symbol='QQQ', side='sell', kind='limit', quantity=532, limit=664.29, dollars=0),
          dict(symbol='QQQ', side='sell', kind='market_qty', quantity=0.818474, note='stub'),
          dict(symbol='SPY', side='buy', kind='limit', quantity=440, limit=716.70, dollars=0),
          dict(symbol='SPY', side='buy', kind='market_dollars', dollars=600.80)]
    new, ch = L.reprice_orders(od, q50, dict(QQQ=dict(last=665.2, bid=665.18, ask=665.25), SPY=dict(last=717.3, bid=717.27, ask=717.28)))
    assert [o.get('limit') for o in new] == [665.18, None, 717.28, None] and new[2]['quantity'] == 440 and len(ch) == 2, new
    new, _ = L.reprice_orders(od, q50, dict(SPY=dict(last=725.0, bid=724.9, ask=725.0)))   # ran away: held at the cap
    assert new[2]['limit'] == 718.85 and new[0]['limit'] == 664.29, new                      # 716.70 x 1.003; no QQQ quote: kept
    new, _ = L.reprice_orders(od, q50, dict(QQQ=dict(last=650.0, bid=649.9, ask=650.1)))    # sell into a drop: never below the cap
    assert new[0]['limit'] == 662.31, new                                                     # 664.30 x 0.997, cents up
    print('preflight and fit-buys and final sweep and reprice OK')


check_preflight_and_fit_buys()


def check_rsp_half():
    """Half risk in D while RSP is weaker than SPY (owner 2026-12-31; rsp_rule.py, state.rsp_half)."""
    import state as S, live_run as L, rsp_rule as RR
    assert S.RSP_HALF_ENABLED and S.RSP_HALF_SCALE == 0.5 and S.RSP_HALF_FROM_SESSION == '2026-12-31' and 'RSP' in L.QUOTE_BASE
    w = S.rsp_half((.26, .1, .16, 0, .168, 0, 0, .312))
    assert abs(sum(w) - 1) < 1e-9 and [round(x, 3) for x in w] == [.13, .05, .08, 0, .168, 0, 0, .572]
    S.validate_weights_live8('D', *w)
    ds = ['%04d' % i for i in range(300)]
    up, dn = {d: 100 + i for i, d in enumerate(ds)}, {d: 500 - i for i, d in enumerate(ds)}
    assert RR.weaker(ds[-1], {}, ds[-5:], dict(SPY=up, RSP=dn)) == (True, 'SPY A / RSP F')
    assert not RR.weaker(ds[-1], {}, ds[-5:], dict(SPY=dn, RSP=up))[0] and not RR.weaker(ds[-1], {}, ds[-5:], dict(SPY=up, RSP=up))[0]
    hole = {d: v for d, v in up.items() if d != ds[-3]}
    try:
        RR.weaker(ds[-1], {}, ds[-5:], dict(SPY=up, RSP=hole)); raise AssertionError('a hole must raise')
    except ValueError:
        pass
    print('OK: RSP half-risk rule in D -- weights, states and the missing-data guard')


check_rsp_half()


def check_core_rotation():
    """Core SPY/VTI rotation for wash sales (owner 2026-12-16, live from the 2026-12-17 session; core_rotation.py):
    the core opens in the first candidate with no loss sale inside 30 days, stays in a held ticker, never holds both;
    the 7-leg plumbing (targets, held, orders, sweep) follows the run's core ticker."""
    import state as S, live_run as L, deposit_plan as DP, cash_sweep as CS, core_rotation as CR
    assert S.CORE_PRIMARY == ('SPY', 'VTI') and S.CORE_CANDIDATES[0] == S.CORE_INSTRUMENT
    assert S.CORE_CANDIDATES == ('SPY', 'VTI', 'IWB', 'SCHX', 'VV', 'VONE', 'ITOT', 'SCHB')
    assert L.quote_list('2027-01-15', {'SPY': 1}) == list(L.QUOTE_BASE) and 'IWB' not in L.QUOTE_BASE
    assert L.quote_list('2027-01-15', {'VTI': 1})[-1] in S.CORE_BACKUPS
    assert S.CORE_ROTATION_FROM_SESSION == '2026-12-17' and S.WASH_WINDOW_DAYS == 30
    CR._test()
    assert 'VTI' in L.SYMS and 'VTI' in CS.FIELDS
    legs = ('VTI',) + tuple(L.LEGS7[1:])
    t = DP.dollar_targets((0.5, 0, 0, 0, 0, 0, 0.5), 1000.0, 0.0, legs=legs)
    assert t['VTI'] == 500.0 and 'SPY' not in t
    assert DP.dollar_targets((0.5, 0, 0, 0, 0, 0, 0.5), 1000.0, 0.0)['SPY'] == 500.0, 'default core is SPY'
    h = DP.held_weights(dict(VTI=300.0, BOXX=700.0), 0.0, 1000.0, 0.0, with_vixm=True, with_qqq=True, core='VTI')
    assert h[0] == 0.3 and h[-1] == 0.7
    q = {s: dict(last=100.0, bid=99.9, ask=100.1) for s in legs}
    o = L.plan_orders((0.5, 0, 0, 0, 0, 0, 0.5), dict(BOXX=1000.0), dict(BOXX=10.0), q, 1000.0, legs=legs)
    assert {x['symbol'] for x in o if x['side'] == 'buy'} == {'VTI'} and not any(x['symbol'] == 'SPY' for x in o)
    sw, _ = CS.plan_sweep((0.5, 0, 0, 0, 0, 0, 0.5), dict(VTI=400.0, BOXX=500.0), 100.0, 1000.0, legs=legs, all_to_boxx=False)
    assert set(sw) == {'VTI'} and abs(sum(sw.values()) - 100.0) < 0.02, sw
    print("OK: core rotation -- SPY, or VTI when SPY had a loss sale inside 30 days; held ticker kept; both held is a "
          "guard; targets/held/orders/sweep follow the run's core ticker; live from 2026-12-17")


check_core_rotation()


def check_sqqq_gate():
    """SQQQ on breadth-gated D days (owner 2026-12-18, "Live 25%"): 25% of the account from the cash leg on a macro-D,
    effective-D day with breadth pct < 0.20, from the 2026-12-18 session; never outside D; 8-leg plumbing."""
    import state as S, live_run as L, deposit_plan as DP
    assert S.SQQQ_GATE_SHARE == 0.25 and S.SQQQ_FROM_SESSION == '2026-12-18' and S.D_GATE_BREADTH_PCT == 0.20
    assert S.sqqq_gate_active('D', 'D', 0.10, '2026-12-18')
    assert not S.sqqq_gate_active('D', 'D', 0.25, '2026-12-18'), 'breadth not weak'
    assert not S.sqqq_gate_active('D', 'D', 0.10, '2026-12-17'), 'before go-live'
    assert not S.sqqq_gate_active('D', 'A', 0.10, '2026-12-18'), 'fast overlay lifted D: no SQQQ'
    assert not S.sqqq_gate_active('E', 'E', 0.05, '2026-12-18') and not S.sqqq_gate_active('F', 'F', 0.05, '2026-12-18')
    assert not S.sqqq_gate_active('D', 'D', None, '2026-12-18')
    w = S.to_live8((0, 0, 0, 0, 0, 0, 1.0), True)
    assert w == (0, 0, 0, 0, 0, 0, 0.25, 0.75), w
    S.validate_weights_live8('D', *w)
    assert [round(x, 9) for x in S.to_live8((0, 0, 0, 0, 0.3, 0, 0.7), True)[6:]] == [0.25, 0.45], 'VIXY sleeve is not a long equity leg'
    assert S.to_live8((0, 0, 0, 0, 0, 0.25, 0.75), True)[6:] == (0.0, 0.75), 'either-or: a QQQ leg on means no SQQQ'
    assert S.to_live8((0.1, 0, 0, 0, 0, 0, 0.9), True)[6:] == (0.0, 0.9), 'either-or: core on means no SQQQ'
    assert S.to_live8((0.5, 0, 0.5, 0, 0, 0, 0), False) == (0.5, 0, 0.5, 0, 0, 0, 0.0, 0)
    for bad in (('E', (0, 0, 0, 0, 0, 0, 0.25, 0.75)), ('D', (0, 0, 0, 0, 0, 0, 0.40, 0.60)), ('D', (0, 0, 0, 0, 0, 0.1, 0.25, 0.65))):
        try:
            S.validate_weights_live8(bad[0], *bad[1])
        except S.WeightSanityError:
            pass
        else:
            raise AssertionError(f'validate_weights_live8 accepted {bad}')
    assert L.to8([0.1, 0.2, 0.3, 0.0, 0.25, 0.15]) == [0.1, 0.2, 0.3, 0.0, 0.25, 0.0, 0.0, 0.15], 'old 6-leg run files'
    assert L.to8([0.4, 0, 0, 0, 0, 0.1, 0.5]) == [0.4, 0, 0, 0, 0, 0.1, 0.0, 0.5], '7-leg run files'
    t = DP.dollar_targets((0, 0, 0, 0, 0, 0, 0.25, 0.75), 1000.0, 0.0, legs=L.LEGS8)
    assert t['SQQQ'] == 250.0 and t['BOXX'] == 750.0
    q = {s: dict(last=100.0, bid=99.9, ask=100.1) for s in L.LEGS8}
    o = L.plan_orders((0, 0, 0, 0, 0, 0, 0.25, 0.75), dict(BOXX=1000.0), dict(BOXX=10.0), q, 1000.0, legs=L.LEGS8)
    assert {x['symbol'] for x in o if x['side'] == 'sell'} == {'BOXX'} and {x['symbol'] for x in o if x['side'] == 'buy'} == {'SQQQ'}
    do, _, why = S.needs_rebalance((0, 0, 0, 0, 0, 0, 0, 1.0), (0, 0, 0, 0, 0, 0, 0.02, 0.98), False)
    assert do and 'sqqq' in why, 'a leftover SQQQ stub is sold'
    assert S.drop_xlu((0.4, 0.1, 0, 0, 0, 0, 0, 0.5)) == (0.4, 0.1, 0, 0, 0, 0, 0.5)
    try:
        S.drop_xlu((0.4, 0, 0, 0.1, 0, 0, 0, 0.5))
    except S.WeightSanityError:
        pass
    else:
        raise AssertionError('drop_xlu accepted a non-zero XLU weight')
    print("OK: SQQQ gate -- 25% of the account from cash on breadth-gated D days (macro D, effective D, pct < 0.20) from "
          "2026-12-18; never in E/F or when the fast overlay lifts D; 8-leg targets/orders/stub-sale; old run files padded")


check_sqqq_gate()


def check_split_guard():
    """Operations review 2026-12-18: record refuses a held leg's +/-40% close-to-close move (reverse split / bad print)
    before writing anything."""
    import os, json, shutil, tempfile, live_run as L
    root = tempfile.mkdtemp()
    try:
        shutil.copytree(os.path.join(L.ROOT, 'data'), os.path.join(root, 'data'))
        old = (L.CLOSES_CSV, L.RUNS_DIR)
        L.CLOSES_CSV = os.path.join(root, 'data', 'live_closes.csv'); L.RUNS_DIR = os.path.join(root, 'data', 'runs')
        try:
            c = L.load_closes(); prev = max(c['QQQ']); run = L._load_run(prev)
            legs = run.get('legs') or L.LEGS7; held = [s for w, s in zip(run['target'], legs) if w > 0][0]
            day = '2099-01-02'; closes = {s: c[s][prev] for s in c if prev in c[s]}; closes[held] = c[held][prev] * 4
            before = open(L.CLOSES_CSV).read()
            assert L.cmd_record(dict(date=day, closes=closes, fills=[], session_lag=0, total_value=1.0)) == 2
            assert open(L.CLOSES_CSV).read() == before, 'nothing written'
        finally:
            L.CLOSES_CSV, L.RUNS_DIR = old
    finally:
        shutil.rmtree(root)
    print("OK: split guard -- a held leg's x4 close-to-close move stops record before anything is written")


check_split_guard()


def check_signal_price_guard():
    """Signal price guard (owner 2026-12-22): an unadjusted QQQ / QQEW split or a bad print stops the signal run before
    it trades or saves the prices, whichever side of the split the prior close is on; a real -12% day does not."""
    import copy, io, json, os, contextlib, live_run as L
    f = lambda x: {f'2026-01-{i + 1:02d}': v for i, v in enumerate(x)}
    assert L.price_jumps(dict(QQQ=f([100, 88, 98, 112]))) == [] and L.price_jumps(dict(QQQ=f([100, float('nan')])))
    assert len(L.price_jumps(dict(QQQ=f([100, 50, 51]), QQEW=f([100, 100, 200])))) == 2
    base = json.load(open(os.path.join(L.ROOT, 'data', 'runs', 'in', '2026-12-21.json')))
    before = open(L.CLOSES_CSV).read()
    for sym in ('QQQ', 'QQEW'):
        for adj_close in (True, False):
            d = copy.deepcopy(base)
            for k in ('last', 'bid', 'ask') + (('close',) if adj_close else ()):
                d['quotes'][sym][k] *= 0.5
            b = io.StringIO()
            with contextlib.redirect_stdout(b):
                code = L.cmd_signal(d, write=False)
            assert code == 2 and 'SIGNAL PRICE CHECK: ' + sym in b.getvalue() and 'SELL' not in b.getvalue(), (sym, adj_close)
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        assert L.cmd_signal(copy.deepcopy(base), write=False) == 0, b.getvalue()[-400:]
    assert open(L.CLOSES_CSV).read() == before
    print("OK: signal price guard -- an unadjusted QQQ or QQEW split stops the trade run (exit 2, no orders)")


check_signal_price_guard()


def check_vix_data_guard():
    """Missing VIX data (owner 2026-12-23 "the default rule should be no trade"): a late official close is filled from that
    day's own saved run reading and changes nothing; with neither, or no VIX history at all, the run stops with no orders."""
    import copy, io, json, os, tempfile, contextlib, live_run as L
    base = json.load(open(os.path.join(L.ROOT, 'data', 'runs', 'in', '2026-12-23.json')))
    saved = json.load(open(os.path.join(L.ROOT, 'data', 'runs', '2026-12-22.json')))['vixm']
    days = sorted(d for d, v in L.load_closes()['QQQ'].items() if v and d < '2026-12-23')
    old, runs = L.VC.load_vix_inputs, L.RUNS_DIR

    def fake(drop=()):
        def f(today, now, vix3m_now=None):
            v = {d: 20.0 for d in days[-400:]}
            w = {d: 22.0 for d in v}
            v['2026-12-18'], v['2026-12-21'], v['2026-12-22'] = 17.0, 17.0, float(saved['vix'])
            w['2026-12-22'] = float(saved['vix3m'])
            v = {d: x for d, x in v.items() if d not in drop}
            w = {d: x for d, x in w.items() if d not in drop}
            v[today], w[today] = float(now), 19.3
            return v, w, 'test'
        return f

    def go():
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            code = L.cmd_signal(copy.deepcopy(base), write=False)
        return code, b.getvalue()

    def boom(*a, **k):
        raise RuntimeError('no VIX history: test')
    line = lambda t: next(x for x in t.splitlines() if x.startswith('target:'))
    try:
        L.VC.load_vix_inputs = fake()
        c0, t0 = go()
        L.VC.load_vix_inputs = fake(('2026-12-22',))
        c1, t1 = go()
        assert c0 == c1 == 0 and line(t0) == line(t1) and 'VIXY 0.0%' not in line(t0), (c0, c1, t1[-600:])
        assert 'not published yet' in t1 and 'not published yet' not in t0
        with tempfile.TemporaryDirectory() as td:
            L.RUNS_DIR = td
            bad = [go()]
        L.RUNS_DIR = runs
        L.VC.load_vix_inputs = boom
        bad.append(go())
        L.VC.load_vix_inputs, base['vix'] = fake(), None
        bad.append(go())
        for c, t in bad:
            assert c == 2 and 'VIX DATA MISSING' in t and 'SELL' not in t and 'BUY ' not in t, (c, t[-600:])
    finally:
        L.VC.load_vix_inputs, L.RUNS_DIR = old, runs
    print("OK: VIX data guard -- a late close uses that day's run reading; no data at all = no trade (exit 2, no orders)")


check_vix_data_guard()


def check_frec_offset():
    """Frec tax-loss offset arithmetic and status lines (owner 2026-12-23; weekly report only)."""
    import frec_offset
    print('OK:', frec_offset._test())


check_frec_offset()
