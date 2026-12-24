# $5,000 paper account: SPX same-day options, own rules v2 (frozen 24 Dec 2026)

PAPER ONLY. No order is ever placed. v2 replaced v1 before any trade, after the owner said: no edge or not confident enough, don't trade.
**Staying out is the default.** Every test below must pass; confidence is never judged by feel on the day.

1. **Contract:** SPXW expiring the same day. Cash settled, European style, so nothing has to be sold before the close.
2. **Scan:** SPX every ~20 seconds from 15:30 to 15:50 ET (12:30-12:50 on 13:00 closes). At most one trade a day.
3. **Big day only:** SPX must be up or down at least 0.75% from the prior close. Side is against the day: put if up, call if down.
4. **Turn:** SPX must have come back at least 0.04% (~3 points) from its extreme since the scan began.
5. **Strike:** ~5 points out of the money; if the ask is above 5% of the account ($2.50 at the start), one or two strikes further out; else no trade.
6. **Fair price:** no trade if the ask is over 110% of fair value (`fair()` in paper.py: VIX1D and the average last-half-hour move of the last 250 sessions on file).
7. **Clean quotes:** no trade without a quote under 60 seconds old, a fresh VIX1D, or if the bid/ask gap is over 15% of the ask (or $0.10 if larger).
8. **Size and fill:** 1 contract at the highest fresh ask of Robinhood, Webull and Public. $1.20 a contract a side for fees (assumed).
9. **Exit:** resting sell at 3x the price paid, counted as filled only if it later trades $0.05 above that. Otherwise cash settlement at the official close.
10. **Stop:** no new trades once the account is below $2,500. Review after 40 trades or on 30 June 2027, whichever is first; no rule changes before that.

A skip on price or quotes is final for the day. Each no-trade day is logged with its reason. Also scored daily, not traded: the same idea without
the skip tests (0.25% move, no price test), a bot-style call/put volume tilt, always call, always put. That shows whether staying out helped.

**How strong is the evidence?** Weak. Modelled prices, `../skip_design.log`: days of 0.75%+ (about 82 a year, before tests 4-7) returned 1.11 per $1 in 2024-25
and 1.27 in 2026, 1.17 overall, 90% range 0.87 to 1.51, and 1.00 if options cost 10% more. The 0.75% cut was picked after seeing both periods.
The turn, the 3x exit and the 110% limit are untested judgement calls. `replay.log` is a plumbing check on five days, not evidence.
