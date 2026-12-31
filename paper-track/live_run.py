"""live_run.py -- every computation a live Routine run needs, in code (2026-10-08).

The Routine prompts used to carry ~40k characters each of recipe that the model
re-derived at 15:5x. This script IS that recipe: it calls the same state.py /
tracker functions the prompts named, so it trades exactly what they traded,
and prints the decision, the orders and the report lines. The model only
fetches a handful of quotes, runs this, places the printed orders, and runs
the record step. RUNBOOK.md is the procedure; STRATEGY.md the design.

    python3 paper-track/live_run.py signal  data/runs/in/<date>.json   # 15:5x
    python3 paper-track/live_run.py record  data/runs/in/<date>-record.json   # after the close
    python3 paper-track/live_run.py check   data/runs/in/<date>-check.json   # same as signal, writes nothing
    python3 paper-track/live_run.py status  [<date>]                   # did today's run finish?
    python3 paper-track/live_run.py draw-orders                        # whole-share buys for the latest margin draw
    python3 paper-track/live_run.py preflight                          # before writing the input: exit 3 if the market is closed now
    python3 paper-track/live_run.py fit-buys <buying_power> [<date>]   # resize today's printed buys to the cash the sells left
    python3 paper-track/live_run.py final-sweep <buying_power> [<date>]  # LAST step of a trade: leftover cash -> BOXX (owner 2026-12-17)
    python3 paper-track/live_run.py reprice data/runs/in/<date>-reprice.json  # 15:54: limits to the fresh touch (owner 2026-12-17)

Exit codes: 0 ok, 2 GUARD tripped (do not trade), 3 market closed (stop).

signal input (all numbers straight from the MCP tools; see RUNBOOK.md):
  {"date": "YYYY-MM-DD",                      # today, US/Eastern
   "time": "15:51",                           # ET wall clock of the snapshot
   "quotes": {SYM: {"last": x, "bid": x, "ask": x,
                    "close": x, "close_date": "YYYY-MM-DD",   # official prior close
                    "last_trade_date": "YYYY-MM-DD"}}         # for QQQ QQEW SPY VTI TQQQ QLD BOXX VIXY SQQQ (XLU retired 2026-12-18)
   "vix": x,                                  # get_index_quotes VIX value
   "positions": {SYM: qty},                   # get_equity_positions quantity (0s may be omitted)
   "idle_cash": x, "total_value": x}          # get_portfolio cash / total_value
record input:
  {"date": ..., "closes": {SYM: last_trade_price after 16:00, for the 8 symbols (VIXY, not VIXM, from 2026-11-11)},
   "fills": [{"symbol":, "side": "buy"|"sell", "quantity":, "price":}], "session_lag": 0,
   "total_value": x}
"""
import csv
import datetime
import json
import math
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import state as S                 # noqa: E402
import breadth_tracker as BT      # noqa: E402
import core_rotation as CR
import rsp_rule as RR        # noqa: E402
import cash_sweep as CS           # noqa: E402
import deposit_plan as DP         # noqa: E402
import drawdown_tracker as DT     # noqa: E402
import fill_quality as FQ         # noqa: E402
import funding_policy as FP       # noqa: E402
import margin_funding as MF       # noqa: E402
import shadow_tracker as ST       # noqa: E402
import vol_curve as VC            # noqa: E402

ROOT = os.path.dirname(HERE)
CLOSES_CSV = os.path.join(ROOT, 'data', 'live_closes.csv')
RUNS_DIR = os.path.join(ROOT, 'data', 'runs')
LEGS6 = ('SPMO', 'TQQQ', 'QLD', 'XLU', 'VIXM', 'BOXX')     # == state.LIVE_LEGS order (run files to 2026-11-10)
LEGS7 = (S.CORE_INSTRUMENT, 'TQQQ', 'QLD', 'XLU', S.VIXM_INSTRUMENT, 'QQQ', 'BOXX')   # == state.LIVE_LEGS7 order; core ticker = state.CORE_INSTRUMENT (SPY from 2026-11-20, SPMO before), sleeve = state.VIXM_INSTRUMENT (VIXY from 2026-11-11)
# NYSE early closes (13:00 ET): the trade run fires at 12:50 on these days (RUNBOOK 4); the regular 15:50 run
# exits 3. Source: NYSE Group 2026-2028 holiday and early-closings calendar. Add each new year's dates here.
EARLY_CLOSES = {'2026-11-27': '13:00', '2026-12-24': '13:00', '2027-11-26': '13:00',
                '2028-07-03': '13:00', '2028-11-24': '13:00'}   # 2028 added 2026-12-18 (NYSE Group 2026-2028 calendar)

# Pre-committed rules (owner, 2026-11-19; research_notes/stop_rules_2026_11):
#  1. RISK BRAKE: strategy NAV drawdown <= -40% -> every non-BOXX leg at half size; back to full once the
#     FULL-SIZE strategy is within 20% of the peak again. While on, the full-size path is rebuilt from the live
#     NAV returns: r_full = (r_live - (1 - share) * r_boxx) / share.
#  2. PAUSE: a file data/trading_paused.json stops all trading (guard, exit 2) until the owner deletes it. Written
#     by this script when the same guard trips on 3 runs in a row, and by the monthly check (RUNBOOK 3) when live
#     trails the model by 3 pp or more cumulative.
RISK_BRAKE_ENABLED = True
RISK_BRAKE_ON, RISK_BRAKE_OFF, RISK_BRAKE_SHARE = -0.40, -0.20, 0.5
RISK_BRAKE_PATH = os.path.join(ROOT, 'data', 'risk_brake.json')
PAUSE_PATH = os.path.join(ROOT, 'data', 'trading_paused.json')


def brake_scale(w, share):
    """Every non-BOXX leg x share, the rest to BOXX (LEGS order, BOXX last)."""
    w = [x * share for x in w[:-1]]
    return tuple(w) + (1.0 - sum(w),)


def brake_step(st, dd_live, nav_rows, boxx, share=RISK_BRAKE_SHARE):
    """Advance the brake state from the NAV log. st: dict(on, since, peak, full, last) or None.
    dd_live: (drawdown, peak_date, peak_value, last_date, last_value) from drawdown_tracker.current_drawdown().
    nav_rows: [(date, daily_return, index)] ; boxx: {date: close}. Returns (new_state, changed: 'on'|'off'|None)."""
    st = dict(st or dict(on=False))
    if not st['on']:
        if dd_live[0] <= RISK_BRAKE_ON:
            return dict(on=True, since=dd_live[3], peak=dd_live[2], full=dd_live[4], last=dd_live[3]), 'on'
        return st, None
    bd = sorted(boxx)
    for d, r, _ in nav_rows:
        if d <= st['last']:
            continue
        prev = [x for x in bd if x < d]
        rb = (boxx[d] / boxx[prev[-1]] - 1) if d in boxx and prev else 0.0
        st['full'] *= 1 + (r - (1 - share) * rb) / share
        st['last'] = d
    if st['full'] / st['peak'] - 1 > RISK_BRAKE_OFF:
        return dict(on=False, released=st['last']), 'off'
    return st, None
LEGS8 = LEGS7[:6] + ('SQQQ',) + LEGS7[6:]                 # == state.LIVE_LEGS8: SQQQ on breadth-gated D days (2026-12-18)
LEGS_NOW = tuple(l for l in LEGS8 if l != 'XLU')          # == state.LIVE_LEGS_NOW: XLU retired 2026-12-18 (owner)
LEGS = LEGS_NOW                                            # the live legs
LEGS5 = ('SPMO', 'TQQQ', 'QLD', 'XLU', 'BOXX')             # shadow tracks / old NAV
SYMS = ('QQQ', 'QQEW') + tuple(l for l in LEGS if l not in ('QQQ', 'QQEW'))
SYMS = SYMS + tuple(l for l in ('VIXM', 'SPMO') if l not in SYMS)   # legacy columns: VIXM (sleeve until 2026-11-10), SPMO (core until 2026-11-19; shadow tracks)
SYMS = SYMS + tuple(l for l in S.CORE_CANDIDATES if l not in SYMS)  # core rotation (2026-12-17): VTI alongside SPY; ranked backups (2026-12-18) quoted only when active
QUOTE_BASE = ('QQQ', 'QQEW') + tuple(l for l in LEGS if l not in ('QQQ', 'QQEW')) + ('VTI', 'RSP')   # RSP: rsp_rule.py
RSP_NOW = {}     # SPY and RSP quotes of the run in progress, for rsp_rule (set by cmd_signal)
# Funding-policy triggers (drawdown tiers, D/E/F -> A/B/C turn) and their margin draws:
# OFF from 2026-10-19 (owner: "remove the funding trigger"). The drawdown log still
# records the tiers (drawdown_tracker); nothing is pushed and nothing is borrowed.
FUNDING_TRIGGERS = False
LIMIT_BAND = 0.003            # never more than 0.3% through the touch
YAHOO_DAILY = "https://query2.finance.yahoo.com/v8/finance/chart/{sym}?range=1y&interval=1d"


class Guard(RuntimeError):
    """A safety guard tripped: report, do not trade (exit code 2)."""


# ------------------------------------------------------------------ closes cache
def load_closes(path=CLOSES_CSV):
    out = {s: {} for s in SYMS}
    with open(path) as f:
        for r in csv.DictReader(f):
            for s in SYMS:
                v = r.get(s)
                if v not in (None, '', 'nan'):
                    out[s][r['date']] = float(v)
    return out


def save_closes(c, path=CLOSES_CSV):
    dates = sorted(set().union(*[set(v) for v in c.values()]))
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['date'] + list(SYMS))
        for d in dates:
            w.writerow([d] + [('%.4f' % c[s][d]) if d in c[s] else '' for s in SYMS])


def _yahoo(sym):
    req = urllib.request.Request(YAHOO_DAILY.format(sym=sym), headers=VC.UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        res = json.loads(r.read().decode())['chart']['result'][0]
    out = {}
    for t, c in zip(res['timestamp'], res['indicators']['quote'][0]['close']):
        if c is not None:      # split-adjusted, NOT dividend-adjusted == Robinhood adjustment_type='split'
            d = datetime.datetime.fromtimestamp(t, datetime.timezone(datetime.timedelta(hours=-5))).date()
            out[d.isoformat()] = round(float(c), 4)
    return out


def ensure_history(c, prev_session, notes):
    """QQQ and QQEW must have every session up to prev_session. Fill gaps (missed
    runs, weekends of no runs) from Yahoo; raise Guard if still missing."""
    for s in SYMS:
        if prev_session in c[s]:
            continue
        if s in S.CORE_BACKUPS and not c[s]:
            continue           # a backup core ticker is gap-filled only once it has been quoted (core_rotation.quote_extras)
        try:
            y = _yahoo(s)
            n = 0
            for d, v in y.items():
                if d <= prev_session and d not in c[s]:
                    c[s][d] = v
                    n += 1
            notes.append(f'{s}: filled {n} missing closes from Yahoo')
        except Exception as e:   # noqa: BLE001
            notes.append(f'{s}: Yahoo gap-fill failed ({e})')
    for s in ('QQQ', 'QQEW'):
        if prev_session not in c[s]:
            raise Guard(f'{s} has no close for the prior session {prev_session}: pull get_equity_historicals '
                        f'and add it to data/live_closes.csv, then re-run')


HIGHS = os.path.join(ROOT, 'data', 'qqq_highs.csv')


def load_highs():
    """QQQ intraday high up to each run (D gate on the high, 2026-11-11)."""
    out = {}
    if os.path.exists(HIGHS):
        for row in csv.DictReader(open(HIGHS)):
            out[row['date']] = float(row['high_to_run'])
    return out


def save_highs(h):
    with open(HIGHS, 'w') as f:
        f.write('date,high_to_run\n')
        for d in sorted(h):
            f.write(f'{d},{h[d]:.4f}\n')


# ------------------------------------------------------------------ readings
def reading(dates, qqq, qqew, as_of, qqq_high=None):
    """Every step-1 input for one session, from the given closes series.
    qqq_high: QQQ intraday high up to the run (D gate on the high, 2026-11-11)."""
    i = dates.index(as_of)
    states_all = S.compute_states(dates, qqq)
    fast_raw = S.compute_fast_states(dates, qqq)
    fast_all = S.live_fast_states(dates, qqq, states_all, fast_raw)     # main wins on a downgrade (owner 2026-12-31)
    gaps_all = S.compute_extension_gaps(dates, qqq)
    state, fast, gaps = states_all[i], fast_all[as_of], gaps_all[as_of]
    # deep-E leg with its hold-through-F latch (2026-11-23), replayed from the closes
    deep_e = S.deep_e_series(dates[:i + 1], states_all[:i + 1], fast_all, gaps_all).get(as_of, False)
    micro = S.compute_micro_agreement(dates, qqq)[as_of]
    vol = S.realized_vol_live(dates, qqq, as_of=as_of)
    cd = [d for d in dates if d in qqew]
    br = BT.breadth_reading(cd, qqew, qqq, as_of=as_of)
    if br['pct'] is None:
        raise Guard(f'breadth pct is None for {as_of}: too little QQEW history')
    a_trim = S.a_trim_state(dates, qqq, as_of=as_of)
    eff = S.effective_state(state, fast)
    g200 = S.gate_gap200(gaps[200], qqq[as_of], qqq_high, as_of)
    gate = S.d_gate_active(state, br['pct'], g200)
    zone = S.d_zone_series(dates[:i + 1], qqq)[as_of] if eff == 'D' and not gate else None
    rw, rnote, rerr = False, '', None
    if S.RSP_HALF_ENABLED and as_of >= S.RSP_HALF_FROM_SESSION and eff == 'D' and not gate:
        try:
            rw, rnote = RR.weaker(as_of, RSP_NOW, dates[max(0, i - 200):i + 1])
        except Exception as e:   # noqa: BLE001  -- cmd_signal turns this into a guard
            rerr = str(e)
    return dict(rsp_weaker=rw, rsp_note=rnote, rsp_err=rerr, date=as_of, state=state, fast=fast, fast_raw=fast_raw[as_of], eff=eff, gaps=gaps, micro=micro, vol=vol,
                d_zone=zone,                                      # buffered (2026-10-29)
                d_zone_plain=S.d_zone(gaps) if eff == 'D' and not gate else None,
                mult=S.vol_target_multiplier(vol), breadth_pct=br['pct'], x60=br['x60'],
                d_flags=S.d_gate_flags(br['pct'], g200),
                qqq_high=qqq_high, gap200_gate=g200,
                d_gate=gate,
                raw_votes=S.extension_votes(eff, gaps), a_trim=a_trim, deep_e=deep_e)


def _wgaps(r):
    """gaps for the target: in macro D the gap200 is the gate's reading (max of the 15:50
    price and the day's high, 2026-11-11), so the row agrees with r['d_gate']. Outside D the
    gate does not act and every gap stays on the 15:50 price."""
    g = r['gaps']
    if r.get('state') == 'D' and r.get('gap200_gate') is not None and r['gap200_gate'] != g.get(200):
        g = dict(g); g[200] = r['gap200_gate']
    return g


def weights5(r):
    return S.live_target_weights(r['state'], r['micro'], r['vol'], r['fast'], _wgaps(r),
                                 r['breadth_pct'], r['a_trim'], zone=_zone(r))


def weights6(r, vx):
    return S.live_target_weights_with_vixm(r['state'], r['micro'], r['vol'], r['fast'], _wgaps(r),
                                           r['breadth_pct'], r['a_trim'], vx, zone=_zone(r))


def weights7(r, vx):
    """The live weights from 2026-11-11 (deep-E QQQ leg), LEGS7 order."""
    return S.live_target_weights7(r['state'], r['micro'], r['vol'], r['fast'], _wgaps(r),
                                  r['breadth_pct'], r['a_trim'], vx, zone=_zone(r), session=r['date'],
                                  deep_e=r.get('deep_e'))


def weights8(r, vx):
    """The live weights from 2026-12-18: weights7 plus SQQQ on breadth-gated D days, LEGS8 order."""
    w = S.to_live8(weights7(r, vx), S.sqqq_gate_active(r['state'], r['eff'], r.get('breadth_pct'), r['date']))
    return S.rsp_half(w) if r.get('rsp_weaker') else w


def weights_live(r, vx):
    """The live book from 2026-12-18: weights8 with the retired XLU slot removed (LEGS_NOW order)."""
    return S.drop_xlu(weights8(r, vx))


def to8(w):
    """A stored target in LEGS8 order: 6-leg (to 2026-11-10) and 7-leg (to 2026-12-17) run files padded with zeros."""
    w = to7(w)
    return w[:6] + [0.0] + w[6:] if len(w) == 7 else list(w)


def to7(w):
    """A stored target in LEGS7 order: run files to 2026-11-10 hold 6 legs (no QQQ)."""
    w = list(w)
    return w[:5] + [0.0] + w[5:] if len(w) == 6 else w


def _zone(r):
    """The reading's ladder zone. Run files written before 2026-10-29 hold the plain zone
    under d_zone (what that day traded); recompute it from gaps if a D-day file lacks it."""
    if r['eff'] != 'D' or r.get('d_gate'):
        return None
    return r.get('d_zone') or S.d_zone(r['gaps'])


VIX_FILL_SESSIONS = 5


def vix_inputs(dates, today, vix_now, notes):
    """vol_curve.load_vix_inputs, with any of the last VIX_FILL_SESSIONS sessions the published history lacks (CBOE posts a
    close only overnight) filled from the reading that day's own trade run saved. Raises when a session has neither, so a
    gap is never skipped or guessed (owner 2026-12-23: missing data = no trade)."""
    if vix_now is None or not float(vix_now) > 0:
        raise RuntimeError('no VIX value in the run input')
    vix, vix3m, note = VC.load_vix_inputs(today, vix_now)
    for d in [d for d in dates if d < today][-VIX_FILL_SESSIONS:]:
        if d in vix and d in vix3m:
            continue
        p = os.path.join(RUNS_DIR, f'{d}.json')
        sv = (json.load(open(p)).get('vixm') or {}) if os.path.exists(p) else {}
        if not sv.get('available') or not sv.get('vix') or not sv.get('vix3m'):
            raise RuntimeError(f'no VIX/VIX3M close for {d}, and no reading saved by that day\'s run')
        got = [n for n, h in (('vix', vix), ('vix3m', vix3m)) if d not in h]
        for n, h in (('vix', vix), ('vix3m', vix3m)):
            h.setdefault(d, float(sv[n]))
        notes.append(f"{' and '.join(n.upper() for n in got)} close for {d} not published yet: used that day's run reading "
                     + ', '.join(f'{float(sv[n]):.2f}' for n in got))
    return vix, vix3m, note


def vixm_pair(dates, qqq, today, prev, vix_now, notes, vixy=None):
    """(today's vixm input, prior session's, note). Never raises: a data failure becomes vixm_unavailable, on which
    cmd_signal raises the VIX DATA MISSING guard (no trade)."""
    try:
        vix, vix3m, note = vix_inputs(dates, today, vix_now, notes)
        vx = S.vixm_state(dates, qqq, vix, vix3m, as_of=today, vixy=vixy)
        vh = {d: v for d, v in vix.items() if d != today}
        v3h = {d: v for d, v in vix3m.items() if d != today}
        vx_prev = S.vixm_state(dates[:-1], {d: v for d, v in qqq.items() if d != today}, vh, v3h, as_of=prev, vixy=vixy)
        return vx, vx_prev, note
    except Exception as e:   # noqa: BLE001
        notes.append(f'VIXM inputs unavailable: {e}')
        u = S.vixm_unavailable(e)
        return u, u, f'UNAVAILABLE: {e}'


# ------------------------------------------------------------------ orders
def cents_up(x):
    """Round a price up to the cent. round() first, so a quote like 152.33 (152.33*100 =
    15233.000000000002 in floating point) stays 152.33 instead of becoming 152.34."""
    return math.ceil(round(x * 100, 6)) / 100


def cents_down(x):
    return math.floor(round(x * 100, 6)) / 100


def plan_orders(target, values, qty, quotes, tv, res=0.0, legs=None):
    """Dollar targets -> concrete orders, sells first. Whole shares as marketable
    limits (sell at the bid, buy at the ask, capped 0.3% through the last), the
    fractional remainder as a regular-hours dollar-based market order; a leg
    going to 0% is a market sell of the full quantity."""
    tgt = DP.dollar_targets(target, tv, res, legs=legs)
    sells, buys = [], []
    for sym in tgt:
        delta = tgt[sym] - values.get(sym, 0.0)
        if abs(delta) < 1.0:
            continue
        q = quotes[sym]
        last = q['last']
        if delta < 0:
            px = cents_up(max(q.get('bid') or last, last * (1 - LIMIT_BAND)))   # never below the cap
            if tgt[sym] < 1.0:          # leg to 0%: whole shares as a limit, the fractional stub at market
                held_q = qty.get(sym, 0.0)
                sh = math.floor(held_q)
                if sh:
                    sells.append(dict(symbol=sym, side='sell', kind='limit', quantity=sh, limit=px,
                                      dollars=round(sh * px, 2)))
                stub = round(held_q - sh, 6)
                if stub > 0:
                    sells.append(dict(symbol=sym, side='sell', kind='market_qty', quantity=stub,
                                      note='fractional stub of a 0% leg (market, regular hours)'))
                continue
            sh = math.floor(-delta / px)
            if sh:
                sells.append(dict(symbol=sym, side='sell', kind='limit', quantity=sh, limit=px,
                                  dollars=round(sh * px, 2)))
            rest = -delta - sh * px
            if rest >= 1.0:
                sells.append(dict(symbol=sym, side='sell', kind='market_dollars', dollars=round(rest, 2)))
        else:
            px = cents_down(min(q.get('ask') or last, last * (1 + LIMIT_BAND)))  # never above the cap
            sh = math.floor(delta / px)
            if sh:
                buys.append(dict(symbol=sym, side='buy', kind='limit', quantity=sh, limit=px,
                                 dollars=round(sh * px, 2)))
            rest = delta - sh * px
            if rest >= 1.0:
                buys.append(dict(symbol=sym, side='buy', kind='market_dollars', dollars=round(rest, 2)))
    return sells + buys


# ------------------------------------------------------------------ helpers
def _draw_push(led, got, msg, tv, today):
    if not got:
        return f"MARGIN: {msg}"
    d = led['draws'][-1]
    buy = ''
    if d.get('basket'):
        buy = '; then buy ' + ', '.join(f"{b['shares']} {l} @ {b['limit']:.2f}" for l, b in sorted(d['basket'].items())) + \
              ' (extended-hours limits; `live_run.py draw-orders`)'
    return (f"MARGIN DRAW: borrow ${got:,.0f} in account 6826 and transfer it to Agentic{buy or ' (the sweep invests it)'}; "
            f"loan ${MF.principal(led):,.0f} of cap ${MF.cap(led, tv):,.0f}; repays when the NAV index is back to "
            f"{led['peak_value']:.4f} ({led['peak_date']} high) or {MF.DEADLINE_SESSIONS} sessions after "
            f"{led['first_draw']}")


def _fmt_w(w, legs=None):
    return ' / '.join(f'{l} {x * 100:.1f}%' for l, x in zip(legs if legs and len(legs) == len(w) else {8: LEGS8, 7: LEGS_NOW}.get(len(w), LEGS6), w))


def _ser(x):
    if isinstance(x, tuple):
        return list(x)
    if isinstance(x, dict):
        return {str(k): _ser(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_ser(v) for v in x]
    return x


def _run_path(date):
    os.makedirs(RUNS_DIR, exist_ok=True)
    return os.path.join(RUNS_DIR, f'{date}.json')


def _load_run(date):
    p = _run_path(date)
    return json.load(open(p)) if os.path.exists(p) else None


def _restore_reading(r):
    r = dict(r)
    r['gaps'] = {int(k): v for k, v in r['gaps'].items()}
    at = dict(r['a_trim'])
    at['base'] = tuple(at['base']) if at.get('base') else None
    r['a_trim'] = at
    r['d_flags'] = tuple(r['d_flags'])
    return r


# ------------------------------------------------------------------ signal
SIGNAL_JUMP = 0.20            # QQQ / QQEW: largest one-session move the signal accepts (largest since 2022: 12.0%, 9 Apr 2025)


def price_jumps(series, window=260):
    """Session-to-session moves beyond SIGNAL_JUMP in the last `window` closes of {symbol: {date: price}}: a split the
    stored history was not adjusted for, or a bad print. Returns ['QQQ -50% on 2026-12-22 (from 2026-12-21)', ...]."""
    out = []
    for s, px in series.items():
        ds = sorted(px)[-window:]
        for a, b in zip(ds, ds[1:]):
            mv = px[b] / px[a] - 1
            if not abs(mv) <= SIGNAL_JUMP:      # also catches NaN
                out.append(f'{s} {mv * 100:+.0f}% on {b} (from {a})')
    return out


def cmd_signal(inp, write=True):
    today = inp['date']
    q = inp['quotes']
    notes, lines, pushes = [], [], []
    if q['QQQ'].get('last_trade_date') != today:
        print(f"MARKET CLOSED: QQQ last trade {q['QQQ'].get('last_trade_date')} != {today}. No action.")
        return 3
    if today in EARLY_CLOSES:
        hm = str(inp.get('time') or '').strip()[:5]
        if '13:00' <= hm < '16:00':
            print(f"MARKET CLOSED: {today} is an early close ({EARLY_CLOSES[today]} ET). The 12:50 trade run trades "
                  f"this session; if it was missed, the 16:10 post-close fallback (RUNBOOK 2.2) handles it. No action.")
            return 3
    prev = q['QQQ']['close_date']

    # closes: record the official prior closes carried by the quotes, fill gaps, append today's snapshot
    c = load_closes()
    for s in SYMS:
        if s in q and q[s].get('close') and q[s].get('close_date'):
            c[s][q[s]['close_date']] = float(q[s]['close'])
    ensure_history(c, prev, notes)
    qqq = {d: v for d, v in c['QQQ'].items() if d < today}
    qqew = {d: v for d, v in c['QQEW'].items() if d < today}
    qqq[today], qqew[today] = float(q['QQQ']['last']), float(q['QQEW']['last'])
    dates = sorted(qqq)
    # signal price guard (owner 2026-12-22): every state, vol and breadth reading comes from these two series, so an
    # unadjusted split or a bad print would trade the whole book. Raised with the other guards below; the suspect
    # prices are not saved.
    jumps = price_jumps(dict(QQQ=qqq, QQEW=qqew))
    if write and not jumps:
        save_closes(c)

    hi = load_highs()
    if inp.get('qqq_high') is not None:
        hi[today] = max(float(inp['qqq_high']), qqq[today])
        if write and not jumps:
            save_highs(hi)
    elif today >= S.DGATE_HIGH_FROM_SESSION and S.DGATE_HIGH_ENABLED:
        notes.append('qqq_high missing from the input: D gate read on the 15:50 price only')
    RSP_NOW.clear()
    RSP_NOW.update({s: dict(last=q[s].get('last'), close=q[s].get('close'), close_date=q[s].get('close_date'), date=today)
                    for s in ('SPY', 'RSP') if s in q})
    r = reading(dates, qqq, qqew, today, qqq_high=hi.get(today))
    rp = reading(dates[:-1], {d: v for d, v in qqq.items() if d != today},
                 {d: v for d, v in qqew.items() if d != today}, prev, qqq_high=hi.get(prev))
    vx, vx_prev, vnote = vixm_pair(dates, qqq, today, prev, inp.get('vix'), notes,
                                   dict(c['VIXY'], **({today: float(q['VIXY']['last'])} if q.get('VIXY', {}).get('last') else {})))

    # core rotation (2026-12-17, core_rotation.py): the core leg trades the held candidate, or opens in the first
    # candidate (SPY, then VTI) with no loss sale inside the wash window
    core_err = None
    try:
        core, core_note = CR.choose(inp['positions'], today)
    except ValueError as e:
        core, core_note, core_err = S.CORE_INSTRUMENT, '', str(e)
    if core not in q:
        core_err = core_err or (f"no {core} quote in the input: the quotes must include the list "
                                f"`live_run.py quotes` prints ({core} among them) (RUNBOOK 1.1)")
        core = S.CORE_INSTRUMENT
    legs = (core,) + tuple(LEGS[1:])
    if core_note:
        notes.append(core_note)

    # account
    qty = {s: float(inp['positions'].get(s, 0.0)) for s in legs}
    extra = {s: v for s, v in inp['positions'].items() if s not in legs and float(v) > 0}
    miss_q = [s for s in legs if s not in q]
    if miss_q and not core_err:
        core_err = f"no quote for {miss_q} in the input: the quotes must include every leg (RUNBOOK 1.1)"
    values = {s: qty[s] * float(q[s]['last']) if s in q else 0.0 for s in legs}
    idle, tv = float(inp['idle_cash']), float(inp['total_value'])
    implied = sum(values.values()) + idle
    plan = DP.load()
    plan_active = DP.active(plan)
    led = MF.load()
    led_dirty = False

    out = dict(date=today, time=inp.get('time'), prev=prev, notes=notes, legs=list(legs), core_note=core_note, reading=_ser(r), prev_reading=_ser(rp),
               vixm=_ser(vx), vixm_prev=_ser(vx_prev), vixm_note=vnote, quotes=q, positions=inp['positions'],
               idle_cash=idle, total_value=tv)
    code = 0
    try:
        if jumps:
            raise Guard(f"SIGNAL PRICE CHECK: {'; '.join(jumps)} is beyond {SIGNAL_JUMP:.0%} in one session -- a split or a bad "
                        f"print. Check it; after a split, put split-adjusted closes in data/live_closes.csv (RUNBOOK 0.3)")
        if S.VIXM_OVERLAY_ENABLED and not vx.get('available'):       # owner 2026-12-23: missing data = no trade
            raise Guard(f"VIX DATA MISSING: nothing traded, all positions kept ({vx.get('reason')})")
        if core_err:
            raise Guard(core_err)
        if r.get('rsp_err'):
            raise Guard(f"RSP DATA MISSING in state D: nothing traded ({r['rsp_err']})")
        if extra:
            raise Guard(f'positions outside the strategy legs: {extra} -- ask the owner (old dust such as XLU/IAU is not '
                        f'the band; anything else is not this strategy)')
        S.circuit_breaker_check(tv, implied)
        if os.path.exists(PAUSE_PATH):
            raise Guard(f'TRADING PAUSED by data/trading_paused.json ({json.load(open(PAUSE_PATH)).get("reason", "")}) '
                        f'-- the owner deletes the file to resume (RUNBOOK 0.8)')
        w8 = weights8(r, vx)          # 8 legs incl. the retired XLU slot, validated, then XLU dropped (7 live legs)
        S.validate_weights_live8(r['state'], *w8)
        w6 = S.drop_xlu(w8)           # name kept: the code below is leg-count agnostic
        brake_flip = None
        if RISK_BRAKE_ENABLED:
            bst = json.load(open(RISK_BRAKE_PATH)) if os.path.exists(RISK_BRAKE_PATH) else None
            bst, brake_flip = brake_step(bst, DT.current_drawdown(), DT.load_log(), c.get('BOXX', {}))
            if bst['on']:
                w6 = brake_scale(w6, RISK_BRAKE_SHARE)
                lines.append(f"RISK BRAKE ON since {bst['since']}: non-BOXX legs at {RISK_BRAKE_SHARE:.0%}; full-size "
                             f"strategy {bst['full'] / bst['peak'] - 1:+.1%} from its peak, off above {RISK_BRAKE_OFF:.0%}")
            if write:
                json.dump(bst, open(RISK_BRAKE_PATH, 'w'), indent=1)
        # margin loan (margin_funding.py): settle a sent repay, flag a due one, size the cash hold
        repay_new = False
        if led and led.get('status') == 'repay_due':
            if idle >= MF.repay_hold(led) and not led['repay'].get('raised'):
                led['repay']['raised'] = today
                led_dirty = True
            led, closed = MF.settle_if_sent(led, today, idle)
            if closed:
                led_dirty = True
                lines.append('margin loan: repay transfer seen (idle cash left the account) -- loan closed')
        if MF.is_open(led) and led['status'] == 'open':
            reason, _ = MF.repay_check(led, DT.load_log(), dates, today)
            if reason:
                led = MF.mark_repay_due(led, today, reason)
                led_dirty = repay_new = True
        hold = MF.repay_hold(led)
        if hold and plan_active:
            raise Guard('margin repay due while a deposit plan is active: settle one by hand first')
        if led:
            lines.append(MF.summary_line(led, tv, today, DT.load_log(), dates))
        # margin netting (owner 2026-10-16): no BOXX while a loan is drawn -- the BOXX leg pays it down
        net_plan = dict(T=0.0, hold=0.0, gap=0.0)
        if not plan_active and MF.is_open(led) and led['status'] == 'open':
            led, net_plan, npush, nline, ndirty = MF.net_step(led, today, w6[-1] * (tv - hold + MF.netted(led)),
                                                             idle, tv)
            led_dirty = led_dirty or ndirty
            if npush:
                pushes.append(npush)
            if nline:
                lines.append(nline)
        imag = tv - hold + MF.netted(led)
        hold_all = hold + net_plan['hold']
        w_eff = w6
        if net_plan['T'] or net_plan['hold'] or net_plan['gap']:
            nd = MF.net_dollar_targets(w6, legs, tv - hold_all, imag, net_plan)
            w_eff = tuple(nd[s] / (tv - hold_all) for s in legs)
            lines.append(f"margin netting: BOXX {w6[-1]*100:.1f}% of the imaginary account ${imag:,.0f} -> "
                         f"${net_plan['T']:,.0f} netted against the loan, BOXX held ${nd['BOXX']:,.0f}"
                         + (f", ${net_plan['hold']:,.0f} kept as cash for the transfer" if net_plan['hold'] else '')
                         + (f", risky legs scaled until the ${net_plan['gap']:,.0f} re-borrow arrives"
                            if net_plan['gap'] else ''))
        if plan_active:
            sess = dates
            if idle > DP.ARRIVAL_MIN:
                raise Guard('deposit plan active and idle cash present: follow STRATEGY.md "Staged deposit" '
                            'arrival step by hand, then re-run')
            res = DP.reserve(plan, sess, today)
            h7 = DP.held_weights(values, idle, tv, res, with_vixm=True, with_qqq=True, core=core)
            held = h7[:3] + h7[4:6] + (values.get('SQQQ', 0.0) / (tv - res),) + h7[6:]   # no XLU
            lines.append(DP.summary_line(plan, sess, today))
        else:
            res = 0.0
            inv = tv - hold_all
            if inv <= 0:
                raise Guard(f'margin repay hold ${hold_all:,.0f} >= account ${tv:,.0f}')
            held = tuple(values[s] / inv for s in legs[:-1]) + ((values['BOXX'] + idle - hold_all) / inv,)
        w6_prev = weights_live(rp, vx_prev)
        changed = []
        if r['eff'] != rp['eff']:
            changed.append(f"effective state {rp['eff']}->{r['eff']}")
        if r['a_trim']['held'] != rp['a_trim']['held']:
            changed.append(f"held trim votes {rp['a_trim']['held']}->{r['a_trim']['held']}")
        if r['eff'] == rp['eff'] == 'A' and tuple(r['a_trim']['base']) != tuple(rp['a_trim']['base']):
            changed.append(f"A base {tuple(rp['a_trim']['base'])}->{tuple(r['a_trim']['base'])}")
        if bool(r.get('rsp_weaker')) != bool(rp.get('rsp_weaker')) and r['eff'] == rp['eff'] == 'D':
            changed.append(f"half risk in D {'on' if r['rsp_weaker'] else 'off'} ({r.get('rsp_note') or 'gate on'})")
        if r['d_gate'] != rp['d_gate']:
            changed.append(f"D gate {'on' if r['d_gate'] else 'off'}")
        if r.get('d_zone') != rp.get('d_zone') and r['eff'] == rp['eff'] == 'D':
            changed.append(f"D zone {rp.get('d_zone')}->{r.get('d_zone')}")
        if bool(vx.get('allowed')) != bool(vx_prev.get('allowed')):
            changed.append(f"VIXM {'in' if vx.get('allowed') else 'out'}")
        else:                                               # same signal, but the state switched the sleeve (full C or D2, vixm_blocked)
            vi = list(LEGS).index(S.VIXM_INSTRUMENT)
            if (w6[vi] > 0) != (w6_prev[vi] > 0):
                changed.append(f"VIXY {'on' if w6[vi] > 0 else 'off'} by state ({rp['state']}/{rp['eff']} -> {r['state']}/{r['eff']})")
        de, de_prev = (S.deep_e_active(x['state'], x['fast'], x['gaps'], x['date'], latched=x.get('deep_e'))
                       for x in (r, rp))
        if de != de_prev:
            changed.append(f"deep-E QQQ {'in' if de else 'out'}")
        vp, vp_prev = S.vix_panic_active(vx, r['date']), S.vix_panic_active(vx_prev, rp['date'])
        if vp != vp_prev:
            changed.append(f"VIX-panic QQQ {'in' if vp else 'out'}")
        si = list(LEGS).index('SQQQ')
        sq_on, sq_prev = w6[si] > 0, w6_prev[si] > 0        # the SQQQ actually targeted (either-or with the long legs)
        if sq_on != sq_prev:
            changed.append(f"breadth-gate SQQQ {'in' if sq_on else 'out'}")
        if brake_flip:
            changed.append(f"risk brake {brake_flip}")
            pushes.append(f"RISK BRAKE {brake_flip.upper()}: " + ("strategy drawdown reached -40%, running at half size"
                          if brake_flip == 'on' else "full-size strategy back within 20% of its peak, full size again"))
        if hold and idle < hold:
            changed.append(f"margin repay: raise ${hold:,.0f} cash")
        if net_plan['hold'] and idle < hold_all:
            changed.append(f"margin netting: keep ${net_plan['hold']:,.0f} of the BOXX leg as cash")
        do, drift, why = S.needs_rebalance(w_eff, held, bool(changed), legs=tuple(l.lower() for l in legs))
        orders = plan_orders(w_eff, values, qty, q, tv - hold_all, res, legs=legs) if do else []
        sweep = {}
        if not do:
            sweep, swhy = CS.plan_sweep(w_eff, {s: values[s] for s in legs}, idle - hold_all, tv - hold_all,
                                        plan_active=plan_active, legs=legs)
            if sweep:
                lines.append(f'idle-cash sweep (${idle:,.2f}): ' + ', '.join(f'{k} ${v:,.2f}' for k, v in sweep.items()))
        # push events (RUNBOOK: exactly these)
        if r['state'] != rp['state']:
            pushes.append(f"Regime shift: macro {rp['state']} -> {r['state']} ({S.STATE_LABEL[r['state']]})")
        if FUNDING_TRIGGERS and rp['eff'] in 'DEF' and r['eff'] in 'ABC':
            amt = FP.turn_funding_amount(tv)
            pushes.append(f"FUNDING TRIGGER (turn): effective {rp['eff']} -> {r['eff']}; account ${tv:,.0f}; "
                          f"suggested deposit ${amt:,.0f}")
            dd = DT.current_drawdown()
            led, got, msg = MF.request_draw(led, today, 'turn', amt, tv, dd[1], dd[2], dd[4],
                                            weights=dict(zip(legs, w6)),
                                            prices={s: float(q[s]['last']) for s in legs})
            led_dirty = True
            pushes.append(_draw_push(led, got, msg, tv, today))
        if repay_new:
            pushes.append(f"MARGIN REPAY DUE ({led['repay']['reason']}): holding ${hold:,.0f} as cash; once the "
                          f"sells settle, transfer ${hold:,.0f} to account 6826 to repay the margin loan")
        elif hold and led['repay'].get('raised'):
            lines.append(f"margin repay: ${hold:,.0f} held as cash -- waiting for the transfer to 6826")
        if w_eff is not w6:
            out.update(target_net=list(w_eff), margin_net=dict(net_plan, imaginary=imag))
        out.update(target=list(w6), target_prev=list(w6_prev), held=list(held), drift=drift, decision=do,
                   why=why, regime_changed=changed, orders=orders, sweep=sweep, pushes=pushes, status='signal')
    except (Guard, S.WeightSanityError, S.CircuitBreakerTripped, S.MissingOverlayInputs) as e:
        out.update(status='guard', guard=f'{type(e).__name__}: {e}')
        code = 2
        if write and not os.path.exists(PAUSE_PATH):
            rd = os.path.dirname(_run_path(today))
            prior = sorted(f for f in os.listdir(rd) if f.endswith('.json') and f[:10] < today)[-2:]
            same = [json.load(open(os.path.join(rd, f))) for f in prior]
            if len(same) == 2 and all(x.get('status') == 'guard' and (x.get('guard') or '')[:60] == out['guard'][:60]
                                      for x in same):
                json.dump(dict(since=today, reason=f'same guard on 3 runs in a row: {out["guard"][:120]}'),
                          open(PAUSE_PATH, 'w'), indent=1)
                pushes.append('TRADING PAUSED: the same guard tripped on 3 runs in a row -- see data/trading_paused.json')
                out['pushes'] = pushes

    if write:
        out['input'] = inp
        json.dump(_ser(out), open(_run_path(today), 'w'), indent=1)
        if led_dirty:
            MF.save(led)
    else:
        print('(check mode: nothing written)')

    # ---- report
    vz = vx if vx.get('available') else {}
    print(f"=== {today} {inp.get('time', '')} ET snapshot (15:5x proxy for the close) ===")
    prev_eff = '' if r['eff'] == rp['eff'] else f"  [prev effective {rp['eff']}]"
    print(f"macro {r['state']} ({S.STATE_LABEL[r['state']]}), fast {r.get('fast_raw', r['fast'])}, effective {r['eff']}{prev_eff}")
    if r.get('fast_raw', r['fast']) != r['fast']:
        print(f"      main state wins: it dropped to {r['state']}, so the fast read ({r['fast_raw']}) may not lift it until the fast read changes")
    if r.get('rsp_note'):
        print(f"      {r['rsp_note']}: " + ('RSP is weaker, risk legs halved' if r['rsp_weaker'] else 'RSP is not weaker, full size'))
    g = r['gaps']
    print(f"gaps 100/150/200: {g[100]*100:+.1f}% / {g[150]*100:+.1f}% / {g[200]*100:+.1f}%; trim votes raw "
          f"{r['raw_votes']} held {r['a_trim']['held']} (prev {rp['a_trim']['held']}); A spell from "
          f"{r['a_trim']['spell_start']}, base {r['a_trim']['base']}")
    bf, gf = r['d_flags']
    hg = r.get('gap200_gate')
    hs = (f" (gate reads {hg*100:+.2f}% on the day high ${r['qqq_high']:.2f})"
          if r.get('qqq_high') is not None and hg is not None and hg > g[200] else '')
    print(f"breadth pct {r['breadth_pct']:.2f}, 200d gap {g[200]*100:+.1f}%{hs}, D gate "
          f"{'ON (' + ('both' if bf and gf else 'breadth' if bf else 'gap200') + ')' if r['d_gate'] else 'off'}"
          f"{'' if r['state'] == 'D' else ' (informational outside D)'}")
    if r['eff'] == 'D':
        z = r.get('d_zone')
        print(f"D ladder zone: {z or 'n/a (gated)'}" + (f" -> row {S.CORE_INSTRUMENT}/TQQQ/QLD {S.D_LADDER_ROWS[z]}" if z else '')
              + (f" (held by the +/-{S.D_ZONE_BUFFER:.1%} buffer; plain reading {r['d_zone_plain']})"
                 if z and r.get('d_zone_plain') and r['d_zone_plain'] != z else ''))
    print(f"QQQ vol {'max(10d,30d)' if S.VOL_ESTIMATOR_MAX_ENABLED else '30d'} {r['vol']*100:.1f}% -> multiplier {r['mult']:.3f}")
    print(f"VIXM: {vnote}")
    if vz:
        hi = f", VIX high since entry {vz['vix_high']:.2f}" if vz.get('vix_high') else ''
        print(f"      latch {'ON' if vz['on'] else 'off'}, stress {'yes' if vz['stress'] else 'no'}, "
              f"allowed {'YES' if vz['allowed'] else 'no'}{', faded' if vz.get('faded') else ''}{hi}")
        if vz['allowed'] and S.vixm_blocked(r['state'], r['fast'], g, r['breadth_pct'], r.get('d_zone')):
            print(f"      sleeve OFF in this state ({'full C' if r['eff'] == 'C' else 'D2'}): the signal is on, no VIXY is held")
        if S.VIXM_CAP_SESSIONS is not None and (vz.get('capped') or vz.get('cap_n') is not None):
            print(f"      session cap: sold {vz['capped']}, waiting for a buy-back signal" if vz.get('capped') else
                  f"      session cap: day {vz['cap_n']} of {S.VIXM_CAP_SESSIONS}")
    de_on = S.deep_e_active(r['state'], r['fast'], g, r['date'], latched=r.get('deep_e'))
    print(f"deep-E QQQ: {'ON' if de_on else 'off'} (effective {r['eff']}, 200d gap {g[200]*100:+.1f}%; "
          + ("in at %+.0f%%, out above %+.0f%%" % tuple(x * 100 for x in S.deep_e_lines(r['date'])))
          + ("; held through F until the gap recovers"
                                                if de_on and r['eff'] != 'E' else '')
          + ('' if r['date'] >= S.DEEP_E_FROM_SESSION else
                                                f"; live from {S.DEEP_E_FROM_SESSION}") + ")")
    vp_on = S.vix_panic_active(vx, r['date'])
    print(f"VIX-panic QQQ: {'ON' if vp_on else 'off'} (latch {'on' if vx.get('panic') else 'off'}: in at VIX >= "
          f"{S.VIX_PANIC_ON:g}, out below {S.VIX_PANIC_OFF:g}" + ('' if r['date'] >= S.VIX_PANIC_FROM_SESSION else
                                                                f"; live from {S.VIX_PANIC_FROM_SESSION}") + ")")
    for n in notes:
        print(f"note: {n}")
    for l in lines:
        print(l)
    if code:
        print(f"\nGUARD TRIPPED -- DO NOT TRADE: {out['guard']}")
        return code
    print(f"\naccount ${tv:,.2f} (positions+cash ${implied:,.2f}, breaker ok)")
    print(f"target: {_fmt_w(out['target'], legs)}")
    if out.get('target_net'):
        print(f"netted: {_fmt_w(out['target_net'], legs)}  (of the account less holds; BOXX nets the margin loan)")
    print(f"held:   {_fmt_w(out['held'], legs)}")
    print(f"L1 drift {drift*100:.2f}%; regime change: {', '.join(changed) or 'none'}")
    if do:
        print(f"\nDECISION: TRADE ({why}). Place in this order, sells first:")
        for o in orders:
            if o['kind'] == 'limit':
                print(f"  {o['side'].upper():4} {o['symbol']:5} {o['quantity']:>8} sh  LIMIT {o['limit']:.2f}  (~${o['dollars']:,.2f})")
            elif o['kind'] == 'market_dollars':
                print(f"  {o['side'].upper():4} {o['symbol']:5} ${o['dollars']:,.2f}  MARKET dollar-based (regular hours)")
            else:
                print(f"  SELL {o['symbol']:5} {o['quantity']} sh  MARKET (regular hours) -- {o['note']}")
        if any(o['symbol'] == 'VIXM' for o in orders):
            print("  VIXM: regular hours ONLY (no extended-hours trading); it must fill now or wait for the next open.")
        if any(o['symbol'] == S.VIXM_INSTRUMENT for o in orders) and S.VIXM_INSTRUMENT != 'VIXM':
            print(f"  {S.VIXM_INSTRUMENT}: regular hours ONLY on Robinhood (no extended hours); it must fill now or wait for the next open.")
    else:
        print(f"\nDECISION: NO TRADE ({why})")
        if sweep:
            print("  idle-cash sweep: dollar-based market BUYs: " + ', '.join(f'{k} ${v:,.2f}' for k, v in sweep.items()))
    for p in pushes:
        print(f"\nPUSH: {p}")
    return 0


# ------------------------------------------------------------------ record
def _shadow_closes(closes, c, date):
    """The shadow tracks model the SPMO core (LEGS5). SPMO is no longer a live leg from 2026-11-20: take it from the
    record input if given, else the closes cache, else Yahoo."""
    out = {}
    for s in LEGS5:
        if s == 'XLU':                  # retired 2026-12-18: weight 0 in every shadow design, so a flat price is exact
            out[s] = 1.0
            continue
        v = closes.get(s) or c.get(s, {}).get(date)
        if v is None:
            try:
                v = _yahoo(s).get(date)
            except Exception:   # noqa: BLE001
                v = None
        if v is None:
            raise Guard(f'shadow tracks need a {s} close for {date}: add "{s}" to the record closes')
        out[s] = float(v)
    return out


def cmd_record(inp):
    date = inp['date']
    run = _load_run(date)
    closes = {s: float(v) for s, v in inp['closes'].items()}
    # core rotation (2026-12-17): every core sell needs its realized gain, before anything is written
    core_sells = sorted({f['symbol'] for f in inp.get('fills', []) if f['side'] == 'sell' and f['symbol'] in S.CORE_CANDIDATES})
    missing = [s for s in core_sells if s not in {x['symbol'] for x in inp.get('realized', [])}]
    if missing and date >= S.CORE_ROTATION_FROM_SESSION:
        print(f"CORE ROTATION: {', '.join(missing)} sold today but the record input has no `realized` row for it. Add "
              f"\"realized\": [{{\"symbol\": ..., \"realized_gain\": ...}}] from get_pnl_trade_history span 'day' "
              f"(RUNBOOK 2.3) and re-run record. Nothing was written.")
        return 2
    lag = int(inp.get('session_lag', 0))
    out_lines, pushes = [], []
    # split guard (2026-12-18 operations review): leveraged ETFs reverse-split often (SQQQ, TQQQ). A raw close-to-close
    # return beyond +/-40% on a held leg is a split or a bad print, not a market move (3x QQQ's worst day is about -36%):
    # stop BEFORE anything is written and have the owner check the split-adjusted closes.
    c0 = load_closes()
    prev0 = max((d for d in c0['QQQ'] if d < date), default=None)
    pr0 = _load_run(prev0) if prev0 else None
    if pr0 and pr0.get('target'):
        w0 = list(pr0['target']); pl0 = tuple(pr0.get('legs') or {8: LEGS8, 7: LEGS7, 6: LEGS6}.get(len(w0), LEGS))
        bad = {s: closes[s] / c0[s][prev0] - 1 for w, s in zip(w0, pl0)
               if w > 0 and s in closes and s in c0 and c0[s].get(prev0) and abs(closes[s] / c0[s][prev0] - 1) > 0.40}
        if bad:
            print(f"SPLIT/BAD PRINT CHECK: {', '.join(f'{s} {r*100:+.0f}%' for s, r in bad.items())} close-to-close on a held leg. "
                  f"Check for a split; put split-adjusted prior closes in data/live_closes.csv and re-run record. Nothing was written.")
            return 2
    # 1. fills
    for f in inp.get('fills', []):
        row = FQ.record_fill(date, f['symbol'], f['side'], float(f['quantity']), float(f['price']),
                             closes[f['symbol']], session_lag=lag,
                             note=f.get('note', '' if lag == 0 else 'post-close fallback'))
        flag = '  <-- over 25bp' if abs(row['slippage_bps']) > FQ.SLIPPAGE_FLAG_BPS else ''
        out_lines.append(f"fill {f['side']} {f['symbol']} {f['quantity']} @ {f['price']}: {row['slippage_bps']:+.1f}bp{flag}")
    if inp.get('fills'):
        sm = FQ.summarize()
        out_lines.append(f"fill quality: {sm['n']} same-session fills, notional-weighted {sm['weighted_bps']}bp "
                         f"vs the {FQ.COST_MODEL_BPS:g}bp model; {len(sm['flagged'])} over 25bp; {sm['n_lagged']} lagged fills")
    # 2. closes cache (provisional; the next signal run overwrites with the official close)
    c = load_closes()
    for s, v in closes.items():
        if s in SYMS:                       # RSP is kept by refresh_data.py in data/rsp_long_history.csv
            c[s][date] = v
    save_closes(c)
    # 3. NAV: the weights held into today (yesterday's target) x today's close-to-close returns
    prev = max(d for d in c['QQQ'] if d < date)
    pr = _load_run(prev)
    if pr and pr.get('target'):
        w_prev = list(pr['target'])                     # with the run's own legs below (6, 7 or 8 of them)
    else:
        qqq = {d: v for d, v in c['QQQ'].items() if d <= prev}
        qqew = {d: v for d, v in c['QQEW'].items() if d <= prev}
        dts = sorted(qqq)
        rp = reading(dts, qqq, qqew, prev)
        vx = run['vixm_prev'] if run and run.get('vixm_prev') else S.vixm_unavailable('no run file')
        w_prev = list(weights_live(rp, vx))
        out_lines.append(f'NAV weights for {prev} recomputed (no run file)')
    pl = tuple((pr or {}).get('legs') or (LEGS if not pr else {8: LEGS8, 7: LEGS7, 6: LEGS6}.get(len(w_prev), LEGS)))   # the run's own legs
    rets = {s: closes[s] / c[s][prev] - 1 for s in pl if s in closes and c[s].get(prev)}
    miss = [s for s, w in zip(pl, w_prev) if w > 0 and s not in rets]
    if miss:
        out_lines.append(f"WARNING: no close-to-close return for {miss} (add them to the record closes); counted as 0")
    daily = sum(w * rets.get(s, 0.0) for w, s in zip(w_prev, pl))
    before = DT.load_log()
    after = DT.record_return(date, daily)
    dd = DT.current_drawdown(after)
    tier = DT.newly_crossed(before, after)
    out_lines.append(f"NAV {date}: strategy {daily*100:+.2f}%, index {after[-1][2]:.4f}, drawdown {dd[0]*100:.2f}% "
                     f"from {dd[1]}")
    tv = float(inp.get('total_value') or (run or {}).get('total_value') or 0)
    led0 = MF.load()
    if MF.is_open(led0):
        out_lines.append(f"account ${tv:,.2f} gross; margin loan ~${MF.owed(led0, date):,.2f} owed -> "
                         f"NET ${MF.net_value(led0, tv, date):,.2f} (report this as the account value)")
    led = MF.load()
    if led and led.get('status') == 'repay_due' and any(f['side'] == 'sell' for f in inp.get('fills', [])):
        led['repay']['raised'] = date
        MF.save(led)
    np_ = (led or {}).get('net_pending')
    if np_ and np_['kind'] == 'repay' and not np_.get('raised') and \
            any(f['side'] == 'sell' and f['symbol'] == 'BOXX' for f in inp.get('fills', [])):
        np_['raised'] = date            # the netting cash was freed from BOXX today
        MF.save(led)
    if np_ and np_.get('notified') == date:
        out_lines.append(f"margin netting: {np_['kind']} ${np_['amount']:,.0f} requested today (see the trade-run push)")
    if tier and FUNDING_TRIGGERS:
        amt = FP.tier_funding_amount(tv, tier)
        pushes.append(f"FUNDING TRIGGER (drawdown): strategy crossed -{int(tier*100)}% from its 252-day high; "
                      f"account ${tv:,.0f}; suggested deposit ${amt:,.0f}")
        prior = [x for x in after if x[0] < date]
        pk = DT.current_drawdown(prior) if prior else dd
        tw = to8((run or {}).get('target') or w_prev)
        led, got, msg = MF.request_draw(led, date, f'tier-{int(tier*100)}', amt, tv, pk[1], pk[2], after[-1][2],
                                        weights=dict(zip(LEGS, tw)), prices={s: closes[s] for s in LEGS})
        MF.save(led)
        pushes.append(_draw_push(led, got, msg, tv, date))
    # 4. shadow tracks + breadth D log, on the inputs the book traded on
    if run and run.get('reading'):
        r = _restore_reading(run['reading'])
        ST.update(date, _shadow_closes(closes, c, date), closes['QQQ'], r['state'], r['micro'], r['vol'],
                  r['fast'], r['gaps'], r['breadth_pct'], r['a_trim'], zone=_zone(r))
        v = ST.revert_check()
        out_lines.append(ST.summary_line())
        if r['state'] == 'D':
            bf, gf = r['d_flags']
            BT.record_d_day(date, 'D', r['x60'], r['breadth_pct'], r['d_gate'],
                            note=f"gap200={r['gaps'][200]*100:+.1f}% gap_flag={gf} applied={r['d_gate']}")
        out_lines.append(f"revert check: {v}")
    else:
        out_lines.append('no signal run file for today: shadow tracks / breadth log NOT updated -- run signal first')
    try:
        prev_d = [x for x in BT._read(BT.LOG) if x['date'] == prev and not x['qld_next']]
        if prev_d:
            BT.fill_next_returns(prev, rets['QLD'], closes['QQQ'] / c['QQQ'][prev] - 1)
    except FileNotFoundError:
        pass
    if inp.get('realized') is not None or core_sells:
        led = CR.record_sales(CR.load(), date, inp.get('realized'))
        if any(f['side'] == 'buy' and f['symbol'] in S.CORE_CANDIDATES for f in inp.get('fills', [])) and \
                (run or {}).get('core_note', '').startswith('core opens'):
            led = CR.note_open(led, date, run['legs'][0], run['core_note'])
        CR.save(led)
        new = [x for x in led['loss_sales'] if x['date'] == date]
        out_lines.append('core rotation: ' + ('; '.join(f"{x['symbol']} loss {x['realized']:,.2f} logged (wash window to "
                         f"{CR.blocked_until(led, x['symbol'], date)})" for x in new) if new else 'no core loss sale today'))
    if run:
        run['status'] = 'recorded'
        run['record'] = dict(fills=inp.get('fills', []), nav_return=daily, tier=tier, session_lag=lag)
        json.dump(_ser(run), open(_run_path(date), 'w'), indent=1)
    print('\n'.join(out_lines))
    # the trade run's margin lines go to the owner in this run's push (RUNBOOK 2.6)
    pushes = [p for p in (run or {}).get('pushes', []) if p.startswith('MARGIN') and p not in pushes] + pushes
    for p in pushes:
        print(f"\nPUSH: {p}")
    print(f"\nNext: commit data/ (git add data && git commit -m '{date}: <state>, <traded|no trade>, NAV {daily*100:+.2f}%' && git push)")
    return 0


def cmd_draw_orders():
    """Print the whole-share buys for the latest margin draw (after its transfer
    has landed). After 16:00 they are extended-hours limits; anything not
    filled by the next 15:50 is left to the idle-cash sweep."""
    led = MF.load()
    draws = [d for d in (led or {}).get('draws', []) if d.get('basket')]
    if not MF.is_open(led) or not draws:
        print('no open margin draw with a whole-share basket')
        return 1
    d = draws[-1]
    print(f"margin draw {d['date']} ({d['kind']}): ${d['amount']:,.0f} -- place once the transfer has landed:")
    for line in MF.basket_lines(d):
        print('  ' + line)
    return 0


def cmd_status(date=None):
    date = date or datetime.date.today().isoformat()
    run = _load_run(date)
    if not run:
        print(f'{date}: NO RUN FILE -- the 15:50 signal run did not complete')
        return 1
    print(f"{date}: status {run['status']}; decision {'TRADE' if run.get('decision') else 'no trade'} "
          f"({run.get('why', run.get('guard', ''))}); orders {len(run.get('orders', []))}")
    return 0


def quote_list(today=None, positions=None):
    """Symbols the runs quote today: the base list, plus ranked backup core tickers once the rotation is active."""
    today = today or datetime.date.today().isoformat()
    if positions is None:
        runs = sorted(f for f in os.listdir(os.path.join(ROOT, 'data', 'runs', 'in'))
                      if f[:10] <= today and f.endswith('.json') and len(f) == 15)
        positions = json.load(open(os.path.join(ROOT, 'data', 'runs', 'in', runs[-1]))).get('positions', {}) if runs else {}
    return list(QUOTE_BASE) + [s for s in CR.quote_extras(today, positions=positions) if s not in QUOTE_BASE]


def cmd_quotes(date=None):
    """Print the quote symbols for today's runs (RUNBOOK 1.1, 5.1): QQQ QQEW SPY TQQQ QLD VIXY SQQQ BOXX VTI,
    plus a ranked backup core ticker while VTI (or a backup) is in use."""
    print('QUOTES: ' + ' '.join(quote_list(date)))
    return 0


def cmd_preflight(now=None):
    """Run FIRST, before writing data/runs/in/<today>.json (owner 2026-11-30). On an early-close date the
    regular 15:50 run fires after the 13:00 close; writing its input would overwrite the 12:50 run's input
    file, which the post-close record and every later audit read. Exit 3 (market closed: stop, write nothing)
    on a weekend or at/after an early close; 0 otherwise."""
    from zoneinfo import ZoneInfo
    now = now or datetime.datetime.now(ZoneInfo('America/New_York'))
    today, hm = now.date().isoformat(), now.strftime('%H:%M')
    if now.weekday() >= 5:
        print(f'MARKET CLOSED: {today} is a weekend. Stop; write nothing.')
        return 3
    if today in EARLY_CLOSES and hm >= EARLY_CLOSES[today]:
        print(f'MARKET CLOSED: {today} closed early at {EARLY_CLOSES[today]} ET (now {hm} ET). Stop; write nothing '
              f'(data/runs/in/{today}.json holds the 12:50 run\'s input).')
        return 3
    print(f'preflight ok: {today} {hm} ET')
    print('QUOTES: ' + ' '.join(quote_list(today)))
    return 0


def fit_buys(orders, buying_power):
    """Resize the printed BUY orders to the cash actually available after the sells filled (owner 2026-11-30).
    The signal prices sells at their limits; a sell that fills lower (a re-placed limit inside the 0.3% chase)
    leaves less cash than the printed buys need, and a whole-share buy over buying power is rejected. Scales
    every buy by the same factor, floors whole-share limit quantities, and puts the leftover cash (less $1)
    into the dollar-based stub of the largest buy. Returns (new_buys, fits_unchanged)."""
    import math
    buys = [dict(o) for o in orders if o['side'] == 'buy']
    def cost(o):
        return o['quantity'] * o['limit'] if o['kind'] == 'limit' else float(o.get('dollars') or 0.0)
    need = sum(cost(o) for o in buys)
    if not buys or need <= buying_power:
        return buys, True
    f = buying_power / need
    for o in buys:
        if o['kind'] == 'limit':
            o['quantity'] = math.floor(o['quantity'] * f)
            o['dollars'] = round(o['quantity'] * o['limit'], 2)
        else:
            o['dollars'] = round(float(o.get('dollars') or 0.0) * f, 2)
    left = round(buying_power - sum(cost(o) for o in buys) - 1.0, 2)
    if left > 0:
        big = max(buys, key=cost)['symbol']
        stub = next((o for o in buys if o['symbol'] == big and o['kind'] != 'limit'), None)
        if stub is None:
            stub = dict(symbol=big, side='buy', kind='market_dollars', dollars=0.0)
            buys.append(stub)
        stub['dollars'] = round(float(stub.get('dollars') or 0.0) + left, 2)
    return [o for o in buys if (o.get('quantity') or 0) > 0 or (o['kind'] != 'limit' and o.get('dollars', 0) >= 1.0)], False


def cmd_fit_buys(buying_power, date=None):
    date = date or datetime.date.today().isoformat()
    run = _load_run(date)
    if not run:
        print(f'{date}: NO RUN FILE')
        return 1
    buys, same = fit_buys(run.get('orders_repriced') or run.get('orders', []), buying_power)   # the 15:54 limits if repriced
    print(f"buying power ${buying_power:,.2f}: " + ('the printed buys fit; place them as printed' if same
          else 'the printed buys do NOT fit; place these instead:'))
    for o in buys:
        if o['kind'] == 'limit':
            print(f"  BUY  {o['symbol']:5} {o['quantity']:>9} sh  LIMIT {o['limit']:.2f}  (~${o['quantity'] * o['limit']:,.2f})")
        else:
            print(f"  BUY  {o['symbol']:5} ${o['dollars']:,.2f}  MARKET dollar-based (regular hours)")
    return 0


def reprice_orders(orders, q_signal, q_now):
    """Owner 2026-12-17 ("add the 3:54 reprice step"): the signal prices limits from the 15:50 quotes, but they are
    placed at 15:54; on a trending day a buy limit is already behind the market (2026-12-17: SPY missed, one chase).
    Re-set every LIMIT to the fresh touch -- a sell at the current bid, a buy at the current ask -- capped LIMIT_BAND
    (0.3%) from the SIGNAL's last price, exactly as plan_orders caps it, so the decision and its price bound stay the
    15:50 ones. Quantities, market and dollar-based lines are unchanged (fit-buys resizes buys to the cash).
    A symbol without a fresh quote keeps its printed limit. Returns (new_orders, changes)"""
    out, changes = [], []
    for o in orders:
        o = dict(o)
        if o.get('kind') == 'limit' and o['symbol'] in q_now and o['symbol'] in q_signal:
            last = float(q_signal[o['symbol']]['last'])
            qn = q_now[o['symbol']]
            if o['side'] == 'sell':
                touch = float(qn.get('bid') or qn['last'])
                px = cents_up(max(touch, last * (1 - LIMIT_BAND)))
            else:
                touch = float(qn.get('ask') or qn['last'])
                px = cents_down(min(touch, last * (1 + LIMIT_BAND)))
            if abs(px - o['limit']) >= 0.005:
                capped = (px != round(touch, 2))
                changes.append(f"{o['side']} {o['symbol']} limit {o['limit']:.2f} -> {px:.2f}"
                               + (f" (touch {touch:.2f}; held at the 0.3% cap from the 15:50 price {last:.2f})" if capped else ''))
            o['limit'] = px
            o['dollars'] = round(o['quantity'] * px, 2)
        out.append(o)
    return out, changes


def cmd_reprice(inp):
    """inp: {"date", "time", "quotes": {SYM: {last, bid, ask}}} -- fresh get_equity_quotes for the order symbols."""
    date = inp['date']
    run = _load_run(date)
    if not run or not run.get('decision') or not run.get('orders'):
        print(f'{date}: no trade in the run file -- nothing to reprice')
        return 1
    new, changes = reprice_orders(run['orders'], run['quotes'], inp['quotes'])
    run['orders_repriced'] = new
    run['reprice'] = dict(time=inp.get('time'), quotes=inp['quotes'], changes=changes)
    json.dump(_ser(run), open(_run_path(date), 'w'), indent=1)
    print(f"reprice at {inp.get('time', '?')}: " + ('; '.join(changes) if changes else 'limits unchanged'))
    print('Place in this order, sells first (then fit-buys after the sells fill, then final-sweep):')
    for o in new:
        if o['kind'] == 'limit':
            print(f"  {o['side'].upper():4} {o['symbol']:5} {o['quantity']:>8} sh  LIMIT {o['limit']:.2f}  (~${o['dollars']:,.2f})")
        elif o['kind'] == 'market_dollars':
            print(f"  {o['side'].upper():4} {o['symbol']:5} ${o['dollars']:,.2f}  MARKET dollar-based (regular hours)")
        else:
            print(f"  SELL {o['symbol']:5} {o['quantity']} sh  MARKET (regular hours) -- {o['note']}")
    return 0


def final_sweep(buying_power, total_value=None):
    """Owner 2026-12-17 ("Last step should always be filled boxx with whatever cash is left"): after every order of a
    trade run has filled, the cash left (fills away from the 15:50 prices, chase re-prices, fit-buys rounding) buys BOXX
    as one dollar-based market order. Returns (dollars, reason); dollars 0.0 = nothing to place."""
    amt = int(float(buying_power) * 100) / 100          # round down to cents: never more than the cash
    if amt < CS.MIN_ORDER:
        return 0.0, f'${amt:,.2f} left: under the ${CS.MIN_ORDER:g} order minimum'
    if total_value and amt > CS.UNEXPECTED_FRACTION * float(total_value):
        return 0.0, (f'${amt:,.2f} left is over {CS.UNEXPECTED_FRACTION:.0%} of the account: an order did not fill or cash '
                     f'arrived -- do NOT sweep; report it (the next run trades it to target)')
    return amt, 'leftover cash to BOXX'


def cmd_final_sweep(buying_power, date=None):
    date = date or datetime.date.today().isoformat()
    run = _load_run(date)
    tv = (run or {}).get('total_value')
    amt, why = final_sweep(buying_power, tv)
    if not amt:
        print(f'final sweep: nothing to place ({why})')
        return 0
    print(f'final sweep ({why}): place this LAST, regular hours, before 15:59 ET:')
    print(f'  BUY  BOXX  ${amt:,.2f}  MARKET dollar-based (regular hours)')
    print('  then add its fill to the record step\'s fills')
    if run is not None:
        run['final_sweep'] = dict(dollars=amt, buying_power=float(buying_power))
        json.dump(_ser(run), open(_run_path(date), 'w'), indent=1)
        CS.log_sweep(date, float(buying_power), float(tv or 0), {'BOXX': amt}, note='post-trade leftover (final sweep)')
    return 0


def main(argv):
    os.chdir(ROOT)                # tracker logs use repo-relative paths
    if len(argv) < 2 or argv[1] not in ('signal', 'check', 'record', 'status', 'draw-orders', 'preflight', 'fit-buys',
                                        'final-sweep', 'reprice', 'quotes'):
        print(__doc__)
        return 1
    if argv[1] == 'preflight':
        return cmd_preflight()
    if argv[1] == 'quotes':
        return cmd_quotes(argv[2] if len(argv) > 2 else None)
    if argv[1] == 'final-sweep':
        return cmd_final_sweep(float(argv[2]), argv[3] if len(argv) > 3 else None)
    if argv[1] == 'fit-buys':
        return cmd_fit_buys(float(argv[2]), argv[3] if len(argv) > 3 else None)
    if argv[1] == 'draw-orders':
        return cmd_draw_orders()
    if argv[1] == 'status':
        return cmd_status(argv[2] if len(argv) > 2 else None)
    inp = json.load(open(argv[2]))
    if argv[1] == 'record':
        return cmd_record(inp)
    if argv[1] == 'reprice':
        return cmd_reprice(inp)
    return cmd_signal(inp, write=(argv[1] == 'signal'))


if __name__ == '__main__':
    sys.exit(main(sys.argv))
