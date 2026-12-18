# Public.com taxable account (5OG87042) — trend + rotation strategy

> **RETIRED 2026-12-18.** Owner: "sell the holdings and retire this strategy". At 09:44 ET the strategy's 111.448 DVY
> (at $149.11) and 415.0146 BOXX (at $119.4701, highest-cost lots first) were sold; the autopilot's 17.67 BOXX and its
> stocks were not touched. Final value $66,206.96 in cash against $64,862.99 put in: +$1,343.97, +2.07%, over four
> weeks (live 2026-11-20 to 2026-12-18); the same deposits in SPY would be worth $65,087.60. Realized in 2026:
> $1,341.92, all short-term (VTI 565.02, DBC 429.32, BOXX 134.61, SSO 111.55, DVY 101.42). `config.json` has
> enabled=false and the four scheduled tasks are disabled (not deleted). The proceeds sit as account cash, no longer
> tracked by any strategy. Nothing below is in force; it is kept as the record.


Status: **LIVE since 2026-11-20** with $15,000, 2% trend band, SSO volatility target 30% (`data/public/config.json` `enabled=true`, `max_capital` 15000). Owner request 2026-11-19. Separate from the
Robinhood Agentic strategy (STRATEGY.md) and the IRA (buy-and-hold SPMO).

## Rules
- **Trend sleeve, 50%.** SSO (2x S&P 500) while SPY's dividend-adjusted price is above its 200-day average, with 2.5%
  hysteresis (in above +2.5%, out below -2.5%; owner 2026-12-09; 2% from 2026-11-20, 1% before); otherwise IEF (7-10 year Treasuries). Read daily at 15:50.
  **Fallback filter (owner 2026-11-19):** IEF is held only if its 6-month total return at the last completed
  month-end beats T-bills, the same test the rotation uses; otherwise the trend half sits in BOXX.
  **(Share raised from 25% to 50% on 2026-11-24, see the last section.)** **VIX-panic leg (owner 2026-11-20):** while the trend is off and the VIX latch is on (a close at or above 30 turns it
  on, a close below 25 off), 25% of the trend half is 1x S&P: SSO 6.25% of the strategy, fallback 37.5%, BOXX 6.25%.
- **Rotation sleeve, 50%.** The 2 strongest of DVY, EFA, EEM, TLT, GLD, DBC by 6-month total return (VNQ dropped 2026-12-08; DVY took VTI's place 2026-12-17, owner; see the last sections) at the
  last completed month-end close, 25% each. A pick that does not beat T-bills (BOXX) over those 6 months is held in
  BOXX. Changes trade at the first 15:50 run of the new month.
- **Trading.** Trade only when a target holding is missing, a non-target holding is still held, or L1 drift is
  above 20%. No calendar rebalancing (fewer taxable sales). Fractional-share limit orders (4 decimals), at most 0.3% through the touch.
- **Scope.** The strategy manages only its ten tickers plus positive cash. Every other position in the account
  (the existing individual stocks) is ignored. `max_capital` in the config caps what it deploys.

## No wash-sale overlap
Its tickers (SSO IEF DVY EFA EEM TLT GLD DBC BOXX; VNQ until 2026-12-08, VTI until 2026-12-17, when the Robinhood side took VTI and it became reserved here) share none with the Robinhood strategy (SPY TQQQ QLD QQQ VTI
VIXY XLU; SPMO until 2026-11-19) or the IRA (SPMO), except **BOXX, the cash fund, shared on purpose** (owner
2026-11-19): BOXX almost never sells at a loss, a washed loss between two taxable accounts is only deferred, and
its return is a capital gain that the owner's capital losses can offset (T-bill interest cannot be, beyond $3,000 a
year). In the backtest the cash slot was used in 14 of 232 months, 6 months at most, about 2% of the account on
average. The 8.5 BOXX shares already in the account (~$1,013) now count as strategy capital. SPY is read as a signal and never traded here; the code
refuses to run if the account holds a reserved ticker. SSO and VTI track the S&P 500 x2 and
the total US market: different securities from SPY, generally not "substantially identical", but the IRS has not
ruled on it; a cautious reading avoids harvesting an SSO/VTI loss in a week the Robinhood account buys SPY.

## Evidence (`public-strategy/backtest.py`, pre-registered, Jul 2007 - Nov 2026, adjusted closes, 5bp/side)
| | CAGR | Sharpe | Max DD | Worst year |
|---|---|---|---|---|
| Combined 50/50 | 12.3% | 0.77 | -22.8% | -16.9% (2022) |
| Trend sleeve alone | 12.8% | 0.63 | -37.9% | -26.3% |
| Rotation sleeve alone | 10.6% | 0.72 | -19.9% | -8.3% |
| SPY buy & hold | 10.5% | 0.61 | -55.2% | -36.8% |
2007-2015: 9.7% / 0.61 vs SPY 5.7% / 0.36. 2016-2026: 14.4% / 0.91 vs 14.4% / 0.85.
These figures include the fallback filter and the VIX-panic leg (filter alone: 12.0% / 0.75 / -22.9%, 2008 +17%). Before it (always IEF): 12.0% / 0.75 / -26.7%, worst year -23.5%, 2008 +22%;
the research sections below that say "current" were run before the filter.
After federal tax (38.8% short-term, 18.8% long-term, paid yearly): **9.3%** vs SPY buy & hold **9.2%**: in a
taxable account the return ties the index; what it buys is the drawdown (-23% vs -55%; +15% in 2008) and a
0.58 daily correlation to the Robinhood strategy. Behind SPY in 2010, 2015 (-16% vs +1%), 2019, 2022, 2023, 2026.
Differences from the backtest when live: rotation changes trade one session after month-end.

## Running it
`public-strategy/public_run.py` does every calculation; RUNBOOK-PUBLIC.md has the steps (10:00 brief, 15:50 trade
run). Go-live needs: capital in the account (it is currently all individual stocks with negative cash), the owner
setting `enabled=true`, and two scheduled tasks in a session that has the Public connector.

Dashboard: https://claude.ai/artifact/Ut3LWwtHC9ztXDCviogdZK (five attached CSV files: status, holdings, stats, years, nav; regenerate from `public_run.py` and `backtest.py`).

## Rotation check day: stays on the last session of the month (tested 2026-11-19)

The rotation check was moved 0 to 20 trading days after month-end (`public-strategy/research_notes/rebalance_day.py`,
results in `rebalance_day.txt`). Across the 21 days the combined strategy returned 9.9% to 12.3% a year (mean 11.2%,
Sharpe 0.63 to 0.76). Month-end (12.0%, 0.75) is near the top; mid-month (days 8 to 12) averaged 10.9% and 0.68 and was
not better in either half. The spread between neighbouring days is noise, so the honest expectation is the mean, about
11%, not the month-end 12.0%. No change.

## Rotation check frequency: stays monthly (tested 2026-11-19)

Weekly, two-weekly and daily rotation checks, all with a 126-trading-day lookback
(`public-strategy/research_notes/rebalance_weekly.py`, results in `rebalance_weekly.txt`): 10.9% to 11.4% a year and
Sharpe 0.69 to 0.71 against 11.1% and 0.70 monthly on the same lookback; after tax 8.2% to 8.6% against 8.6%. Weekly
makes 14 to 15 rotation changes a year against about 6. No gain for more than twice the trading. No change.

## Rotation cash rule: unchanged (tested 2026-11-19)

The rotation already goes to the cash slot when a pick fails to beat T-bills over 6 months. Removing the rule, and five
stricter versions (above own 200-day average; beat T-bills by 2 or 5 points; at least 3 or 4 of 7 funds beating
T-bills), are in `public-strategy/research_notes/cash_rule.py` and `cash_rule.txt`. The current rule has the best
return, Sharpe and maximum drawdown of the seven (12.0% / 0.75 / -26.7%); stricter rules hold 6% to 36% cash and return
10.4% to 11.6%. No change.

## Rotation lookback: stays 6 months (tested 2026-11-19)

Lookbacks of 1, 3, 6, 9 and 12 months and six blends (`public-strategy/research_notes/lookback.py`, `lookback.txt`).
Combined strategy: 10.1% to 12.0% a year, Sharpe 0.66 to 0.75; 6 months is joint best (12.0% / 0.75) and no blend beats
it before tax (the 3/6/12 blend is 0.4pp better after tax, within noise). Caution recorded: the rotation half alone
shows a -19.9% maximum drawdown at 6 months but -23% to -38% at every other setting, so the 6-month figure is partly
luck; plan on the rotation half being able to fall 30% or more. No change.

## Rotation scoring system: not adopted, close call (tested 2026-11-19)

Owner's idea: score each fund on several lookbacks with 6 months weighted most. Seven weightings, each as a weighted
return over T-bills and as a weighted rank (`public-strategy/research_notes/score.py`, `score.txt`). All 14 land at
11.4% to 12.4% a year and Sharpe 0.71 to 0.76 against 12.0% / 0.75 for 6 months alone. The return-weighted scores that
include 12 months are 0.3 to 0.7pp better after tax (9.3% to 9.7% against 9.0%) and 2pp better on maximum drawdown,
but all are worse in 2007-2015 (9.0% to 9.4% against 9.8%) and the rank versions show no gain, so the both-halves bar
is not met. Kept 6 months. If revisited, the candidate is 3/6/12 = 25/50/25 (12.3% / 0.76 / -24.8%, 9.7% after tax).

## Structure tests (2026-11-19): fallback filter is the one candidate; band, middle step, top-N, split unchanged

Scripts and outputs in `public-strategy/research_notes/` (`trend12`, `ideas34`, `band_long`). Current = 12.0% / 0.75 / -26.7%.
- **Bond fallback filter (ADOPTED by the owner 2026-11-19).** Trend half holds IEF below the 200-day line only if IEF's
  6-month return beats T-bills, else the cash slot: 12.3% / 0.77 / -22.8%, both halves no worse (9.9% and 14.2% against
  9.8% and 13.8%), 2022 -18.4% against -23.5%, 2023 +7.5% against +9.5%. Passes the bars, but the gain is one episode (2022).
  That test used a 126-trading-day lookback. As built (month-end to month-end, the rotation's own dates) the return is
  unchanged at 12.0% / 0.75, 2008 is +17% instead of +22%, and the maximum drawdown is -22.9%: it is drawdown
  insurance, not extra return.
- **Middle 1x step: rejected.** Eleven versions: 11.1% to 12.3%, more than twice the trend trades, after tax lower in all but one.
- **Wider band: not adopted.** 1.5% to 4% bands show 13.1% to 13.7% in 2007-2026, but on 2x S&P / T-bills for
  1951-2007, untouched by this design, 1% gives 16.8% and 2.5% to 3% give 16.3% to 16.6%. The gain is a 2010/2015/2023
  artifact. A 3% band does switch 1.0 times a year against 2.5 for the same 75-year return, so it is a fair choice on
  trading and tax grounds only.
- **Top 3 (or 1, 4) instead of top 2: rejected.** 10.3% to 11.6% against 12.0%; combined maximum drawdown no better.
- **Split: stays 50/50.** 30/70 to 70/30 trade return for drawdown in a straight line (11.6% / -19.5% to 12.3% / -35.1%).

## 50-day line in the trend half: rejected (tested 2026-11-19)

Seven rules using the S&P's 50-day line, as the Robinhood strategy does on QQQ (`research_notes/fifty.py`,
`fifty_long.py`). Rules that cut 2x to 1x or to bonds below the 50-day line: 9.9% to 11.2% against 12.0% in 2007-2026,
and 11.3% to 14.4% against 16.8% on 2x S&P for 1951-2007, with two to three times the trades. The one rule ahead in
2007-2026 (1x when below the 200-day but above the 50-day: 13.0%) is level on 1951-2007 (16.8% against 16.8%) with a
deeper drawdown (-47.5% against -37.1%). Golden cross: fewer trades but -59% drawdown. No change.

## VIX pieces from the Robinhood strategy (tested 2026-11-19): sleeve rejected, panic leg is a candidate

`public-strategy/research_notes/vix.py`, `panic_long.py`. Both act only while the trend half is off.
- **VIX sleeve (VIXY 20-50% or VIXM 75% of the fallback, live latch, S&P vol threshold 10-20%): rejected.** 2011-2026:
  11.1% to 11.7% against 11.7%, Sharpe 0.73 to 0.76 against 0.77; on 0.5% to 1.5% of days; cost up to 6.5 points in 2015.
  It would also need a VIX fund the Robinhood account does not trade.
- **VIX-panic leg (VIX closes >= 30 on, < 25 off; that share of the fallback in 1x S&P, held as SSO at half weight):
  ADOPTED at 25% by the owner 2026-11-20.** 2007-2026 at 25% / 50%: 12.3% / 0.77 / -22.8% and 12.6% / 0.78 / -23.0% against 12.0% /
  0.75 / -22.9%; both halves better; after tax 9.3% / 9.4% against 9.0%. On 2x S&P / T-bills for 1990-2007, untouched:
  13.4% and 14.0% against 12.8%, Sharpe 0.48 and 0.50 against 0.46, drawdown no worse; thresholds 25/20, 35/28 and 40/30
  also ahead. Cost: it buys into falling markets, so 2008 is +14.8% / +12.2% against +17.1%, and at 100% the drawdown
  grows to -28%.

## VIX as a factor in the rotation score: rejected (tested 2026-11-20)

Thirteen versions on the month-end VIX (`research_notes/vixscore.py`): barring the four stock funds when VIX is high or
above VIX3M (10.9% to 11.9% against 12.0%), tilting scores toward bonds and gold or toward stocks with VIX (10.7% to
12.0%), and switching the lookback on VIX. Only "3-month lookback when VIX is 20/25 or more" is ahead (12.4% to 12.7%,
Sharpe 0.76 to 0.78), and it gets there by giving up the 2008 gain (+6% to +8% against +17%) and taking the rotation
half's drawdown from -20% to -34%. No change.

## Deep-drawdown study (2026-11-20): no free fix; two dials offered to the owner

`research_notes/dd.py`, `dd_long.py`. Current: 12.3% / 0.77 / -22.8%, 11% of days 15% or more below the high.
- **Anatomy.** The five deepest drops (-19.5% to -22.8%: 2018 Q4, 2010, 2022, 2015, 2020) all began with SSO at 50%;
  the trend half lost 16 to 24 points in each, the rotation half 1 to 8. The 200-day rule cannot react to a fast fall
  from above the line.
- **Rejected.** Account-level brake (half size at -10/-12/-15%): 9.5% to 10.8%, drawdown no better (it sells after the
  fall and misses the rebound). Rotation stop-loss (-8/-12% from the pick): return and drawdown both worse.
- **Dials (cost return for depth, Sharpe unchanged).** SSO volatility target 30% (SSO share cut in quarter steps when
  S&P vol x2 is above 30%): 12.2% / 0.80 / -20.0%, 4% of days below -15%, after tax 8.7% against 9.3%; on the 75-year
  2x S&P rule it costs about 1 point a year on the trend half (14.5% against 15.5%) for -31.9% against -39.3%, Sharpe
  0.60 both. Split 40/60: 12.1% / 0.78 / -21.4%, after tax 8.8%. Both together: 12.0% / 0.81 / -18.8%, after tax 8.3%.
  1.5x instead of 2x: 11.0% / -19.3%.
- **October 1987.** The 200-day rule had already left the S&P before the 19 October crash (0% that day); the month
  still cost the 2x rule -23% on the way out.

## The daily 15:50 check stays (tested 2026-11-20)

Checking the trend rule and the VIX latch less often (`research_notes/freq.py`, `freq_long.py`). On 2007-2026 a weekly
or monthly check looks better (13.0% to 14.0% against 12.3%), the same whipsaw artifact as the wider band. On the
2x S&P rule for 1951-2007 it is worse (15.1% to 16.2% against 16.8%) and the worst drawdown goes from -37% to about
-60%: in October 1987 the daily rule left the S&P before the 19th and lost -23% for the month; checking even every
second day could still hold 2x through the crash and lose -55%. With a 2x fund the daily check is the protection.

## Rebalancing only when the trend half trades: no gain (tested 2026-11-20)

`research_notes/rebal_sso.py`, before tax. Resetting the two halves to 50/50 only when the trend half trades (4.7 times
a year against 10.9): 12.4% / 0.75 / -23.7% against 12.3% / 0.77 / -22.8%; the trend half drifts up to 64% of the
strategy. Reset only when SSO is bought: 12.4% / 0.75 / -24.0%. Once a year: 12.4% / 0.77 / -23.0%. Never: 11.8% / 0.74.
Changing the rotation picks only on days the trend half trades: 9.5% / 0.62 / -41.4% (picks go stale for a year or more).
No change.

## Every signal once a week: rejected (tested 2026-11-20)

`research_notes/weekly_all.py`. Trend, VIX latch, IEF test and rotation all read on one weekday: 11.7% to 13.2% a year
(average 12.4% against 12.3%), Sharpe 0.72 to 0.80, maximum drawdown -23.2% to -35.4% depending on the weekday, 16 to 17
trading days a year against 11. The result is a draw on return with a drawdown set by which weekday is chosen, and it
keeps the 1987 exposure found in the check-frequency test. No change.

## Owner decision 2026-11-20: rotation stays monthly, full reset on every trade

After the weekly and two-weekly tests the owner confirmed: rotation is read at month-end only, and whenever anything
trades the whole strategy is brought back to its targets (50% trend / 50% rotation). This is what `public_run.py`
already does: on a trade day it sizes every holding to target, not only the one that changed.

## Cash in the rotation half while the S&P is below its 200-day line: rejected (tested 2026-11-20)

`research_notes/downcash.py`. Current 12.3% / 0.77 / -22.8%. Rotation half all to cash: 10.4% / 0.69 / -25.1% (2008
+2.7% against +14.8%: it sells the Treasuries and gold that carried that year). Half to cash: 11.4% / 0.73. Stock funds
only to cash or swapped for bonds/gold/commodities: 11.1% to 11.2% / -25%. Only when the S&P is more than 5% or 10%
below the line: 12.0% to 12.5%, Sharpe 0.75 to 0.78, drawdown -22% to -23%, 2008 +6% to +13%: no better than noise.
The deep drawdowns start with SSO above the line, where none of these rules act. No change.

## Account state 2026-11-20: all cash

The owner sold most of the individual stocks during the morning and then instructed the agent to sell the rest: 46
positions (about $19,190) sold with market orders at about 11:15 ET, all filled. The account holds no positions and
$65,362.52 cash. `enabled` is still false: with no `max_capital` set, enabling it would deploy the whole cash balance.

## Account state 2026-11-20, 11:33 ET: autopilot basket plus $15,000 for this strategy

Minutes after the liquidation, 93 dollar-amount market buys (11:17-11:23 ET, $49,999.89) put 77 individual stocks and
14.97 BOXX in the account. Owner 2026-11-20: that $50,000 is managed by Public's autopilot and trades on its own.
Account: $15,362.60 cash, $49,730.85 in 78 positions. The owner set this strategy's capital at $15,000
(`max_capital`) and told the agent to go live: `enabled=true`, first trade at the 15:50 run on 2026-11-20, with two
weekday scheduled tasks in the Public strategy chat (about 10:00 brief, 15:50 trade run).

Because the autopilot also holds BOXX, the account's positions cannot tell the two apart. `public_run.py` now counts
only its own ledger (`data/public/ledger.json`: shares it bought and its cash, starting at `max_capital`), updated
with `public_run.py record` after every fill. It refuses to run if the account holds fewer shares of a ticker than the
ledger says. Dividends on strategy holdings land in account cash and are not added to the ledger. The Scope rule above
("ten tickers plus positive cash") is replaced by the ledger.

## VIX latch keeps the 15:50 reading (owner 2026-11-20)

The 15:50 run treats the live VIX as that day's close. Later runs now replay that same reading for the day (from
`data/public/runs/<date>.json`) instead of the official close, so a 30.1 at 15:50 followed by a 29.8 close no longer
buys the panic leg one day and sells it the next. Thresholds are unchanged (on at 30, off below 25). The run files are
therefore part of the strategy's state: always commit them.

## Tax lots and realized gains (owner 2026-11-20)

Sells name their tax lots, highest cost first, from all the account's lots of that ticker, the autopilot's included
(owner: "you can sell autopilot's lot, its fine"); the number of shares sold still comes from the strategy's ledger.
Public's lot data is as of the previous night and allows at most 8 lots per order; when the lots do not cover a sale or
the broker refuses the instruction, the sell goes without one. `record` appends every sale to
`data/public/realized.csv` (proceeds, cost of the lots named, gain, short or long term; a sale without a lot
instruction is costed at the strategy's average price and marked `average`). The dashboard has a tax section fed by
`tax.csv` (`public_run.py dash`): realized gain or loss per ETF for the tax year.

## Weekly review (owner 2026-11-20)

Every Friday after the close a scheduled task runs `public_run.py review`: the strategy's value against SPY for the
week and since the $15,000 start, the week's orders, realized gains, holdings against targets and the signals, with one
push and a dashboard refresh. Values are kept in `data/public/weekly.csv`. The first review (2026-11-20) is the baseline.

## Owner decisions 2026-11-20: rotation score stays 6 months; SSO volatility target 30% ADOPTED

- **Rotation score:** 6 months alone. The 3/6/12 blend is not adopted.
- **SSO volatility target 30%:** while the trend is on, the SSO share of the trend half is min(1, 30% / (2 x S&P vol)),
  rounded to the nearest quarter and never below a quarter; S&P vol is the larger of the 10- and 30-session annualized
  volatility; the rest of the trend half sits in BOXX. A change of step trades and resets everything to target. The
  panic-leg SSO (trend off) is not scaled. `public_run.py` (`VOL_TARGET`, `sso_scale`) and `backtest.py` both apply it.
- **Backtest rebuilt.** `backtest.py` no longer needs the private price harness: it downloads Yahoo adjusted closes and
  uses the 13-week T-bill yield for cash. On this data every return is about 0.3 points a year lower than the figures in
  "Evidence" above (SPY 10.3% against 10.5%), so compare like with like, Jul 2007 - 19 Nov 2026:

| | CAGR | Sharpe | Max DD | Worst year | After tax | 2007-2015 | 2016-2026 |
|---|---|---|---|---|---|---|---|
| Without the vol target | 12.0% | 0.75 | -22.8% | -16.9% | 8.9% | 9.7% / 0.61 | 13.9% / 0.88 |
| With the 30% vol target (live) | 12.0% | 0.79 | -20.0% | -14.5% | 8.5% | 10.3% / 0.67 | 13.3% / 0.90 |
| SPY buy & hold | 10.3% | 0.60 | -55.2% | -36.8% | 9.0% | 5.7% / 0.36 | 14.1% / 0.83 |

  Same return before tax, higher Sharpe in both halves, 2.8 points less drawdown; it costs about 0.4 points a year after
  tax (more short-term trades), which leaves the strategy about half a point behind SPY after tax. This matches the
  earlier study (12.2% / 0.80 / -20.0%, 8.7% after tax against 9.3%). The dashboard's backtest figures are these.

## Search for something better (2026-11-20): nothing structural; a 2% band is the one candidate

Owner: "find something better than this". `research_notes/better.py` (results `better.txt`) runs eleven designs, named
before any was run, through one engine with the same costs and taxes; `better_long.py` (`better_long.txt`) checks the
band on 1960-2007. The engine also taxes fund distributions (18.8% stock-fund dividends, 38.8% bond and REIT income),
which the earlier after-tax figures left out: **the live strategy is 8.0% a year after tax, not 8.5%, against 9.0% for
SPY bought and held.** Jul 2007 - 19 Nov 2026:

| | CAGR | Sharpe | Max DD | After tax | 2007-15 pre / after | 2016-26 pre / after |
|---|---|---|---|---|---|---|
| Live | 11.9% | 0.79 | -20.0% | 8.0% | 10.1 / 6.3 | 13.5 / 9.2 |
| Live, 2% band | 12.8% | 0.83 | -19.0% | 8.8% | 12.4 / 8.5 | 13.3 / 9.0 |
| Live, 3% band | 12.9% | 0.83 | -20.0% | 9.0% | 12.5 / 8.5 | 13.4 / 9.5 |
| 50% VTI held + 50% live | 11.1% | 0.76 | -28.4% | 8.5% | 8.2 / 5.5 | 13.6 / 10.7 |
| Live trend half + 7-fund trend | 9.4% | 0.73 | -18.9% | 7.0% | 6.7 / 4.6 | 11.7 / 8.8 |
| Trend rule unlevered (VTI) | 7.8% | 0.66 | -22.5% | 5.7% | | |
| Dual momentum (VTI/EFA/IEF) | 6.0% | 0.44 | -35.0% | 3.9% | | |
| 7 funds, each above its 10-month average | 5.7% | 0.72 | -12.3% | 4.2% | | |
| Static VTI 45 / EFA 15 / IEF 25 / GLD 15 | 8.1% | 0.73 | -27.7% | 6.8% | | |
| SPY bought and held | 10.3% | 0.60 | -55.2% | 9.0% | 5.7 / 4.4 | 14.2 / 12.3 |

- **No different design is better.** Every structural alternative returns less, and none beats SPY after tax.
- **2% band (candidate, not adopted).** Trend half alone on 1960-2007, with the vol target: 14.3% / 0.79 / -34.6%, 11.2%
  after tax, against 13.6% / 0.77 / -37.9%, 10.8% for 1%; better in 1960-1983 and 1984-2007, before and after tax, with
  1.2 switches a year against 2.2. On 2007-2026 it is ahead in the first half and 0.2 points behind in the second. The
  bands are not monotonic (3% is worse than 2% and 4% on 1960-2007; 4% is best), so the return gain is within noise;
  what is solid is about half the switching. The earlier "wider band" entry tested 2.5-3%, not 2%.
- **In a taxable account the strategy costs about 1 point a year against SPY** for a worst drop of -20% instead of -55%.

## Nasdaq-100 tilt (tested 2026-11-20, owner: "lean more towards qqq strategy"): era-dependent; owner decision pending

`research_notes/nasdaq.py`, `nasdaq.txt`; same engine and taxes as `better.py`. QQQ/QLD prices stand in for the fund.
Jul 2007 - 19 Nov 2026, whole strategy:

| | CAGR | Sharpe | Max DD | After tax | 2007-15 pre / after | 2016-26 pre / after |
|---|---|---|---|---|---|---|
| Live (SSO on SPY's signal) | 11.9% | 0.79 | -19.8% | 8.0% | 10.1 / 6.3 | 13.5 / 9.2 |
| Trend half = QLD on QQQ's signal and vol | 14.9% | 0.90 | -19.0% | 10.3% | 12.7 / 8.8 | 16.7 / 11.6 |
| Trend half = 25% SSO + 25% QLD, own signals | 13.5% | 0.86 | -19.2% | 9.2% | 11.6 / 7.7 | 15.1 / 10.5 |
| QLD switched by SPY's signal | 15.8% | 0.89 | -24.7% | 11.0% | | |
| QQQ (1x) added to the rotation funds | 11.4% | 0.73 | -22.0% | 7.8% | | |
| Trend half = QQQ unlevered on its own signal | 11.7% | 0.89 | -16.7% | 8.1% | | |
| QQQ held / SPY held | 15.3% / 10.3% | 0.75 / 0.60 | -53.4% / -55.2% | 14.0% / 9.0% | | |

Trend half alone on Dec 1999 - Jun 2007 (2x funds built from the index funds; the Nasdaq-100 fell 83%): SSO/SPY 6.4% a
year, -22.2%; QLD/QQQ 1.8%, -35.1%; half each 4.5%, -25.0%; QLD on SPY's signal 2.8%, -53.3%. In the bust itself the
two were alike (-7.0% and -5.9% a year to 2002); the Nasdaq version fell behind in 2003-2007 (7.0% against 16.2%).

Reading: the Nasdaq version wins in both halves of 2007-2026 and loses on the one earlier period available, so it is a
bet that the Nasdaq keeps leading, not a rule improvement. It also needs QLD (no other 2x Nasdaq-100 fund is known to
the agent), which the Robinhood strategy trades: that ends the no-shared-ticker rule for this account (wash sales
between the two taxable accounts defer losses and must be tracked by hand), and both accounts would then hold levered
Nasdaq at the same times. Not applied; the live rules are unchanged.

## Structural port of the Robinhood (QQQ) strategy onto non-overlapping funds (tested 2026-11-20): owner decision pending

Owner: lean towards the QQQ strategy "structurally, no overlapping etf". `research_notes/regime_port.py`,
`regime_port.txt`. Ported from `paper-track/state.py` (read only): the six-state 50/200 classifier, the 20/100 fast
re-entry, rows A 40% core / 60% 3x, B 50% core / 50% cash, C core, D 2x (cash under 2% above the 200-day), E and F cash,
extension trim v2, the 20% vol target, trade on a regime change or 5% drift. Not ported: VIXM sleeve, breadth gate,
D ladder, deep-E, VIX-panic. Funds: VTI for SPMO, UPRO for TQQQ, SSO for QLD, BOXX. **The port is faithful:** run on
the original's own funds for Nov 2015 - Nov 2026 it gives 35.4% / 1.58 / -19.2% (A 50/50) against about 37% / 1.48 /
-18.6% documented for that strategy.

| Jul 2007 - 19 Nov 2026 | CAGR | Sharpe | Max DD | After tax | 2007-15 pre / after | 2016-26 pre / after | Turnover a year |
|---|---|---|---|---|---|---|---|
| Live | 11.9% | 0.79 | -20.0% | 8.0% | 10.1 / 6.3 | 13.5 / 9.2 | 7x |
| Port, signals on SPY | 15.9% | 0.79 | -48.8% | 10.6% | 8.4 / 4.6 | 22.0 / 14.9 | 18x |
| Port, signals on QQQ (read only), S&P funds | 18.1% | 0.98 | -36.1% | 11.4% | 8.5 / 5.0 | 26.7 / 16.7 | 16x |
| Half live + half port (QQQ signals) | 15.8% | 1.01 | -21.8% | 9.9% | 9.3 / 5.6 | 21.8 / 13.6 | 11x |
| SPY held | 10.3% | 0.60 | -55.2% | 9.0% | 5.7 / 4.4 | 14.2 / 12.3 | 0 |

Earlier history, S&P 500 funds built from the index (no rotation funds exist, so the comparison is the live trend half):
- 1960 - Jun 2007, signals on the S&P: port 13.2% / 0.78 / -59.9%, 8.5% after tax; live trend half 13.6% / 0.77 /
  -38.0%, 10.8% after tax; S&P held 10.3%, 9.8% after tax. 2000-2002: port -42%, trend half -22%.
- 1972 - Jun 2007, signals on the Nasdaq Composite: port 15.4% / 0.94 / -43.3%, 9.8% after tax; trend half 14.0% /
  0.74 / -37.8%, 11.2% after tax; S&P held 11.1%, 10.4% after tax. 2000-2002: port -8%, trend half -22%.
- Dec 1999 - Jun 2007, real QQQ as signal: port 10.0% / 0.78 / -14.6%, 6.4% after tax; trend half 5.7%, 4.0% after tax.

Reading: on S&P signals the structure is worse than what is live (deeper falls, lower after-tax return on 1960-2007).
On Nasdaq signals it has the better Sharpe before tax in every period tested, but it turns the account over 13 to 16
times a year, so after tax it is ahead of the live strategy only since 2016 and behind on 1972-2007, and its worst fall
is -36% to -43% against -20%. Both accounts would then act on the same QQQ signals. Not applied; live rules unchanged.

## Berkshire and a defensive fund (tested 2026-11-20): only a held Berkshire slice helps, a little; owner decision pending

Owner: "add Berkshire as a position, and something defensive like XLU". `research_notes/defensive.py`,
`defensive.txt`. XLU is reserved for the Robinhood strategy; its prices stand in for a utilities fund (VPU would be the
one traded) and XLP for staples. Three roles, Jul 2007 - 19 Nov 2026 (live: 11.9% / 0.79 / -20.0%, 8.0% after tax, 2008 +15%):
- **Added to the rotation list** (top 2 of 8-10): 11.1% to 11.8%, Sharpe 0.74 to 0.78, drawdown -21% to -24%, after
  tax 7.6% to 8.1%. No gain from any of the five combinations.
- **Held by the trend half while the S&P trend is off**, in place of IEF/BOXX: 11.9% to 12.5%, drawdown -23%, and 2008
  goes from +15% to -1% (utilities), +11% (staples), +8% (Berkshire): defensive stocks still fall in a bear market.
  On 2000 - Jun 2007 utilities helped (10.4% against 7.6% for T-bills) and Berkshire deepened the drawdown. Rejected.
- **A slice bought once and held**, the rest on the live rules: 20% Berkshire 11.8% / 0.82 / -18.9%, 8.6% after tax
  (both halves no worse after tax; 2008 +3%); 30% Berkshire 11.7% / 0.82 / -20.2%, 8.8% after tax (2008 -2%); 20% plain
  VTI, as a reference, 11.6% / 0.79 / -19.7%, 8.2% after tax, so a third of the Berkshire gain is only the holding;
  20% utilities 11.3% / 0.79 / -17.7%, 7.7% after tax. Berkshire pays no dividend and a held slice is never sold, so
  the gain is mostly tax; Berkshire itself returned 11.3% a year with a -54% fall, about the S&P's.
Not applied; live rules unchanged.

## Owner decisions 2026-11-20 (afternoon): 2% band ADOPTED; no Nasdaq tilt, no structural port, no Berkshire or utilities

After the four studies above the owner said: "leave it as is, add the 2% band". `HYST` in `public_run.py` and `BAND` in
`backtest.py` are 0.02. The trend was off at the change (SPY 3.8% below its 200-day), so nothing traded on it; it turns
back on above +2%. Live rules now, Jul 2007 - 19 Nov 2026 (`backtest.py`): **12.9% / 0.84 / -19.0%**, worst year
-13.5%; 2007-2015 12.4%, 2016-2026 13.1%; after tax with distributions taxed 8.8% against 9.0% for SPY held
(`backtest.py`'s own after-tax line, 9.2%, leaves distributions out). The Nasdaq tilt, the regime port and the
Berkshire / defensive ideas are not adopted. The agent's advice, accepted: no further rule changes for three to six
months unless something breaks.

## VIX-leg thresholds 25/20 and 30/20 against 30/25 (tested 2026-11-20): no change

`research_notes/vix_levels.py`, `vix_levels.txt`; live rules otherwise. A VIX close of 30 or more is 8% of days since
1990; the 30/25 latch starts about once a year and the leg is active on about 10% of days.
- Jul 2007 - 19 Nov 2026, whole strategy: 30/25 12.8% / 0.83 / -19.0%, 8.8% after tax; 25/20 12.7% / 0.83 / -19.2%,
  9.0%; 30/20 12.9% / 0.84 / -19.0%, 9.1%; 35/28 12.8% / 0.83 / -18.6%, 8.6%; no leg 12.5% / 0.81 / -18.6%, 8.3%.
- 1990 - Jun 2007, trend half alone: 30/25 13.1% / 0.70 / -33.3%, 10.8% after tax; 25/20 12.7% / 0.68 / -36.0%, 10.6%;
  30/20 12.6% / 0.68 / -36.8%, 10.5%; 35/28 13.2% / 0.70 / -34.3%, 10.9%; no leg 12.7% / 0.68 / -33.8%, 10.4%.
The lower exits are 0.1 to 0.3 points ahead after tax on the recent period and 0.2 to 0.3 behind, with a deeper
drawdown, on the earlier one: no difference beyond noise. 30/25 kept.

## Buffer on the SSO volatility-target steps (tested 2026-11-20): less trading, same result; owner decision pending

The step flickers when volatility sits on a rounding boundary (January 2015: eight flips between full and three-quarter
size in a month). `research_notes/vt_buffer.py`, `vt_buffer.txt`: keep the current step until 30% / (2 x vol) is more
than a buffer past the boundary. Whole strategy, Jul 2007 - 19 Nov 2026: live 12.8% / 0.83 / -19.0%, 8.8% after tax,
10.8 size changes and 19.9 trade days a year; buffer 0.025 12.8% / 0.83 / -19.3%, 8.8%, 7.7 and 16.9; buffer 0.05
12.7% / 0.83 / -20.6%, 8.8%, 6.5 and 15.8; buffering only the step back up (0.05, 0.10) 12.5% to 12.7%, 8.6% to 8.7%.
Trend half alone, 1960 - Jun 2007: live 14.3% / 0.79 / -34.6%, 11.2% after tax, 5.8 size changes a year; buffer 0.025
14.1% / 0.78 / -34.5%, 11.2%, 3.8; buffer 0.05 14.0%, 11.2%, 2.9. No effect on return or drawdown beyond noise; a
0.025 buffer removes about a third of the size changes. Not applied.

## Owner decision 2026-11-20: 0.025 buffer on the vol-target steps ADOPTED

"add the small buffer". `VT_BUFFER = 0.025` in `public_run.py` and `backtest.py`: a step of the SSO volatility target
moves down only when 30% / (2 x vol) is more than 0.025 below the boundary under the current step, and up only when
it is more than 0.025 above the boundary of the higher step. The live script replays the step from the price history
and takes yesterday's step from yesterday's run file when there is one; it matches the backtest's step on all of the
last 250 sessions. Live rules now, Jul 2007 - 19 Nov 2026: 12.9% / 0.84 / -19.3%, worst year -13.8%, 8.8% after tax
with distributions taxed (SPY 9.0%). The trend was off at the change, so nothing traded on it.

## Holding 1x in place of SSO at certain times (tested 2026-11-20): rejected

Owner: "consider times hold 1x?". `research_notes/one_x.py`, `one_x.txt`; live rules otherwise. (A middle 1x step by
distance from the 200-day and a 1.5x fund were already logged as rejected.) Whole strategy Jul 2007 - 19 Nov 2026,
live 12.8% / 0.83 / -19.3%, 8.8% after tax; trend half alone 1960 - Jun 2007, live 14.1% / 0.78 / -34.5%, 11.2%:
- Same exposure with less borrowing (VTI where the vol target has SSO at half size, half and half at three-quarters):
  12.7%, 8.2% after tax; 14.0%, 10.4%. The swaps between the two funds cost more in tax than the borrowing saved.
- VTI while T-bills yield more than 3 / 4 / 5%: 12.3% to 12.5%, 8.4% to 8.7% after tax; 11.9% to 13.1%, 9.4% to 9.9%
  on 1960-2007, where rates were above 4% on 62% of days. Sharpe a little higher, return lower in both periods.
- VTI while S&P volatility is above 18 / 22%: 12.2% to 12.5%, 7.5% to 8.1%; 12.9% to 13.8%, 9.3% to 10.6%.
- VTI always (no leverage): 10.2% / 0.86 / -16.3%, 6.7% after tax; 11.2% / 1.06 / -19.1%, 9.0%.
Every version is less return for less risk; none is ahead after tax in either period. No change.

## 1x during a dip and while recovering from one (tested 2026-11-20): rejected

Owner: "what about during a dip and when recovering from a dip". `research_notes/dip_1x.py`, `dip_1x.txt`; 1x tried
as VTI and as SSO at half weight. Live: 12.8% / 0.83 / -19.3%, 8.8% after tax (2007-2026); trend half 14.1% / 0.78 /
-34.5%, 11.2% (1960-2007).
- **During a dip** (trend on, SPY more than 5% or 8% below its 252-session high): 12.1% to 12.4%, 7.5% to 8.4% after
  tax, drawdown -20% to -21%; 1960-2007 12.6% to 14.0%, 8.8% to 11.0%.
- **While recovering** (first 20 or 60 sessions after the trend turns back on, or until a new 252-session high):
  11.8% to 12.4%, 7.8% to 8.5% after tax, drawdown -18%; 1960-2007 13.1% to 13.7%, 10.1% to 10.9%; 60 sessions cut the
  1960-2007 drawdown to -26.6% (the 1987 re-entry) for 0.4 points of return.
- Both together: 11.5% to 11.7%, 7.1% to 7.9%; 11.9% to 12.4%, 8.3% to 9.6%.
All twelve versions return less before and after tax in both periods. No change.

## Fractional shares (owner 2026-11-20)

The first trade used whole shares and left $411.82 (2.7% of the strategy) idle, because one VTI share is over 2% of
$15,000. From the next trade on, `public_run.py` sizes orders to 4 decimals, still as LIMIT / DAY / CORE orders
(Public's preflight accepted fractional limit buys and sells for these ETFs; no fractional order has been placed yet,
so the first one is the real test). Buys are scaled so they never cost more than the strategy's cash plus the sells at
their limits, less $1. The trade triggers are unchanged, so this alone does not cause a trade: the idle cash is
invested at the next trade day.

## Capital added 2026-11-23 (owner: "apply all buying power into the strategy")

The account's cash went from $774.42 to $50,201.09 over the weekend. The $49,426.67 of new cash was added to the
strategy's ledger (total put in $64,426.67). "Buying power" was read as the account's cash: the $182,646 margin
figure was not used and the strategy never borrows. Invested all at once at the 23 Nov 15:50 run, through the normal
drift rule (44% of it goes to BOXX while the trend is off). The value line and the weekly review treat added money
as capital, not gain (`data/public/flows.csv`).

## Dividends: credited on arrival, reinvested on strategy trading days (owner 2026-11-23/24)

Public pays dividends as cash (no automatic reinvestment in this account). The 15:50 run reads the account history
and credits each new dividend on a strategy ETF to the strategy's cash once. First version (23 Nov) bought the same
day; changed on 24 Nov to spend the cash only when a regular trade is due, when everything resets to target anyway.
Reason: the wait costs a few dollars a year (dividends are roughly $300-650 a year, estimate), while every small buy
adds a tax lot, and a sell can name at most 8 lots for highest-cost-first. Backstop: if idle cash passes 1% of the
strategy, it is bought into the target holdings furthest below target (buys only, no taxable sale).
Dividends count as gain in the value line; they are not in the realized-gain table.

## VIX-panic leg share 25% -> 50% (owner 2026-11-24)

`research_notes/panic_share.py`, live rules otherwise, Jul 2007 - 19 Nov 2026 (after tax includes distributions):

| share | CAGR | Sharpe | MaxDD | worst yr | after tax | 2007-15 CAGR / after tax | 2016-26 CAGR / after tax |
|---|---|---|---|---|---|---|---|
| 0% | 12.5 | 0.81 | -19.0 | -15.1 | 8.4 | 12.2 / 8.2 | 12.8 / 8.5 |
| 25% (before) | 12.8 | 0.83 | -19.3 | -13.8 | 8.8 | 12.4 / 8.6 | 13.2 / 9.0 |
| 50% (now) | 13.1 | 0.84 | -19.6 | -12.6 | 9.0 | 12.6 / 8.7 | 13.6 / 9.3 |
| 75% | 13.4 | 0.84 | -22.8 | -11.4 | 9.2 | 12.8 / 8.8 | 14.0 / 9.6 |
| 100% | 13.6 | 0.84 | -28.1 | -10.2 | 9.4 | 12.9 / 8.8 | 14.3 / 9.9 |

50% is better in both halves by 0.2 to 0.4 points with the drawdown 0.3 worse; the Sharpe gain (0.83 to 0.84) is within
noise. Above 50% the 2008-09 drawdown grows quickly (-22.8% at 75%, -28.1% at 100%). 2008 itself: about +15% at 25%,
+12% at 50%. While the leg is on the strategy holds SSO 12.5%, BOXX 12.5% + the 25% fallback. Live: no trade is forced;
the larger SSO position is bought at the next trade day (the 6-point gap is inside the 20% drift band).

## Take-profit trigger on SSO (tested 2026-12-01): rejected

Owner: "look into any take profit trigger will be fit". `research_notes/take_profit.py`, `take_profit.txt`; live rules
otherwise, what is sold sits in cash. Live: 13.1% / 0.84 / -19.6%, 9.0% after tax (Jul 2007 - 19 Nov 2026); trend half
alone 14.1% / 0.78 / -34.5%, 11.2% (1960 - Jun 2007). Ten versions, named before running:
- **Fixed gain from entry** (half the SSO at +20 / +30 / +50%, all of it at +30%, or a quarter at each +20%): 10.6% to
  12.1%, 6.2% to 8.1% after tax; 1960-2007 10.8% to 13.4%, 7.0% to 10.1%. Drawdown 2 points shallower (-17.5%), Sharpe
  0.85 to 0.90, but 1 to 2.5 points of return a year lost in every period: trends that reach +30% mostly keep going,
  and the trigger leaves the strategy trimmed on 37% to 74% of trend-on days.
- **Stretch above the 200-day** (half SSO above +10% / +15%): +10% costs 0.2 to 1.1 points. +15% is level on 2007-2026
  (13.1%, 8.9% after tax; 12.3% in 2007-2015 against 12.6%) and ahead on 1960-2007 (15.0% against 14.1%, 11.5% against
  11.2% after tax), all of it from 1984-2007; it acts on 6% to 11% of trend-on days. Fails the both-halves bar; noise.
- **RSI above 75** (half until under 55): 13.4%, 9.0% after tax on 2007-2026, but 12.3% against 14.1% on 1960-2007.
- **Trailing stop** (all out 10 / 15% below SSO's high since entry): 9.9% and 11.8%, drawdown deeper (-23% to -24%);
  it sells the dips the trend rule rides through and buys back higher.
No version is ahead after tax in both periods. No change: the trend exit, the vol target and the 20% drift reset stay
the only ways SSO is sold.

## SSO holdings one by one, in groups (studied 2026-12-01): descriptive, no rule change

Owner: "study each period and analyze the +/- in different groups". `research_notes/hold_periods.py`, `.txt`. 16 SSO
holdings Jul 2007 - 19 Nov 2026; "points" = what the SSO position added to the whole strategy's value.
- 9 winners added +162 points (median 374 days), 7 losers cost -20 (median 28 days); no loser cost more than 4.6.
- By length: under 90 days 0 of 6 won (-20 points); 90 days to a year 4 of 5 (+32); over a year 5 of 5 (+131).
  1960-2007: 0 of 8, 4 of 6, 15 of 15. Three holdings (2012-15, 2016-18, 2020-22) made 71% of the total.
- Every winner gave back 14% to 23% of SSO's price from its best level before the trend exit sold it.
- Re-entries within 21 sessions of an exit won 2 of 6 (1 of 4 on 1960-2007); after 21-125 sessions off, 6 of 8 (11 of
  15). Not actionable: a size cut after re-entry (rec20/rec60) and wider bands are already logged as rejected, because
  the quick re-entries that work (Nov 2023: +23 points) pay for the ones that do not.
- VIX at entry does not separate winners from losers. After the exit SPY was lower 63 sessions on in 5 of 15 cases.

## Rules suggested by the holdings study (tested 2026-12-01): none adopted; a slower exit is the nearest miss

Owner: "any rules can be found from this?". `research_notes/entry_exit_rules.py`, `.txt`; twelve versions named before
running. Live: 13.1% / 0.84 / -19.6%, 9.0% after tax (2007-2026; halves 12.6 / 13.6, after tax 8.7 / 9.3); trend half
alone 14.1% / 0.78 / -34.5%, 11.2% (1960-2007; halves 10.0 / 18.4).
- **Harder to get in** (3 / 5 / 10 sessions above +2% before buying; buy above +3% / +4%): 12.9% to 13.3% and 8.9% to
  9.0% after tax on 2007-2026, drawdown 2 points shallower; 13.2% to 14.0%, 10.5% to 11.1% on 1960-2007. Level at best,
  behind on the long history.
- **No re-entry for 21 / 42 sessions after an exit:** 13.0% and 12.5% (8.9%, 8.5%); 13.8% and 14.3% (11.0%, 11.3%). The
  two lengths point opposite ways in the two periods: noise.
- **Slower to get out** (sell after 5 sessions in a row below -2%; or sell below -4%): 13.2%, 9.4% after tax on
  2007-2026 and 14.8% to 14.9%, 11.8% on 1960-2007, with 1.0 to 1.1 switches a year against 1.7. But both lose 2007-2015
  (11.7% and 12.0% against 12.6%; 8.0% and 8.3% after tax against 8.7%) because they sat longer in the 2008 fall, the
  5-session version deepens the worst drop (-20.6%, and -37.7% against -34.5% on 1960-2007), and the 3-session and -3%
  versions are no better than live. Fails the both-halves bar.
- Quicker in and slower out (+1% / -3%): worse everywhere.
No change.

## A second moving-average line next to the 200-day (tested 2026-12-01): rejected

Owner: "what about a second dma line". The 50-day line was already rejected (seven rules, golden cross included).
`research_notes/second_line.py`, `.txt`: a 100-, 150- or 300-day line with the same 2% band, used three ways (half the
SSO on each line; SSO only above both; SSO above either). Live: 13.1% / 0.84 / -19.6%, 9.0% after tax (2007-2026);
trend half alone 14.1% / 0.78 / -34.5%, 11.2% (1960-2007).
- **100-day:** 12.1% to 12.3%, 8.0% to 8.6% after tax; 1960-2007 11.9% to 12.4% with drawdowns of -45% to -50%.
- **150-day:** above-both is the best of the nine on 2007-2026 (13.5% / 0.88 / -17.5%, 9.2% after tax) but behind in
  2007-2015 (12.3% against 12.6%) and well behind on 1960-2007 (13.0%, 9.9% after tax). Half-and-half 13.0%, 9.0%;
  13.2%, 10.4%. Above-either 12.4%; 13.2% with a -50% drawdown.
- **300-day:** 12.8% to 13.0%, 8.7% to 9.3% after tax; 1960-2007 13.5% to 14.3%, 10.7% to 11.4%. Above-either is 0.2 to
  0.3 points ahead after tax in both periods but loses 2007-2015 (11.2% against 12.6%) and deepens the 1960-2007
  drawdown to -40.8%. Noise.
No version is ahead in both periods and both halves. No change.

## Short second lines: 10, 15, 20, 30, 50 days (tested 2026-12-01): rejected

Owner: "try 10, 15, 20, 30, 50". Same script (`LINES=10,15,20,30,50`), output `research_notes/second_line_short.txt`;
same three uses, 2% band on each line. Live: 13.1% / 0.84 / -19.6%, 9.0% after tax; 14.1% / 0.78 / -34.5%, 11.2%.
- **SSO only above both:** 10.0% to 11.0%, 6.0% to 6.7% after tax; 1960-2007 6.8% to 8.4%, 4.0% to 5.6%, drawdowns to
  -55%. A short line is below its band a third of the time in a rising market, so the strategy keeps selling dips.
- **Half on each line:** 11.3% to 11.8%, 7.4% to 7.9%; 9.7% to 10.9%, 7.5% to 8.4%; 21 to 25 trade days a year.
- **SSO above either:** 12.5% to 12.9%, 8.7% to 9.0%; 11.8% to 13.0%, 9.6% to 10.6%, drawdowns -43% to -57% on
  1960-2007 (it buys back into falling markets on every bounce). Nearest to live, never ahead of it.
All fifteen are behind live in both periods, before and after tax. No change.

## Exponential averages in place of simple ones (tested 2026-12-01): rejected

Owner: "try ema instead of sma". Same script (`EMA=10,20,50,100,150`), output `research_notes/second_line_ema.txt`; EMA
with span N, 2% band. Live: 13.1% / 0.84 / -19.6%, 9.0% after tax; 14.1% / 0.78 / -34.5%, 11.2% (1960-2007).
- **One EMA line in place of the 200-day SMA** (span 100 / 150 / 200 / 250 / 300): 10.8% to 12.2%, 7.4% to 8.7% after
  tax; 1960-2007 10.6% to 13.4%, 7.7% to 10.7%, drawdowns -43% to -63%. The 200-span EMA is the worst on 2007-2026
  (10.8%) and the best on 1960-2007 (13.4%): no stable span, all behind.
- **EMA as a second line next to the 200-day SMA** (span 10 / 20 / 50 / 100 / 150; half each, above both, above either):
  9.4% to 13.3%, 5.6% to 9.2% after tax; 6.7% to 13.5%, 4.2% to 11.0%. Above-either on the 50-span is 0.2 points ahead on
  2007-2026 (13.3%, 9.2%) and 1.6 behind on 1960-2007 (12.5%, 10.1%, -48% drawdown).
All twenty are behind live on 1960-2007; none is ahead in both periods. No change.

## One rotation slot in the best fund when none beats T-bills (tested 2026-12-01): no evidence, no change

Owner: "test holding only one BOXX slot and the best fund", on the day the December rotation picked nothing (best: VNQ
+1.2% against T-bills +2.07%). `research_notes/one_slot.py`, `.txt`. Live 13.09% / 0.84 / -19.6%, 9.01% after tax.
- **Best fund in one slot whatever its return:** 13.15%, 9.06% after tax; halves 12.66 / 13.67 against 12.62 / 13.59.
  It differs from live in 5 of 232 months (Aug-Sep 2015 TLT, Sep 2022 DBC, Oct-Nov 2022 VTI): the fund's next month was
  +2.0%, -0.4%, +5.1%, +5.2%, -5.9%. Three up, two down; +0.05 points a year is five coin flips.
- **Only if the best fund's return is above zero:** identical to live. In all five months the best fund was negative,
  so a "positive but below T-bills" pick, as VNQ is today, has never occurred in the sample.
The rotation funds start in 2007, so there is no longer history to settle it. No change.

## VNQ on its own (studied 2026-12-01): a weak momentum fund; dropping it is a candidate, not adopted

Owner: "analyze vnq on its own". `research_notes/vnq_alone.py`, `.txt`; Jul 2007 - 19 Nov 2026.
- Bought and held: 5.6% a year, 29.5% volatility, -70.2% worst drop (VTI 10.2%, 19.9%, -55.5%). Correlation with VTI
  0.75; with Treasuries -0.15 over the whole period but +0.33 since 2022 (it now falls with bonds as well as stocks).
- Momentum does not work on it: in the 69 months the strategy held it, its next month averaged +0.3% (-0.1% over three
  months); in the 160 months it ranked 3rd to 7th, +1.2% (+3.2%). When it ranked first, -0.5%. Its 69 months added about
  4.5 points to the strategy in 19 years, -15% summed over its 7 months since 2022.
- "Positive but below T-bills", as on 30 Nov 2026: 10 months, next month -2.2% on average (median +0.3%, one -31.7% in
  Oct 2008), next three months -4.0%. Small sample; no support for holding it now.
- Leaving one fund out of the rotation, all seven tried: without VNQ 13.8% / 0.90 / -18.6%, 9.9% after tax, against
  13.1% / 0.84 / -19.6%, 9.0%; halves 12.2 / 15.3 against 12.6 / 13.6 (after tax 8.8 / 10.8 against 8.7 / 9.3). Best of
  the seven, but it is behind before tax in 2007-2015, it was picked after seeing the data, and leaving out VTI does
  nearly as well (13.5%, 9.7%), which says some of this is the luck of a seven-way pick. Leaving out GLD costs 1.8
  points. Candidate for the owner; no change.

## Payouts and fund prices around the ex-dividend date (studied 2026-12-01): no edge to trade

Owner: "research dividend payout to funds price on the period". `research_notes/exdiv.py`, `.txt`; every ex-date of the
paying funds since Jul 2007 (VNQ 78, VTI 78, EFA 39, EEM 42, IEF 233, TLT 232, DBC 8, SSO 68).
- On the ex-day the price gives up about the payout: median 63% to 131% of it across funds (VNQ 72%, VTI 103%, EFA 96%,
  IEF 122%). The ex-day total return (price change plus payout) is not distinguishable from an ordinary day for any
  fund (t between -1.6 and +1.5).
- Buying 5 sessions before and selling 5 after earns no more than any 11 sessions: VNQ -0.42% against +0.33%, VTI
  +0.43% against +0.45%, IEF +0.12% against +0.13%; EEM and DBC are higher on 42 and 8 events (noise).
- VNQ's December ex-day had a positive total return in 15 of 19 years (average +0.6%), but those days are 20-27 Dec,
  when stocks in general rise; its Decembers averaged +2.1% with a range of -8.4% to +16.7%, negative in 3 of the last 4.
Nothing here changes a rule; total return, which the rotation already ranks on, is the right measure.

## Each fund by calendar month (studied 2026-12-01): no seasonal rule supported

Owner: "each fund's performance in every month". `research_notes/seasonality.py`, `.txt`; total return by month, Jul
2007 - Oct 2026, 19-20 observations a cell, 108 cells (about 5 would pass t > 2 by chance; 9 pass with the same sign in
both halves).
- Stock funds: best months April (VTI +2.3%, EFA +2.5%, EEM +2.6%, VNQ +3.5%), July (VTI +2.5%, VNQ +3.1%, up 19 of 20
  years) and November (VTI +2.4%); worst September (VTI -0.5%, VNQ -1.6%).
- GLD January +3.8% (up 68%); Treasuries strongest in November (TLT +2.1%, IEF +1.2%) and weakest in October (up 30%).
- The longer S&P record does not back the strongest cell: July averaged +0.3% in 1960-2006 against +2.4% in 2007-2026.
  What holds in both eras is a weak September (-0.8%, -0.6%), and a firm April and November (+1.1% / +2.3%, +1.6% /
  +1.6%). December was +1.5% in 1960-2006 and +0.6% since.
- The seven funds' averages are a point or two a month against monthly swings of 4 to 8 points, and the other six funds
  have no history before 2007 to check against. Not tested as a rule; nothing here justifies one.

## Buying 2% under the average and selling 2% over (tested 2026-12-02): rejected

Owner: "should we buy at 2% under and sell at 2% over?". `research_notes/entry_exit_rules.py` with
`RULES=contrarian,early`, output `reversed_band.txt`. Live: 13.1% / 0.84 / -19.6%, 9.0% after tax; 14.1% / 0.78 /
-34.5%, 11.2% (1960-2007).
- **Contrarian** (hold SSO while SPY is more than 2% under the average, sell once it is more than 2% over): 6.8% / 0.65 /
  -27.3%, 3.7% after tax; 1960-2007 2.2% / 0.22 / -62.1%. It holds 2x through every bear market (below the average is
  where the large falls happen) and is in cash through every long rise.
- **Early** (buy when SPY climbs back above -2%, sell when it drops back below +2%): 7.3%, 4.2% after tax; 4.5% /
  -63.6%. With the sell level above the buy level a position bought on a bounce that fails never reaches its exit, and
  one sold on a dip that recovers is never bought back.
The band has to be buy-above, sell-below: the gap between the two levels is what stops the rule flipping on noise.

## 3% band re-tested under today's rules (2026-12-02): no change

Owner: "test a 3% band". `research_notes/band3.py`, `.txt` (panic leg 50%, vol-target buffer; first logged 2026-11-20).
| Band | 2007-2026 | after tax | 2007-15 / 2016-26 | 1960-2007 | after tax | 1960-83 / 1984-2007 | switches a year |
|---|---|---|---|---|---|---|---|
| 2% (live) | 13.1% / 0.84 / -19.6% | 9.0% | 12.6 / 13.6 | 14.1% / 0.78 / -34.5% | 11.2% | 10.0 / 18.4 | 1.7, 1.2 |
| 2.5% | 13.3% / 0.85 / -17.5% | 9.3% | 12.1 / 14.3 | 13.9% / 0.77 / -36.9% | 11.0% | 10.1 / 18.0 | 1.2, 1.1 |
| 3% | 13.1% / 0.84 / -19.6% | 9.1% | 12.5 / 13.7 | 13.4% / 0.75 / -34.6% | 10.7% | 8.7 / 18.5 | 1.1, 1.0 |
| 4% | 13.6% / 0.87 / -17.5% | 9.6% | 12.5 / 14.5 | 14.8% / 0.81 / -29.1% | 11.8% | 9.8 / 20.3 | 0.8, 0.7 |
3% is level with 2% on 2007-2026 and 0.7 points behind on 1960-2007 (1.3 behind in 1960-1983). 4% is ahead in both
periods and behind by 0.1 to 0.2 points in the first half of each; the order 4% > 2% > 2.5% > 3% on the long history is
not a curve, so the differences are noise. What is solid is fewer switches as the band widens. No change.

### Negative months against SPY, by cause (2026-12-08, analysis only, no change)
Owner: "list all the negative month from the strategy vs spy, since 2000, and analyze causes". Live rules, before tax,
Jul 2007 to 8 Dec 2026 (the full strategy cannot be run earlier: the funds do not all exist). 234 months: strategy
negative in 84, SPY in 81; average negative month -3.2% against -3.8%; months below -5%: 20 against 24; below -10%:
1 against 3 (worst -11.7% Mar 2026 against -16.5% Oct 2008). Both negative in 67, the strategy worse in 39 of them.
By cause, summed monthly losses: SSO held through a dip with no exit 30 months (-112 points), SSO held into a fall and
then sold 13 (-75), rotation funds 18 (-57), strategy down while SPY up 17 (-16, mostly rotation), panic leg / IEF 4
(-9), bad re-entry 2 (-2). Two thirds of all negative-month loss is the trend leg, one third rotation. No rule is
tested here; the levers this points at (band width, slower/faster exit, 1x in dips, vol target) are all logged above
as tested and not adopted. Script and full list: research_notes/negative_months.py / .txt.

Relative reading (owner, same day: "I mean negative relative to spy"), `REL=1`, list in negative_months_rel.txt. Behind
SPY in 103 of 234 months (avg -2.5%), ahead in 131 (avg +2.3%); behind by more than 5% in 15, ahead by more than 5% in
17. Shortfall by situation: SPY up with the trend off (rebounds while in BOXX / IEF / gold / bonds) is the largest
block and holds 12 of the 15 worst months (Apr 2009 -11.0, Oct 2015 -9.2, Sep 2010 -9.0, Jul 2022 -8.8, Apr 2020 -7.8);
SPY up with the trend on is many small months where the rotation pair lagged SPY; SPY down with the trend on is the
2x leg (Mar 2026 -6.8, Nov 2026 -6.4). Each half against half of SPY over all months: trend half +45.6 points,
rotation half -0.7: the rotation half has added nothing over SPY before its lower drawdown is counted. No change.

## Faster re-entry after the trend switches off (tested 2026-12-08): rejected

Owner: "test a faster re-entry after the trend is off", after the months-behind-SPY study put missed rebounds first.
Already logged: a 1% band both ways (replaced by 2%), +1% in / -3% out (worse everywhere), short second lines used as
"above either" (behind), the reversed band. New here, named before running, exit unchanged at -2%:
`research_notes/entry_exit_rules.py` with `RULES=in1out2,in0out2,half0,reb10,reb15,reb20`, output `fast_reentry.txt`,
data to 8 Dec 2026. Live: 13.0% / 0.84 / -19.6%, 9.1% after tax (2007-2026; halves 12.6 / 13.4, after tax 8.7 / 9.5);
trend half alone 14.1% / 0.78 / -34.5%, 11.2% (1960-2007; halves 10.0 / 18.4).
- **Buy back above +1% / above the average itself:** 11.9% and 11.6%, 8.3% and 8.2% after tax, behind in both halves
  (10.8 and 9.9 against 12.6 in 2007-2015); 1960-2007 13.4% and 13.7% with drawdowns of -36.5% and -39.6%. Switches rise
  from 1.7 a year to 2.5 and 3.4: the extra entries are mostly bounces that fail.
- **Half size above the average, full above +2%:** 11.9%, 8.4% after tax; 13.9%, 11.1%. Behind everywhere.
- **Buy back 10 / 15 / 20% off the low since the exit:** 12.9%, 12.8%, 13.0% (9.1%, 9.0%, 9.1% after tax); 0.4 ahead in
  2016-2026 at 10% and 0.6 behind in 2007-2015 (the 2008 bear-market rallies). On 1960-2007 10% and 15% are 0.1 and 0.3
  ahead (11.4%, 11.5% after tax) with the gain all in 1960-1983 and a loss in 1984-2007; 20% is behind with a -44.6%
  drawdown. No level is ahead in both periods and both halves; within noise.
The rebounds the strategy misses and the failed bounces it avoids look the same on the day; buying earlier collects
both. No change.

## SPY in place of the rotation half (tested 2026-12-08): a tax-for-drawdown trade, not adopted; owner decision

Owner: "test replacing the rotation half with spy". Logged before: "50% VTI held + 50% live" (only 25% in the trend
leg) and the 30/70-70/30 split; this is new. `research_notes/spy_half.py`, `.txt`, five versions named before running,
trend half unchanged, data to 8 Dec 2026, Jul 2007 on only (no rotation half exists before, so no long-history check).

| | CAGR | Sharpe | Max DD | After tax | 2007-15 pre / after / DD | 2016-26 pre / after / DD |
|---|---|---|---|---|---|---|
| Live | 13.0% | 0.84 | -19.6% | 9.1% | 12.6 / 8.7 / -17.5 | 13.4 / 9.5 / -19.6 |
| SPY half, reset on trend trades | 12.7% | 0.72 | -42.2% | 10.3% | 9.8 / 7.6 / -42.2 | 15.2 / 12.3 / -31.6 |
| SPY half bought once, never touched | 12.9% | 0.70 | -41.2% | 10.3% | 10.1 / 7.8 / -41.2 | 15.0 / 12.3 / -31.6 |
| SPY half only while the trend is on | 11.5% | 0.73 | -26.0% | 8.9% | 10.4 / 8.0 / -22.3 | 12.6 / 9.8 / -26.0 |
| VTI half, reset (what the account could hold) | 12.7% | 0.71 | -42.4% | 10.3% | 9.9 / 7.8 / -42.4 | 15.1 / 12.2 / -32.3 |
| 25% rotation + 25% SPY | 13.0% | 0.80 | -26.6% | 9.8% | 11.3 / 8.2 / -26.6 | 14.4 / 10.9 / -23.2 |
| SPY bought and held | 10.4% | 0.60 | -55.2% | 9.0% | 5.7 / 4.4 / -55.2 | 14.3 / 12.3 / -33.7 |

- Before tax the SPY half returns a little less than rotation and doubles the worst drop (-42% against -20%): the held
  half has no exit, so 2008 is -20.2% against +12.2% and 2022 -18.2% against -12.6%.
- After tax it is 1.2 points a year ahead (10.3% against 9.1%), because a held fund realizes nothing and rotation pays
  short-term tax on every switch. All of that lead is 2016-2026 (12.3 against 9.5); in 2007-2015 it is 1.1 behind after
  tax and 2.8 behind before. Fails the both-halves bar; the after-tax lead rests on one period without a deep bear.
- SPY only while the trend is on is behind live on return and drawdown both. The 25/25 mix sits in between on a
  straight line (9.8% after tax, -26.6%).
- SPY itself cannot be held here (Robinhood strategy, wash sales); VTI gives the same result.
Not a better strategy, a different risk level. No change unless the owner wants the deeper drawdown for the tax saving.

## SPY while the trend is off, SSO while it is on (tested 2026-12-08): rejected

Owner: "What about spy when trend is off than sso when its on". 1x while the trend is ON was rejected before; 1x while
it is OFF is new. `research_notes/spy_off.py`, `.txt`, three readings named before running, data to 8 Dec 2026.
Live: 13.0% / 0.84 / -19.6%, 9.1% after tax (2007-15 12.6 / 8.7, 2016-26 13.4 / 9.5).
- **Trend half SSO / SPY, rotation as live:** 13.0% / 0.78 / -30.0%, 8.7% after tax; 2007-15 10.8 / 6.9, 2016-26
  14.9 / 10.3. Same return, 10 points more drawdown, less after tax; 2008 is -9.0% against +12.2%.
- **Whole account SSO / SPY, no rotation:** 14.5% / 0.65 / -58.6%, 11.1% after tax; 2007-15 9.6 / 7.8 (-58.6%), 2016-26
  18.7 / 13.9. The clean comparison is against the trend half run alone with cash / IEF when off, which is the same
  thing except for the off state: 14.6% / 0.73 / -29.8%, 11.4% after tax. Holding SPY when off adds nothing and doubles
  the drawdown. On 1960-2007: 13.0% / 0.67 / -54.3%, 10.3% after tax against 14.1% / 0.78 / -34.5%, 11.2%; behind in
  both halves (8.1 against 10.0, 18.2 against 18.4).
- **Trend half as live, other half SSO / SPY:** 14.7% / 0.70 / -44.8%, 11.3% after tax; behind in 2007-15 before tax
  (11.7 against 12.6). More return only through more exposure (150-200% stock when on).
The S&P's return below its 200-day line has not paid for its risk in either period: stock held there gains in the
rebounds and gives it back in the falls. The higher returns in this table come from dropping rotation for more SSO,
not from the SPY. No change.

## No rotation, the trend rule on the whole account (tested 2026-12-08): more return for more risk; owner decision

Owner: "test dropping rotation, whole account sso when on". The end of the split line logged before (30/70 to 70/30).
`research_notes/trend_only.py`, `.txt`, data to 8 Dec 2026; rules otherwise live (2% band, vol target, IEF / cash when
off, panic leg).

| | CAGR | Sharpe | Max DD | After tax | 2007-15 pre / after / DD | 2016-26 pre / after / DD | Months < -5% / < -10% | Vol |
|---|---|---|---|---|---|---|---|---|
| Live 50/50 | 13.0% | 0.84 | -19.6% | 9.1% | 12.6 / 8.7 / -17.5 | 13.4 / 9.5 / -19.6 | 20 / 1 | 16.2% |
| 75 trend / 25 rotation | 14.0% | 0.79 | -23.3% | 10.4% | 13.2 / 9.7 / -20.2 | 14.7 / 10.9 / -23.3 | 28 / 5 | 18.6% |
| Trend 100% | 14.6% | 0.73 | -29.8% | 11.4% | 13.5 / 10.5 / -28.1 | 15.7 / 12.2 / -29.8 | 32 / 12 | 21.9% |
| SPY held | 10.4% | 0.60 | -55.2% | 9.0% | 5.7 / 4.4 / -55.2 | 14.3 / 12.3 / -33.7 | 24 / 3 | 19.7% |

- Ahead of live in both halves, before and after tax (after tax +2.3 points a year: the rotation half is the heavier
  taxed one and returns about what half of SPY does). On 1960-2007 the trend rule alone is 14.1% / 0.78 / -34.5%, 11.2%
  after tax, against 10.3% / -45.6%, 9.8% for the S&P held.
- It is more exposure, not a better signal: Sharpe falls from 0.84 to 0.73, the worst drop goes from -20% to -30%
  (-34.5% on the long history), thirteen drops deeper than 15% in 19 years, and bad years get worse (2007 -13.9, 2015
  -11.5, 2022 -18.8, 2026 -8.0 so far). It still trails SPY in 2019 and 2023 and loses to live in 2008, 2011, 2020, 2025.
- One signal instead of two: everything rides on the 200-day rule, with no second source of return when it whipsaws.
Passes the both-halves bar as a risk choice. Not adopted: the owner decides the risk level.

## Four follow-ups (2026-12-08, owner: "Do all"): no rule change; dropping VNQ stays the one live candidate

Data to 8 Dec 2026. Live: 13.0% / 0.84 / -19.6%, 9.1% after tax (2007-15 12.6 / 8.7, 2016-26 13.4 / 9.5).

**1. Rotation that does not double up on US stock** (`research_notes/rot_overlap.py`, `.txt`; six universes named first).

| | CAGR | Sharpe | Max DD | After tax | 2007-15 pre / after | 2016-26 pre / after | Months < -5% | Corr. with SSO |
|---|---|---|---|---|---|---|---|---|
| Live (7 funds) | 13.0% | 0.84 | -19.6% | 9.1% | 12.6 / 8.7 | 13.4 / 9.5 | 20 | 0.57 |
| Without VTI | 13.4% | 0.87 | -17.6% | 9.7% | 12.2 / 8.6 | 14.4 / 10.6 | 18 | 0.50 |
| Without VNQ | 13.7% | 0.89 | -18.6% | 10.0% | 12.2 / 8.8 | 15.1 / 11.0 | 18 | 0.57 |
| Without VTI and VNQ | 13.4% | 0.90 | -17.6% | 9.9% | 11.0 / 8.0 | 15.4 / 11.5 | 15 | 0.42 |
| No US stock while the trend is on | 13.1% | 0.87 | -20.4% | 9.7% | 10.5 / 7.6 | 15.3 / 11.4 | 15 | 0.43 |
| TLT GLD DBC only while on | 12.4% | 0.95 | -19.0% | 9.4% | 10.7 / 7.8 | 13.9 / 10.6 | 12 | 0.06 |
| TLT GLD DBC only, always | 12.3% | 0.96 | -19.5% | 9.4% | 10.9 / 8.0 | 13.6 / 10.5 | 12 | 0.04 |

Removing stock funds does what it should to risk (fewer bad months, higher Sharpe, correlation with SSO from 0.57 to
0.04) but every version is behind before tax in 2007-2015 by 0.4 to 2.1 points; the gains are all 2016-2026. Without
VNQ is the nearest: ahead after tax in both halves (8.8 against 8.7, 11.0 against 9.5), 0.4 behind before tax in the
first. Same verdict as the VNQ study: a candidate, not proven. Fails the both-halves bar as tested.

**2. How large a difference is more than noise** (`noise_band.py`, `.txt`; paired block bootstrap, 63-session blocks,
4000 draws, before tax, annual log return against live).

| Variant | Difference | Standard error | 90% interval | Ahead in |
|---|---|---|---|---|
| 1% band | -0.75 | 0.68 | -1.9 to +0.4 | 13% |
| 3% band | -0.01 | 0.42 | -0.7 to +0.7 | 47% |
| 4% band | +0.45 | 0.57 | -0.5 to +1.4 | 77% |
| No vol target | +0.16 | 0.82 | -1.3 to +1.4 | 61% |
| No panic leg | -0.61 | 0.57 | -1.5 to +0.4 | 14% |
| Rotation without VTI | +0.35 | 0.48 | -0.4 to +1.2 | 78% |
| Rotation without VNQ | +0.66 | 0.47 | -0.1 to +1.4 | 92% |
| Rotation TLT GLD DBC only | -0.58 | 1.10 | -2.4 to +1.2 | 30% |
| 75 trend / 25 rotation | +0.84 | 1.07 | -1.0 to +2.6 | 79% |
| Trend on the whole account | +1.42 | 2.15 | -2.2 to +5.0 | 76% |
| Unlevered trend + rotation | -2.85 | 1.06 | -4.6 to -1.1 | 1% |
| Live minus SPY held | +2.36 | 2.63 | -1.8 to +6.8 | 82% |

Placebo, the average's window from 180 to 220 sessions: 12.6% to 13.4%, standard deviation 0.32 points. **Yardstick:
for a small rule change the standard error is about 0.5 points a year on these 19 years, so under about 1 point is
noise and nothing logged so far clears it except leverage itself (unlevered: -2.9, 1% of draws ahead).** The live
rules' own lead over SPY, +2.4 points, is not statistically established on this window either (82%); the case for
them rests on the drawdown (-20% against -55%) and on 1960-2007, not on the 2007-2026 return.

**3. The trend rule unchanged on other markets** (`other_markets.py`, `.txt`; 13 indexes, local currency, Yahoo
closes, assumed dividends, US T-bill as cash everywhere, 2x built, before tax).

| Market (from) | Index held: CAGR / Sharpe / DD | 1x when on: CAGR / Sharpe / DD | Live rule 2x: CAGR / Sharpe / DD |
|---|---|---|---|
| S&P 500 (1929) | 9.2 / 0.56 / -85 | 10.0 / 0.82 / -51 | 13.2 / 0.72 / -60 |
| Nasdaq Comp (1972) | 11.2 / 0.62 / -77 | 11.8 / 0.89 / -56 | 16.0 / 0.81 / -43 |
| Russell 2000 (1988) | 9.5 / 0.53 / -59 | 6.5 / 0.52 / -38 | 6.5 / 0.40 / -47 |
| NYSE Comp (1971) | 9.7 / 0.65 / -58 | 8.8 / 0.82 / -27 | 10.2 / 0.59 / -56 |
| Canada TSX (1980) | 9.0 / 0.64 / -49 | 9.2 / 0.91 / -27 | 12.0 / 0.71 / -40 |
| UK FTSE 100 (1985) | 9.1 / 0.60 / -47 | 6.8 / 0.63 / -26 | 7.6 / 0.45 / -50 |
| Germany DAX (1989) | 8.0 / 0.47 / -73 | 9.0 / 0.67 / -27 | 9.9 / 0.53 / -42 |
| France CAC (1991) | 7.6 / 0.45 / -63 | 6.4 / 0.53 / -30 | 5.9 / 0.37 / -49 |
| Japan Nikkei (1971) | 7.9 / 0.47 / -76 | 7.1 / 0.57 / -44 | 7.5 / 0.45 / -61 |
| Hong Kong (1988) | 9.2 / 0.48 / -64 | 7.4 / 0.52 / -48 | 10.1 / 0.53 / -64 |
| Australia (1993) | 9.0 / 0.64 / -51 | 6.8 / 0.67 / -23 | 8.9 / 0.53 / -40 |
| Korea KOSPI (1998) | 10.7 / 0.51 / -55 | 11.5 / 0.67 / -39 | 11.4 / 0.59 / -61 |
| Brazil Bovespa (1994) | 19.3 / 0.71 / -64 | 12.9 / 0.67 / -60 | 13.1 / 0.61 / -76 |

The signal's risk effect is general: unlevered, it cuts the worst drop in all 13 markets and raises Sharpe in 11.
Its return effect is not: unlevered it returns more than the index in 5 of 13, and the levered live rule in 7 of 13,
losing on the Russell 2000, FTSE, CAC, Nikkei, Australia and Brazil. The large return edge is a US large-cap result
(S&P, Nasdaq) plus Canada and Germany; on choppier, lower-trend markets 2x whipsaw costs more than leverage earns.
Reason to expect less from the rule on the S&P than its backtest shows, and no reason to change it.

**4. Tax handling** (`tax_handling.py`, `.txt`; after tax).

| | After tax | 2007-15 | 2016-26 | Events |
|---|---|---|---|---|
| Live | 9.10% | 8.70 | 9.47 | |
| Year-end loss harvest into a similar fund | 9.07% | 8.70 | 9.45 | 18 harvests |
| Harvest at any month-end when 5% under cost | 8.85% | 8.54 | 9.15 | 11 |
| Keep a rotation fund 300-365 days old with a gain until long-term | 9.18% | 8.46 | 9.81 | 4 delays |
| Year-end harvest + long-term wait | 9.15% | 8.45 | 9.79 | |

Harvesting adds nothing: losses are realized soon anyway by the next signal and carry forward, while the swap costs
10bp and restarts the holding period. The long-term wait fired four times in 19 years and its halves point opposite
ways. Lot choice is already handled live (highest cost first). The tax drag is the short-term gains on SSO and
rotation exits, which only fewer switches can reduce. No change.

## LVHD, the low-volatility high-dividend fund (studied 2026-12-08): no role for it

Owner: "And what about lvhd, look into it". Franklin U.S. Low Volatility High Dividend ETF: about 115 US stocks chosen
for yield and low price and earnings volatility, a quarter utilities, then financials and staples; 0.27% a year, about
3.6% yield; listed 28 Dec 2015, so only 2016 on (no 2008, no first half). `research_notes/lvhd.py`, `.txt`.
- **The fund itself, 2016 - 8 Dec 2026:** 9.1% a year against 13.9% for SPY, volatility 15.3% against 17.8%, beta 0.61,
  correlation with SSO 0.71. It held up in slow declines (2018 Q4 -5.4% against -13.5%; 2022 -1.8% against -18.2%) and
  not at all in a crash (Feb-Mar 2020 -36.9% against -33.7%; worst drop -37.3%).
- **In the rotation list** (top 2 of 8): 13.3% / 0.90 / -18.4%, 9.4% after tax against live 13.4% / 0.90 / -19.6%,
  9.5%; picked in 16 of 131 months. In place of VNQ 14.0%, 9.8%; in place of VTI 13.3%, 9.6%. The VNQ swap's gain is the
  removal of VNQ: the list without VNQ and without LVHD does 15.1% / 1.00 / -18.6%, 11.0% on the same days.
- **Held by the trend half while the trend is off:** 12.5% / 0.85 / -19.0%, 8.6% after tax. Behind, as utilities and
  staples were.
- **Held in place of the rotation half:** 13.1% / 0.84 / -33.1%, 10.1% after tax; VTI in the same seat 15.1% / -32.3%,
  12.2%. A 20% held slice: 12.8% / 0.93 / -19.7%, 9.1%.
A stock fund with less upside and the same crash risk, and its 3.6% yield is taxed every year. Same verdict as the
utilities and staples test of 2026-11-20. No change.

## LVHI, the international low-volatility high-dividend fund (studied 2026-12-08): better than EFA, still no role

Owner: "what about lvhi, non us". Franklin International Low Volatility High Dividend ETF: about 190 developed-market
stocks outside the US (Canada, Japan, UK, France; a quarter financials, a sixth energy), currency-hedged to the dollar,
0.40% a year, about 3.3% yield; listed 28 Jul 2016. `research_notes/lvhd.py` with `SYM=LVHI`, output `lvhi.txt`.
- **The fund itself, Aug 2016 - 8 Dec 2026:** 11.0% a year against 8.7% for EFA and 14.2% for SPY; volatility 13.6%,
  beta 0.53, correlation with SSO 0.70. 2018 Q4 -5.8%, 2022 +3.8%, Feb-Mar 2020 -31.6% (worst drop -32.3%). **The
  return is one period: 3.5% a year in 2016-2020, 16.8% in 2021-2026** (value and energy stocks, and the currency hedge
  paying while US rates were above foreign ones).
- **In the rotation list** (top 2 of 8): 13.0% / 0.86 / -19.6%, 9.2% after tax, the same as live (13.0% / 0.86 / -19.6%,
  9.2%); picked in 15 of 125 months. In place of EFA 12.8%, 9.0%. In place of VTI 13.8% / 0.94 / -18.8%, 10.1%. In place
  of VNQ 14.4%, 10.5%, but the list with VNQ only removed does 14.6%, 10.7%.
- **Held while the trend is off:** 12.1% / 0.81, 8.3% after tax. Behind.
- **Held in place of the rotation half:** 14.1% / 0.92 / -30.6%, 10.7% after tax (2016-2020 11.5 against live 14.9;
  2021-2026 16.2 against 11.9); VTI in that seat 15.1% / -32.3%, 12.1%. A 20% held slice 12.8% / 0.93 / -19.8%, 9.1%.
The best figures (+0.8 for the VTI swap, +1.1 for the held half) are within the noise yardstick, on ten years with no
first half and with the fund's own return all in the last five. No change.

## Owner decision 2026-12-08: VNQ DROPPED from the rotation list

Owner: "drop vnq from rotation", after the VNQ study (2026-12-01), the rotation-overlap test and the noise test of
today. The list is now VTI EFA EEM TLT GLD DBC; everything else unchanged (top 2 by 6-month return, each must beat
T-bills). Applied in `public_run.py` and `backtest.py` (VNQ prices stay loaded there for the research scripts).
Evidence as logged: 13.7% / 0.89 / -18.6%, 10.0% after tax against 13.0% / 0.84 / -19.6%, 9.1% with VNQ; 2007-2015
12.2 / 8.8 after tax against 12.6 / 8.7, 2016-2026 15.1 / 11.0 against 13.4 / 9.5; ahead in 92% of resampled histories,
+0.66 points with a standard error of 0.47. Short of proof (0.4 behind before tax in the first half); taken as a
simplification that removes a weak momentum fund with heavily taxed income.
Effect today: none. The strategy holds no VNQ (100% BOXX; December's rotation picked nothing with or without it).
The strategy may no longer buy VNQ. From here "live" in the research scripts means the six-fund list, so their
baseline moves to the figures above; results logged before this date were measured against the seven-fund list.

## 4% band on the six-fund list (tested 2026-12-08): an isolated peak, no change

Owner: "test the 4% band on the six-fund list". `research_notes/band4_six.py`, `.txt`: bands 2% to 6% with the paired
bootstrap against 2%. Whole strategy Jul 2007 - 8 Dec 2026 (six funds); trend half alone 1960 - Jun 2007.

| Band | 2007-2026: CAGR / Sharpe / DD | After tax | 2007-15 / 2016-26 after tax | vs 2% (s.e.), ahead in | 1960-2007: CAGR / Sharpe / DD | After tax | vs 2% (s.e.), ahead in |
|---|---|---|---|---|---|---|---|
| 2% (live) | 13.7% / 0.89 / -18.6% | 10.0% | 8.8 / 11.0 | | 14.1% / 0.78 / -34.5% | 11.2% | |
| 2.5% | 13.9% / 0.90 / -17.8% | 10.3% | 8.5 / 11.7 | +0.16 (0.40), 63% | 13.9% / 0.77 / -36.9% | 11.0% | -0.13 (0.50), 38% |
| 3% | 13.7% / 0.89 / -18.1% | 10.1% | 8.7 / 11.3 | -0.01 (0.42), 47% | 13.4% / 0.75 / -34.6% | 10.7% | -0.56 (0.52), 14% |
| 3.5% | 14.0% / 0.90 / -17.8% | 10.3% | 8.9 / 11.3 | +0.19 (0.48), 63% | 14.1% / 0.78 / -31.0% | 11.1% | +0.02 (0.72), 49% |
| 4% | 14.3% / 0.91 / -17.8% | 10.5% | 8.7 / 11.8 | +0.45 (0.57), 76% | 14.8% / 0.81 / -29.1% | 11.8% | +0.68 (0.91), 76% |
| 4.5% | 13.7% / 0.88 / -17.8% | 10.0% | 7.9 / 11.7 | -0.07 (0.67), 45% | 14.2% / 0.77 / -41.6% | 11.3% | +0.11 (1.05), 53% |
| 5% | 13.4% / 0.86 / -17.8% | 9.8% | 7.7 / 11.4 | -0.34 (0.70), 31% | 13.3% / 0.73 / -41.9% | 10.6% | -0.70 (1.15), 26% |
| 6% | 13.0% / 0.84 / -19.2% | 9.5% | 7.4 / 11.1 | -0.68 (0.77), 18% | 12.6% / 0.70 / -41.8% | 10.0% | -1.30 (1.25), 15% |

4% is the best width in both periods, by 0.5 to 0.7 points, less than one standard error each time (76% of draws),
and level or 0.1 behind in the first half of each (8.7 against 8.8 after tax; 7.1 against 7.5). Its neighbours do
not support it: 3.5% and 4.5% are level with 2% in both periods, and on 1960-2007 the drawdown jumps from -29% at 4% to
-42% at 4.5%, so the 4% result turns on a few exits landing on the right side of a line. A real effect would show a
slope around it; this is a spike. The one solid gain is fewer switches (0.9 a year against 1.7), worth a little tax.
No change.

## 1929 - 1959, a period never used before (2026-12-08): the rule holds up, the 4% band does not, the worst case is worse

Owner: "And is there longer history to test?". Yes for the trend half: the S&P index has daily closes from 30 Dec
1927; earlier long runs began in 1960 only because the T-bill series did. `research_notes/pre1960.py`, `.txt`, with
cash from FRED TB3MS (`TB3MS.csv`; 1928-1933 set by year), dividends 4.5% a year, 2x built as before. No for the
rotation half: its funds begin 2004-2006 and index stand-ins for gold, commodities and foreign stock before the
1970s do not exist as daily series.

| 1929-1959, trend half alone | CAGR | Sharpe | Max DD | After tax | 1929-42 | 1943-59 |
|---|---|---|---|---|---|---|
| Live rule (2% band, vol target) | 12.8% | 0.69 | -61.2% | 10.8% | -1.6% | 26.0% |
| 4% band | 12.3% | 0.67 | -65.5% | 10.1% | 0.4% | 22.9% |
| Rule unlevered | 9.1% | 0.63 | -46.9% | 7.5% | 2.2% | 15.1% |
| No vol target | 14.4% | 0.59 | -78.1% | 12.3% | -0.8% | 28.3% |
| Index held | 7.6% | 0.43 | -84.4% | 7.0% | -2.2% | 16.3% |
| 2x held | 7.3% | 0.39 | -98.6% | 6.7% | -15.2% | 30.0% |

- **The rule works out of sample**: 12.8% against 7.6% for the index with a smaller worst drop, on data no rule here
  was fitted to. All of the gain is 1943-1959; over 1929-1942 it lost 1.6% a year for fourteen years (index -2.2%).
- **The worst case is far worse than the 1960-2026 record shows: -61%**, against -35% (1960-2007) and -30% (2007-2026
  for the trend rule alone). The 1930s had repeated rallies above the average that failed (1930, 1932, 1934, 1937,
  1939: -30% in a year the index lost 1%). At the live 50/50 that is roughly a 30% loss from the trend half alone.
- **The 4% band is behind 2% here** (-0.5 points, ahead in 35% of draws; over 1929-2007 +0.2 with s.e. 0.8). Bands by
  return on 1929-1959: 2.5 > 3.5 > 2 = 3 > 4.5 > 4 > 5 > 6. Confirms the spike reading of the last section.
- The vol target earns its place: without it the drop is -78%.
Caveats: 1930s index closes were not tradable prices, no 2x daily fund existed, and 1929-32 is one event. No change.

## 2.5% band (owner 2026-12-08, "Test 2.5 band then"): level with 2%, no change

Read from the two runs above (`band4_six.txt`, `pre1960.txt`), no new run. Against the live 2% band:
2007-2026, six funds: 13.9% / 0.90 / -17.8%, 10.3% after tax against 13.7% / 0.89 / -18.6%, 10.0%; +0.16 (s.e. 0.40),
ahead in 63% of draws; 2007-2015 11.7 / 8.5 after tax against 12.2 / 8.8, 2016-2026 15.8 / 11.7 against 15.1 / 11.0;
1.3 switches a year against 1.7. 1960-2007, trend half: 13.9% / 0.77 / -36.9%, 11.0% against 14.1% / 0.78 / -34.5%,
11.2%; -0.13 (0.50), 38%. 1929-1959: 13.4% / 0.72 / -60.2%, 11.2% against 12.8% / 0.69 / -61.2%, 10.8%; +0.53 (0.64),
79%. 1929-2007 together: +0.16 (0.39), 65%. Ahead in two periods of three, behind in one and in 2007-2015, never by
a standard error. Indistinguishable from 2%. No change.

## Uneven band with an earlier sell, and a profit-lock ratchet (tested 2026-12-09): rejected

Owner: "Also I want uneven band maybe, lock down profit early". Uneven bands with a later sell or a different buy
level, take-profits and trailing stops are logged above; a tighter sell side was not. `research_notes/uneven_band.py`,
`.txt`, eleven versions named before running, three periods (whole strategy with six funds 2007-2026; trend half
alone 1960-2007 and 1929-1959). After-tax CAGR, and the bootstrap lead over live with its standard error:

| Buy / sell level | 2007-2026 | lead | 1960-2007 | lead | 1929-1959 | lead | Switches/yr (2007-26) |
|---|---|---|---|---|---|---|---|
| Live +2 / -2 | 10.0% | | 11.1% | | 10.8% | | 1.7 |
| +2 / -1 | 10.0% | +0.2 (0.5) | 10.7% | -0.4 (0.6) | 10.7% | 0.0 (0.6) | 2.2 |
| +2 / 0 | 9.9% | 0.0 (0.6) | 10.9% | +0.1 (0.8) | 10.4% | -0.2 (0.9) | 2.8 |
| +2 / +1 | 9.4% | -0.5 (0.8) | 9.6% | -0.4 (1.0) | 10.7% | +0.1 (1.0) | 4.8 |
| +3 / -1 | 9.9% | +0.1 (0.6) | 10.0% | -1.2 (0.7) | 11.1% | +0.6 (1.1) | 1.9 |
| +3 / 0 | 9.8% | -0.1 (0.7) | 10.0% | -1.0 (1.0) | 10.6% | 0.0 (1.3) | 2.2 |
| +4 / 0 | 9.7% | -0.2 (0.8) | 9.9% | -1.1 (1.1) | 11.0% | +0.7 (1.5) | 1.7 |
| +2.5 / -1.5 | 10.2% | +0.3 (0.4) | 10.6% | -0.5 (0.6) | 10.7% | 0.0 (0.8) | 1.8 |
| Sell at 0 once 5% above | 9.7% | -0.3 (0.5) | 10.8% | 0.0 (0.6) | 9.9% | -0.9 (0.7) | 2.5 |
| Sell at 0 once 8% above | 9.8% | -0.1 (0.4) | 11.0% | +0.1 (0.5) | 10.1% | -0.6 (0.6) | 2.2 |
| Sell at 0 once 10% above | 9.9% | 0.0 (0.4) | 11.1% | +0.1 (0.5) | 9.9% | -0.9 (0.5) | 2.1 |
| Sell at +2 once 10% above | 9.6% | -0.5 (0.3) | 9.8% | -0.6 (0.4) | 9.8% | -0.6 (0.4) | 2.6 |

- No version is ahead after tax in all three periods; none leads live by a standard error anywhere, and several are
  behind by more than one (+3/-1 on 1960-2007, the ratchets on 1929-1959, the +2 ratchet in all three).
- An earlier sell does trim the worst drop a little (2007-2026 -17.6% against -18.6%; 1929-1959 -54% to -59% against
  -61%), and pays for it in switches: 2.2 to 4.8 a year against 1.7, each a short-term gain or a small loss, with the
  buy-back usually higher than the sale. Average SSO holding falls from 224 sessions to 77-170, so fewer gains reach
  the long-term rate.
- The profit lock does not lock profit: a market 5-10% above its average that falls back to it has mostly recovered
  (that is what a pullback in an uptrend looks like), and the ratchet sells exactly those.
Same finding as the take-profit and trailing-stop tests: on the S&P, selling strength or selling early costs a
little; the 2-point cushion below the average is what keeps the rule in through ordinary dips. No change.

## Owner decision 2026-12-09: band widened from 2% to 2.5%

Owner: "Change to 2.5 band", after the band tests of 2026-12-08. `HYST` in `public_run.py` and `BAND` in `backtest.py`
are 0.025: SSO is bought when SPY closes more than 2.5% above its 200-day average and sold more than 2.5% below.
Evidence as logged: indistinguishable from 2% on return (+0.16 with s.e. 0.40 on 2007-2026, -0.13 (0.50) on 1960-2007,
+0.53 (0.64) on 1929-1959), with fewer switches (1.3 a year against 1.7 since 2007). Six funds, 2.5% band, Jul 2007 -
8 Dec 2026: **13.9% / 0.90 / -17.8%, 10.3% after tax** (2007-2015 11.7 / 8.5, 2016-2026 15.8 / 11.7). Taken for the
lower switching, not for return.
Effect today: none. The trend has been off since 20 Nov (SPY then 5.5% below the average), which is off under either
width; the switch-on level moves from +2% to +2.5% (about $751 against $747 on 8 Dec). The research scripts pass
band=.02 explicitly as "live"; from here the live rule is 2.5% and new scripts should say so.

## Reversed rule in a tighter band (tested 2026-12-09): rejected at every width

Owner: "What about reversed in a tighter band" (buy SSO below the average, sell above). The reversed 2% band was
rejected on 2026-12-02. `research_notes/reversed_tight.py`, `.txt`: reversed at 2.5 / 2 / 1.5 / 1 / 0.5 / 0%, three
periods. Live (buy above +2.5%, sell below -2.5%): 13.9% / -17.8%, 10.3% after tax (2007-2026, whole strategy);
13.9% / -35.9%, 10.9% (1960-2007, trend half); 13.4% / -60.2%, 11.2% (1929-1959).
- 2007-2026, whole strategy: 7.3% to 8.3%, 4.6% to 5.1% after tax, worst drop -27%; most of that return is the
  rotation half, which the trend rule does not touch.
- 1960-2007, trend half: 1.2% to 2.7% a year, 0.3% to 1.2% after tax, worst drop -56% to -66%; the index held did 10.3%.
- 1929-1959, trend half: -1.0% to -2.1% a year, worst drop -76% to -78%; the index held did 7.6%.
Width makes no difference (the best of the six is never the same twice and the range is about a point): the rule is
in SSO on the 21% to 34% of days the S&P is below its average, which is where its losses are, and in cash on the rest,
which is where its gains are. Tightening the band only adds switches (1.3 to 5.9 a year). No change.

## Owner decision 2026-12-11: idle cash is invested every Friday

Owner: "every Friday, buy the cash into box". `FRIDAY_CASH_MIN = 5.0` in `public_run.py`: at a Friday 15:50 run
with no other trade, the strategy's own idle cash (ledger cash: swept deposits, credited dividends, rounding left
from trades), if $5 or more, is bought into the target holding furthest below target, less $1 for cent rounding.
That is BOXX whenever the strategy is in BOXX, as now; when it holds SSO or rotation funds the cash goes to those
targets instead, because a BOXX position outside the targets would force a full reset trade the next day. Buys only;
the autopilot's $100 and any account cash the ledger does not own are never used. The 1% idle-cash backstop on other
days is unchanged. A Friday on which the market is closed is skipped: the cash waits a week (or for the next trade).
No backtest: this is housekeeping on about 0.5% of the strategy.

Same day, owner on what counts as cash (account cash $532: $368.64 the strategy's, $100 the autopilot's reserve, a $2.05
deposit, about $61 of dividends and rebalance leftovers from the autopilot's own stocks): **"Everything above $100"**.
`friday_sweep` in `public_run.py`: at a Friday run, all account cash above the autopilot's $100 that the ledger does
not already own is added to the strategy as new money (`flows.csv`, total put in) and the Friday buy invests it. More
than $500 unexplained is not taken, only reported (it may be an owner transfer or an autopilot rebalance in progress).
Consequence the owner accepted: the autopilot's dividends move to the strategy week by week, so its basket shrinks
relative to the strategy; the money counts as put in, not as strategy return.

## Death cross (50-day below 200-day) event study (2026-12-15): a late, weak signal; no change

Owner: "study spy's death crossing of 50 dma vs 200 dma". The cross as the trend half's signal was already rejected
twice (fifty.py, fifty_long.py). This is an event study on the S&P 500 price index, 1928 to 2026-12-15 (intraday last
bar), 50 death crosses (`research_notes/death_cross.py`, `death_cross.txt`). Price returns, no dividends.
- Forward return after a death cross: 3 months +3.2% mean / +0.8% median (any day +1.9 / +2.5), 12 months +5.4% /
  +8.6% (any day +7.9 / +9.4), positive in 68% (any day 70%). Slightly weak, not bearish. After golden crosses +10.4%.
- By era the sign flips: 1928-59 +1.9% at 12 months, 1960-89 +1.4%, 1990-2026 +12.6% and positive in 82% (14 of 17).
- At the cross the index is already a median 9.5% off its 1-year high. Further fall before the next golden cross:
  median 7.4%; under 5% in 40%, over 20% in 18% (1929, 1937, 1940, 1962, 1969, 1973, 1981, 2000, 2007).
- Selling at the death cross and buying at the golden cross got back in lower in only 26% of cases (median re-entry
  4.3% higher). Since 1990 it paid twice: 2000 (-33%) and 2007 (-40%).
- The live rule (2.5% band, here on the price index) was already off at 90% of death crosses, by a median 20 sessions.
- State as of 2026-12-15 (intraday): 50-day 1.4% above the 200-day; a cross in about 6-8 sessions if prices stay here.
Verdict: the cross adds no information the live rule lacks; it confirms what the 200-day band said a month earlier.

## Golden cross for re-entry (tested 2026-12-15): rejected

Owner: "test golden cross for re-entry". Exit kept at -2.5%; five ways of using the 50/200 golden cross to get back
in (`research_notes/golden_reentry.py`, `.txt`). Before tax CAGR / worst drop; lead over live with bootstrap s.e.
| re-entry | 2007-2026 whole strategy | 1960-2007 trend half | 1929-1959 trend half |
|---|---|---|---|
| live, above +2.5% | 13.9 / -17.8 | 13.9 / -35.9 | 13.4 / -60.2 |
| +2.5% and 50d above 200d | 14.1 / -17.8, +0.1 ± 0.5 | 13.0 / -30.4, -0.8 ± 0.7 | 12.6 / -58.5, -0.7 ± 1.1 |
| +2.5% or golden cross | identical to live in all three: the cross never came first | | |
| golden cross if a death cross since exit | 13.9, 0.0 ± 0.4 | 12.5, -1.2 ± 0.6 | 12.3, -1.1 ± 1.0 |
| 50d above 200d and SPY above 200d, no band | 13.2 / -19.4, -0.7 ± 0.6 | 12.2 / -37.8, -1.5 ± 0.7 | 11.8, -1.4 ± 1.1 |
| same, plus exit on a death cross | 13.4, -0.5 ± 0.6 | 12.2, -1.5 ± 0.7 | 12.1, -1.2 ± 1.1 |
None ahead in more than one period; four are behind in all three or level. The golden cross comes after the +2.5%
level, so waiting for it only delays re-entry. No change.

## Five other directions (2026-12-15, owner "Do all 5"): one small candidate (SPUU), nothing else

Scripts in `research_notes/`: `rh.py` (helpers), `mf.py`, `nonprice.py`, `spuu.py`, `puts.py`, outputs `.txt`.
Live = six funds, 2.5% band: 13.9% / 0.90 / -17.8%, 10.3% after tax, Jul 2007 - 2026-12-08.
1. **Account placement (no backtest; read from STRATEGY.md, not edited).** Tax drag: this strategy 3.6 points a year
   (38.8/18.8 rates); the Robinhood strategy about 8 (23.25% to 15.10%, 2015-2026, 40.8/23.8 rates); SPMO held, as the
   IRA does, about 2.3 and only on sale. The IRA shelters the holding that needs it least. Owner's stated position
   there (2026-09-06): gains are offset by a separate loss-harvesting account, so after-tax is not the objective.
   Public's API serves non-IRA accounts only, so this strategy cannot be run by the agent in an IRA at Public.
2. **Managed futures (RYMFX 2007+, AQMIX 2010+, DBMF 2019+), five roles.** Added to the rotation list: +0.0 ± 0.2,
   +0.3 ± 0.5, +0.2 ± 0.8 a year; 2022 improves from -9.0% to -6.2 / -1.3 / -3.9%. Held as a fixed sleeve (20%, 25%,
   or the whole rotation half): 1.0 to 5.1 a year behind on every fund. As the trend-off holding: -0.4, -0.3, +0.4.
   Not adopted: every lead is within noise, and the only fund with a 2008 record (RYMFX) returned 0.9% a year.
3. **Non-price signals.** Credit (HYG against IEF, 2007+ only; FRED unreachable so no older spread data): as a
   filter on SSO -2.5 ± 1.2, half size -1.2 ± 0.6, 50-day -2.2 ± 1.6; as an early re-entry it never fired before
   +2.5% (identical to live). Yield curve (^TNX - ^IRX): half SSO while inverted -0.7 ± 0.6 on 2007-2026 but
   +0.4 ± 0.5 on 1963-2007; inverted in last 12 months -0.9 / -0.3; year after inversion ends -0.2 / -0.8. Rejected.
4. **SPUU in place of SSO.** Expense ratio about 0.60% against about 0.87-0.91% (web sources, not the prospectus).
   Since 2020 SPUU returned 0.53 a year more than SSO (0.26 to 0.74 every year 2020-2026); daily correlation 0.997.
   Its 2014-2019 data is unreliable (2015 -4.5, 2019 +2.1 against SSO). In the strategy since Jun 2014: 13.71 against
   13.51, +0.17 ± 0.11. Costs: median dollar volume $4.6M a day against $268M; quoted spread 2026-12-15 0.12%
   (179.16 / 179.37) against 0.02% for SSO. At about 1.3 round trips a year the spread costs roughly 0.15% of the
   SSO position a year, against 0.3-0.5% saved in fees. Net gain about 0.1 a year on the account. Owner's call.
5. **Puts (model-priced: Black-Scholes at VIX x (1 + 2 x OTM), 3-month, rolled monthly, 3% cost each way).**
   Live + 10%-out puts while holding SSO: 13.4% / -17.6% (-0.5 ± 0.8) on 2007-2026, 10.5% against 12.7% (-2.0 ± 1.1)
   on the trend half 1990-2007. 5%-out: -2.0 and -4.6. Puts in place of the exit: -2.0 to -8.1, worst drop -65% to
   -68% on 1990-2007. Rejected; and the prices are an estimate, not a record.

Owner decision 2026-12-15 on SPUU: "Keep sso". Public allows only whole-share buys of SPUU (get_instrument:
fractionalTrading LIQUIDATION_ONLY), so the swap would need whole-share order logic and leave up to one share
(about $180) uninvested per buy, for a gain of about 0.1 a year. SSO stays. Do not re-propose unless Public opens
fractional buying in SPUU.

## Strategy against an S&P fund with loss harvesting (2026-12-15, owner question): no rule change

`research_notes/tlh_compare.py`, `.txt`. Fund-level harvesting (a lot 5% under cost is swapped into a similar fund),
tax saved reinvested, liquidated at the end; after-tax CAGR to 2026-12-08 (worst drop). Stock-level harvesting
(direct indexing) not simulated: no constituent data.
| start | strategy | S&P held | harvested, losses offset ST gains elsewhere | offset LT gains | no other gains | 50/50 netted |
|---|---|---|---|---|---|---|
| 2007-07 | 10.3 (-20) | 9.0 (-56) | 10.5 | 9.7 | 9.8 | 10.2 (-31) |
| 2009 | 10.9 | 12.6 (-34) | 13.0 | 12.8 | 12.9 | 12.0 (-25) |
| 2010 | 10.6 | 12.0 | 12.1 | 12.0 | 12.1 | 11.4 |
| 2012 | 11.3 | 12.6 | 12.6 | 12.6 | 12.6 | 12.0 |
| 2014 | 10.0 | 11.4 | 11.4 | 11.4 | 11.4 | 10.7 |
| 2016 | 11.7 | 12.3 | 12.5 | 12.4 | 12.5 | 12.1 |
| 2018 | 10.3 | 11.4 | 11.9 | 11.6 | 11.8 | 11.1 |
| 2020 | 11.6 | 11.7 | 12.8 | 12.0 | 12.4 | 12.1 (-23) |
| 2022 | 7.5 (-18) | 8.4 (-25) | 9.8 | 8.7 | 9.2 | 8.5 (-18) |
The strategy is ahead after tax only from the 2007 start (the one window holding a 2008-size fall); from every later
start the S&P held is ahead by 0.1 to 1.7 a year before any harvesting. Harvesting adds 0 to 1.5 a year, all of it
from crash years (2008, 2020, 2022); nothing was harvested from 2012 or 2014 starts. The strategy's worst drop is
-18 to -20% against -25 to -56%.

## Other funds in VTI's rotation seat (tested 2026-12-17): no change

Owner: "Switch vti from the rotation with other candidates". Fourteen replacements named first
(`research_notes/vti_swap.py`, `.txt`); Jul 2007 - 2026-12-08, everything else as live. Live: 13.9% / 0.90 / -17.8%,
10.3% after tax, halves 11.7 / 15.8. Lead over live a year, bootstrap s.e., share of resamples ahead:
DVY +0.39 ± 0.44 (82%; 14.4%, halves 11.9 / 16.4), RSP +0.16 ± 0.39 (66%; 12.4 / 15.6), VGK +0.06 ± 0.55,
VUG -0.01 ± 0.49 (worst drop -23.2%), VTV -0.11, IWM -0.20 (2026 -8.2% against -3.6%), MDY -0.24 (-20.3%),
VNQ -0.32, none -0.33 (halves 10.5 / 16.1), VIG -0.33, EWJ -0.38, LQD -0.38, TIP -0.45, IEF -0.55 ± 0.62.
Nothing is one standard error ahead, and the best of 14 tries would be expected to show about this much by luck.
The bond funds and "none" give up 1.0 to 1.6 a year in 2007-2015. VTI stays.

## RSP and DVY together in the rotation (tested 2026-12-17): rejected

Owner: "test RSP and DVY together in the rotation" (`research_notes/rsp_dvy.py`, `.txt`). Live 13.9% / -17.8%, 10.3%
after tax. RSP+DVY in place of VTI: 13.2% / -18.3%, 9.7% after tax, -0.65 ± 0.51 (ahead in 10% of resamples).
VTI+RSP+DVY: 13.0%, 9.3%, -0.81 ± 0.48. VTI+DVY -0.44 ± 0.38; VTI+RSP -0.51 ± 0.43. Cause: with two or three US
stock funds in the list both rotation slots go to US stock in 22 to 37 of 233 months (never with one), next to SSO;
2016-2026 falls from 15.8% to 13.7-14.9% and 2022 from -9.0% to as low as -12.7%. One US stock fund in the list is the limit.

## Owner decision 2026-12-17: DVY takes VTI's place in the rotation

Owner: "dvy for vti" (and, in the Robinhood chat the same day, "I will switch public": the Robinhood strategy now
uses VTI, so VTI must not trade here). Rotation list: DVY EFA EEM TLT GLD DBC. VTI is added to the reserved tickers
in `public_run.py`; its last sales here (2026-12-01) were gains, so no wash sale is open. Evidence as measured: DVY
in VTI's seat +0.39 ± 0.44 a year, not distinguishable from luck (best of 14 tried). Backtest with DVY, its
dividends taxed yearly: 14.4% / 0.94 / -17.6%, 10.6% after tax (Jul 2007 - 2026-12-08). "Live" in the research
scripts now means this list; earlier entries were measured against the VTI list.
**Immediate effect:** DVY's 6-month return at the 2026-11-30 month-end is +5.4%, above the +2.07% hurdle, so the
rotation target becomes DVY 25% / BOXX 75% and the first 15:50 run after the change buys about $16,500 of DVY.
Public: DVY fractional trading BUY_AND_SELL. The tax table keeps a row for any fund with sales this year (VTI).

DVY against VTI (2026-12-17, owner "investigate dvy, why it's so much different to vti"; Yahoo adjusted prices).
DVY is about 100 high-yield US stocks weighted by dividend: financials ~25%, utilities ~22%, consumer staples ~14%,
almost no technology. Alone it is the weaker fund: 8.3% a year against 10.5% since 2004, worst drop -62.6% against
-55.5% (2008: -32.9 / -37.0, 2020: -4.9 / +21.1, 2023: +1.1 / +26.0, 2022: +1.8 / -19.5). The May 29 - Nov 30 2026
gap (+5.4 against -2.6) is sector mix: XLK -15.1, XLF +11.0, XLE +12.0, XLP +11.5. Daily correlation with VTI 0.87
since 2004 but 0.37 over the last 252 sessions (beta 0.29). In the rotation it helps only because it leads in
different months than SSO does. On the Jun 30 window that the Dec 31 check will use, DVY is -3.0% so far against a
+2.0% hurdle: bought today, it would most likely be sold again at the first January run.

## Sector SPDRs in the rotation (tested 2026-12-17): rejected, not applied

Owner: "included all state streets sector etf into this, all the xl" (`research_notes/sectors_rot.py`, `.txt`).
Baseline live (DVY list): 14.4% / 0.94 / -17.6%, 10.6% after tax. XLU is reserved, so only the 8-sector lists
could go live. Lead over live a year ± bootstrap s.e. (share of resamples ahead):
+9 sectors 11.3% / -24.9%, -2.7 ± 1.2 (1%); +8 without XLU 11.7%, -2.3 ± 1.1 (2%); +8 with at most one US stock
pick 12.2% / -22.9%, -1.9 ± 0.9 (2%); 8 in DVY's place 11.8%, -2.3 ± 1.1; same capped 12.2%, -1.9 ± 0.9;
+10 (XLRE, XLC) capped 12.3%, -1.8 ± 0.9; sectors only 12.0% / -28.8%, -2.1 ± 1.7 (2008 -14.7%).
With sectors a US stock fund is held in 181-188 of 233 months (89 now) and both slots are US stock in 94-98 unless
capped; months below -5% rise from 15 to 23-27; 2026 goes from -1.8% to about -12%. A sector nearly always tops
the 6-month ranking, so the rotation stops diversifying the SSO half. Behind by two standard errors: a real loss.

XLU in the rotation (2026-12-17, owner: "Include xlu, robinhood don't need it anymore"; `research_notes/xlu_rot.py`,
`.txt`). Against live (DVY list, 14.4% / -17.6%, 10.6% after tax): live + XLU 13.7% / -20.1%, -0.6 ± 0.5 (7% of
resamples ahead); live + XLU with at most one US stock pick 14.2%, -0.15 ± 0.43; XLU in DVY's place 13.5%,
-0.75 ± 0.60; all nine sectors -2.7 ± 1.2, capped at one US pick -2.0 ± 0.9. No version ahead; not applied.
XLU stays on the reserved list in `public_run.py` only because nothing here trades it; the owner has said the
Robinhood side no longer uses it (its E state is 100% BOXX), so it can come off if XLU is ever adopted here.

## Re-ranking the rotation more often (tested 2026-12-17): rejected

Owner: "What about a biweekly rotation rebalancing" (`research_notes/rot_freq.py`, `.txt`). Each re-rank uses the
126 sessions to that day. Live (monthly): 14.4% / 0.94 / -17.6%, 10.6% after tax, 5.3 rotation changes a year.
Every 21 sessions (same pace, off the calendar) 13.9% / -20.5%, -0.4 ± 0.5; twice a month 13.5% / -23.1%, 9.8%
after tax, -0.8 ± 0.7; every 10 sessions 13.5% / -25.0%, 9.9%, -0.8 ± 0.8 (8.1 changes a year); weekly 13.2%,
9.5%, -1.1 ± 0.8; daily 12.5%, 9.0%, -1.6 ± 0.8 (30 changes a year). Return falls and the worst drop grows with
every step up in frequency; 2016-2026 loses 1.6 to 2.0 a year. Faster re-ranking would have helped in 2026
(+1.4 to +3.2 against -1.8) and is otherwise whipsaw. Consistent with the Nov 2026 day-of-month study (month-end best).

## Owner decision 2026-12-17: the rotation is re-ranked every other Friday

Owner: "Do it every other Friday", after the test above (every 10 sessions: 13.5% / -25.0%, -0.8 ± 0.8 a year
against monthly; logged as rejected on the evidence, adopted on the owner's call). Live rule in `public_run.py`:
rotation Fridays are 2026-12-18 and every 14 days after; the ranking uses the 126 sessions ending at the last
completed close before that Friday, with the T-bill hurdle over the same days, and holds until the next rotation
Friday. The IEF fallback test now uses the same window. A rotation Friday that is a market holiday trades at the
next run. Until the first rotation Friday the rotation stays as held (all BOXX), so the DVY buy that the Nov 30
month-end ranking called for on 2026-12-17 is not made. `backtest.py` and `research_notes/better.py` still model the
monthly rule until they are updated.
**Amended the same day (owner: "buy dvy today and let's see for the next two wks"):** the first rotation Friday is
2027-01-01, not 2026-12-18. Until then the rotation is fixed at DVY 25% + BOXX 25% (`ROT_BEFORE`), bought at the
2026-12-17 run. 2027-01-01 is a market holiday, so the first re-rank trades on Mon 2027-01-04 on the window ending
2026-12-31; rotation Fridays then run 01-15, 01-29, ...

## Every 1 / 2 / 3 / 4 Fridays (tested 2026-12-17): all behind the month-end rule

Owner: "continue the Friday rebalancing test, every 1/2/3/4 Friday rebalancing" (`research_notes/rot_fridays.py`,
`.txt`). Modeled as the live rule: ranked on the 126 sessions to the Thursday close, traded at the Friday close;
every starting week (phase) run. Month-end rule: 14.4% / 0.94 / -17.6%, 10.6% after tax, 5.3 changes a year.
| every | CAGR (phase average) | worst drop | after tax | vs month-end ± s.e. | changes / yr |
|---|---|---|---|---|---|
| 1 Friday | 12.9% | -24.2% | 9.4% | -1.3 ± 0.8 | 13.1 |
| 2 Fridays | 13.1% | -25.0% | 9.6% | -1.1 ± 0.7 | 8.5 |
| 3 Fridays | 13.1% | -25.0% | 9.6% | -1.2 ± 0.7 | 6.5 |
| 4 Fridays | 12.8% | -25.2% | 9.5% | -1.4 ± 0.7 | 5.5 |
All ten schedules are behind (-0.5 to -1.9), every one with a worst drop of -20% to -29%. The live schedule
(2 Fridays, phase A) is 13.1% / -25.2%, -1.1 ± 0.8. Frequency is not the cause: every 4 Fridays changes the
rotation as often as monthly and is 1.4 behind. Nor is the one-day lag (Friday's own close: -1.2 and -1.4). A
month-end ranking on the same 126-session window is +0.3 ± 0.5 traded that day and 0.0 ± 0.6 a day later. The gap
is month-end against any other day, as in the 2026-11 day-of-month study. On this evidence the month-end rule is
better than any Friday schedule by about one and a half standard errors; the owner's biweekly decision stands.

Why month-end (2026-12-17, owner: "Why is that.."; `research_notes/rot_dayofmonth.py`, `.txt`). Ranked once a month
on the k-th session, same 126-session window, traded that day: last session 14.8% (first of 20 overall and in each
half), sessions 17-19 and 1-2 13.4-13.6%, sessions 8-14 12.2-13.1% with worst drops of -26% to -31% against -20% to
-22% near the turn of the month. Mean of the 20 days 13.1%, st.dev. 0.58. Every 21 sessions at the 21 offsets:
11.8% to 14.6%, mean 13.0%, st.dev. 0.71. So an arbitrary day earns about 13.0-13.1% (the Friday schedules: 12.8-
13.1%) and month-end is the outlier. The U shape around the turn of the month looks like a calendar effect; the
extra 1.2 of the last session over its neighbours may be luck (rank correlation of the 20 days between the halves
-0.06). Mechanism not established. A fair forward estimate for month-end is between 13.1% and 14.8%.

## Owner decision 2026-12-17: back to the month-end rotation

Owner: "go back to month-end", after the Friday and day-of-month tests above. The every-other-Friday schedule is
withdrawn before it ever traded; `public_run.py` ranks at the last completed month-end again and trades a change at
the first 15:50 run of the new month. On the Nov 30 ranking the target is DVY 25% / BOXX 75% (owner the same day:
"buy dvy today"), bought at the 2026-12-17 run. Next check: the Dec 31 close, trading Mon 2027-01-04.
`backtest.py` and `better.py` were never changed and match the live rule.

Fix 2026-12-17 (owner: "fix the tax lot rounding"): the order lines printed quantities with six significant digits,
so the BOXX sale planned as 138.1313 shares printed, and was placed, as 138.131, and Public refused the lot
instruction because the lots summed to 138.1313. Quantities are now printed in full (`qf`) on the order lines, in
realized.csv, the weekly review and the guard messages. The lot arithmetic itself was right. Effect of the bug on
the day: 0.0003 BOXX and 0.0001 DVY fewer than planned, and the sale went by Public's default lots.
