# RUNBOOK — Robinhood Agentic account (576391551)

The procedure every Routine follows. **STRATEGY.md** says what the strategy is
and why; **`paper-track/live_run.py`** does every calculation; this file says
what to do, in what order. Routine prompts only point here. If this file and a
prompt disagree, this file wins; if this file and STRATEGY.md disagree on the
design, STRATEGY.md wins and the run reports the conflict.

Account `576391551` only. Everything below is US/Eastern.

## 0. Rules for every run

1. `git pull --ff-only` first. If it is not a fast-forward, stop and report.
2. **Trade what the code prints.** Never a number from prose, a past report or
   memory. Never edit `state.py`, `STRATEGY.md`, this file or a Routine from a
   run. Design changes come from the owner.
3. **Guards.** `live_run.py` exits **2** when a guard trips (weight sanity,
   circuit breaker, missing overlay input, positions outside the strategy,
   VIX data missing (owner 2026-12-23: missing data = no trade, all positions kept; a past day's late official
   close is filled from that day's own run reading and is only a note),
   signal price check: QQQ or QQEW moving more than 20% in one session, a split
   or a bad print; the owner has the split-adjusted closes put in
   `data/live_closes.csv` before trading resumes).
   Do not trade; report the guard line verbatim; it is the day's push.
   Exit **3** = market closed: say so and stop (no push, no data rows).
4. If the Robinhood tools are unavailable: do not guess prices or trade. Say
   so; the post-close run's push carries it.
5. Time matters more than prose. In the trade window do nothing but steps 1.1–1.5.
6. Commit only `data/` files the run wrote, one line per commit.
7. **Pre-committed rules (owner 2026-11-19; STRATEGY.md "Pre-committed rules").**
   - **Risk brake (automatic).** `live_run.py` halves every non-BOXX leg once the strategy NAV is 40% below its
     peak, and goes back to full size once the full-size strategy is within 20% of the peak (state in
     `data/risk_brake.json`). It prints `RISK BRAKE ON/OFF` and a push; trade the printed orders as usual.
     Never edit the brake file by hand.
   - **Pause.** While `data/trading_paused.json` exists, `live_run.py` exits 2 with `TRADING PAUSED`: trade
     nothing, lead the push with it. `live_run.py` writes the file itself when the same guard trips on 3 runs in
     a row; the monthly check writes it on a tracking breach (section 3). Only the owner deletes it.

## 1. Trade run — 15:50, Mon–Fri

1.0 **Preflight, before anything else** (owner 2026-11-30): run `python3 paper-track/live_run.py preflight`.
Exit **3** = market closed (a weekend, or the regular 15:50 run on an early-close day after the 13:00 close):
stop at once, fetch nothing and **write nothing** — on an early-close day `data/runs/in/<today>.json` holds the
12:50 run's input and must not be overwritten. Exit 0: carry on with 1.1; its `QUOTES:` line is the symbol list for 1.1. (Holidays still exit 3 at 1.3.)

1.1 **Fetch** (four calls, nothing else):
- `get_equity_quotes` for the symbols on preflight's `QUOTES:` line (`live_run.py quotes` prints the same list): normally `QQQ QQEW SPY TQQQ QLD VIXY SQQQ BOXX VTI RSP` (RSP from 2026-12-31: half-risk rule in D, `rsp_rule.py`; read only in state D, where a missing RSP price is a guard), plus one ranked backup core ticker (IWB, then SCHX VV VONE ITOT SCHB) once the rotation is active -- VTI or a backup held, SPY inside a wash window, or the last core open not SPY (owner 2026-12-18). A held backup is quoted too. (XLU retired 2026-12-18: no quote, no close) (the core trades SPY from 2026-11-20, SPMO before, and rotates to VTI for wash sales from 2026-12-17, see 2.3b-core; the volatility sleeve trades VIXY from 2026-11-11, VIXM before)
- `get_index_quotes` for VIX, id `3b912aa2-88f9-4682-8ae3-e39520bdf4db`
- `get_equity_positions` and `get_portfolio` for `576391551`
- `get_equity_historicals` for `["QQQ"]`, interval `30minute`, start_time `<today>T14:30:00Z` (regular session):
  `qqq_high` = the largest `high_price` across today's bars. Since 2026-11-17 the D gate reads the
  15:50 price only (L1 switched off, owner); the high is still logged so `l1_tracker.py` can follow L1 on
  paper. If the call fails, omit `qqq_high`; the run is unaffected.

1.2 **Write** `data/runs/in/<today>.json`:
```json
{"date": "<today>", "time": "<HH:MM ET>",
 "quotes": {"<SYM>": {"last": <quote.last_trade_price>, "bid": <bid_price>, "ask": <ask_price>,
                      "close": <close.price>, "close_date": "<close.date>",
                      "last_trade_date": "<date of venue_last_trade_time, ET>"}, "...": "all 9"},
 "vix": <VIX value; null if the tool returned none: the run then stops with VIX DATA MISSING, never type a guess>,
 "qqq_high": <QQQ intraday high so far, from the historicals call>,
 "positions": {"<SYM>": <quantity>},
 "idle_cash": <portfolio cash>, "total_value": <portfolio total_value>}
```

1.3 **Run** `python3 paper-track/live_run.py signal data/runs/in/<today>.json`.
It prints the readings, the target, the held weights, the drift, the decision and
the orders. It also writes `data/runs/<today>.json`, which every later step reads.

1.4 **If `DECISION: TRADE`:** place the printed orders, in the printed order (sells first).
- **Reprice at 15:54 first** (owner 2026-12-17). At 15:54 (12:54 on early-close days), before placing anything:
  `get_equity_quotes` for the symbols in the orders, write `data/runs/in/<today>-reprice.json` =
  `{"date": "<today>", "time": "<HH:MM ET>", "quotes": {"<SYM>": {"last": .., "bid": .., "ask": ..}}}` and run
  `python3 paper-track/live_run.py reprice data/runs/in/<today>-reprice.json`. It resets each LIMIT to the fresh
  touch (sells at the bid, buys at the ask), capped 0.3% from the 15:50 price; quantities stay as printed. **Place
  the orders it prints instead of the signal's.** `fit-buys` then uses the repriced buys. If the quote call fails,
  place the signal's orders as printed.
- `LIMIT` lines are whole-share marketable limits. Never chase more than 0.3% beyond the printed limit.
- `MARKET dollar-based` and `MARKET` stub lines are regular-hours market orders.
- If a buy exceeds buying power, wait for the sells to fill.
- **Size the buys to the cash the sells left** (owner 2026-11-30). Once every sell has filled, read
  `buying_power` (`get_portfolio`) and run `python3 paper-track/live_run.py fit-buys <buying_power>`. If it says
  the printed buys fit, place them as printed; otherwise place the resized buys it prints instead (a sell that
  filled under its limit, e.g. after a re-placed limit inside the chase, leaves less cash than the signal assumed).
- Target 15:54–15:57; never place after 15:59. **Early-close days** (13:00 close, `live_run.EARLY_CLOSES`):
  the trade run fires at 12:50 instead; target 12:54–12:57, never after 12:59. The 15:50 run then exits 3.
- **Last step: leftover cash to BOXX** (owner 2026-12-17). Once every order has filled (or been finally cancelled),
  read `buying_power` (`get_portfolio`) and run `python3 paper-track/live_run.py final-sweep <buying_power>`. Place the
  one dollar-based BOXX buy it prints, before 15:59 (it prints nothing under $1, and refuses when over 20% of the
  account is left: that means an order did not fill, so report it instead). Add its fill to the record step's fills.
- **VIXY trades in regular hours only on Robinhood (like VIXM before it).** It must fill in this window; if it cannot, it waits for the next open; report that.
- **Gross cap 2.0x (2026-11-11):** `live_run.py` already applies it; trade the printed orders as they are.

**If `NO TRADE`** and an idle-cash sweep is printed, place those dollar-based buys. Otherwise do nothing. The sweep puts ALL idle cash of $1 or more into BOXX (owner 2026-12-17; `cash_sweep.py`), unless a deposit plan is active or the cash is over 20% of the account (then ask the owner).

1.5 **Stop.** Fills, records, report and push all belong to the post-close run.
Only after the orders are placed: one short line to the session ("traded / no trade, why").

## 2. Post-close run — 16:10, Mon–Fri

2.1 **Holiday check.** Read the QQQ quote. If today did not trade, stop; send no push.

2.2 **Did the trade run finish?** Run `python3 paper-track/live_run.py status`.
- **Run file present:** pull today's agentic orders with
  `get_equity_orders(account_number, created_at_gte=<today 00:00 UTC>, placed_agent='agentic')`.
  Any order rejected, cancelled or partially filled, or a leg still off target, means finishing the rebalance now.
  To see what is left without overwriting the trade-run record, refetch per 1.1 into
  `data/runs/in/<today>-check.json` and run `live_run.py check <that file>`.
- **No run file, or a non-guard failure:** that is the FALLBACK. Refetch per 1.1 and run
  `live_run.py signal` on it; it computes on the close. Then place the orders.
  - After 16:00, extended hours: WHOLE-SHARE limit orders only, `market_hours='extended_hours'`, at most 0.3% through the touch.
  - Fractional stubs and every VIXY (or legacy VIXM) line wait for the next regular session. List them in the push.
  - Lose the overnight, never the signal.
- **Guard tripped in the trade run:** do not override it. It leads the push.

2.3 **Record.** Write `data/runs/in/<today>-record.json`:
```json
{"date": "<today>", "closes": {"<SYM>": <last_trade_price now, for every symbol `live_run.py quotes` prints (QQQ QQEW SPY TQQQ QLD VIXY SQQQ BOXX VTI RSP, plus any backup core ticker), plus SPMO for the shadow tracks>},
 "fills": [{"symbol": "...", "side": "buy|sell", "quantity": <cumulative_quantity>, "price": <average_price>}],
 "realized": [{"symbol": "SPY|VTI|<backup>", "realized_gain": <realized_gain>}],
 "session_lag": 0, "total_value": <get_portfolio total_value>}
```
- `realized` (core rotation, from 2026-12-17): on a day with any SPY or VTI sell, one row per such trade from
  `get_pnl_trade_history(account_number='576391551', span='day', asset_classes=['equity'])`. Without it `record`
  refuses (exit 2) and writes nothing; add it and re-run. Omit the key on days with no core sell.
- `fills` lists every agentic order filled today. Use `session_lag` 0 when the fill was on today's signal, even after the close.
- Run `python3 paper-track/live_run.py record data/runs/in/<today>-record.json`.
- It logs the fills and their slippage, the NAV row and drawdown, the shadow tracks with the trim-v2 revert rule,
  and the breadth log on D days. It prints any funding push.

2.3c **SQQQ on breadth-gated D days (owner 2026-12-18, from the 2026-12-18 run; `state.sqqq_gate_active`).** On a
day whose macro and effective state are both D and whose breadth pct is under 0.20 (the breadth half of the D gate),
25% of the account moves from BOXX into SQQQ; it leaves when that stops being true. **Either-or** (owner 2026-12-18): SQQQ is never held with a long equity leg (core, TQQQ, QLD, QQQ); if one is on, the longs win and SQQQ is 0. The VIXY sleeve and BOXX are not long equity legs. The signal handles it (7 legs since XLU was retired,
SQQQ before BOXX; a change counts as a regime change, so it always trades); place the orders as printed. SQQQ trades
in extended hours too, but follow the normal window. Dashboard: add an SQQQ row when it is first held.

2.3b-core **Core rotation SPY/VTI for wash sales (owner 2026-12-16, from the 2026-12-17 run; `paper-track/core_rotation.py`).**
The core leg opens (from zero) in SPY unless SPY had a loss sale in the last 30 calendar days, then in VTI (and back to
SPY once its window has passed). While a core ticker is held, adds and trims trade that ticker; the run never switches
a held lot and never holds both (both held is a guard). If both had a loss sale inside 30 days the older one is used
and the run says the buy washes. The signal prints which ticker it uses (`note: core opens in VTI: ...`) and the
orders name it; place them as printed. Loss sales are logged in `data/core_rotation.json` by `record` from the
`realized` rows (2.3). VTI tracks a different index (CRSP US Total Market) from SPY (S&P 500); whether the two are
"substantially identical" has never been ruled on. Dashboard: name the held core ticker in the positions table.
Wash sales count across all the owner's accounts: VTI must not be traded elsewhere. The Public strategy's rotation
sleeve traded VTI until 2026-12-17, when the owner swapped it for DVY ("dvy for vti"); its last VTI sales (2026-12-01)
were gains, so nothing is open.
**Ranked backups (owner 2026-12-18, "rank these as backup").** If SPY and VTI are both inside a wash window the core opens
in the first clear backup, in order IWB (Russell 1000), SCHX (Dow Jones US Large-Cap), VV (CRSP Large Cap), VONE
(Russell 1000), ITOT (S&P Total Market), SCHB (Dow Jones US Broad); all ~51% / 2.09 / -16.8% as the core
(research_notes/core_2026_12). Only if every one is blocked is the oldest loss reused. A backup is quoted only once the
rotation is active (1.1). None of these may be traded in the owner's other accounts.

2.3a **Core is SPY (owner 2026-11-19, from the 2026-11-20 run).** The core leg (`state.CORE_INSTRUMENT`) is SPY.
Any SPMO left in this account is outside the strategy: `live_run.py` raises the positions guard. Never buy SPMO here:
the owner's IRA holds SPMO, and the switch removes the wash-sale overlap.

2.3b **Simple-rule yardstick (owner 2026-11-19).** Run `python3 paper-track/simple_sp_track.py`. It rebuilds
`data/simple_sp_paper.csv` (2x S&P above SPY's 200-day, T-bills below; paper only, nothing traded) and prints two
lines: the yardstick's holding and NAV since 19 Nov 2026, and the IRA SPMO buy window. Commit the CSV with the
day's data. Put both lines in the Friday weekly report; add nothing to the daily push. If Yahoo fails, say so and
carry on.

2.4 **Fridays only** (when Friday is a market holiday, do them on the week's last trading day instead, e.g. Thu 24 and
Thu 31 Dec 2026). Do these before the dashboard:
- **Weekly report.** Append one entry, newest at top, to `https://claude.ai/artifact/65u1kZeRoYha2Amps9mESw` from the week's
  `data/runs/*.json` files. It covers:
  - state, trim, D gate, D ladder zone (D1/D2/D3, on D days; note a day the ±0.5% buffer held the zone —
    `live_run.py` prints "held by the +/-0.5% buffer; plain reading …") and VIXM readings
  - each day's decision and trades, with slippage
  - realized P&L split usable / wash-sale-deferred, via `wash_sale.flag_wash_sales(trades, require_buys=True)`.
    The trade list comes from `get_pnl_trade_history` plus the BUYS from `get_equity_orders`, filled, from 30 days before the earliest loss sale.
  - drawdown
  - **tax-year capital gains** (owner 2026-11-11: this account is taxable and the owner offsets it with
    tax-loss harvesting elsewhere, so the aim is to keep its net gain low and visible). One small table for the
    calendar tax year to date: realized gain/loss from `get_realized_pnl` span `ytd`, once with `asset_classes=['equity']` and once with
    `['option']` (this account had $2,181 of option losses in Jul–Aug 2026, before the strategy; owner 2026-12-01), shown as two rows; the wash-sale-deferred part
    (from the `wash_sale.flag_wash_sales` line above) and so the estimated reportable net; short- vs long-term
    where `get_equity_tax_lots` / the trade history shows the term; unrealized gain/loss on open lots
    (`get_equity_tax_lots` per held symbol against Friday's close), noting any deferred loss sitting in a lot's
    basis that the next sale will release. Add the change since last Friday, and the 2027 projection range from
    `paper-track/research_notes/tax_2026_11/` until January, then the projection for the year in progress.
    Robinhood's numbers are before its own wash-sale adjustments; say so. Not tax advice.
    **K-1 split** (owner 2026-11-17): VIXY and VIXM (and VIXM before them) are ProShares Trust II commodity
    pools that issue a Schedule K-1, not a 1099-DIV; their futures gains pass through as roughly 60% long-term /
    40% short-term whatever the holding period. In the table, show the VIXY+VIXM realized gain/loss on its own
    row with that 60/40 estimate beside it, every other symbol as short-term, and the netted total under both
    views (all short-term as Robinhood reports it, and the K-1 estimate). Say that the true split comes on the
    K-1s in mid-March and that the 1099-B for these funds needs the K-1 basis adjustment. The owner is in New
    York City: state and city tax treat all capital gains as ordinary income, so the 60/40 saving is federal
    only.
    **Lot method: Highest cost** (owner 2026-11-27, set in the Robinhood app under Tax lots disposal method
    for this account only). Sells dispose of the highest-cost lots first, so the run places orders without
    `tax_lots` and never picks lots by hand. When estimating a sale's realized gain, use the highest-cost open
    lots from `get_equity_tax_lots`, not `average_buy_price` (e.g. 2026-11-27: 259 QQQ sold from the $647.22 lot
    for +$55.49, where the $634.47 average would have suggested about +$3,370).
  - **Frec tax-loss offset** (owner 2026-12-23: Frec is the account whose harvested losses offset this account's gains; "let me
    know if the rate of tax loss is behind, I can upgrade to long short"). Read-only, through the Frec connector
    (`retrieve_frec_account_data`): get the clearing account id and each direct index's `status` / `strategyType` / `leverage`
    from `user { clearingAccounts { ... } }`, the value from `clearingAccountPortfolioAggregates`, and `realizedLotsSummary(input:
    {fromDate, toDate})` `netRealizedGainLoss` for the year to date, the pace window and the week. Strategy side:
    `get_realized_pnl` for this account, all asset classes, over the same dates (`start_date` / `end_date`). Write the input JSON
    in the scratchpad and run `python3 paper-track/frec_offset.py <file>` (its docstring defines the fields and the pace window;
    long-only from the 2026-12-22 transition). Report a small table: Frec losses this week and this year, the harvest rate, strategy
    gains this year, the loss carried in (owner 2026-12-23: until they give the filed figure at tax time, use the two-account estimate and mark it
    provisional, `"carry_provisional": true`: Frec's 2026 `netRealizedGainLoss` plus this account's 2026 realized P&L, all asset
    classes, both for 1 Jan - 31 Dec 2026, less the loss carried from 2025 into 2026 (from the owner's 2025 return, given
    2026-12-23; the amount is in the weekly report's Frec table from the 24 Dec entry on, not here); if the total is a loss,
    carry = its size less $3,000. Re-query both each time. It is
    too high if other accounts had net gains; when the owner gives the filed figure, use that and drop the flag), cover, projected cover, and the
    status. On BEHIND or FALLING BEHIND put it at the top of the entry and lead that day's push with `FREC <status>, cover <$>`; say
    that long-short is the owner's option and what it costs. Other accounts' gains count for tax year 2026 only (owner 2026-12-23).
    Never change anything at Frec. These figures go in the weekly report only: never under `data/`, in a commit or on the
    dashboard (its link is public). If the connector is unavailable, say so in the entry and carry on.
  - **December year-end wash check** (owner 2026-11-11; every Friday report from the first Friday of December
    through the last Friday of January). List each loss sale in the prior 30 days that is still open to a wash
    (symbol, date, shares, realized loss, the date its 30-day window closes) and say, for each, whether the
    current target holds or would buy that symbol, so a re-buy would push the loss across the year boundary
    (a December loss washed by a January buy lands in the next tax year). Flag any such loss above $5k at the
    top of the entry. Report only: the run still trades exactly the printed orders; the owner decides whether
    to ask for a substitute (research: `research_notes/tax_2026_11/`, December-only substitute rules rejected).
  - the shadow-track summary line and verdict
  - the standing limitations (STRATEGY.md "Known limitations")

  Read the artifact first (action `read`), then edit surgically. Layout since the 2026-12-23 redesign: insert the new entry's flat
  `<section>` blocks, unchanged in form (`.verdict` with eyebrow, h2, "Mon 14 Dec: ..." narrative, tiles; then the `.rule` sections), before the first
  `<section style="margin-top:0">`; the page script opens the newest, folds the rest and draws the masthead. Update the three `.meta` lines and
  replace the `const WEEKS = [...];` line with the output of `python3 paper-track/weekly_bars.py <last session of the week>`. Refresh the
  VIX / VIX3M chart (owner 2026-12-24) in the saved page: `python3 paper-track/vix_ratio_chart.py <last session of the week> <saved page>`. Keep
  the tile names "Account value", "Strategy, week" and "Realized, week".
- **Top-N paper mark.** Run the paper-only top-5/10/15 momentum mark per the docstring of
  `paper-track/topn_momentum_track.py`. Commit `data/topn_momentum_*`. It never touches the live book.

2.5 **Dashboard.** Update `https://claude.ai/artifact/HoxQpURsWcALzFG7hGr5ck`.
- Read it first, then edit the saved `index.html` surgically. Use figures from today's run file and the record output only.
- Derived figures (moving averages, state lines, positions table): `python3 paper-track/dashboard_figures.py <today> SYM=qty@avg_cost ...`.
  Copy the saved page into the scratchpad and change it with the Edit tool (pre-approved), then publish with the Artifact tool.
  No inline `python3 -` scripts: they are not pre-approved and stop an unattended run at a permission prompt.
- **Daily checklist** (owner 2026-11-20, after a full review; every item, every trading day, whether or not the run traded):
  (Layout since the 2026-12-23 redesign: cobalt header with the headline, account value, return stats and chart; the long notes, the
  archive sections and the daily log sit in `<details>` folds. All strings below are still in the page once. The headline, the price
  ladder, the held/target bars and the month table are drawn by the page script from `CUM`, the regime card's "Next: ... below about
  $x ...; B above about $y; A above about $z" sentence, the close/50d/200d line, `legs` and `cum-months`, so keep those wordings.)
  1. As-of line: weekday + date, state and day count, the legs on, the weights; "next trade run" date; "unattended runs completed ... <today>".
  2. Account value card: value, time, NAV index and day return, drawdown, QQQ day move, what traded.
  3. Regime state card: day count, effective state, overlays on/off with their readings, breadth, the "Next:" levels.
  4. Realized vol card: estimator %, multiplier, sleeve status with VIX / VIX3M / ratio, VIXY move, VIX-panic status.
  5. Drift card: drift %, traded / no trade pill, held vs target weights, idle cash, fills.
  6. Cumulative return: **all four** stat blocks (`cum-s` strategy, `cum-q` QQQ, `cum-p` SPY, `cum-m` SPMO) with their sub-lines, the `CUM` line, the month line.
  7. Target vs held: the note (state, legs, held date, idle cash), the `legs` array in the script (target and held, every leg), the legend date.
  8. QQQ vs SMA card: close / 50d / 200d, the regime strip label if the state changed, the distance and threshold sentence.
     Then the VIX / VIX3M chart (owner 2026-12-24): `python3 paper-track/vix_ratio_chart.py <today> <saved page>` rewrites its `const RATIO`
     line in place (closes, VIXY held spells, buy and calm-sale levels, backtest spells); if it reports no reading for today, leave the chart as it is and say so.
  9. Yearly bars (`dashboard_years.py`, below).
  10. Positions: the note (close date, target, tax-year realized from `get_realized_pnl` span `ytd`), every row's qty / avg / price /
      value / weight / unrealized, the total row.
  11. Footer: prepend today's line to the daily log; "State run lengths ... through <today>"; the NAV index sentence; the
      "QQQ price return ... 2026 to <today>" and "live since 31 Aug: <x> to <today>" figures.
  **On a day with any sell:** the Realized column (below) and the "Realized P&L, last 3 months" table (Robinhood monthly buckets,
  `get_realized_pnl` span `all`, equity: the last three buckets, a last-3-months total and the all-time total; label the current month "<Month> so far (last sale <date>)").
  **On a state change:** move `class="live-state"` in the six-states table to the new state's row.
  **On a design or instrument change (owner decisions only):** the as-of design text, the six-states table rows, "Live design, at a
  glance", the research notes. Never from a run.
  **Before publishing:** search the page for the previous session's date (e.g. "19 Nov") and its NAV figure, and fix any hit that is
  not part of the dated footer log.
- **Realized column in the positions table** (added 2026-10-22, owner): on a day with any sell, refresh it from
  `get_pnl_trade_history(account_number='576391551', span='all')`: per-symbol sums of `realized_gain` for SPMO, QLD,
  TQQQ, VIXM (sleeve until 2026-11-10), VIXY (sleeve from 2026-11-11), QQQ (deep-E leg, from 2026-11-11), BOXX; the "closed earlier" row is everything else (gold, the 31 Aug stock mirror, pre-strategy trades);
  the total must equal `get_realized_pnl(span='all', asset_classes=['equity'])['total_returns']`. Sum in code, never
  by hand. Robinhood's figures are before wash-sale deferral; keep the note saying so.
- **Cumulative return section** (added 2026-10-22, owner): `dashboard_figures.py` prints a `cumulative since ...` block.
  Replace the whole `const CUM = [...];` line in the page script with the printed one; set the four figures
  (`id="cum-s"`, `cum-q`, `cum-p` = SPY, `cum-m`, sign class `pos`/`neg`), their sub-lines (NAV and distance from its high;
  strategy vs QQQ, vs SPY and vs SPMO in points) and the month line (`id="cum-months"`) from the same block.
- **Yearly backtest bars** (card "Design of 11 Nov ... real instruments by year, daily"; owner 2026-11-20: update daily).
  Run `python3 paper-track/dashboard_years.py` (research harness, reads `data/`, writes nothing, ~3 s). It prints three lines:
  replace the whole `const years = [...];` line of the page script with the `YEARS` line (without the `YEARS ` prefix), and
  the inner text of `<span id="yr-asof">` and `<span id="yr-full">` with the `ASOF` and `FULL` lines. If it raises (stale
  research data: a price, VIX or T-bill file more than a few sessions behind), leave the bars as they are and add one
  line to the push: "yearly bars not updated: <first line of the error>". Never edit the research data by hand from a run.
- Leave the other backtest charts alone.

2.6 **One push** per trading day: `PushNotification`, proactive, one line, at most about 250 characters, figures only.
- **Lead with whatever needs the owner:**
  - a guard trip, or a missed or fallback run, naming any legs that wait for the open
  - ~~a funding trigger~~ — removed 2026-10-19 (owner); `live_run.py` no longer prints one
  - a regime shift
  - a REVERT or AFFIRM verdict
  - missing records
  - a long-term buy level (below)
- **Then the shape:** `Agentic $X (±$Y / ±Z% strategy) · <eff> <split>, drift d% · <traded …|no trade> · VIXM <in/out/latch> · DD -x% · recorded`.
- **Long-term line: RETIRED 2026-10-19** (VTI/VXUS sold; `longterm_watch.json` has `retired`). Skip the two bullets below while `retired` is set.
- **Long-term line.** `data/longterm_watch.json` holds VTI and VXUS entries in the owner's account ending 6826, which is READ-ONLY.
  - Add `LT: VTI ±a%, VXUS ±b% vs entry`.
  - When a level not yet in `reached` closes at or below, lead with `BUY-MORE LEVEL …`, append it to `reached`, and commit.
- If a re-fire finds today's push already sent, send nothing.

2.7 **Commit** the run's `data/` files: `<today>: <eff state>, <traded|no trade>, NAV ±x%`.

## 3. Monthly check — 1st of the month, 10:00

This is not a strategy review and changes nothing.
- **Compare.** The account's time-weighted return since the last check (deposits removed) against `data/live_nav_index.csv`.
- **Holdings.** Every `data/runs/*.json` against its record:
  - a regime change not traded in the same session is MATERIAL
  - drift above 5% not traded by the next session is MATERIAL
- **Fills.** `fill_quality.summarize()` against the 4bp cost model.
- **D gate on the day's high (L1, off since 2026-11-17, followed on paper).** Run `python3 paper-track/l1_tracker.py` and copy its table into the report: the sessions where the gate would have opened on the day high while the 15:50 price kept it shut, and what QQQ did after 1, 5 and 20 sessions. Report it; change nothing.
- **Report.**
  - Gap within about 1.5pp per month or 3pp cumulative, and nothing material: one paragraph.
  - Otherwise: find the dates, check the Routines' `last_run`, and report the cause. Change nothing.
- **Pause on a tracking breach (owner 2026-11-19; reworded 2026-12-18, owner "reword").** "The model" is
  `data/live_nav_index.csv`: the return of the targets each run actually computed, on the 4pm closes. It is fixed at
  the time and never re-run, so later design changes do not move it (the research backtests do; they are not this
  benchmark). "Live" is the account's time-weighted return with deposits and withdrawals removed
  (`data/transfers.csv`). Each check records the month's gap (live minus model, in pp) in the report; the
  **cumulative gap** is the sum of those monthly gaps from the December 2026 month on (first measured at the
  2027-01-01 check). The gap is costs, fills away from the closes, idle cash and missed or late trades. If the
  cumulative gap reaches **−3 pp or worse**, write
  `data/trading_paused.json` = `{"since": "<today>", "reason": "tracking breach: live <x>% vs model <y>% since <date>"}`,
  commit it, and push "TRADING PAUSED: tracking breach …". The owner investigates and deletes the file to resume.
- **Strategy review flag (owner 2026-11-19).** Once 3 years of live NAV exist (from 2029-09), report the rolling
  3-year return of `data/live_nav_index.csv` against the T-bill return over the same window. Below cash: say
  "STRATEGY REVIEW DUE" at the top of the report and in the push. This is a decision for the owner, not an action.

## 5. Morning brief — about 10:00, Mon–Fri (owner 2026-11-19)

Read-only. Never place, modify or cancel an order, and write nothing under `data/`.
5.1 **Fetch** the first three calls of 1.1 (quotes for the list `python3 paper-track/live_run.py quotes` prints, plus SPMO, VIX, positions/portfolio for `576391551`),
    and `get_index_quotes` with symbols `["SPX"]` for the S&P 500 level. The S&P 500 is reported only, not used by the rules.
    If QQQ's last trade is not today: market closed, stop, no push.
5.2 **Write** the 1.2 JSON (with `"time"`, SPY in `quotes`, `"spx": <SPX value>`, no `qqq_high` needed) to `/tmp/morning_<today>.json`, not `data/`.
5.3 **Run** `python3 paper-track/morning_brief.py /tmp/morning_<today>.json`. It runs `live_run.py check` on
    the morning price (what 15:50 would do if QQQ closed here), then the same live rules with QQQ moved
    −8%..+8% and VIX from 12 to 40, and prints where the target would change.
5.4 **Push** exactly one notification: the script's `PUSH:` line exactly as printed (it is kept under 200
    characters, because longer pushes are truncated or dropped on phones). Add nothing to it. If a guard trips or the tools are
    unavailable, push that instead. This push is separate from the post-close run's one push.

## 4. Schedule, sessions, recovery

- **Routines.** Trade run `50 15 * * 1-5`, post-close `10 16 * * 1-5`, morning brief `57 9 * * 1-5`, monthly `0 10 1 * *`, all `CRON_TZ=America/New_York`.
  US daylight-saving changes need no edit.
- **Session.** They fire into the lean runner session, not the owner's long conversation session.
- **Missed trade run.** The post-close run's fallback (2.2) catches it. A missed post-close run is caught by the next trade run:
  `live_run.py` fills price gaps from Yahoo and recomputes a missing prior-day target.
  Run `record` for a missed date by hand if its NAV row matters.
- **Rollback.** The pre-2026-10-08 prompts are saved in `paper-track/trigger_prompts/archive-2026-10-08/`.
  Re-creating the old Routines from them restores the old workflow exactly. `state.VIXM_OVERLAY_ENABLED = False` removes VIXM alone;
  `state.DEEP_E_ENABLED = False` removes the deep-E QQQ leg alone (2026-11-11).
- **Early closes (added 2026-11-19).** NYSE closes at 13:00 on the day after Thanksgiving and some Christmas
  Eves (2026-11-27, 2026-12-24, 2027-11-26). One-shot Routines fire the trade run at 12:50 ET on those dates, into
  the same runner session; the regular 15:50 run exits 3 (`EARLY_CLOSES` in `live_run.py`); the 16:10 post-close
  run is unchanged and is the fallback if the 12:50 run was missed. Each December, add the next year's early
  closes to `EARLY_CLOSES` and create their 12:50 one-shot Routines.
- **Same account, other Routines.** The 0DTE/7DTE options Routines also name this account. They are dry-run.
  If they ever go live, their buying power must be fenced from this strategy first.
